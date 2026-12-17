"""Notificações dentro da aplicação: criar, listar as visíveis e marcar como lidas."""

import datetime


def _notificar(c, tarefa_id, titulo, rid, rnome, prazo, mensagem, origem, tipo="criada"):
    nid = c.execute("INSERT INTO notificacoes(tarefa_id,titulo,mensagem,prazo,responsavel_id,responsavel,origem,criado_em,tipo) "
                    "VALUES(?,?,?,?,?,?,?,?,?)", (tarefa_id, titulo, mensagem, prazo or None, rid, rnome or None, origem, agora(), tipo)).lastrowid
    try:
        _enfileirar_emails(c, nid, titulo, rid, rnome, prazo, mensagem, origem, tipo)
    except Exception as x:  # o e-mail nunca pode impedir a gravação de uma tarefa
        LOG.error("E-mail (fila): %s", x)


EVENTOS_PROPRIOS = "('alterada','concluida','excluida','equip_avaria','equip_concluida')"  # quem os provocou não os vê (já sabe)


def _visiveis(u):
    """Administradores veem todas as notificações; os outros só as das tarefas (ou equipamentos) em que são o responsável.
    Quem gere os equipamentos vê também todos os avisos dos equipamentos."""
    if u["papel"] == "admin":
        return "1=1", ()
    gestor = "n.tipo LIKE 'equip%' " if pode_gerir_equip(u) else ("n.tipo='equip_stock' " if pode_eq(u, "mat") else "")
    nao_meus = "(n.tipo IS NULL OR n.tipo NOT IN " + EVENTOS_PROPRIOS + " OR lower(COALESCE(n.origem,''))<>lower(?))"
    if u.get("pessoaId"):  # o responsável vê os avisos das suas tarefas (menos os das alterações que ele próprio fez)
        return ("(n.responsavel_id=?" + (" OR " + gestor if gestor else "") + ") AND " + nao_meus, (u["pessoaId"], u["username"]))
    if gestor:
        return "(" + gestor + ") AND " + nao_meus, (u["username"],)
    return "1=0", ()


def listar_notificacoes(c, u, tam=100):
    """As `tam` mais recentes (20 a 1000, por omissão 100); «temMais» diz se há mais antigas. O ecrã pede mais com «Carregar mais antigas»."""
    tam = max(20, min(1000, tam))
    cond, par = _visiveis(u)
    lista = [{"id": r["id"], "tid": r["tarefa_id"] or "", "tit": r["titulo"], "msg": r["mensagem"],
              "prazo": r["prazo"] or "", "resp": r["responsavel"] or "", "por": r["origem"] or "",
              "em": r["criado_em"], "tipo": r["tipo"] or "", "lida": bool(r["lida"]),
              "subst": bool(u.get("pessoaId") and r["responsavel_id"] and r["responsavel_id"] != u["pessoaId"] and u["papel"] != "admin")}
             for r in c.execute("SELECT n.*, EXISTS(SELECT 1 FROM notificacoes_lidas l WHERE l.notificacao_id=n.id AND l.utilizador_id=?) AS lida "
                                "FROM notificacoes n WHERE " + cond + " ORDER BY n.id DESC LIMIT %d" % (tam + 1), (u["id"],) + par)]
    tem_mais = len(lista) > tam
    lista = lista[:tam]
    nao = c.execute("SELECT COUNT(*) FROM notificacoes n WHERE " + cond + " AND NOT EXISTS(SELECT 1 FROM notificacoes_lidas l "
                    "WHERE l.notificacao_id=n.id AND l.utilizador_id=?)", par + (u["id"],)).fetchone()[0]
    return {"lista": lista, "naoLidas": nao, "temMais": tem_mais}


def marcar_lidas(c, u, d):
    """Guarda, por utilizador, que a notificação já foi vista."""
    cond, par = _visiveis(u)
    extra, ep = "", ()
    if d.get("todas") is not True:
        ids = [int(i) for i in d.get("ids", [])][:500]
        if not ids:
            return
        extra, ep = " AND n.id IN (%s)" % ",".join("?" * len(ids)), tuple(ids)
    with c:
        c.execute("INSERT INTO notificacoes_lidas(notificacao_id,utilizador_id,lida_em) "
                  "SELECT n.id, ?, ? FROM notificacoes n WHERE " + cond + extra + " ON CONFLICT DO NOTHING", (u["id"], agora()) + par + ep)


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.avisos.correio import _enfileirar_emails
from sgq.maquinas.permissoes import pode_eq, pode_gerir_equip
from sgq.nucleo.log import LOG
from sgq.nucleo.util import agora
