"""Avisos de equipamentos (intervenções preventivas em atraso, stock negativo)."""

import datetime


# --- avisos automáticos (intervenções preventivas a vencer e em atraso)
def _gerar_avisos_equip(c, hoje, cfg=None, silencioso=False):
    """Um aviso por equipamento (não um por intervenção preventiva): «a vencer em breve» a cada marco configurado e «em atraso» (com repetição opcional).
    «silencioso»: só regista o que já estaria avisado, sem notificar (usado na carga inicial, para não inundar as notificações)."""
    cfg = cfg or ler_equip_cfg(c)
    c.execute("DELETE FROM eq_avisos WHERE criado_em < ?", ((datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=500)).strftime("%Y-%m-%d %H:%M:%S"),))
    if not cfg["ativo"]:
        return
    por_eq = {}
    for r in c.execute("SELECT p.n, p.u, p.ultima, p.equipamento_id, e.cod, e.descricao, e.responsavel_id, t.texto, r.nome AS rnome FROM eq_plano p "
                       "JOIN equipamentos e ON e.id=p.equipamento_id JOIN eq_tipos t ON t.id=p.tipo_id LEFT JOIN pessoas r ON r.id=e.responsavel_id "
                       "WHERE e.ativo=1 ORDER BY p.equipamento_id, p.id").fetchall():
        prox = _eq_proxima(r["ultima"], r["n"], r["u"])
        if prox:
            por_eq.setdefault(r["equipamento_id"], {"r": r, "l": []})["l"].append(((prox - hoje).days, prox, r["texto"]))

    def novo(chave):
        if c.execute("SELECT 1 FROM eq_avisos WHERE chave=?", (chave,)).fetchone():
            return False
        c.execute("INSERT INTO eq_avisos(chave,criado_em) VALUES(?,?)", (chave, agora()))
        return True

    def lista(L):
        nomes = [x[2] for x in L[:3]]
        return "; ".join(nomes) + (" e mais %d" % (len(L) - 3) if len(L) > 3 else "")

    for eid, x in por_eq.items():
        r0, L = x["r"], sorted(x["l"])
        titulo = _eq_ref(r0)
        atr = [l for l in L if l[0] < 0]
        if atr and cfg["atraso"] and -atr[0][0] <= cfg["maxDias"]:
            chave = "%d:a:%d" % (eid, hoje.toordinal() // cfg["repetirDias"]) if cfg["repetirDias"] else "%d:a:0:%s" % (eid, atr[0][1].isoformat())
            if novo(chave) and not silencioso:
                _notificar(c, "eq:%d" % eid, titulo, r0["responsavel_id"], r0["rnome"], atr[0][1].isoformat(),
                           "%d intervenção(ões) preventiva(s) em atraso (a mais antiga há %d dia%s): %s" % (len(atr), -atr[0][0], "" if atr[0][0] == -1 else "s", lista(atr)),
                           "(automático)", "equip_atraso")
        breves = [l for l in L if 0 <= l[0] <= max(cfg["dias"] or [-1])]
        if breves:
            marco = min(d for d in cfg["dias"] if d >= breves[0][0])
            if novo("%d:b:%d:%s" % (eid, marco, breves[0][1].isoformat())) and not silencioso:
                f = breves[0][0]
                _notificar(c, "eq:%d" % eid, titulo, r0["responsavel_id"], r0["rnome"], breves[0][1].isoformat(),
                           "%d intervenção(ões) preventiva(s) a vencer %s: %s" % (len(breves), "hoje" if f == 0 else "em %d dia%s" % (f, "" if f == 1 else "s"), lista(breves)),
                           "(automático)", "equip_breve")


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.avisos.notificacoes import _notificar
from sgq.maquinas.configuracao import ler_equip_cfg
from sgq.maquinas.equipamentos import _eq_ref
from sgq.maquinas.util import _eq_proxima
from sgq.nucleo.util import agora
