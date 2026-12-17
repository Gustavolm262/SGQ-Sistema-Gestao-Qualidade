"""Ficha do equipamento em PDF (Máquinas): dados, plano de verificações, histórico das verificações e intervenções (avarias incluídas).

Usa o escritor de PDF do núcleo (sgq/nucleo/pdf.py). Os dados vêm da mesma função que alimenta o ecrã (listar_equip), por isso a ficha
mostra exatamente o que a pessoa vê e respeita a regra das intervenções em aberto (só quem as iniciou e os administradores as veem).
"""

from sgq.maquinas.equipamentos import listar_equip
from sgq.maquinas.util import _eq_proxima
from sgq.nucleo.pdf import A4, MARGEM, Pdf, data, hoje

_UN = {"d": "dias", "m": "meses", "a": "anos"}


def _duracao(seg):
    seg = int(seg or 0)
    return "%dh%02d" % (seg // 3600, seg % 3600 // 60) if seg else ""


def gerar(c, u, eid):
    """Devolve (código, bytes do PDF) ou None se o equipamento não existir."""
    d = listar_equip(c, u)
    eq = next((x for x in d["equipamentos"] if x["id"] == eid), None)
    if not eq:
        return None
    tipos = {t["id"]: t["t"] for t in d["tipos"]}
    pdf = Pdf("SGQ · Ficha do equipamento %s · emitida a %s" % (eq["cod"], hoje()))
    pdf.cabecalho("Ficha do equipamento", "%s  ·  %s" % (eq["cod"], eq["desc"]))
    for rot, v in (("Marca:", eq["marca"]), ("Nº de série:", eq["serie"]), ("Localização:", eq["local"]), ("Setor:", eq["area"]),
                   ("Família › Grupo:", " › ".join(x for x in (eq["grupo"], eq["familia"]) if x)), ("Responsável:", eq["resp"]),
                   ("Estado:", "Ativo" if eq["ativo"] else "Inativo"), ("Observações:", eq["obs"])):
        pdf.par(rot, v)

    pdf.titulo_secao("Plano de verificações")
    linhas = []
    for p in eq["plano"]:
        prox = _eq_proxima(p["d"], p["n"], p["u"])
        linhas.append((tipos.get(p["tipoId"], "—"), "cada %s %s" % (p["n"], _UN.get(p["u"], "")), data(p["d"]), data(prox.isoformat()) if prox else ""))
    pdf.tabela([("Verificação", 5), ("Periodicidade", 2.4), ("Última", 2), ("Próxima", 2)], linhas, vazio="Este equipamento ainda não tem plano de verificações.")

    pdf.titulo_secao("Histórico do plano")
    pdf.tabela([("Data", 1.6), ("Verificação", 3), ("Alteração", 3), ("Origem", 1.6), ("Por", 2)],
               [(data(h["d"] or h["em"]), h["t"], h["nova"], h["o"], h["por"]) for h in eq["hist"][:60]], vazio="Sem alterações ao plano registadas.")

    pdf.titulo_secao("Intervenções e avarias")
    ints = sorted([i for i in d["intervencoes"] if i["eq"] == eid], key=lambda i: i["t0"] or "", reverse=True)
    pdf.tabela([("Data", 1.5), ("Tipo", 2), ("Descrição", 4), ("Quem", 2), ("Duração", 1.2), ("Observações", 3)],
               [(data(i["ed"]), ("%s%s" % (i["tp"] or "Intervenção extra", "" if i["t1"] else " (em curso)")) if i["x"] else "Verificação" + ("" if i["t1"] else " (em curso)"),
                 i["desc"], i["por"] or i["util"] or i["quem"], _duracao(i["secs"]), i["obs"]) for i in ints[:80]],
               vazio="Sem intervenções registadas.")
    if len(ints) > 80:
        pdf.paragrafo("Mostradas as 80 intervenções mais recentes de %d." % len(ints), 8.5, cinza=0.4)
    return eq["cod"], pdf.bytes()
