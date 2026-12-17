"""Auditorias › anexos: evidências (PDF, imagens, Excel, Word, CSV…) ligadas a uma auditoria, a uma constatação ou a uma verificação de eficácia.
Cada anexo pertence a UM registo (prog_id, cons_id ou efic_id). Apagar um anexo envia-o para a Reciclagem; apagar o registo leva os anexos com ele."""

from sgq.auditorias.entidades import ENT
from sgq.comum.ajudas_modulo import aud, texto
from sgq.comum.registos.lixeira import _lixo_registo
from sgq.estrategica.registos import MAX_ANEXO, _tipo_anexo
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora

MAX_POR_REGISTO = 30
COLUNA = {"prog": "prog_id", "cons": "cons_id", "efic": "efic_id"}
ENTIDADE_LIXO = {"prog": "aut_anexo_p", "cons": "aut_anexo_c", "efic": "aut_anexo_e"}


def _registo(c, ent, id_):
    if ent not in COLUNA:
        raise ErroHTTP(400, "Só se anexam ficheiros a auditorias, constatações e verificações de eficácia.")
    r = c.execute("SELECT * FROM %s WHERE id=?" % ENT[ent]["tab"], (id_,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Registo não encontrado.")
    return r


def listar(c, ent, id_):
    _registo(c, ent, id_)
    return [{"id": r["id"], "nome": r["nome"], "mime": r["mime"] or "", "tamanho": r["tamanho"] or 0, "nota": r["nota"] or "", "por": r["criado_por"] or "", "em": r["criado_em"] or ""}
            for r in c.execute("SELECT id, nome, mime, tamanho, nota, criado_por, criado_em FROM aut_anexos WHERE %s=? ORDER BY id DESC" % COLUNA[ent], (id_,))]


def anexar(c, u, ent, id_, nome, nota, dados):
    reg = _registo(c, ent, id_)
    if not dados:
        raise ErroHTTP(400, "O ficheiro está vazio.")
    if len(dados) > MAX_ANEXO:
        raise ErroHTTP(413, "O ficheiro é demasiado grande (máximo 15 MB).")
    nome = (nome or "ficheiro").replace("\\", "/").split("/")[-1][:200] or "ficheiro"
    if c.execute("SELECT COUNT(*) FROM aut_anexos WHERE %s=?" % COLUNA[ent], (id_,)).fetchone()[0] >= MAX_POR_REGISTO:
        raise ErroHTTP(400, "Cada registo tem no máximo %d anexos." % MAX_POR_REGISTO)
    mime = _tipo_anexo(nome, dados)
    nota = texto(nota, "Nota", 300)
    fid = c.execute("INSERT INTO aut_anexos(%s, nome, mime, tamanho, conteudo, nota, criado_por, criado_em) VALUES(?,?,?,?,?,?,?,?)" % COLUNA[ent],
                    (id_, nome, mime, len(dados), dados, nota, u["username"], agora())).lastrowid
    aud(c, u, "anexar", "aut_anexo", fid, "%s · %s" % (reg[ENT[ent]["titulo"]], nome), {"tamanho": len(dados)})
    return fid


def remover(c, u, fid):
    f = c.execute("SELECT * FROM aut_anexos WHERE id=?", (fid,)).fetchone()
    if not f:
        raise ErroHTTP(404, "Anexo não encontrado.")
    ent = next(k for k, col in COLUNA.items() if f[col] is not None)
    pai = c.execute("SELECT * FROM %s WHERE id=?" % ENT[ent]["tab"], (f[COLUNA[ent]],)).fetchone()
    titulo = "%s · %s" % (pai[ENT[ent]["titulo"]] if pai else "?", f["nome"])
    _lixo_registo(c, ENTIDADE_LIXO[ent], f, titulo, u["username"], {"pai": str(pai[ENT[ent]["titulo"]]) if pai else ""})
    c.execute("DELETE FROM aut_anexos WHERE id=?", (fid,))
    aud(c, u, "remover", "aut_anexo", fid, titulo, "enviado para a Reciclagem")
