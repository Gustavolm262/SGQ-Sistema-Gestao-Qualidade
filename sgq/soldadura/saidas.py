"""Soldadura: alertas (notificações) sobre prazos de certificados e revalidações, e a exportação em CSV."""

import csv
import datetime
import io
import threading
import time

from sgq.soldadura import dados as D

LIMITE_LINHAS = 40
GRUPOS = (("ee", "CERTIFICADOS EXTERNOS VENCIDOS (não podem soldar)"), ("ie", "REVALIDAÇÕES INTERNAS EM ATRASO"),
          ("es", "Certificados externos a vencer"), ("is", "Revalidações internas a vencer"), ("ok", "Certificados e revalidações em dia"))


def _fmt(s):
    return "/".join(reversed(s.split("-"))) if s else ""


def digest(c):
    """Os certificados em vigor que pedem atenção, por grupo (ee/ie/es/is), do mais urgente para o menos."""
    t = D.tudo(c)
    ativos = [x for x in t["certs"] if x["prazos"] and x["s"] < 3]
    cfg = t["config"]
    g = {"ee": [x for x in ativos if x["se"] == 0], "es": [x for x in ativos if x["se"] == 1],
         "ie": [x for x in ativos if x["si"] == 0 and x["se"] != 0], "is": [x for x in ativos if x["si"] == 1 and x["se"] != 0],
         "ok": [x for x in ativos if x["se"] >= 2 and x["si"] >= 2]}
    for k, flag in (("ee", "avisarVencidas"), ("ie", "avisarVencidas"), ("es", "avisarPorVencer"), ("is", "avisarPorVencer"), ("ok", "avisarEmDia")):
        if not cfg[flag]:
            g[k] = []  # o que não está marcado em Administração › Alertas não entra nos avisos
    for k in g:
        g[k].sort(key=lambda x: ((x["de"] if k in ("ee", "es") else x["di"]) if (x["de"] if k in ("ee", "es") else x["di"]) is not None else 9e9, x["nome"]))
    return g, t


def texto_digest(g):
    linhas, n = [], 0
    for k, titulo in GRUPOS:
        lista = g[k]
        if not lista:
            continue
        if k == "ok":  # em dia: só o total (a lista completa está no Painel)
            linhas.append("%s: %d" % (titulo, len(lista)))
            continue
        n += len(lista)
        linhas.append("%s (%d)" % (titulo, len(lista)))
        for x in lista[:LIMITE_LINHAS]:
            ext = k in ("ee", "es")
            data = x["vencimento"] if ext else x["due"]
            dias = x["de"] if ext else x["di"]
            linhas.append("  - %s  %s  (%s: %s%s)" % (x["nome"], x["codigo"], "vence" if ext else "revalidar até", _fmt(data), "" if dias is None else (", há %d d" % -dias if dias < 0 else ", faltam %d d" % dias)))
        if len(lista) > LIMITE_LINHAS:
            linhas.append("  … e mais %d (veja na Soldadura)" % (len(lista) - LIMITE_LINHAS))
        linhas.append("")
    return n, "\n".join(linhas).strip()


def _resumo_curto(g):
    nomes = (("ee", "%d externo(s) vencido(s)"), ("ie", "%d revalidação(ões) em atraso"), ("es", "%d externo(s) a vencer"), ("is", "%d revalidação(ões) a vencer"), ("ok", "%d em dia"))
    return [t % len(g[k]) for k, t in nomes if g[k]]


def destinatarios(c):
    """Quem recebe os avisos: as pessoas escolhidas em Administração › Alertas; se não houver escolha, as contas ativas ligadas a uma pessoa
    que editam a Soldadura ou têm acesso à sua Administração."""
    escolhidas = D.config(c)["destinatariosIds"]
    if escolhidas:
        return [{"pessoaId": r["id"], "nome": r["nome"], "username": ""} for r in c.execute("SELECT id, nome FROM pessoas WHERE ativo=1 ORDER BY nome") if r["id"] in escolhidas]
    out = []
    for r in c.execute("SELECT u.id, u.username, u.papel, u.pessoa_id, p.nome FROM utilizadores u JOIN pessoas p ON p.id=u.pessoa_id WHERE u.ativo=1 AND p.ativo=1"):
        mods = _permissoes(c, r["id"], r["papel"])["modulos"]
        if mods.get("sol") == "editar" or mods.get("soladm", "nada") != "nada":
            out.append({"pessoaId": r["pessoa_id"], "nome": r["nome"], "username": r["username"]})
    return out


def gerar_alertas(c, forcar=False):
    """Cria as notificações do dia (uma por pessoa). Devolve quantas criou."""
    g, _ = digest(c)
    n, corpo = texto_digest(g)
    if n == 0 and not forcar:
        return 0
    titulo = "Soldadura: " + ("; ".join(_resumo_curto(g)) if n else "sem alertas")
    criadas = 0
    for p in destinatarios(c):
        _notificar(c, None, titulo, p["pessoaId"], p["nome"], None, corpo or "Sem alertas.", "(Soldadura)", "sol_alerta")
        criadas += 1
    return criadas


def _ciclo_alertas():
    """Uma vez por dia (a partir das 07:00) cria as notificações da Soldadura."""
    while True:
        try:
            agora_ = datetime.datetime.now()
            c = ligar()
            try:
                hoje = datetime.date.today().isoformat()
                if agora_.hour >= 7 and D.meta_get(c, "sol_alertas", "1") == "1" and D.meta_get(c, "sol_alerta_dia") != hoje:
                    with c:
                        gerar_alertas(c)
                        _meta(c, "sol_alerta_dia", hoje)
            finally:
                c.close()
        except Exception as x:
            LOG.error("Alertas da Soldadura: %s", x)
        time.sleep(1800)


def iniciar_ciclo():
    threading.Thread(target=_ciclo_alertas, daemon=True).start()


def gerar_csv(c):
    t = D.tudo(c)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["Nº soldador", "Soldador", "Certificado", "Processo", "Junta", "Posições", "Execução", "Vencimento", "Dias (externo)", "Última validação", "Revalidação interna",
                "Dias (interno)", "Situação", "Ação necessária", "Versão", "PDF", "Observações"])
    sit = {0: "Em atraso / vencido", 1: "A expirar", 2: "Em dia", 3: "Substituído"}
    for x in t["certs"]:
        w.writerow([x["num"], x["nome"], x["codigo"], x["processo"], x["junta"], x["posicoes"], x["execucao"], x["vencimento"], "" if x["de"] is None else x["de"], x["ult"],
                    "" if x["arq"] else x["due"], "" if (x["arq"] or x["di"] is None) else x["di"], sit[x["s"]], "; ".join(x["acao"]), x["versao"], "Sim" if x["nfich"] else "Não", x["obs"]])
    return ("﻿" + buf.getvalue()).encode("utf-8")


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.avisos.notificacoes import _notificar
from sgq.comum.acesso.permissoes import _permissoes
from sgq.nucleo.bd_acesso import _meta, ligar
from sgq.nucleo.log import LOG
