"""Orçamentação › cálculo dos custos e preços. Reproduz, passo a passo, o programa original (Empresa Orçamentação):
o custo de cada linha é a soma das colunas (preparação, aquisição, fabrico, soldadura, ligações, desperdícios, tratamento, transporte, montagem, outros…);
a margem, os imprevistos e a negociação calculam-se a seguir; o preço unitário arredonda-se a 2 casas e o total é preço × quantidade.
Tudo em euros por unidade da linha. Os testes comparam estes resultados com o JavaScript do programa original."""

import copy
import datetime
import math

from sgq.orcamentacao.base import CAPS, DEF, LBL
from sgq.orcamentacao.perfis import PM

# colunas de custo, pela ordem em que o original as soma (a ordem conta: somar decimais noutra ordem pode dar uma diferença na 15.ª casa)
COLUNAS = ("prep", "aq", "fab", "sold", "lig", "desp", "trat", "transp", "mont", "outros", "rem", "ladroes", "lumieiras", "conectores", "consumiveis", "chumbadouros", "remos", "tarugos")


def num(v):
    """Como o «+x||0» do JavaScript: texto vazio, inválido ou infinito = 0."""
    if v is None or isinstance(v, bool):
        return 0.0
    try:
        x = float(str(v).strip().replace(",", ".")) if isinstance(v, str) else float(v)
    except ValueError:
        return 0.0
    return x if math.isfinite(x) else 0.0


def r2(x):
    """Arredonda a 2 casas como o Math.round do JavaScript (meio para cima)."""
    return math.floor(num(x) * 100 + 0.5) / 100


def parametros_padrao():
    return copy.deepcopy(DEF)


def fundir(p):
    """Parâmetros guardados + os que faltem (valores por defeito). Aceita só números nos valores conhecidos."""
    base = parametros_padrao()
    if not isinstance(p, dict):
        return base

    def junta(dest, src):
        for k, v in src.items():
            if k in dest and isinstance(dest[k], dict):
                if isinstance(v, dict):
                    junta(dest[k], v)
            elif k in dest:
                dest[k] = num(v)
            elif k in ("custom", "cgrupos", "apoio"):
                dest[k] = v
    junta(base, p)
    return base


def taxa_montagem(o, P):
    sel = o.get("montSel") or "auto"
    km = num(o.get("km"))
    if sel == "auto":
        sel = "t1" if km <= 50 else "t2" if km <= 200 else "t3"
    return P["montT"].get(sel, 0)


def tem_perfil(l):
    return l.get("tipo") == "kg" and bool(l.get("perf")) and l.get("perf") in PM and bool(num(l.get("n"))) and bool(num(l.get("comp")))


def quantidade(l):
    if tem_perfil(l):
        return r2(num(l["n"]) * num(l["comp"]) * PM[l["perf"]]["kg"])
    return num(l.get("qtd"))


def contexto(linhas):
    kg = m2 = 0.0
    for l in linhas:
        if l.get("tipo") == "kg":
            kg += quantidade(l)
        if l.get("tipo") == "rev":
            m2 += quantidade(l)
    return {"kg": kg, "m2": m2}


def calcular_linha(l, o, C, P):
    """Custos e preço de uma linha. «o» = orçamento (distância, esquema de tratamento, escalão de montagem); «C» = totais (kg e m²); «P» = parâmetros."""
    c = {k: 0.0 for k in COLUNAS}
    wk = P["hom"] * 40 * taxa_montagem(o, P) + (P["nEmp"] * P["dEmp"] + P["nPlat"] * P["dPlat"]) * 5
    q = quantidade(l)
    km = num(o.get("km"))
    tipo = l.get("tipo")
    if tipo == "kg":
        A = P["aco"]
        tabela = {"perfil": A["s275_perf"], "perfil355": A["s355_perf"], "tubo": A["s275_tubo"], "tubo355": A["s275_tubo"] + A["s355_perf"] - A["s275_perf"],
                  "chapa": A["s275_chapa"], "chapa355": A["s355_chapa"], "galv": A["galv"], "galv350": A["galv350"], "magn": A["magn"], "inox": A["inox"]}
        mat = l.get("mat")
        a = (tabela[mat] / 1000) if mat in tabela else 0
        if not a:
            a = P["aq"]["madre"] if mat == "madre" else (num(l.get("aqm")) if mat == "outro" else 0)
        c["aq"] = a
        c["fab"] = P["fab"].get(l.get("cat"), 0) * P["fabH"] / 1000
        c["sold"] = P["sold"] / 100 * a
        c["lig"] = P["lig"] / 100 * a
        c["desp"] = P["desp"] / 100 * a
        c["trat"] = P["trat"].get(l.get("trat") or o.get("esq"), 0)
        c["transp"] = 2 * km * P["kmP"] / P["camKg"]
        c["mont"] = 0 if l.get("mont") == "none" else wk / (P["prodKg"].get(l.get("mont")) or 1)
        c["prep"] = P["sEst"] * P["pess"] * 40 * P["prepH"] / C["kg"] if C["kg"] else 0
    elif tipo == "rev":
        c["aq"] = num(l.get("pm"))
        c["desp"] = P["desp"] / 100 * c["aq"]
        c["mont"] = wk / (P["prod"].get(l.get("prod")) or 1)
        c["prep"] = P["sRev"] * P["pess"] * 40 * P["prepH"] / C["m2"] if C["m2"] else 0
        c["outros"] = P["revT"]
    elif tipo == "cal":
        k = P["cal"]
        peso = (1.5 if l.get("cmat") == "magn" else 1.25) * 9.42
        c["aq"] = peso * k.get(l.get("cmat"), 0)
        c["fab"] = k["quin"]
        c["desp"] = (c["aq"] + c["fab"]) * k["despC"] / 100
        c["ladroes"] = k["ladrao"]
        c["outros"] = (k["inertol"] if l.get("cmat") == "galv" else 0) + (k["forra"] + k["la"] if l.get("ctipo") == "dupla" else 0)
        c["mont"] = P["calMont"]
    elif tipo == "proj":
        c["outros"] = P["projH"]
    else:
        c["outros"] = num(l.get("custo"))
    ov = l.get("ov") or {}
    for x in list(c):
        if ov.get(x) not in (None, ""):
            c[x] = num(ov[x])
    custo = 0.0
    for v in c.values():
        custo += v
    marg = l.get("marg")
    perc = P["marg"] if marg in ("", None) else num(marg)
    mg = num(ov["mg"]) if ov.get("mg") not in (None, "") else perc / 100 * custo
    imp = num(ov["imp"]) if ov.get("imp") not in (None, "") else (P["imprev"] or 0) / 100 * custo
    ng = num(ov["ng"]) if ov.get("ng") not in (None, "") else P["neg"] / 100 * (custo + mg + imp)
    pu = r2(custo + mg + imp + ng)
    return {"c": c, "custo": custo, "mg": mg, "imp": imp, "ng": ng, "pu": pu, "q": q, "tot": r2(pu * q)}


def validade(o):
    """Data até à qual o orçamento é válido (data do orçamento + dias de validade)."""
    try:
        d = datetime.date.fromisoformat(o.get("data") or "")
    except ValueError:
        return None
    dias = o.get("valid")
    return d + datetime.timedelta(days=30 if dias in (None, "") else int(num(dias)))


def calcular(o, P):
    """Calcula o orçamento inteiro: cada linha, totais, decomposição do preço e total por capítulo.
    Devolve {linhas: {id: resultado}, C, T, cost, margem, tt, capitulos, validade}."""
    linhas = o.get("lines") or o.get("linhas") or []
    C = contexto(linhas)
    res = {}
    T = 0.0
    cost = 0.0
    tt = {k: 0.0 for k in LBL}
    cap = {c: 0.0 for c in CAPS}
    for l in linhas:
        k = calcular_linha(l, o, C, P)
        k["ro"] = tem_perfil(l)
        res[str(l.get("id"))] = k
        T += k["tot"]
        cost += k["custo"] * k["q"]
        for x, v in k["c"].items():
            tt[x] += v * k["q"]
        for x in ("mg", "imp", "ng"):
            tt[x] += k[x] * k["q"]
        if l.get("cap") in cap:
            cap[l["cap"]] += k["tot"]
    soma = 0.0
    for v in tt.values():
        soma += v
    v = validade(o)
    return {"linhas": res, "C": C, "T": T, "cost": cost, "margem": (T - cost), "margemPerc": ((T - cost) / T * 100) if T else 0, "tt": tt, "somaTt": soma, "capitulos": cap,
            "validade": v.isoformat() if v else ""}
