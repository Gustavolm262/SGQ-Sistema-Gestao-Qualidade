"""Orçamentação › avisos: orçamentos cuja validade acaba ou já acabou.

Os avisos criam-se 1 vez por dia (a partir das 07:00, de segunda a sexta). Recebem:
· as pessoas escolhidas em Administração › Avisos (sem escolha: as contas que editam os orçamentos ou administram a Orçamentação) → o resumo completo;
· o orçamentista de cada orçamento (se marcado) → só os seus."""

import datetime
import threading
import time

from sgq.comum.ajudas_modulo import fmt_data, meta_get
from sgq.orcamentacao import dados as D
from sgq.orcamentacao.dados import ESTADOS

LIMITE_LINHAS = 40


def digest(c, hoje=None):
    """{expirar: [...], expirados: [...]}: orçamentos «Em elaboração» ou «Enviado» a acabar a validade (ou já acabada há menos de 60 dias)."""
    hoje = hoje or datetime.date.today()
    cfg = D.config(c)
    g = {"expirar": [], "expirados": []}
    if not cfg["avisarValidade"]:
        return g
    P = D.parametros(c)
    for r in c.execute("SELECT * FROM orc_orcamentos WHERE estado IN ('Em elaboração','Enviado') ORDER BY data"):
        o = D.resumo(c, {"papel": "admin"}, r, P)
        dv = o["diasValidade"]
        if dv is None:
            continue
        x = {"id": o["id"], "num": o["num"], "rev": o["rev"], "cliente": o["cliente"], "obra": o["obra"], "estado": o["estado"], "validade": o["validade"], "dias": dv,
             "total": o["total"], "pessoaId": o["pessoaId"], "por": o["por"]}
        if -60 <= dv < 0:
            g["expirados"].append(x)
        elif 0 <= dv <= cfg["diasAntes"]:
            g["expirar"].append(x)
    return g


def _eur(v):
    return ("%s €" % format(round(v, 2), ",.2f")).replace(",", " ").replace(".", ",")


def texto(g, so_pessoa=None):
    """(n de orçamentos, corpo do aviso). Com «so_pessoa», só os desse orçamentista."""
    linhas, n = [], 0
    for k, titulo in (("expirados", "ORÇAMENTOS COM A VALIDADE ACABADA"), ("expirar", "ORÇAMENTOS A ACABAR A VALIDADE")):
        lista = [x for x in g[k] if so_pessoa is None or x["pessoaId"] == so_pessoa]
        if not lista:
            continue
        n += len(lista)
        linhas.append("%s (%d)" % (titulo, len(lista)))
        for x in lista[:LIMITE_LINHAS]:
            d = x["dias"]
            quando = "acaba hoje" if d == 0 else "acaba em %d dia(s)" % d if d > 0 else "acabou há %d dia(s)" % -d
            linhas.append("  - %s rev. %d  %s – %s  (%s, %s, %s, %s)" % (x["num"], x["rev"], x["cliente"], x["obra"], x["estado"], _eur(x["total"]), "válido até " + fmt_data(x["validade"]), quando))
        if len(lista) > LIMITE_LINHAS:
            linhas.append("  … e mais %d (veja na Orçamentação)" % (len(lista) - LIMITE_LINHAS))
        linhas.append("")
    return n, "\n".join(linhas).strip()


def destinatarios(c):
    escolhidas = D.config(c)["destinatariosIds"]
    if escolhidas:
        return [{"pessoaId": r["id"], "nome": r["nome"]} for r in c.execute("SELECT id, nome FROM pessoas WHERE ativo=1 ORDER BY nome") if r["id"] in escolhidas]
    out = []
    for r in c.execute("SELECT u.id, u.papel, u.pessoa_id, p.nome FROM utilizadores u JOIN pessoas p ON p.id=u.pessoa_id WHERE u.ativo=1 AND p.ativo=1"):
        mods = _permissoes(c, r["id"], r["papel"])["modulos"]
        if mods.get("orc") == "editar" or mods.get("orcadm", "nada") != "nada":
            out.append({"pessoaId": r["pessoa_id"], "nome": r["nome"]})
    return out


def gerar_alertas(c, forcar=False):
    """Cria as notificações do dia. Devolve quantas criou."""
    g = digest(c)
    n, corpo = texto(g)
    cfg = D.config(c)
    criadas, ja = 0, set()
    if n or forcar:
        titulo = "Orçamentação: " + ("%d orçamento(s) a acabar a validade ou já fora de validade" % n if n else "sem avisos")
        for p in destinatarios(c):
            _notificar(c, None, titulo, p["pessoaId"], p["nome"], None, corpo or "Sem avisos.", "(Orçamentação)", "orc_alerta")
            ja.add(p["pessoaId"])
            criadas += 1
    if cfg["avisarOrcamentista"]:
        for pid in sorted({x["pessoaId"] for k in ("expirar", "expirados") for x in g[k] if x["pessoaId"]} - ja):
            nn, t = texto(g, pid)
            nome = next((r["nome"] for r in c.execute("SELECT nome FROM pessoas WHERE id=? AND ativo=1", (pid,))), None)
            if nn and nome:
                _notificar(c, None, "Orçamentação: %d orçamento(s) seu(s) a acabar a validade" % nn, pid, nome, None, t, "(Orçamentação)", "orc_alerta")
                criadas += 1
    return criadas


def _ciclo_alertas():
    while True:
        try:
            agora_ = datetime.datetime.now()
            c = ligar()
            try:
                hoje = datetime.date.today()
                if agora_.hour >= 7 and hoje.weekday() < 5 and D.config(c)["alertasAtivos"] and meta_get(c, "orc_alerta_dia") != hoje.isoformat():
                    with c:
                        gerar_alertas(c)
                        _meta(c, "orc_alerta_dia", hoje.isoformat())
            finally:
                c.close()
        except Exception as x:
            LOG.error("Avisos da Orçamentação: %s", x)
        time.sleep(1800)


def iniciar_ciclo():
    threading.Thread(target=_ciclo_alertas, daemon=True).start()


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import _permissoes
from sgq.comum.avisos.notificacoes import _notificar
from sgq.nucleo.bd_acesso import _meta, ligar
from sgq.nucleo.log import LOG
