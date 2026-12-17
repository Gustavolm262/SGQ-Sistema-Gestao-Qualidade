"""Cálculo do estado de um registo (aberta, atrasada, fechada…), das suas ações e dos custos. Funções puras: recebem o registo já em forma de dicionário."""

import datetime

ESTADOS = ("Aberta", "Atrasada", "Fechada", "Fechada fora do prazo", "Histórico")
ESTADOS_ACAO = ("Aberta", "Atrasada", "Concluída no prazo", "Concluída fora do prazo")


def hoje():
    return datetime.date.today().isoformat()


def dias_entre(a, b):
    """Dias de a até b (datas ISO); 0 se faltar alguma."""
    try:
        return (datetime.date.fromisoformat(a) - datetime.date.fromisoformat(b)).days
    except (TypeError, ValueError):
        return 0


def estado_acao(a, hj):
    """Estado de uma ação e dias de atraso (concluída: dias a mais sobre o prazo; aberta: dias desde o prazo)."""
    prazo, conc = a.get("prazo") or "", a.get("conc") or ""
    if conc:
        est = "Concluída fora do prazo" if prazo and conc > prazo else "Concluída no prazo"
    else:
        est = "Atrasada" if prazo and prazo < hj else "Aberta"
    atraso = max(0, dias_entre(conc or hj, prazo)) if prazo else 0
    return est, atraso


def calcular(n, hj=None):
    """Devolve {e, A, vOver, vLate, pend, atraso, dias, custo, pronto} para o registo n (dicionário na forma da API)."""
    hj = hj or hoje()
    A = []
    for a in n.get("acoes") or []:
        est, atraso = estado_acao(a, hj)
        A.append({"e": est, "atraso": atraso})
    efic_data, efic_dec, efic_prazo = n.get("eficData") or "", n.get("eficDecisao") or "", n.get("eficPrazo") or ""
    v_over = bool(not efic_data and not efic_dec and efic_prazo and efic_prazo < hj)  # verificação de eficácia em atraso
    v_late = bool(efic_data and efic_prazo and efic_data > efic_prazo)               # verificação feita fora do prazo
    if n.get("legado"):
        e = "Histórico"
    elif n.get("dataFecho"):
        e = "Fechada fora do prazo" if (any(x["e"] == "Concluída fora do prazo" for x in A) or v_late) else "Fechada"
    else:
        e = "Atrasada" if (any(x["e"] == "Atrasada" for x in A) or v_over) else "Aberta"
    pend = [x for x, a in zip(A, n.get("acoes") or []) if not a.get("conc")]
    atraso = max([x["atraso"] for x in pend] + ([dias_entre(hj, efic_prazo)] if v_over else []) + [0])
    dias = None
    if n.get("dataAbertura") and not n.get("legado"):
        dias = dias_entre(n.get("dataFecho") or hj, n["dataAbertura"])
    custo = (n.get("corrCusto") or 0) + sum((a.get("custo") or 0) for a in n.get("acoes") or []) + (n.get("custoOutros") or 0)
    pronto = bool(A) and not pend and bool(efic_dec)
    return {"e": e, "A": A, "vOver": v_over, "vLate": v_late, "pend": len(pend), "atraso": atraso, "dias": dias, "custo": custo, "pronto": pronto}
