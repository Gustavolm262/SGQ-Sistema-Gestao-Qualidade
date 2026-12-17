"""Cálculo de datas das tarefas periódicas (periodicidade, próximas datas, séries)."""

import calendar
import datetime


# ---------------------------------------------------------------- tarefas periódicas e notificações
PERIODOS = {"mensal": 1, "trimestral": 3, "semestral": 6, "anual": 12}  # meses entre criações


def _somar_meses(ym, n):
    k = ym[0] * 12 + (ym[1] - 1) + n
    return (k // 12, k % 12 + 1)


def _ym_txt(ym):
    return "%04d-%02d" % ym


def _ym_ler(s):
    a, m = s.split("-")
    return (int(a), int(m))


def _data_nominal(ym, dia):
    """Dia escolhido no mês ym (limitado ao último dia desse mês), sem acertos."""
    return datetime.date(ym[0], ym[1], min(int(dia), calendar.monthrange(ym[0], ym[1])[1]))


def _data_ocorrencia(ym, dia):
    """Data da criação no mês ym. Sábado e domingo passam para a segunda-feira seguinte."""
    d = _data_nominal(ym, dia)
    if d.weekday() >= 5:
        d += datetime.timedelta(days=7 - d.weekday())
    return d


def _primeiro_ym(per, anc, hoje):
    """Mês da próxima tarefa da série. A tarefa original tem o prazo «anc»; as seguintes têm o mesmo dia de prazo, um período depois
    (mensal +1 mês, trimestral +3…). Salta os períodos cujo prazo já passou. A criação faz-se sempre no dia 1 desse mês."""
    passo = PERIODOS[per]
    ym = _somar_meses((anc.year, anc.month), passo)
    for _ in range(2500):
        if _data_nominal(ym, anc.day) >= hoje:
            break
        ym = _somar_meses(ym, passo)
    return _ym_txt(ym)


def _data_auto(t):
    """Data (AAAA-MM-DD) escolhida para a criação automática. Nas tarefas antigas deduz-se do mês e do dia guardados."""
    if t["data_auto"]:
        return t["data_auto"]
    if t["periodicidade"] and t["proxima_auto"] and t["dia_auto"]:
        return _data_nominal(_ym_ler(t["proxima_auto"]), t["dia_auto"]).isoformat()
    return ""


def _prox_data(t):
    """Dia em que a próxima tarefa da série será criada: sempre o dia 1 do mês."""
    if t["periodicidade"] and t["proxima_auto"] and t["dia_auto"]:
        ym = _ym_ler(t["proxima_auto"])
        return datetime.date(ym[0], ym[1], 1).isoformat()
    return ""


def _recorrencia(t):
    notif = 1  # as notificações das tarefas estão sempre ativas
    per = _txt(t.get("per")).strip().lower()
    if per not in PERIODOS:
        per = ""
    data = None
    if per:
        try:
            data = datetime.date.fromisoformat(_txt(t.get("prazo")).strip())
        except ValueError:
            data = None
        if data is None or not 2000 <= data.year <= 2100:
            raise ValueError("Para repetir a tarefa indique o prazo: as repetições mantêm o dia do prazo (e são criadas no dia 1 do mês).")
    return notif, per, data


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.nucleo.util import _txt
