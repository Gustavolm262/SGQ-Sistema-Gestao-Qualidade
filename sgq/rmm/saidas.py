"""RMM: tudo o que sai do sistema — resumo de alertas (notificações), calendário (.ics) e exportações em CSV."""

import csv
import datetime
import io
import threading
import time

from sgq.rmm.dados import config, criterios_por_rever, listar_equipamentos, meta_get
from sgq.rmm.calculo import hoje

LIMITE_LINHAS = 40


# ---------------------------------------------------------------- alertas
def digest(c):
    eqs = [e for e in listar_equipamentos(c) if e["sujeito"] and e["estado"] == "Ativo"]
    ordem = lambda l: sorted(l, key=lambda e: (e["proxima"] or "", e["codigo"]))
    return dict(vencidos=ordem([e for e in eqs if e["estado_cal"] == "Vencido"]),
                nao_conformes=[e for e in eqs if e["estado_cal"] == "Não conforme"],
                sem_calibracao=[e for e in eqs if e["estado_cal"] == "Sem verificação"],
                urgentes=ordem([e for e in eqs if e["estado_cal"] == "Urgente"]),
                a_vencer=ordem([e for e in eqs if e["estado_cal"] == "A vencer"]),
                criterios=criterios_por_rever(c))


def _fmt(s):
    return "/".join(reversed(s.split("-"))) if s else ""


def texto_digest(d, so_detentor=None):
    """Texto do resumo. Com «so_detentor» (id de pessoa) só entram os equipamentos dessa pessoa."""
    L = []

    def bloco(titulo, lista, fmt):
        if so_detentor:
            lista = [e for e in lista if e.get("detentor_id") == so_detentor]
        if lista:
            L.append("%s (%d)" % (titulo, len(lista)))
            L.extend("  - " + fmt(e) for e in lista[:LIMITE_LINHAS])
            if len(lista) > LIMITE_LINHAS:
                L.append("  … e mais %d (veja no RMM)" % (len(lista) - LIMITE_LINHAS))
            L.append("")
        return len(lista)

    f = lambda e: "%s  %s  (%s)  %s" % (e["codigo"], e["designacao"], e["detentor"] or "sem detentor", ("validade: " + _fmt(e["proxima"])) if e["proxima"] else "")
    n = bloco("NÃO PODEM SER USADOS: verificação vencida", d["vencidos"], f)
    n += bloco("NÃO PODEM SER USADOS: resultado não conforme", d["nao_conformes"], f)
    n += bloco("NÃO PODEM SER USADOS: sem verificação registada", d["sem_calibracao"], f)
    n += bloco("A vencer em poucos dias", d["urgentes"], f)
    n += bloco("A vencer em breve", d["a_vencer"], f)
    if not so_detentor and d["criterios"]:
        L.append("Critérios de aceitação por rever (%d)" % len(d["criterios"]))
        L.extend("  - %s (versão %s)" % (k["nome"], k["versao"]) for k in d["criterios"][:LIMITE_LINHAS])
    return n, "\n".join(L).strip()


def _resumo_curto(d, so_detentor=None):
    def n(l):
        return len([e for e in l if not so_detentor or e.get("detentor_id") == so_detentor])
    partes = []
    nu = n(d["vencidos"]) + n(d["nao_conformes"]) + n(d["sem_calibracao"])
    if nu:
        partes.append("%d não podem ser usados" % nu)
    if n(d["urgentes"]):
        partes.append("%d a vencer em poucos dias" % n(d["urgentes"]))
    if n(d["a_vencer"]):
        partes.append("%d a vencer em breve" % n(d["a_vencer"]))
    return partes


def destinatarios(c):
    """Quem recebe o resumo completo: contas ativas, ligadas a uma pessoa, que editam o RMM ou têm acesso à Administração do RMM."""
    out = []
    for r in c.execute("SELECT u.id, u.username, u.papel, u.pessoa_id, p.nome FROM utilizadores u JOIN pessoas p ON p.id=u.pessoa_id WHERE u.ativo=1 AND p.ativo=1"):
        perm = _permissoes(c, r["id"], r["papel"])
        mods = perm["modulos"]
        if mods.get("rmm") == "editar" or mods.get("rmmadm", "nada") != "nada":
            out.append({"pessoaId": r["pessoa_id"], "nome": r["nome"], "username": r["username"]})
    return out


def gerar_alertas(c, forcar=False):
    """Cria as notificações do dia (uma por pessoa): o resumo completo para quem gere o RMM e o das suas próprias peças para cada detentor.
    Devolve quantas notificações criou."""
    d = digest(c)
    criadas = 0
    gestores = destinatarios(c)
    ids_gestores = {g["pessoaId"] for g in gestores}
    for g in gestores:
        n, corpo = texto_digest(d)
        if n == 0 and not d["criterios"] and not forcar:
            continue
        partes = _resumo_curto(d) + (["%d critérios por rever" % len(d["criterios"])] if d["criterios"] else [])
        titulo = "RMM: " + ("; ".join(partes) if partes else "sem alertas")
        _notificar(c, None, titulo, g["pessoaId"], g["nome"], None, corpo or "Sem alertas.", "(RMM)", "rmm_alerta")
        criadas += 1
    detentores = {e["detentor_id"]: e["detentor"] for lista in (d["vencidos"], d["nao_conformes"], d["sem_calibracao"], d["urgentes"], d["a_vencer"]) for e in lista if e.get("detentor_id")}
    for pid, nome in detentores.items():
        if pid in ids_gestores:
            continue
        n, corpo = texto_digest(d, pid)
        if not n:
            continue
        _notificar(c, None, "Os seus RMMs: " + "; ".join(_resumo_curto(d, pid)), pid, nome, None, corpo, "(RMM)", "rmm_alerta")
        criadas += 1
    return criadas


def _ciclo_alertas():
    """Uma vez por dia (a partir das 07:00) cria as notificações do RMM."""
    while True:
        try:
            agora_ = datetime.datetime.now()
            c = ligar()
            try:
                if agora_.hour >= 7 and meta_get(c, "rmm_alertas", "1") == "1" and meta_get(c, "rmm_alerta_dia") != hoje().isoformat():
                    with c:
                        gerar_alertas(c)
                        _meta(c, "rmm_alerta_dia", hoje().isoformat())
            finally:
                c.close()
        except Exception as x:
            LOG.error("Alertas do RMM: %s", x)
        time.sleep(1800)


def iniciar_ciclo():
    threading.Thread(target=_ciclo_alertas, daemon=True).start()


# ---------------------------------------------------------------- calendário (.ics) e CSV
def gerar_ics(c):
    hj = hoje()
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//SGQ//RMM Calibracoes//PT", "CALSCALE:GREGORIAN", "X-WR-CALNAME:Verificações RMM"]
    s = lambda t: str(t).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", " ")
    for e in listar_equipamentos(c):
        if not (e["sujeito"] and e["estado"] == "Ativo" and e["proxima"]):
            continue
        d = datetime.date.fromisoformat(e["proxima"])
        if d < hj - datetime.timedelta(days=30) or d > hj + datetime.timedelta(days=400):
            continue
        L += ["BEGIN:VEVENT", "UID:rmm-%d-%s@sgq" % (e["id"], e["proxima"]), "DTSTAMP:%sT000000Z" % hj.strftime("%Y%m%d"),
              "DTSTART;VALUE=DATE:%s" % d.strftime("%Y%m%d"), "DTEND;VALUE=DATE:%s" % (d + datetime.timedelta(days=1)).strftime("%Y%m%d"),
              "SUMMARY:%s" % s("Verificação: %s – %s" % (e["codigo"], e["designacao"])),
              "DESCRIPTION:%s" % s("Detentor: %s. Verificação %s. Estado: %s." % (e["detentor"] or "-", e["modo"] or "-", e["estado_cal"])),
              "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:Verificação a vencer", "TRIGGER:-P7D", "END:VALARM", "END:VEVENT"]
    L.append("END:VCALENDAR")
    return ("\r\n".join(L) + "\r\n").encode("utf-8")


def gerar_csv(c, qual):
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    if qual == "plano":
        w.writerow(["Código", "Designação", "Tipo", "Detentor", "Setor do detentor", "Sujeito", "Modo", "Periodicidade (meses)", "Última verificação", "Próxima", "Dias",
                    "Estado verificação", "Estado do RMM", "Padrão", "Critério", "Problemas"])
        for e in listar_equipamentos(c):
            w.writerow([e["codigo"], e["designacao"], e["tipo"], e["detentor"], e["detentor_setor"], "Sim" if e["sujeito"] else "Não", e["modo"], e["periodicidade"] or "",
                        e["ultima"], e["proxima"], "" if e["dias"] is None else e["dias"], e["estado_cal"], e["estado"], e["padrao_cod"], e["criterio_nome"], "; ".join(e["problemas"])])
    else:
        w.writerow(["Código", "Designação", "Tipo", "Data", "Estado", "Resultado", "Próxima", "Entidade", "Certificado", "Executante", "Padrão", "Critério", "Concluído por", "Origem"])
        for r in c.execute("SELECT c.*, e.codigo, e.designacao FROM rmm_calibracoes c JOIN rmm_equipamentos e ON e.id=c.equipamento_id ORDER BY c.data DESC, c.id DESC"):
            w.writerow([r["codigo"], r["designacao"], r["tipo"], r["data"], r["estado"], r["resultado"] or "", r["proxima"] or "", r["entidade"] or "", r["certificado"] or "",
                        r["executante"] or "", r["padrao_cod"] or "", r["crit_nome"] or "", r["concluido_por"] or "", r["origem"] or ""])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.avisos.notificacoes import _notificar
from sgq.comum.acesso.permissoes import _permissoes
from sgq.nucleo.bd_acesso import _meta, ligar
from sgq.nucleo.log import LOG
