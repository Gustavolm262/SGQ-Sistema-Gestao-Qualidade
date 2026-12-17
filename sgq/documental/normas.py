"""Normas e requisitos: criar, editar, apagar e carga inicial."""

import json
import re
from sgq.documental.dados_iniciais import NORMAS_INICIAIS


def semear_normas(c):
    """Carga inicial das normas e requisitos que antes estavam no código. Corre uma só vez (marca em meta)."""
    if c.execute("SELECT 1 FROM meta WHERE chave='normas_semeadas'").fetchone():
        return
    with c:
        nn = nr = 0
        if c.execute("SELECT COUNT(*) FROM normas").fetchone()[0] == 0:
            ts = agora()
            for i, n in enumerate(NORMAS_INICIAIS):
                c.execute("INSERT INTO normas(id,nome,edicao,prazos,acao,ordem,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?)",
                          (n["id"], n["nome"], n["edicao"], n["prazos"], n["acao"], i, "(carga inicial)", ts))
                nn += 1
                for cod, tit, nota in n["reqs"]:
                    c.execute("INSERT INTO requisitos(id,norma_id,codigo,titulo,nota,criado_por,criado_em) VALUES(?,?,?,?,?,?,?)",
                              ("%s-%s" % (n["id"], cod), n["id"], cod, tit, nota, "(carga inicial)", ts))
                    nr += 1
            auditar(c, "(servidor)", "criar", "norma", None, "carga inicial", "%d normas e %d requisitos importados" % (nn, nr))
        _meta(c, "normas_semeadas", "1")


# ---------------------------------------------------------------- normas e requisitos
RE_NORMA = re.compile(r"^[A-Za-z0-9_]{1,20}$")  # sem hífen: o id do requisito é "norma-ponto"


def _bump(c):
    """Sobe a versão dos dados: quem tiver documentos abertos vê o aviso e recarrega (as ligações mudaram)."""
    c.execute("UPDATE meta SET valor=CAST(valor AS INTEGER)+1 WHERE chave='versao'")


def listar_normas(c):
    ligs = {r[0]: r[1] for r in c.execute("SELECT req_id, COUNT(*) FROM documento_requisito GROUP BY req_id")}
    reqs = {}
    for r in c.execute("SELECT * FROM requisitos ORDER BY norma_id, codigo"):
        reqs.setdefault(r["norma_id"], []).append(
            {"id": r["id"], "codigo": r["codigo"], "titulo": r["titulo"], "nota": r["nota"] or "",
             "docs": ligs.get(r["id"], 0),
             "criadoPor": r["criado_por"] or "", "criadoEm": r["criado_em"] or "",
             "altPor": r["alterado_por"] or "", "altEm": r["alterado_em"] or ""})
    return [{"id": n["id"], "nome": n["nome"], "edicao": n["edicao"] or "", "prazos": n["prazos"] or "",
             "acao": n["acao"] or "", "reqs": reqs.get(n["id"], []),
             "criadoPor": n["criado_por"] or "", "criadoEm": n["criado_em"] or "",
             "altPor": n["alterado_por"] or "", "altEm": n["alterado_em"] or ""}
            for n in c.execute("SELECT * FROM normas ORDER BY ordem, id")]


def _dados_norma(d):
    nome = _txt(d.get("nome")).strip()
    if not nome:
        raise ValueError("Indique o nome da norma.")
    if len(nome) > 80:
        raise ValueError("O nome da norma é demasiado longo (máximo 80 caracteres).")
    return (nome, _txt(d.get("edicao")).strip()[:1000], _txt(d.get("prazos")).strip()[:3000],
            _txt(d.get("acao")).strip()[:3000])


def criar_norma(c, u, d):
    nome, edicao, prazos, acao = _dados_norma(d)
    nid = _txt(d.get("id")).strip()
    if not RE_NORMA.match(nid):
        raise ValueError("O identificador deve ter 1 a 20 caracteres (letras, números ou sublinhado; sem espaços nem hífen).")
    with c:
        if c.execute("SELECT 1 FROM normas WHERE lower(id)=lower(?) OR lower(nome)=lower(?)", (nid, nome)).fetchone():
            raise ErroHTTP(409, "Já existe uma norma com esse identificador ou com esse nome.")
        ordem = c.execute("SELECT COALESCE(MAX(ordem), -1) + 1 FROM normas").fetchone()[0]
        c.execute("INSERT INTO normas(id,nome,edicao,prazos,acao,ordem,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?)",
                  (nid, nome, edicao, prazos, acao, ordem, u["username"], agora()))
        auditar(c, u["username"], "criar", "norma", nid, nome)
    return nid


def atualizar_norma(c, u, nid, d):
    nome, edicao, prazos, acao = _dados_norma(d)
    with c:
        old = c.execute("SELECT * FROM normas WHERE id=?", (nid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Norma não encontrada.")
        if c.execute("SELECT 1 FROM normas WHERE lower(nome)=lower(?) AND id<>?", (nome, nid)).fetchone():
            raise ErroHTTP(409, "Já existe outra norma com esse nome.")
        novo = {"nome": nome, "edicao": edicao, "prazos": prazos, "acao": acao}
        difs = {k: [_txt(old[k]), v] for k, v in novo.items() if _txt(old[k]) != v}
        if not difs:
            return
        c.execute("UPDATE normas SET nome=?,edicao=?,prazos=?,acao=?,alterado_por=?,alterado_em=? WHERE id=?",
                  (nome, edicao, prazos, acao, u["username"], agora(), nid))
        auditar(c, u["username"], "alterar", "norma", nid, nome, json.dumps(difs, ensure_ascii=False))


def apagar_norma(c, u, nid):
    with c:
        old = c.execute("SELECT * FROM normas WHERE id=?", (nid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Norma não encontrada.")
        nreq = c.execute("SELECT COUNT(*) FROM requisitos WHERE norma_id=?", (nid,)).fetchone()[0]
        ligs = [[x[0], x[1]] for x in c.execute("SELECT doc_id, req_id FROM documento_requisito WHERE req_id IN (SELECT id FROM requisitos WHERE norma_id=?)", (nid,))]
        _lixo_registo(c, "norma", old, old["nome"], u["username"], ligacoes=ligs)
        nlig = c.execute("DELETE FROM documento_requisito WHERE req_id IN (SELECT id FROM requisitos WHERE norma_id=?)",
                         (nid,)).rowcount
        npdf = c.execute("DELETE FROM normas_ficheiros WHERE norma=?", (nid,)).rowcount
        c.execute("DELETE FROM normas WHERE id=?", (nid,))  # os requisitos saem em cascata
        if nlig:
            _bump(c)
        partes = ["%d requisito(s)" % nreq]
        if nlig:
            partes.append("%d ligação(ões) de documentos" % nlig)
        if npdf:
            partes.append("%d PDF(s)" % npdf)
        auditar(c, u["username"], "eliminar", "norma", nid, old["nome"], "removidos: " + ", ".join(partes))


def _dados_req(d):
    cod, tit = _txt(d.get("codigo")).strip(), _txt(d.get("titulo")).strip()
    if not cod:
        raise ValueError("Indique o ponto (número) do requisito.")
    if len(cod) > 40:
        raise ValueError("O ponto do requisito é demasiado longo (máximo 40 caracteres).")
    if not tit:
        raise ValueError("Indique o título do requisito.")
    return cod, tit[:500], _txt(d.get("nota")).strip()[:2000]


def criar_requisito(c, u, nid, d):
    cod, tit, nota = _dados_req(d)
    rid = "%s-%s" % (nid, cod)
    with c:
        n = c.execute("SELECT nome FROM normas WHERE id=?", (nid,)).fetchone()
        if not n:
            raise ErroHTTP(404, "Norma não encontrada.")
        if c.execute("SELECT 1 FROM requisitos WHERE id=?", (rid,)).fetchone():
            raise ErroHTTP(409, "Já existe o ponto '%s' nesta norma." % cod)
        c.execute("INSERT INTO requisitos(id,norma_id,codigo,titulo,nota,criado_por,criado_em) VALUES(?,?,?,?,?,?,?)",
                  (rid, nid, cod, tit, nota, u["username"], agora()))
        auditar(c, u["username"], "criar", "requisito", rid, "%s · %s – %s" % (n["nome"], cod, tit))
    return rid


def atualizar_requisito(c, u, rid, d):
    cod, tit, nota = _dados_req(d)
    with c:
        old = c.execute("SELECT r.*, n.nome AS nnome FROM requisitos r JOIN normas n ON n.id=r.norma_id WHERE r.id=?",
                        (rid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Requisito não encontrado.")
        novo = {"codigo": cod, "titulo": tit, "nota": nota}
        difs = {k: [_txt(old[k]), v] for k, v in novo.items() if _txt(old[k]) != v}
        if not difs:
            return
        novo_id = "%s-%s" % (old["norma_id"], cod)
        if novo_id != rid and c.execute("SELECT 1 FROM requisitos WHERE id=?", (novo_id,)).fetchone():
            raise ErroHTTP(409, "Já existe o ponto '%s' nesta norma." % cod)
        c.execute("UPDATE requisitos SET id=?,codigo=?,titulo=?,nota=?,alterado_por=?,alterado_em=? WHERE id=?",
                  (novo_id, cod, tit, nota, u["username"], agora(), rid))
        if novo_id != rid:  # as ligações dos documentos acompanham o novo ponto
            c.execute("UPDATE documento_requisito SET req_id=? WHERE req_id=?", (novo_id, rid))
            _bump(c)
        auditar(c, u["username"], "alterar", "requisito", novo_id, "%s · %s – %s" % (old["nnome"], cod, tit),
                json.dumps(difs, ensure_ascii=False))
    return novo_id


def apagar_requisito(c, u, rid):
    with c:
        old = c.execute("SELECT r.*, n.nome AS nnome FROM requisitos r JOIN normas n ON n.id=r.norma_id WHERE r.id=?",
                        (rid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Requisito não encontrado.")
        ligs = [[x[0], rid] for x in c.execute("SELECT doc_id FROM documento_requisito WHERE req_id=?", (rid,))]
        _lixo_registo(c, "requisito", old, "%s · %s – %s" % (old["nnome"], old["codigo"], old["titulo"]), u["username"], {"pai": old["nnome"]}, ligs)
        nlig = c.execute("DELETE FROM documento_requisito WHERE req_id=?", (rid,)).rowcount
        c.execute("DELETE FROM requisitos WHERE id=?", (rid,))
        if nlig:
            _bump(c)
        auditar(c, u["username"], "eliminar", "requisito", rid, "%s · %s – %s" % (old["nnome"], old["codigo"], old["titulo"]),
                ("%d ligação(ões) de documentos removida(s)" % nlig) if nlig else None)


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
from sgq.comum.registos.lixeira import _lixo_registo
