"""Configuração do módulo de equipamentos (validar, ler, gravar)."""

import json


def validar_equip_cfg(d):
    d = d if isinstance(d, dict) else {}
    out = json.loads(json.dumps(EQ_CFG_PADRAO))
    if "ativo" in d:
        out["ativo"] = bool(d["ativo"])
    if "dias" in d:
        l = d["dias"]
        if not isinstance(l, list) or len(l) > 6:
            raise ValueError("Indique no máximo 6 avisos antes do vencimento.")
        out["dias"] = sorted({_int_entre(x, 0, 365, "Dias antes do vencimento") for x in l}, reverse=True)
    if "atraso" in d:
        out["atraso"] = bool(d["atraso"])
    if "repetirDias" in d:
        out["repetirDias"] = _int_entre(d["repetirDias"], 0, 90, "Repetir o aviso de atraso a cada (dias)")
    if "maxDias" in d:
        out["maxDias"] = _int_entre(d["maxDias"], 1, 3650, "Parar de avisar após (dias de atraso)")
    if "stockNeg" in d:
        if d["stockNeg"] not in EQ_STOCK_NEG:
            raise ValueError("Escolha o que fazer quando o stock não chega.")
        out["stockNeg"] = d["stockNeg"]
    return out


def ler_equip_cfg(c):
    try:
        r = c.execute("SELECT valor FROM meta WHERE chave='equip_cfg'").fetchone()
        return validar_equip_cfg(json.loads(r[0])) if r else validar_equip_cfg({})
    except (ValueError, TypeError):
        return validar_equip_cfg({})


def _executantes(c):
    """Pessoas que podem ser indicadas como «quem executa»: as ativas dos setores marcados como visíveis em Máquinas (Configurações › Setores).
    Se ainda não há setores cadastrados, todas as pessoas ativas."""
    if c.execute("SELECT 1 FROM setores LIMIT 1").fetchone():
        rows = c.execute("SELECT p.nome FROM pessoas p JOIN setores s ON s.id=p.setor_id WHERE p.ativo=1 AND s.ativo=1 AND s.vis_maq=1 ORDER BY lower(p.nome)").fetchall()
    else:
        rows = c.execute("SELECT nome FROM pessoas WHERE ativo=1 ORDER BY lower(nome)").fetchall()
    return [r[0] for r in rows]


def _rotulos_equip_cfg(a):
    sn = lambda v: "sim" if v else "não"
    return {"Avisos dos equipamentos": sn(a["ativo"]), "Avisar (dias antes do vencimento)": ", ".join(str(x) for x in a["dias"]) or "(nenhum)",
            "Avisar intervenções preventivas em atraso": sn(a["atraso"]), "Repetir aviso de atraso (dias, 0 = uma só vez)": str(a["repetirDias"]),
            "Parar o aviso de atraso após (dias)": str(a["maxDias"]),
            "Stock insuficiente ao concluir intervenção": EQ_STOCK_NEG[a["stockNeg"]].split(" (")[0]}


def gravar_equip_cfg(c, u, d):
    novo = validar_equip_cfg(d)
    with c:
        antes = ler_equip_cfg(c)
        _meta(c, "equip_cfg", json.dumps(novo))
        a, b = _rotulos_equip_cfg(antes), _rotulos_equip_cfg(novo)
        difs = {k: [a[k], b[k]] for k in a if a[k] != b[k]}
        if difs:
            auditar(c, u["username"], "alterar", "alertas", None, "Alertas dos equipamentos", json.dumps(difs, ensure_ascii=False))
        _bump_equip(c)
    return novo


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.maquinas.constantes import EQ_CFG_PADRAO, EQ_STOCK_NEG
from sgq.maquinas.util import _bump_equip
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.copias import _int_entre
