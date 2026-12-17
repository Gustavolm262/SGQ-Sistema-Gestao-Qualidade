"""RMM: regras de cálculo das verificações (sem base de dados). O navegador faz o mesmo cálculo para mostrar o resultado enquanto se escreve,
mas o servidor volta a calcular ao guardar: é o servidor que decide."""

import calendar
import datetime


def hoje():
    return datetime.date.today()


def add_months(d, m):
    y = d.year + (d.month - 1 + m) // 12
    mo = (d.month - 1 + m) % 12 + 1
    return datetime.date(y, mo, min(d.day, calendar.monthrange(y, mo)[1]))


def proxima_data(data_iso, meses):
    """Validade até ao dia anterior ao aniversário (prática do Excel que o RMM substitui)."""
    return (add_months(datetime.date.fromisoformat(data_iso), meses) - datetime.timedelta(days=1)).isoformat()


def r6(x):
    return round(x + 0.0, 6)


def calcular_linha(l, relativo, regra, limite_crit, erro_def, inc_def):
    """Devolve a linha com erro, erro total, limite e resultado.
    Regra «conservadora»: |erro| + erro do padrão + incerteza do padrão tem de ser MENOR que o limite. Regra «simples»: |erro| ≤ limite.
    Com limite relativo, o limite e as parcelas são percentagens da leitura do padrão (ou do equipamento, se não houver padrão)."""
    out = dict(l)
    e, p = l.get("v_eq"), l.get("v_padrao")
    if e is None:
        out.update(erro=None, erro_total=None, resultado=None)
        return out
    base = abs(p) if p is not None else abs(e)
    absol = (lambda x: x / 100.0 * base) if relativo else (lambda x: x)
    erro = e - p if p is not None else e
    ep = l.get("erro_padrao") if l.get("erro_padrao") is not None else erro_def
    ic = l.get("incerteza") if l.get("incerteza") is not None else inc_def
    total = abs(erro) + absol(abs(ep or 0)) + absol(abs(ic or 0)) if regra == "conservadora" else abs(erro)
    lim = l.get("limite")
    if lim is None and limite_crit is not None:
        lim = base * limite_crit / 100.0 if relativo else limite_crit
    erro, total = r6(erro), r6(total)
    lim = None if lim is None else r6(lim)
    if lim is None:
        res = "Sem limite"
    elif regra == "conservadora":
        res = "Aprovado" if total < lim else "Não aprovado"
    else:
        res = "Aprovado" if total <= lim else "Não aprovado"
    out.update(erro=erro, erro_total=total, limite=lim, resultado=res)
    return out


def resultado_global(linhas):
    ok = [l for l in linhas if l.get("v_eq") is not None]
    if not ok:
        return None
    rs = [l["resultado"] for l in ok]
    if "Sem limite" in rs:
        return "Incompleto"
    return "Não aprovado" if "Não aprovado" in rs else "Aprovado"


def estado_cal(eq, ultima, hj, aviso, urgente):
    """Estado de verificação de um equipamento: (estado, próxima data, dias até à validade)."""
    if not eq["sujeito"]:
        return "Não sujeito", None, None
    if eq["estado"] != "Ativo":
        return "Fora de serviço", (ultima["proxima"] if ultima else None), None
    if not ultima:
        return "Sem verificação", None, None
    if ultima["resultado"] == "Não aprovado":
        return "Não conforme", ultima["proxima"], None
    prox = ultima["proxima"]
    if not prox and eq["periodicidade"]:
        prox = proxima_data(ultima["data"], eq["periodicidade"])
    if not prox:
        return "Sem periodicidade", None, None
    dias = (datetime.date.fromisoformat(prox) - hj).days
    if dias < 0:
        return "Vencido", prox, dias
    if dias <= urgente:
        return "Urgente", prox, dias
    if dias <= aviso:
        return "A vencer", prox, dias
    return "Em dia", prox, dias
