"""RMM: ligação dos nomes de detentores/executantes (texto) às Pessoas do cadastro e limpeza total dos dados do RMM."""

import unicodedata

from sgq.rmm.dados import aud, txt


def _chave_nome(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(s.split())


def _mapa_pessoas(c):
    """{nome ou código normalizado: (id, nome)}; o que se repete (dois com o mesmo nome) fica de fora, porque não se sabe qual é."""
    mapa, rep = {}, set()
    for p in c.execute("SELECT id, nome, codigo FROM pessoas WHERE ativo=1"):
        for chave in {_chave_nome(p["nome"]), _chave_nome(p["codigo"])} - {""}:
            if chave in mapa and mapa[chave][0] != p["id"]:
                rep.add(chave)
            mapa[chave] = (p["id"], p["nome"])
    return {k: v for k, v in mapa.items() if k not in rep}


_CAMPOS = (("rmm_equipamentos", "detentor", "detentor_id"), ("rmm_calibracoes", "executante", "executante_id"))


def por_ligar(c):
    """Nomes (detentores e executantes) que ainda só existem como texto, com quantas peças/verificações os usam."""
    out = {}
    for tabela, campo, cid in _CAMPOS:
        for r in c.execute("SELECT %s AS nome, COUNT(*) AS n FROM %s WHERE %s IS NULL AND %s IS NOT NULL AND %s<>'' GROUP BY %s" % (campo, tabela, cid, campo, campo, campo)):
            o = out.setdefault(r["nome"], {"nome": r["nome"], "equipamentos": 0, "calibracoes": 0})
            o["equipamentos" if tabela == "rmm_equipamentos" else "calibracoes"] += r["n"]
    return sorted(out.values(), key=lambda o: -(o["equipamentos"] + o["calibracoes"]))


def ligar_pessoas(c, u, manual=None):
    """Liga às Pessoas os detentores e executantes que só têm texto: automaticamente quando o texto é o nome ou o código de uma pessoa
    (sem contar acentos nem maiúsculas) e, se «manual» ({texto: id da pessoa}) vier preenchido, também como o utilizador escolheu."""
    mapa = _mapa_pessoas(c)
    manual = {str(k): int(v) for k, v in (manual or {}).items() if v}
    for pid in set(manual.values()):
        if not c.execute("SELECT 1 FROM pessoas WHERE id=?", (pid,)).fetchone():
            raise ErroHTTP(400, "Uma das pessoas escolhidas já não existe.")
    nomes = {r["id"]: r["nome"] for r in c.execute("SELECT id, nome FROM pessoas")}
    ligados = 0
    for tabela, campo, cid in _CAMPOS:
        for r in c.execute("SELECT id, %s AS nome FROM %s WHERE %s IS NULL AND %s IS NOT NULL AND %s<>''" % (campo, tabela, cid, campo, campo)).fetchall():
            if r["nome"] in manual:
                pid = manual[r["nome"]]
                alvo = (pid, nomes[pid])
            else:
                alvo = mapa.get(_chave_nome(r["nome"]))
            if alvo:
                c.execute("UPDATE %s SET %s=?, %s=? WHERE id=?" % (tabela, cid, campo), (alvo[0], alvo[1], r["id"]))
                ligados += 1
    sem = por_ligar(c)
    aud(c, u, "ligar", "rmm_importacao", None, "pessoas", "%d registos ligados a Pessoas, %d nomes ainda por ligar" % (ligados, len(sem)))
    return {"ligados": ligados, "semPessoa": [o["nome"] for o in sem]}


from sgq.nucleo.erros import ErroHTTP
