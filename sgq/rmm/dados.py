"""RMM: RMMs, tipos, critérios de aceitação (com versões), verificações e movimentos. Toda a leitura/gravação da base de dados.
O resto vive em ficheiros próprios (base, criterios, verificacoes); este ficheiro junta-os todos, por isso o resto do programa continua a usar «dados.X»."""

import datetime
import json

from sgq.comum.cadastros.grupos_cat import Catalogo
from sgq.nucleo.auditoria import auditar  # noqa: F401
from sgq.nucleo.bd import ErroIntegridade
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora
from sgq.nucleo.util import agora  # noqa: F401
from sgq.rmm.base import CAMPOS_EQ, CATEGORIAS_TIPO, ESTADOS_EQ, TIPOS_CAL, TIPOS_MOV, aud, avisos, config, data_iso, inteiro, meta_get, nome_utilizador, num, pessoa, txt  # noqa: F401
from sgq.rmm.calculo import add_months, estado_cal, hoje
from sgq.rmm.criterios import acao_criterio, editar_criterio, eliminar_criterio, eliminar_tipo, guardar_tipo, nova_versao_criterio, novo_criterio, restaurar_versao_criterio  # noqa: F401
from sgq.rmm.reciclagem import guardar_catalogo, guardar_equipamento as guardar_equipamento_rec, guardar_foto as guardar_foto_rec
from sgq.rmm.verificacoes import _calcular, _criterio_snapshot, _motivo_padrao, _padrao_valido, _ultrapassadas, anular_cal, carregar_cal, concluir_cal, eliminar_rascunho, guardar_cal, listar_calibracoes  # noqa: F401


# ---------------------------------------------------------------- equipamentos
def listar_equipamentos(c, so_id=None):
    hj = hoje()
    av, urg = avisos(c)
    ultimas = {}
    for r in c.execute("SELECT * FROM rmm_calibracoes WHERE estado='Concluída' ORDER BY data, id"):
        ultimas[r["equipamento_id"]] = r
    ncal = {r[0]: r[1] for r in c.execute("SELECT equipamento_id, COUNT(*) FROM rmm_calibracoes WHERE estado='Concluída' GROUP BY equipamento_id")}
    nfic = {r[0]: r[1] for r in c.execute("SELECT equipamento_id, COUNT(*) FROM rmm_ficheiros WHERE equipamento_id IS NOT NULL GROUP BY equipamento_id")}
    fotos = {r[0]: r[1] or "x" for r in c.execute("SELECT equipamento_id, atualizado_em FROM rmm_fotos")}
    cods = {r["id"]: r["codigo"] for r in c.execute("SELECT id, codigo FROM rmm_equipamentos")}
    crit = {r["id"]: r for r in c.execute("SELECT * FROM rmm_criterios")}
    tipos = {r["id"]: r["nome"] for r in c.execute("SELECT id, nome FROM rmm_tipos")}
    pess = {r["id"]: r for r in c.execute("SELECT id, nome, setor FROM pessoas")}
    deps = {}
    for r in c.execute("SELECT padrao_id, COUNT(*) FROM rmm_equipamentos WHERE padrao_id IS NOT NULL AND sujeito=1 AND estado='Ativo' GROUP BY padrao_id"):
        deps[r[0]] = r[1]
    out = []
    q = "SELECT * FROM rmm_equipamentos" + (" WHERE id=?" if so_id else "")
    linhas = list(c.execute(q, (so_id,) if so_id else ()))
    linhas.sort(key=lambda e: _chave_codigo(e["codigo"]))
    for e in linhas:
        ult = ultimas.get(e["id"])
        est, prox, dias = estado_cal(e, ult, hj, av, urg)
        prob = []
        if e["sujeito"] and e["estado"] == "Ativo":
            if not e["modo"]:
                prob.append("Modo de verificação por definir")
            if not e["periodicidade"]:
                prob.append("Sem periodicidade")
            if e["modo"] == "Interna":
                if not e["criterio_id"]:
                    prob.append("Sem critério de aceitação")
                if not e["padrao_id"]:
                    prob.append("Sem padrão definido")
        d = dict(e)
        p = pess.get(e["detentor_id"])
        d.update(tipo=tipos.get(e["tipo_id"], ""), padrao_cod=cods.get(e["padrao_id"], ""),
                 detentor=(p["nome"] if p else (e["detentor"] or "")), detentor_setor=(p["setor"] or "" if p else ""),
                 criterio_nome=(crit[e["criterio_id"]]["nome"] if e["criterio_id"] in crit else ""),
                 ultima=ult["data"] if ult else "", ultima_resultado=ult["resultado"] if ult else "",
                 ultima_certificado=(ult["certificado"] or "") if ult else "", ultima_executante=((ult["executante"] or ult["entidade"] or "") if ult else ""),
                 ultima_padrao=(ult["padrao_cod"] or "") if ult else "", ultima_tipo=(ult["tipo"] or "") if ult else "",
                 proxima=prox or "", dias=dias, estado_cal=est, problemas=prob, n_cal=ncal.get(e["id"], 0), n_dependentes=deps.get(e["id"], 0), n_fich=nfic.get(e["id"], 0), foto=fotos.get(e["id"], ""),
                 utilizavel=(e["estado"] == "Ativo" and est in ("Em dia", "A vencer", "Urgente", "Não sujeito")))
        out.append(d)
    return out


def gravar_foto(c, u, eid, dados):
    """Foto do RMM (PNG, JPG, GIF ou WEBP, até 5 MB). Substitui a anterior."""
    from sgq.comum.personalizacao.aparencia import _tipo_imagem
    mime = _tipo_imagem(dados)
    if not mime:
        raise ErroHTTP(400, "A foto tem de ser uma imagem PNG, JPG, GIF ou WEBP (até 5 MB).")
    eq = c.execute("SELECT codigo FROM rmm_equipamentos WHERE id=?", (eid,)).fetchone()
    if not eq:
        raise ErroHTTP(404, "RMM não encontrado.")
    c.execute("DELETE FROM rmm_fotos WHERE equipamento_id=?", (eid,))
    c.execute("INSERT INTO rmm_fotos(equipamento_id,mime,conteudo,atualizado_em,atualizado_por) VALUES(?,?,?,?,?)", (eid, mime, dados, agora(), u["username"]))
    aud(c, u, "alterar", "rmm_equipamento", eid, eq["codigo"], {"Foto": ["", "atualizada"]})


def apagar_foto(c, u, eid):
    eq = c.execute("SELECT id, codigo FROM rmm_equipamentos WHERE id=?", (eid,)).fetchone()
    if not eq:
        raise ErroHTTP(404, "RMM não encontrado.")
    guardar_foto_rec(c, eq, u["username"])  # fica na Reciclagem
    c.execute("DELETE FROM rmm_fotos WHERE equipamento_id=?", (eid,))
    aud(c, u, "alterar", "rmm_equipamento", eid, eq["codigo"], {"Foto": ["", "removida"]})


def _chave_codigo(cod):
    """Ordena os códigos numericamente quando são números (101 antes de 1000), senão por texto."""
    cod = str(cod or "")
    return (0, int(cod), "") if cod.isdigit() else (1, 0, cod.lower())


def criterios_por_rever(c):
    meses = int(meta_get(c, "rmm_rever_meses", 12))
    limite = add_months(hoje(), -meses).isoformat()
    return [dict(r) for r in c.execute(
        "SELECT id, nome, versao, revisto_em, valido_desde FROM rmm_criterios WHERE ativo=1 AND (revisto_em IS NULL OR revisto_em='' OR revisto_em<?)", (limite,))]


def resumo(c, eqs=None):
    eqs = eqs if eqs is not None else listar_equipamentos(c)
    ativos = [e for e in eqs if e["sujeito"] and e["estado"] == "Ativo"]
    cont = {}
    for e in ativos:
        cont[e["estado_cal"]] = cont.get(e["estado_cal"], 0) + 1
    av, urg = avisos(c)
    risco = [dict(id=e["id"], codigo=e["codigo"], designacao=e["designacao"], estado_cal=e["estado_cal"], proxima=e["proxima"], dias=e["dias"], n=e["n_dependentes"])
             for e in ativos if e["e_padrao"] and e["n_dependentes"] and e["estado_cal"] in ("A vencer", "Urgente", "Vencido", "Não conforme", "Sem verificação")]
    risco.sort(key=lambda x: (x["dias"] if x["dias"] is not None else -10**6, x["codigo"]))
    rascunhos = c.execute("SELECT COUNT(*) FROM rmm_calibracoes WHERE estado='Rascunho'").fetchone()[0]
    return dict(rascunhos=rascunhos, padroesRisco=risco, total=len(eqs), sujeitos=len(ativos), contagem=cont, avisoDias=av, urgenteDias=urg,
                naoUtilizaveis=[e["id"] for e in ativos if e["estado_cal"] in ("Vencido", "Não conforme", "Sem verificação")],
                criteriosRever=criterios_por_rever(c),
                semCriterio=sum(1 for e in ativos if "Sem critério de aceitação" in e["problemas"]),
                semPadrao=sum(1 for e in ativos if "Sem padrão definido" in e["problemas"]),
                semPeriodicidade=sum(1 for e in ativos if "Sem periodicidade" in e["problemas"]))


def listar_tipos(c):
    return [dict(x) for x in c.execute("SELECT t.*, (SELECT COUNT(*) FROM rmm_equipamentos e WHERE e.tipo_id=t.id) AS n FROM rmm_tipos t ORDER BY lower(nome)")]


def listar_criterios(c):
    return [dict(x) for x in c.execute(
        "SELECT k.*, t.nome AS tipo, (SELECT COUNT(*) FROM rmm_equipamentos e WHERE e.criterio_id=k.id) AS n_equip, "
        "(SELECT COUNT(*) FROM rmm_calibracoes v WHERE v.criterio_id=k.id) AS n_cal "
        "FROM rmm_criterios k LEFT JOIN rmm_tipos t ON t.id=k.tipo_id ORDER BY lower(k.nome), k.versao DESC")]


def tudo(c):
    """Tudo o que o ecrã precisa de uma vez (RMMs, tipos, critérios, configuração e resumo)."""
    eqs = listar_equipamentos(c)
    return {"equipamentos": eqs, "tipos": listar_tipos(c), "criterios": listar_criterios(c), "grupos": CAT.lista(c), "config": config(c), "resumo": resumo(c, eqs)}


def detalhe_equipamento(c, eid):
    eq = listar_equipamentos(c, eid)
    if not eq:
        raise ErroHTTP(404, "RMM não encontrado.")
    eq = eq[0]
    venc = _ultrapassadas(c, {eid})
    eq["calibracoes"] = [dict(x, ultrapassada=x["id"] in venc) for x in c.execute(
        "SELECT categoria,id,tipo,data,estado,resultado,proxima,entidade,certificado,executante,origem,padrao_cod, (SELECT COUNT(*) FROM rmm_ficheiros f WHERE f.calibracao_id=rmm_calibracoes.id) AS n_fich FROM rmm_calibracoes WHERE equipamento_id=? ORDER BY data DESC, id DESC", (eid,))]
    eq["ficheiros_cal"] = [dict(f) for f in c.execute(
        "SELECT f.id, f.nome, f.tamanho, f.criado_por, f.criado_em, f.calibracao_id, k.data, k.tipo, k.estado FROM rmm_ficheiros f JOIN rmm_calibracoes k ON k.id=f.calibracao_id WHERE k.equipamento_id=? ORDER BY k.data DESC, f.id", (eid,))]
    eq["movimentos"] = [dict(x) for x in c.execute("SELECT * FROM rmm_movimentos WHERE equipamento_id=? ORDER BY data DESC, id DESC", (eid,))]
    eq["ficheiros"] = [dict(x) for x in c.execute("SELECT id,nome,tamanho,criado_por,criado_em FROM rmm_ficheiros WHERE equipamento_id=? ORDER BY id", (eid,))]
    eq["dependentes"] = [dict(x) for x in c.execute("SELECT id, codigo, designacao FROM rmm_equipamentos WHERE padrao_id=? AND sujeito=1 AND estado='Ativo' ORDER BY codigo", (eid,))]
    eq["usadoComoPadrao"] = c.execute("SELECT COUNT(*) FROM rmm_equipamentos WHERE padrao_id=?", (eid,)).fetchone()[0]
    return eq


def guardar_equipamento(c, u, d, eid=None):
    cod, des = txt(d.get("codigo")), txt(d.get("designacao"))
    if not cod or not des:
        raise ErroHTTP(400, "Indique o código e a designação.")
    modo = txt(d.get("modo"))
    if modo not in ("", "Interna", "Externa"):
        raise ErroHTTP(400, "Modo de verificação inválido.")
    estado = txt(d.get("estado")) or "Ativo"
    if estado not in ESTADOS_EQ:
        raise ErroHTTP(400, "Estado inválido.")
    p = pessoa(c, d.get("detentor_id"), "detentor")
    grupo, familia = CAT.resolver(c, d.get("grupo"), d.get("familia"))
    novo = {k: txt(d.get(k)) for k in CAMPOS_EQ}
    novo.update(grupo=grupo, familia=familia)
    novo.update(tipo_id=inteiro(d.get("tipo_id"), "tipo"), sujeito=1 if d.get("sujeito") in (1, True, "1", "Sim") else 0, modo=modo,
                detentor_id=p["id"] if p else None, detentor=(p["nome"] if p else txt(d.get("detentor"))),
                periodicidade=inteiro(d.get("periodicidade"), "periodicidade", 1, 240), padrao_id=inteiro(d.get("padrao_id"), "padrão"),
                criterio_id=inteiro(d.get("criterio_id"), "critério"), e_padrao=1 if d.get("e_padrao") in (1, True, "1") else 0,
                erro_padrao=num(d.get("erro_padrao"), "erro do padrão"), incerteza_padrao=num(d.get("incerteza_padrao"), "incerteza do padrão"),
                un_padrao=txt(d.get("un_padrao")), estado=estado)
    old = c.execute("SELECT * FROM rmm_equipamentos WHERE id=?", (eid,)).fetchone() if eid else None
    if eid and not old:
        raise ErroHTTP(404, "RMM não encontrado.")
    if novo["tipo_id"] and (not old or old["tipo_id"] != novo["tipo_id"]):  # ao ligar um tipo, o RMM padrão do tipo passa para o RMM (se ele não tiver outro escolhido agora)
        tp = c.execute("SELECT padrao_id FROM rmm_tipos WHERE id=?", (novo["tipo_id"],)).fetchone()
        if tp and tp["padrao_id"] and tp["padrao_id"] != eid and (novo["padrao_id"] is None or (old and novo["padrao_id"] == old["padrao_id"])):
            novo["padrao_id"] = tp["padrao_id"]
    if novo["padrao_id"] and novo["padrao_id"] == eid:
        raise ErroHTTP(400, "Um RMM não pode ser o seu próprio padrão.")
    try:
        if eid:
            difs = {k: [old[k], v] for k, v in novo.items() if (old[k] if old[k] is not None else "") != (v if v is not None else "")}
            if difs:
                sets = ",".join("%s=?" % k for k in novo)
                c.execute("UPDATE rmm_equipamentos SET %s, alterado_por=?, alterado_em=? WHERE id=?" % sets, list(novo.values()) + [u["username"], agora(), eid])
                aud(c, u, "alterar", "rmm_equipamento", eid, cod, difs)
            return eid
        novo.update(origem="Manual", criado_por=u["username"], criado_em=agora())
        eid = c.execute("INSERT INTO rmm_equipamentos(%s) VALUES(%s)" % (",".join(novo), ",".join("?" * len(novo))), list(novo.values())).lastrowid
        aud(c, u, "criar", "rmm_equipamento", eid, cod, des)
        return eid
    except ErroIntegridade:
        raise ErroHTTP(409, "Já existe um RMM com o código %s." % cod)


LOTE_EQ = ("detentor_id", "tipo_id", "grupo", "familia", "modo", "periodicidade", "criterio_id", "padrao_id", "estado", "sujeito", "localizacao")


def editar_lote(c, u, ids, campos):
    """Edição em lote: aplica os mesmos campos a vários RMMs. Devolve {alterados, erros:[…]}; cada RMM fica na auditoria como numa edição normal."""
    if not isinstance(ids, list) or not ids:
        raise ErroHTTP(400, "Selecione pelo menos um RMM.")
    if not isinstance(campos, dict) or not campos:
        raise ErroHTTP(400, "Escolha pelo menos um campo para alterar.")
    nao = [k for k in campos if k not in LOTE_EQ]
    if nao:
        raise ErroHTTP(400, "Campo não permitido em lote: %s." % ", ".join(nao))
    if "grupo" in campos and "familia" not in campos:
        campos = dict(campos, familia="")  # mudar de família limpa o grupo, que pertence à família anterior
    ok, erros = 0, []
    for eid in ids:
        try:
            eid = int(eid)
        except (TypeError, ValueError):
            continue
        old = c.execute("SELECT * FROM rmm_equipamentos WHERE id=?", (eid,)).fetchone()
        if not old:
            erros.append("RMM %s não encontrado." % eid)
            continue
        d = dict(old)
        d.update(campos)
        try:
            with c:
                guardar_equipamento(c, u, d, eid)
            ok += 1
        except ErroHTTP as x:
            erros.append("%s: %s" % (old["codigo"], x.msg if hasattr(x, "msg") else x))
    with c:
        aud(c, u, "editar em lote", "rmm_equipamento", None, "%d RMM(s)" % ok, {"campos": sorted(campos), "ids": ids})
    return {"alterados": ok, "erros": erros}


def eliminar_equipamento(c, u, eid):
    eq = c.execute("SELECT codigo FROM rmm_equipamentos WHERE id=?", (eid,)).fetchone()
    if not eq:
        raise ErroHTTP(404, "RMM não encontrado.")
    if c.execute("SELECT 1 FROM rmm_calibracoes WHERE equipamento_id=?", (eid,)).fetchone() or c.execute("SELECT 1 FROM rmm_equipamentos WHERE padrao_id=?", (eid,)).fetchone():
        raise ErroHTTP(409, "Tem verificações ou é padrão de outros RMMs: passe-o a «Inativo» em vez de o apagar.")
    guardar_equipamento_rec(c, c.execute("SELECT * FROM rmm_equipamentos WHERE id=?", (eid,)).fetchone(), u["username"])  # fica na Reciclagem
    c.execute("DELETE FROM rmm_fotos WHERE equipamento_id=?", (eid,))
    c.execute("DELETE FROM rmm_ficheiros WHERE equipamento_id=?", (eid,))
    c.execute("DELETE FROM rmm_movimentos WHERE equipamento_id=?", (eid,))
    c.execute("DELETE FROM rmm_equipamentos WHERE id=?", (eid,))
    aud(c, u, "eliminar", "rmm_equipamento", eid, eq["codigo"])


def registar_movimento(c, u, d):
    tipo = txt(d.get("tipo"))
    if tipo not in TIPOS_MOV:
        raise ErroHTTP(400, "Tipo de movimento inválido.")
    eq = c.execute("SELECT * FROM rmm_equipamentos WHERE id=?", (inteiro(d.get("equipamento_id"), "equipamento"),)).fetchone()
    if not eq:
        raise ErroHTTP(404, "RMM não encontrado.")
    dt = data_iso(d.get("data") or hoje().isoformat(), "data", True)
    de_p = c.execute("SELECT id, nome FROM pessoas WHERE id=?", (eq["detentor_id"],)).fetchone() if eq["detentor_id"] else None
    de = de_p["nome"] if de_p else (eq["detentor"] or "")
    para_p = pessoa(c, d.get("para_id"), "destino")
    para = para_p["nome"] if para_p else txt(d.get("para"))
    c.execute("INSERT INTO rmm_movimentos(equipamento_id,data,tipo,de,de_id,para,para_id,notas,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?,?,?)",
              (eq["id"], dt, tipo, de, de_p["id"] if de_p else None, para, para_p["id"] if para_p else None, txt(d.get("notas")), u["username"], agora()))
    if tipo in ("Troca", "Atribuição") and para:
        c.execute("UPDATE rmm_equipamentos SET detentor=?, detentor_id=?, alterado_por=?, alterado_em=? WHERE id=?",
                  (para, para_p["id"] if para_p else None, u["username"], agora(), eq["id"]))
    if tipo == "Devolução":
        c.execute("UPDATE rmm_equipamentos SET detentor='', detentor_id=NULL, alterado_por=?, alterado_em=? WHERE id=?", (u["username"], agora(), eq["id"]))
    if tipo == "Abate":
        c.execute("UPDATE rmm_equipamentos SET estado='Inativo', alterado_por=?, alterado_em=? WHERE id=?", (u["username"], agora(), eq["id"]))
    aud(c, u, "movimento", "rmm_equipamento", eq["id"], eq["codigo"], "%s: %s → %s" % (tipo, de or "—", para or "—"))


# cadastro de grupos e famílias dos equipamentos do RMM (o equipamento guarda o nome do grupo e da família)
CAT = Catalogo("rmm_grupos", "rmm_familias", "rmm_equipamentos", "rmm_", "RMM(s)", "Cadastros › Famílias e grupos", lixo=guardar_catalogo)
