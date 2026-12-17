"""Estado do módulo documental enviado ao ecrã (documentos, tarefas, etc.) numa só leitura."""


# ---------------------------------------------------------------- estado (documentos e tarefas)


def ler_ficheiros_doc(c, doc_id):
    """Os anexos de UM documento (nome, tamanho, versões…), lidos só quando a sua ficha é aberta — não em ler_estado."""
    n_antigas = {r[0]: r[1] for r in c.execute(
        "SELECT ficheiro_id, COUNT(*) FROM ficheiro_versoes WHERE ficheiro_id IN "
        "(SELECT id FROM ficheiros WHERE doc_id=?) GROUP BY ficheiro_id", (doc_id,))}
    return [{"id": f["id"], "name": f["nome"], "size": f["tamanho"], "url": "/api/ficheiros/%d" % f["id"],
             "por": f["criado_por"] or "", "em": f["criado_em"] or "",
             "num": f["numero"] or 1, "nota": f["nota"] or "", "nv": n_antigas.get(f["id"], 0)}
            for f in c.execute("SELECT id, doc_id, nome, tamanho, criado_por, criado_em, numero, nota "
                                "FROM ficheiros WHERE doc_id=? ORDER BY id", (doc_id,))]


def ler_estado(u):
    c = ligar()
    try:
        versao = _versao(c)
        vazio = c.execute("SELECT valor FROM meta WHERE chave='iniciado'").fetchone() is None
        if vazio:
            return {"vazio": True, "versao": versao, "banco": NOME_BANCO(), "areas": listar_areas(c), "setores": listar_setores(c), "listas": ler_listas(c)}
        # Os ficheiros de cada documento só se leem quando a ficha é aberta (ler_ficheiros_doc, abaixo):
        # com muitos anexos no sistema, trazê-los todos aqui tornaria esta leitura lentíssima. Aqui só vai a contagem,
        # para a lista poder mostrar o 📎 com o número de anexos.
        n_fich = {r[0]: r[1] for r in c.execute("SELECT doc_id, COUNT(*) FROM ficheiros GROUP BY doc_id")}
        reqs = {}
        for r in c.execute("SELECT doc_id, req_id FROM documento_requisito"):
            reqs.setdefault(r["doc_id"], []).append(r["req_id"])
        docs = [{"id": d["id"], "cod": d["cod"], "tit": d["titulo"], "tipo": d["tipo"] or "",
                 "resp": d["pnome"] or d["responsavel"] or "", "respId": d["responsavel_id"],
                 "ver": d["versao"] or "", "apr": d["aprovacao"] or "",
                 "rev": d["revisao"] or "", "est": d["estado"] or "", "ob": d["obrigacao"] or "",
                 "loc": d["localizacao"] or "", "reqs": reqs.get(d["id"], []),
                 "nFich": n_fich.get(d["id"], 0),
                 "criadoPor": d["criado_por"] or "", "criadoEm": d["criado_em"] or "",
                 "altPor": d["alterado_por"] or "", "altEm": d["alterado_em"] or "", "rv": d["rev"] or 1, "lei": bool(d["leitura"])}
                for d in c.execute("SELECT d.*, p.nome AS pnome FROM documentos d "
                                   "LEFT JOIN pessoas p ON p.id=d.responsavel_id ORDER BY d.ordem")]
        n_coment = {r[0]: r[1] for r in c.execute("SELECT tarefa_id, COUNT(*) FROM tarefa_comentarios GROUP BY tarefa_id")}
        anexos_t = {}
        for f in c.execute("SELECT id, tarefa_id, nome, tamanho, criado_por, criado_em FROM tarefa_ficheiros ORDER BY id"):
            anexos_t.setdefault(f["tarefa_id"], []).append(
                {"id": f["id"], "name": f["nome"], "size": f["tamanho"], "url": "/api/tarefa-ficheiros/%d" % f["id"],
                 "por": f["criado_por"] or "", "em": f["criado_em"] or ""})
        # administradores veem todas as tarefas; os restantes só aquelas em que são o responsável
        vis, visp = ("1=1", ()) if u["papel"] == "admin" else (
            ("t.responsavel_id=?", (u["pessoaId"],)) if u.get("pessoaId") else ("1=0", ()))
        tasks = [{"id": t["id"], "tit": t["titulo"], "tipo": t["tipo"] or "", "doc": t["doc_cod"] or "", "docs": [x.strip() for x in (t["doc_cod"] or "").split(";") if x.strip()], "area": t["area"] or "", "files": anexos_t.get(t["id"], []), "nc": n_coment.get(t["id"], 0),
                  "resp": t["pnome"] or t["responsavel"] or "", "respId": t["responsavel_id"],
                  "prazo": t["prazo"] or "", "est": t["estado"] or "",
                  "notif": bool(t["notificar"]), "per": t["periodicidade"] or "", "dia": t["dia_auto"], "dataAuto": _data_auto(t) if t["periodicidade"] else "",
                  "serie": t["serie_id"] or "", "prox": _prox_data(t),
                  "criadoPor": t["criado_por"] or "", "criadoEm": t["criado_em"] or "",
                  "altPor": t["alterado_por"] or "", "altEm": t["alterado_em"] or "", "rv": t["rev"] or 1}
                 for t in c.execute("SELECT t.*, p.nome AS pnome FROM tarefas t "
                                    "LEFT JOIN pessoas p ON p.id=t.responsavel_id WHERE " + vis + " ORDER BY t.ordem", visp)]
        if nivel_modulo(u, "docs") == "nada":
            docs = []
        if nivel_modulo(u, "plan") == "nada":
            tasks = []
        return {"vazio": False, "versao": versao, "docs": docs, "tasks": tasks, "banco": NOME_BANCO(), "areas": listar_areas(c),
                "setores": listar_setores(c), "listas": ler_listas(c)}
    finally:
        c.close()


def _responsavel(c, x):
    """Devolve (responsavel_id, texto) a gravar. O texto é uma cópia do nome, para o histórico não se perder."""
    pid = x.get("respId")
    if pid not in (None, "", 0):
        r = c.execute("SELECT nome FROM pessoas WHERE id=?", (int(pid),)).fetchone()
        if r:
            return int(pid), r["nome"]
    return None, _txt(x.get("resp"))


def _chave_resp(rid, txt):
    return ("p", rid) if rid else ("t", txt)


def _campos_txt(*pares):
    """«Rótulo: valor; …» só com os campos preenchidos (para o detalhe da Auditoria ao criar/apagar)."""
    return "; ".join("%s: %s" % (k, v) for k, v in pares if _txt(v).strip()) or None


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.cadastros.areas import listar_areas
from sgq.comum.cadastros.listas import ler_listas
from sgq.comum.acesso.permissoes import nivel_modulo
from sgq.comum.cadastros.setores import listar_setores
from sgq.documental.recorrencia import _data_auto, _prox_data
from sgq.nucleo.bd_acesso import NOME_BANCO, _versao, ligar
from sgq.nucleo.util import _txt
