"""Histórico de versões dos documentos, comparação e confirmações de leitura."""

import json


# ---------------------------------------------------------------- versões de documentos e confirmação de leitura
_ROT_SNAP = {"cod": "Código", "titulo": "Título", "tipo": "Tipo", "versao": "Versão", "aprovacao": "Aprovação", "revisao": "Próxima revisão", "estado": "Estado",
             "obrigacao": "Obrigação", "localizacao": "Localização", "responsavel": "Responsável", "requisitos": "Requisitos", "leitura": "Confirmação de leitura"}


def _dados_snap(novo, resp, reqs, lei):
    d = {k: _txt(novo.get(k)) for k in ("cod", "titulo", "tipo", "versao", "aprovacao", "revisao", "estado", "obrigacao", "localizacao")}
    d.update({"responsavel": _txt(resp), "requisitos": sorted(str(r) for r in reqs), "leitura": "sim" if lei else "não"})
    return d


def _snap_doc(c, doc_id, quem, ts, dados, nota):
    """Guarda uma fotografia dos dados do documento (histórico de versões, para comparar)."""
    n = c.execute("SELECT COALESCE(MAX(num), 0) + 1 FROM doc_versoes WHERE doc_id=?", (doc_id,)).fetchone()[0]
    c.execute("INSERT INTO doc_versoes(doc_id,num,versao,dados,nota,criado_por,criado_em) VALUES(?,?,?,?,?,?,?)",
              (doc_id, n, dados.get("versao", ""), json.dumps(dados, ensure_ascii=False), nota[:300], quem, ts))


def doc_versoes(c, doc_id):
    out = []
    for r in c.execute("SELECT * FROM doc_versoes WHERE doc_id=? ORDER BY num DESC LIMIT 200", (doc_id,)):
        try:
            d = json.loads(r["dados"])
        except ValueError:
            d = {}
        out.append({"num": r["num"], "versao": r["versao"] or "", "nota": r["nota"] or "", "por": r["criado_por"] or "", "em": r["criado_em"], "dados": d})
    return out


def _pessoas_com_docs(c):
    """Contas ativas com acesso ao módulo Documentos: [(username, nome)]."""
    out = []
    for r in c.execute("SELECT u.username, u.papel, p.nome, up.modulos FROM utilizadores u LEFT JOIN pessoas p ON p.id=u.pessoa_id "
                       "LEFT JOIN utilizador_permissoes up ON up.utilizador_id=u.id WHERE u.ativo=1 ORDER BY lower(u.username)"):
        if r["papel"] != "admin":
            try:
                m = json.loads(r["modulos"]) if r["modulos"] else None
            except ValueError:
                m = None
            if (m.get("docs", "nada") if m is not None else "editar") == "nada":
                continue
        out.append((r["username"], r["nome"] or r["username"]))
    return out


def doc_leituras(c, u, doc_id):
    d = c.execute("SELECT id, cod, titulo, versao, leitura FROM documentos WHERE id=?", (doc_id,)).fetchone()
    if not d:
        raise ErroHTTP(404, "Documento não encontrado.")
    ver = d["versao"] or ""
    lidos = [{"u": r["utilizador"], "em": r["lido_em"]} for r in c.execute("SELECT utilizador, lido_em FROM doc_leituras WHERE doc_id=? AND versao=? ORDER BY lido_em", (doc_id, ver))]
    nomes = dict(_pessoas_com_docs(c))
    ja = {x["u"].lower() for x in lidos}
    for x in lidos:
        x["nome"] = nomes.get(x["u"], x["u"])
    out = {"lei": bool(d["leitura"]), "versao": ver, "euLi": u["username"].lower() in ja, "lidos": lidos if nivel_modulo(u, "docs") == "editar" else [x for x in lidos if x["u"].lower() == u["username"].lower()]}
    if nivel_modulo(u, "docs") == "editar":
        out["pendentes"] = [nome for un, nome in nomes.items() if un.lower() not in ja]
    return out


def doc_confirmar_leitura(c, u, doc_id):
    d = c.execute("SELECT id, cod, titulo, versao, leitura FROM documentos WHERE id=?", (doc_id,)).fetchone()
    if not d:
        raise ErroHTTP(404, "Documento não encontrado.")
    ver = d["versao"] or ""
    with c:
        if c.execute("SELECT 1 FROM doc_leituras WHERE doc_id=? AND versao=? AND lower(utilizador)=lower(?)", (doc_id, ver, u["username"])).fetchone():
            return {"ok": True, "jaConfirmado": True}
        c.execute("INSERT INTO doc_leituras(doc_id,versao,utilizador,lido_em) VALUES(?,?,?,?)", (doc_id, ver, u["username"], agora()))
        auditar(c, u["username"], "ler", "documento", doc_id, "%s – %s" % (d["cod"], d["titulo"]), "Confirmou a leitura da versão %s" % (ver or "—"))
    return {"ok": True}


def leituras_pendentes(c, u):
    """Documentos que exigem confirmação de leitura e que este utilizador ainda não confirmou (na versão atual)."""
    out = []
    for d in c.execute("SELECT d.id, d.cod, d.titulo, d.versao FROM documentos d WHERE d.leitura=1 AND COALESCE(d.estado,'')<>'Obsoleto' ORDER BY d.cod"):
        if not c.execute("SELECT 1 FROM doc_leituras WHERE doc_id=? AND versao=? AND lower(utilizador)=lower(?)", (d["id"], d["versao"] or "", u["username"])).fetchone():
            out.append({"id": d["id"], "cod": d["cod"], "tit": d["titulo"], "ver": d["versao"] or ""})
    return out


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import nivel_modulo
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
