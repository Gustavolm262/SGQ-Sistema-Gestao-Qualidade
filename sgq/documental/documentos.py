"""Gravação de documentos (campos, responsável, próxima revisão, versão)."""

import json


CAMPOS_DOC = [("cod", "cod"), ("tit", "titulo"), ("tipo", "tipo"), ("ver", "versao"), ("apr", "aprovacao"),
              ("rev", "revisao"), ("est", "estado"), ("ob", "obrigacao"), ("loc", "localizacao")]


def _gravar_docs(c, docs, quem, ts, parcial=False, apagar_ids=()):
    """parcial=True: só trata os documentos enviados e apaga só os de apagar_ids (gravação registo a registo);
    parcial=False: a lista é o estado completo (o que não vem na lista é apagado)."""
    mudou = False
    atuais = {r["id"]: r for r in c.execute(
        "SELECT d.*, p.nome AS pnome FROM documentos d LEFT JOIN pessoas p ON p.id=d.responsavel_id")}
    reqs_at = {}
    for r in c.execute("SELECT doc_id, req_id FROM documento_requisito"):
        reqs_at.setdefault(r["doc_id"], set()).add(r["req_id"])
    validos = {r[0] for r in c.execute("SELECT id FROM requisitos")}
    ids = [str(d["id"]) for d in docs]
    if len(set(ids)) != len(ids):
        raise ValueError("Há documentos com o mesmo identificador.")
    for id_ in ([i for i in apagar_ids if i in atuais] if parcial else [i for i in atuais if i not in set(ids)]):
        old = atuais[id_]
        nf = c.execute("SELECT COUNT(*) FROM ficheiros WHERE doc_id=?", (id_,)).fetchone()[0]
        _lixo_documento(c, id_, old, quem)
        c.execute("DELETE FROM documentos WHERE id=?", (id_,))
        auditar(c, quem, "eliminar", "documento", id_, "%s – %s" % (old["cod"], old["titulo"]),
                "; ".join(x for x in (_campos_txt(("Tipo", old["tipo"]), ("Estado", old["estado"]), ("Responsável", old["pnome"] or old["responsavel"])),
                                      ("%d ficheiro(s) apagado(s) com o documento" % nf) if nf else None, "foi para a Reciclagem") if x))
        mudou = True
    for n, d in enumerate(docs):
        id_ = ids[n]
        rid, rtxt = _responsavel(c, d)
        novo = {col: _txt(d.get(k)) for k, col in CAMPOS_DOC}
        if not novo["cod"].strip() or not novo["titulo"].strip():
            raise ValueError("Todos os documentos precisam de código e título.")
        reqs_n = {str(r) for r in d.get("reqs", []) if str(r) in validos}
        ant = reqs_at.get(id_, set())
        ref = "%s – %s" % (novo["cod"], novo["titulo"])
        old = atuais.get(id_)
        lei = (1 if d.get("lei") else 0) if "lei" in d else (int(old["leitura"] or 0) if old is not None else 0)
        if old is None:
            c.execute("""INSERT INTO documentos(id,cod,titulo,tipo,responsavel,responsavel_id,versao,aprovacao,revisao,
                         estado,obrigacao,localizacao,ordem,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (id_, novo["cod"], novo["titulo"], novo["tipo"], rtxt, rid, novo["versao"], novo["aprovacao"],
                       novo["revisao"], novo["estado"], novo["obrigacao"], novo["localizacao"],
                       c.execute("SELECT COALESCE(MAX(ordem), -1) + 1 FROM documentos").fetchone()[0] if parcial else n, quem, ts))
            if lei:
                c.execute("UPDATE documentos SET leitura=1 WHERE id=?", (id_,))
            _snap_doc(c, id_, quem, ts, _dados_snap(novo, rtxt, reqs_n, lei), "Documento criado")
            auditar(c, quem, "criar", "documento", id_, ref,
                    _campos_txt(("Tipo", novo["tipo"]), ("Versão", novo["versao"]), ("Estado", novo["estado"]), ("Responsável", rtxt), ("Revisão", novo["revisao"])))
            mudou = True
        else:
            difs = {col: [_txt(old[col]), novo[col]] for col in novo if _txt(old[col]) != novo[col]}
            if _chave_resp(old["responsavel_id"], _txt(old["responsavel"])) != _chave_resp(rid, rtxt):
                difs["responsavel"] = [_txt(old["pnome"] or old["responsavel"]), rtxt]
            if reqs_n != ant:
                difs["requisitos"] = {"+": sorted(reqs_n - ant), "-": sorted(ant - reqs_n)}
            if lei != int(old["leitura"] or 0):
                difs["leitura"] = ["sim" if old["leitura"] else "não", "sim" if lei else "não"]
            if difs:
                if not c.execute("SELECT 1 FROM doc_versoes WHERE doc_id=?", (id_,)).fetchone():  # documento anterior ao histórico: guarda primeiro o estado de antes
                    _snap_doc(c, id_, old["alterado_por"] or old["criado_por"] or "", old["alterado_em"] or old["criado_em"] or ts,
                              _dados_snap({col: _txt(old[col]) for col in novo}, _txt(old["pnome"] or old["responsavel"]), ant, int(old["leitura"] or 0)),
                              "Estado anterior ao histórico de versões")
                c.execute("""UPDATE documentos SET cod=?,titulo=?,tipo=?,responsavel=?,responsavel_id=?,versao=?,aprovacao=?,
                             revisao=?,estado=?,obrigacao=?,localizacao=?,ordem=?,alterado_por=?,alterado_em=?,rev=COALESCE(rev,1)+1 WHERE id=?""",
                          (novo["cod"], novo["titulo"], novo["tipo"], rtxt, rid, novo["versao"], novo["aprovacao"],
                           novo["revisao"], novo["estado"], novo["obrigacao"], novo["localizacao"], old["ordem"] if parcial else n, quem, ts, id_))
                c.execute("UPDATE documentos SET leitura=? WHERE id=?", (lei, id_))
                _snap_doc(c, id_, quem, ts, _dados_snap(novo, rtxt, reqs_n, lei), "Alterado: " + ", ".join(_ROT_SNAP.get(k, k) for k in difs))
                auditar(c, quem, "alterar", "documento", id_, ref, json.dumps(difs, ensure_ascii=False))
                mudou = True
            elif old["ordem"] != n and not parcial:
                c.execute("UPDATE documentos SET ordem=? WHERE id=?", (n, id_))
        if reqs_n != ant:
            c.execute("DELETE FROM documento_requisito WHERE doc_id=?", (id_,))
            c.executemany("INSERT INTO documento_requisito VALUES(?,?) ON CONFLICT DO NOTHING", [(id_, r) for r in sorted(reqs_n)])
    return mudou


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.registos.lixeira import _lixo_documento
from sgq.documental.estado import _campos_txt, _chave_resp, _responsavel
from sgq.documental.versoes import _ROT_SNAP, _dados_snap, _snap_doc
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.util import _txt
