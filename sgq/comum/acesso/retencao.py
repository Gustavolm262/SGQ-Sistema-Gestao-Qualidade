"""Manutenção › Geral: por quanto tempo se guardam os dados antigos (auditoria, Reciclagem, fila de e-mail) e a proteção dos cadastros de Máquinas já usados. Guardado na tabela «meta»."""
import json

from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta
from sgq.maquinas.uso import CHAVE as CHAVE_EQ_APAGAR, apagar_usados_permitido
from sgq.nucleo.copias import _int_entre

# chave → (valor por omissão, mínimo, máximo, nome para o utilizador, unidade)
CHAVES = {
    "auditoria_meses": (36, 0, 240, "Auditoria: guardar durante", "meses"),
    "lixeira_dias": (30, 0, 3650, "Reciclagem: guardar durante", "dias"),
    "email_dias": (30, 1, 365, "Fila de e-mail: guardar durante", "dias"),
}


def valor(c, chave):
    """Valor atual (por omissão se nunca foi mudado ou se está inválido)."""
    padrao, lo, hi = CHAVES[chave][:3]
    r = c.execute("SELECT valor FROM meta WHERE chave=?", (chave,)).fetchone()
    try:
        n = int(r[0]) if r else padrao
    except (TypeError, ValueError):
        return padrao
    return n if lo <= n <= hi else padrao


def ler_retencao(c):
    def um(sql):
        r = c.execute(sql).fetchone()
        return r[0] if r else None
    return {
        "itens": [{"chave": k, "valor": valor(c, k), "padrao": v[0], "min": v[1], "max": v[2], "nome": v[3], "unidade": v[4]} for k, v in CHAVES.items()],
        "uso": {"auditoria": um("SELECT COUNT(*) FROM auditoria"), "auditoriaDesde": (um("SELECT MIN(quando) FROM auditoria") or "")[:10],
                "lixeira": um("SELECT COUNT(*) FROM lixeira"), "email": um("SELECT COUNT(*) FROM fila_email")},
        "opcoes": {"eqApagarUsados": apagar_usados_permitido(c)},
    }


def gravar_retencao(c, u, d):
    novos, difs = {}, {}
    for k, (padrao, lo, hi, nome, unidade) in CHAVES.items():
        if k in d:
            novos[k] = _int_entre(d[k], lo, hi, nome)
    with c:
        for k, n in novos.items():
            antes = valor(c, k)
            if antes != n:
                _meta(c, k, str(n))
                difs["%s (%s; 0 = nunca)" % (CHAVES[k][3], CHAVES[k][4]) if CHAVES[k][1] == 0 else "%s (%s)" % (CHAVES[k][3], CHAVES[k][4])] = [str(antes), str(n)]
        if "eqApagarUsados" in d:
            antes, novo = apagar_usados_permitido(c), d["eqApagarUsados"] is True
            if antes != novo:
                _meta(c, CHAVE_EQ_APAGAR, "1" if novo else "0")
                difs["Máquinas: permitir apagar cadastros já usados"] = ["sim" if antes else "não", "sim" if novo else "não"]
        if difs:
            auditar(c, u["username"], "alterar", "manutencao", None, "Conservação de dados", json.dumps(difs, ensure_ascii=False))
    return ler_retencao(c)
