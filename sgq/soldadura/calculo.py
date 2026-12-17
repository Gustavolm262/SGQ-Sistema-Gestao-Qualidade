"""Soldadura: regras de cálculo (sem base de dados).

· Validade EXTERNA = a data de vencimento do certificado.
· Revalidação INTERNA = última validação + 6 meses (se não houver registo da última, vale a «próxima validação» registada).
· Estado de um prazo: 0 = vencido/em atraso, 1 = a expirar (faltam ≤ N dias), 2 = em dia, 3 = substituído por um certificado mais recente.
· Um certificado fica «substituído» quando outro, do mesmo soldador, mais recente e ainda válido, cobre tudo o que ele cobria.
· Habilitação a uma EPS: compara a gama de qualificação do certificado (processo, junta, posição, espessura, tubo…) com a EPS.
Port fiel da lógica do ficheiro «Certificados de soldadores» entregue pelo utilizador; o servidor é quem calcula (ecrãs, alertas e relatórios usam o mesmo código)."""

import calendar
import datetime
import re

FAM_ROBOT = (15, 16, 24, 25)
FAM_STUD = (11, 23)
_RE_DATA = re.compile(r"^\d{4}-\d{2}-\d{2}")


def pd(s):
    """AAAA-MM-DD → date (None se vazio ou inválido)."""
    if not s or not _RE_DATA.match(str(s)):
        return None
    try:
        return datetime.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def add_m(d, n):
    m0 = d.month - 1 + n
    y, m = d.year + m0 // 12, m0 % 12 + 1
    return datetime.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def chave(codigo):
    """Chave de um certificado: sem espaços e sem a terminação «/1», «/2»… (o mesmo certificado aparece com e sem ela)."""
    return re.sub(r"\s", "", re.sub(r"/\d+$", "", str(codigo or "")))


def estado(d, limite):
    return 2 if d is None else 0 if d < 0 else 1 if d <= limite else 2


def _cobre(a, b):
    """O certificado b cobre tudo o que o certificado a cobria?"""
    if bool(a.get("op")) != bool(b.get("op")):
        return False
    pa, pb = a.get("pr") or [], b.get("pr") or []
    if not all(p in pb for p in pa):
        return False
    if not a.get("op") and not all(j in (b.get("j") or []) for j in (a.get("j") or [])):
        return False
    if not all(p in (b.get("ps") or []) for p in (a.get("ps") or [])):
        return False
    if a.get("ml") == "ml" and b.get("ml") != "ml":
        return False
    if a.get("op"):
        return "783" in pa or any(n in (b.get("eps") or []) for n in (a.get("eps") or []))
    tmb, tma = b.get("tm") or 0, a.get("tm") or 0
    return tmb <= tma and (not b.get("tx") or bool(a.get("tx") and a["tx"] <= b["tx"]))


def substituicoes(certs, ref):
    """{chave do certificado: código do que o substitui}. «certs» = certificados com qualificação (dict com n, c, q, w, ven, mv); «ref» = data de referência (date).
    Um certificado com «mv» (manter válido) nunca entra no lado «a»: continua em vigor por si, mesmo que outro cubra tudo o que ele qualifica."""
    por_sold = {}
    for c in certs:
        por_sold.setdefault(c["n"], []).append(c)
    out = {}
    ref_iso = ref.isoformat()
    for a in certs:
        if a.get("mv"):
            continue
        melhor = None
        for b in por_sold.get(a["n"], ()):
            if b is a or not ((b["ven"] or "") >= ref_iso):
                continue
            mais_novo = (b["w"] or "") > (a["w"] or "") or (not b["w"] and not a["w"] and (b["ven"] or "") > (a["ven"] or ""))
            if not mais_novo:
                continue
            if _cobre(a["q"], b["q"]) and (melhor is None or (b["w"] or "") > (melhor["w"] or "")):
                melhor = b
        if melhor:
            out[chave(a["c"])] = melhor["c"]
    return out


def corresponde(e, c):
    """A EPS «e» aplica-se ao certificado «c» (qualificação)? 0 = não, 1 = sim mas sem posição registada, 2 = sim.
    Certificado com «lig» (EPS vinculadas na ficha): vale só a lista «eps». Sem «lig» (dados antigos): cruza pelos processos, juntas, posições e espessuras."""
    if c.get("lig"):  # EPS vinculadas à mão na ficha do certificado: só conta o que foi escolhido (e os «passes», se a EPS os exigir)
        if e["n"] not in (c.get("eps") or []):
            return 0
        return 0 if e.get("m") and e["j"] == "FW" and c.get("ml") != "ml" else 2
    sp = e.get("sp") or ""
    fam = FAM_STUD if e["j"] == "STUD" else FAM_ROBOT if sp == "rob" else None
    eps_c, pr = c.get("eps") or [], c.get("pr") or []
    if sp in ("car", "saw") or fam:
        if not c.get("op"):
            return 0
        if e["n"] in eps_c or (fam and any(n in fam for n in eps_c)) or (e["j"] == "STUD" and "783" in pr):
            return 2
        return 0
    if c.get("op") or "783" in pr or e["j"] not in (c.get("j") or []) or not all(p in pr for p in e["pr"]):
        return 0
    tp = c.get("tp") or []
    if sp == "rep" and not ("135" in tp and "138" in tp):
        return 0
    if e.get("m") and e["j"] == "FW" and c.get("ml") != "ml":
        return 0
    tm, tx = c.get("tm"), c.get("tx")
    if (tx and tx < e["tm"]) or (tm and e.get("tx") and tm > e["tx"]):
        return 0
    if sp == "tub" and not c.get("tb"):
        return 0
    if sp == "chs" and not c.get("ch"):
        return 0
    if e["p"] == "all":
        return 2
    ps = c.get("ps") or []
    return 1 if not ps else 2 if e["p"] in ps else 0


def espessura_parcial(e, c):
    """Texto quando o certificado só cobre parte da gama de espessuras da EPS (senão vazio)."""
    tm, tx = c.get("tm") or 0, c.get("tx")
    if tm > e["tm"]:
        return "só ≥ %s mm" % _n(tm)
    if tx and (not e.get("tx") or e["tx"] > tx):
        return "só até %s mm" % _n(tx)
    return ""


def _n(x):
    return str(int(x)) if float(x) == int(x) else str(x).replace(".", ",")


def acao(se, si, arq=False):
    """Ação necessária (texto) para um certificado, a partir dos estados externo e interno."""
    a = []
    if se == 0:
        a.append("Novo certificado externo (vencido)")
    elif se == 1:
        a.append("Agendar novo certificado externo")
    if not arq and se != 0:
        if si == 0:
            a.append("Revalidação interna em atraso")
        elif si == 1:
            a.append("Agendar revalidação interna")
    return a


def calcular(certs, eps, ref, le, li):
    """Calcula, para cada certificado em vigor, os estados e as habilitações.

    «certs»: lista de dicts com id, num, nome, codigo, execucao, vencimento, ult, prox, prazos (0/1), qual (dict ou None).
    «eps»: lista de dicts (n, pr, j, p, th, q, t, m, sp, v, tm, tx). «ref»: date. «le»/«li»: dias de aviso (externo/interno).
    Devolve (lista de certificados com os campos calculados, {n da EPS: [(id do certificado, q), …]})."""
    com_q = [{"n": c["num"], "c": c["codigo"], "q": c["qual"], "w": c["execucao"], "ven": c["vencimento"], "mv": c.get("manterValido")} for c in certs if c.get("qual")]
    rep = substituicoes(com_q, ref)
    out = []
    for c in certs:
        venc, ult, reg = pd(c["vencimento"]), pd(c["ult"]), pd(c["prox"])
        due = reg if (c.get("prev") and reg) else (add_m(ult, 6) if ult else reg)  # com previstas por confirmar, a próxima é a da 1.ª prevista (não «última + 6 meses»)
        de = (venc - ref).days if venc else None
        di = (due - ref).days if due else None
        se, si = estado(de, le), estado(di, li)
        substituto = rep.get(chave(c["codigo"]))
        problemas = []
        if not substituto and c["prazos"]:
            if not ult:
                problemas.append("Sem registo da última validação")
            elif reg and due != reg and not c.get("prev"):
                problemas.append("Próxima validação registada (%s) ≠ última + 6 meses (%s)" % (reg.strftime("%d/%m/%Y"), due.strftime("%d/%m/%Y")))
        arq = not c["prazos"]
        if substituto:
            s_hab = s_pas = 3
            se_f = si_f = 3
        else:
            s_hab = min(se, si)
            se_f, si_f = se, (2 if arq else si)
            s_pas = min(se_f, si_f)
        x = dict(c)
        x.update(venc=venc.isoformat() if venc else "", due=due.isoformat() if due else "", de=de, di=di, se=se_f, si=si_f, s=s_pas, s_hab=s_hab,
                 substituto=substituto or "", problemas=problemas, arq=arq, acao=acao(se_f, si_f, arq) if not substituto else [])
        out.append(x)
    hab = {}
    for e in eps:
        lst = []
        for x in out:
            if not x.get("qual") or x["s_hab"] >= 3:
                continue
            q = corresponde(e, x["qual"])
            if q:
                lst.append((x["id"], q))
        hab[e["n"]] = lst
    for x in out:
        ap = []
        if x.get("qual") and x["s"] < 3 and x["se"] > 0:
            for e in eps:
                if corresponde(e, x["qual"]) == 2:
                    ap.append([e["n"], 0 if espessura_parcial(e, x["qual"]) else 1])
        x["eps_ap"] = ap
        # todas as EPS a que o certificado se aplica hoje (sirvam para pré-marcar a lista de EPS na ficha do certificado)
        x["eps_cor"] = [e["n"] for e in eps if x.get("qual") and corresponde(e, x["qual"])]
    return out, hab
