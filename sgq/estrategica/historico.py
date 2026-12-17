"""Gestão Estratégica › histórico de alterações dos indicadores: o que mudou na meta, no sentido, na unidade, na periodicidade, no cálculo (fórmula),
no responsável, no nome, no processo e na situação (ativo/inativo), por quem e quando. Serve às auditorias: mostra com que meta e que fórmula
cada resultado foi avaliado em cada momento.

Cada alteração gera uma linha por campo em «ge_indicadores_hist» (antes e depois já em texto legível). Nada se apaga nem se edita aqui.
Os indicadores que já existiam quando esta função apareceu recebem uma linha «situação inicial» com o que tinham nesse dia."""

from sgq.estrategica import calculo as K
from sgq.nucleo.util import agora

CAMPOS = ("nome", "processo", "responsável", "sentido", "meta", "unidade", "monitorização", "cálculo", "situação")


def _n(v):
    return "" if v is None else (("%.4f" % v).rstrip("0").rstrip(".")).replace(".", ",")


def _nomes_dados(c):
    return {r["chave"]: r["descricao"] for r in c.execute("SELECT chave, descricao FROM ge_dados_def")}


def formula_txt(formula, nomes):
    """Frase curta do cálculo (a mesma da ficha); «preenchido à mão» se não há fórmula."""
    from sgq.estrategica import dados as D
    return D.formula_texto({"formula": formula}, nomes) or "preenchido à mão"


def visivel(c, r, formula, nomes=None):
    """Os campos seguidos de uma linha de ge_indicadores, em texto (para comparar antes e depois e para mostrar)."""
    nomes = nomes if nomes is not None else _nomes_dados(c)
    proc = c.execute("SELECT nome FROM ge_processos WHERE id=?", (r["processo_id"],)).fetchone()
    pes = c.execute("SELECT nome FROM pessoas WHERE id=?", (r["pessoa_id"],)).fetchone() if r["pessoa_id"] else None
    return {"nome": r["nome"], "processo": proc[0] if proc else "", "responsável": pes[0] if pes else "",
            "sentido": K.SENTIDOS.get(r["sentido"] or "", r["sentido"] or "") if r["sentido"] else "sem meta", "meta": _n(r["meta"]), "unidade": r["unidade"] or "",
            "monitorização": K.MONIT.get(r["monit"], r["monit"] or ""), "cálculo": formula_txt(formula, nomes), "situação": "ativo" if r["ativo"] else "inativo"}


def registar(c, u, ind_id, antes, depois, motivo=""):
    """Grava uma linha por campo que mudou. Devolve quantas."""
    n, quando = 0, agora()
    for k in CAMPOS:
        if antes.get(k) != depois.get(k):
            c.execute("INSERT INTO ge_indicadores_hist(ind_id, campo, antes, depois, motivo, por, em) VALUES(?,?,?,?,?,?,?)",
                      (ind_id, k, antes.get(k, ""), depois.get(k, ""), motivo or "", u["username"] if u else "sistema", quando))
            n += 1
    return n


def situacao_inicial(c, u, ind_id, depois, rotulo="situação inicial"):
    resumo = "; ".join("%s: %s" % (k, depois[k] or "—") for k in ("processo", "responsável", "sentido", "meta", "unidade", "monitorização", "cálculo", "situação") if k in depois)
    c.execute("INSERT INTO ge_indicadores_hist(ind_id, campo, antes, depois, motivo, por, em) VALUES(?,?,?,?,?,?,?)",
              (ind_id, rotulo, "", resumo, "", u["username"] if u else "sistema", agora()))


def garantir_base(c):
    """Indicadores sem nenhuma linha de histórico (já existiam antes do histórico) ganham a «situação inicial». Devolve quantos."""
    from sgq.estrategica import dados as D
    n = 0
    nomes = _nomes_dados(c)
    for r in c.execute("SELECT * FROM ge_indicadores WHERE id NOT IN (SELECT ind_id FROM ge_indicadores_hist) ORDER BY num").fetchall():
        situacao_inicial(c, None, r["id"], visivel(c, r, D._json(r["formula"]), nomes))
        n += 1
    return n


def listar(c, ind_id=None, limite=3000):
    """Linhas do histórico, as mais recentes primeiro."""
    sql = ("SELECT h.*, i.num, i.nome AS ind_nome FROM ge_indicadores_hist h JOIN ge_indicadores i ON i.id=h.ind_id"
           + (" WHERE h.ind_id=?" if ind_id is not None else "") + " ORDER BY h.id DESC LIMIT %d" % limite)
    return [{"id": r["id"], "indId": r["ind_id"], "num": r["num"], "indicador": r["ind_nome"], "campo": r["campo"], "antes": r["antes"] or "", "depois": r["depois"] or "",
             "motivo": r["motivo"] or "", "por": r["por"] or "", "em": r["em"] or ""} for r in c.execute(sql, (ind_id,) if ind_id is not None else ())]
