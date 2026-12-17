"""Auditorias › avisos (notificações) e o PDF do Resumo.

Os avisos criam-se 1 vez por semana (às segundas-feiras, a partir das 07:00) e quando a administração pede («Criar os avisos agora»). Recebem:
· as pessoas escolhidas em Administração › Avisos (sem escolha: as contas que editam as Auditorias ou as administram) → o resumo completo;
· cada responsável (Pessoa) → só as suas linhas: auditorias, verificações de eficácia e lacunas dele."""

import datetime
import threading
import time

from sgq.auditorias import dados as D
from sgq.comum.ajudas_modulo import fmt_data, meta_get
from sgq.nucleo.pdf import Pdf

LIMITE_LINHAS = 40
GRUPOS = (("prog_atraso", "AUDITORIAS EM ATRASO (data planeada já passou, sem realização)"), ("prog_prox", "AUDITORIAS A REALIZAR EM BREVE"), ("efic_atraso", "VERIFICAÇÕES DE EFICÁCIA E AÇÕES EM ATRASO"),
          ("efic_prox", "VERIFICAÇÕES DE EFICÁCIA E AÇÕES A VENCER"), ("lac", "LACUNAS COM O PRAZO ULTRAPASSADO"), ("cons_sem_resp", "NC/PAC POR FECHAR SEM RESPONSÁVEL"))


def digest(c, hoje=None):
    """{grupo: [linhas]} do que pede atenção hoje (só os grupos ligados na configuração). Cada linha: {txt, pessoaId}."""
    hoje = hoje or datetime.date.today()
    h = hoje.isoformat()
    cfg = D.config(c)
    d = D.carregar(c, h)
    g = {k: [] for k, _ in GRUPOS}
    fim = (hoje + datetime.timedelta(days=cfg["diasAntes"])).isoformat()
    if cfg["avisarAuditorias"]:
        for x in d["prog"]:
            if x["estadoCalc"].startswith("Sem evid"):
                g["prog_atraso"].append({"txt": "%s – %s (%s), planeada para %s" % (x["cod"], x["tipo"], x["ambito"] or x["ref"], fmt_data(x["planeada"])), "pessoaId": x["pessoa_id"]})
            elif x["estadoCalc"] == "Planeada" and D.eh_data(x["planeada"]) and h <= x["planeada"] <= fim:
                g["prog_prox"].append({"txt": "%s – %s (%s), planeada para %s" % (x["cod"], x["tipo"], x["ambito"] or x["ref"], fmt_data(x["planeada"])), "pessoaId": x["pessoa_id"]})
    if cfg["avisarEficacia"]:
        for x in d["efic"]:
            linha = {"txt": "%s – %s: %s, prazo %s" % (x["ocorr"], x["tipo"] or "ação", (x["descr"] or x["origem"] or "")[:80], fmt_data(x["prazo"])), "pessoaId": x["pessoa_id"]}
            if x["estadoCalc"] == "Em atraso":
                g["efic_atraso"].append(linha)
            elif x["estadoCalc"] == "No prazo" and D.eh_data(x["prazo"]) and x["prazo"] <= fim:
                g["efic_prox"].append(linha)
    if cfg["avisarLacunas"]:
        for x in d["lac"]:
            if x["estado"] != "Fechada" and D.eh_data(x["prazo"]) and x["prazo"] < h:
                g["lac"].append({"txt": "%s: %s, prazo %s" % (x["num"] or "", x["lacuna"][:90], fmt_data(x["prazo"])), "pessoaId": x["pessoa_id"]})
    if cfg["avisarConstatacoes"]:
        for x in d["cons"]:
            if x["aberta"] and ("NC" in x["tipo"] or "PAC" in x["tipo"]) and not x["pessoa_id"]:
                g["cons_sem_resp"].append({"txt": "%s (%s, %s)" % (x["cod"], x["tipo"], x["origem"] or x["prog"]), "pessoaId": None})
    return g


def texto(g, so_pessoa=None):
    """(n de linhas, corpo do aviso). Com «so_pessoa», só as linhas dessa pessoa (e sem o grupo «sem responsável»)."""
    linhas, n = [], 0
    for k, titulo in GRUPOS:
        lista = [x for x in g[k] if (so_pessoa is None or (x["pessoaId"] == so_pessoa and k != "cons_sem_resp"))]
        if not lista:
            continue
        n += len(lista)
        linhas.append("%s (%d)" % (titulo, len(lista)))
        linhas += ["  - " + x["txt"] for x in lista[:LIMITE_LINHAS]]
        if len(lista) > LIMITE_LINHAS:
            linhas.append("  … e mais %d (veja nas Auditorias)" % (len(lista) - LIMITE_LINHAS))
        linhas.append("")
    return n, "\n".join(linhas).strip()


def destinatarios(c):
    escolhidas = D.config(c)["destinatariosIds"]
    if escolhidas:
        return [{"pessoaId": r["id"], "nome": r["nome"]} for r in c.execute("SELECT id, nome FROM pessoas WHERE ativo=1 ORDER BY nome") if r["id"] in escolhidas]
    out = []
    for r in c.execute("SELECT u.id, u.papel, u.pessoa_id, p.nome FROM utilizadores u JOIN pessoas p ON p.id=u.pessoa_id WHERE u.ativo=1 AND p.ativo=1"):
        mods = _permissoes(c, r["id"], r["papel"])["modulos"]
        if mods.get("aut") == "editar" or mods.get("autadm", "nada") != "nada":
            out.append({"pessoaId": r["pessoa_id"], "nome": r["nome"]})
    return out


def gerar_alertas(c, forcar=False):
    """Cria as notificações. Devolve quantas criou."""
    g = digest(c)
    n, corpo = texto(g)
    cfg = D.config(c)
    criadas, ja = 0, set()
    if n or forcar:
        titulo = "Auditorias: " + ("%d ponto(s) a pedir atenção" % n if n else "sem avisos")
        for p in destinatarios(c):
            _notificar(c, None, titulo, p["pessoaId"], p["nome"], None, corpo or "Sem avisos.", "(Auditorias)", "aut_alerta")
            ja.add(p["pessoaId"])
            criadas += 1
    if cfg["avisarResponsaveis"]:
        for pid in sorted({x["pessoaId"] for k, _ in GRUPOS if k != "cons_sem_resp" for x in g[k] if x["pessoaId"]} - ja):
            nn, t = texto(g, pid)
            nome = next((r["nome"] for r in c.execute("SELECT nome FROM pessoas WHERE id=? AND ativo=1", (pid,))), None)
            if nn and nome:
                _notificar(c, None, "Auditorias: %d ponto(s) seu(s) a pedir atenção" % nn, pid, nome, None, t, "(Auditorias)", "aut_alerta")
                criadas += 1
    return criadas


def _ciclo_alertas():
    while True:
        try:
            agora_ = datetime.datetime.now()
            c = ligar()
            try:
                hoje = datetime.date.today()
                if agora_.hour >= 7 and hoje.weekday() == 0 and D.config(c)["alertasAtivos"] and meta_get(c, "aut_alerta_dia") != hoje.isoformat():
                    with c:
                        gerar_alertas(c)
                        _meta(c, "aut_alerta_dia", hoje.isoformat())
            finally:
                c.close()
        except Exception as x:
            LOG.error("Avisos das Auditorias: %s", x)
        time.sleep(1800)


def iniciar_ciclo():
    threading.Thread(target=_ciclo_alertas, daemon=True).start()


# ---------------------------------------------------------------- PDF do Resumo (para a revisão pela gestão)
def resumo_pdf(c, u):
    d = D.carregar(c)
    I = D.indicadores(d)
    hoje = datetime.date.today().isoformat()
    pdf = Pdf("SGQ · Auditorias · resumo")
    pdf.cabecalho("Resumo das Auditorias", "Gerado em %s a partir dos dados do programa" % fmt_data(hoje))
    pdf.titulo_secao("1. Números")
    pdf.tabela([("Auditorias internas realizadas", 1.4), ("Externas realizadas", 1.3), ("Clientes/fornecedores", 1.4), ("Em atraso", 1), ("Eficácia em atraso", 1.2), ("Lacunas por fechar", 1.2)],
               [[I["internas"]["realizadas"], I["externas"]["realizadas"], I["cliforn"]["realizadas"], I["internas"]["atraso"] + I["externas"]["atraso"] + I["cliforn"]["atraso"], I["eficaciaAtraso"], I["lacunas"]]], 9)
    pdf.titulo_secao("2. Alertas")
    al = D.alertas(d, hoje)
    for a in al:
        pdf.paragrafo("• " + a["texto"], 9.5)
    if not al:
        pdf.paragrafo("Nada a assinalar.", 9.5, cinza=0.35)
    pdf.titulo_secao("3. Programa de auditorias")
    pdf.tabela([("Código", 0.9), ("Ano", 0.6), ("Classe", 0.9), ("Tipo", 1.6), ("Planeada", 1), ("Realizada", 1), ("Estado", 1.5), ("NC/PAC", 0.7), ("OM/OBS", 0.7)],
               [[x["cod"], x["ano"], x["classe"], x["tipo"], fmt_data(x["planeada"]) if D.eh_data(x["planeada"]) else x["planeada"], fmt_data(x["realizada"]) if D.eh_data(x["realizada"]) else x["realizada"], x["estadoCalc"], x["nc_pac"] if x["nc_pac"] is not None else "", x["om_obs"] if x["om_obs"] is not None else ""] for x in d["prog"]], 8)
    pdf.titulo_secao("4. NC e PAC por fechar")
    ab = [x for x in d["cons"] if x["aberta"] and ("NC" in x["tipo"] or "PAC" in x["tipo"])]
    pdf.tabela([("Referência", 1.1), ("Classe", 0.9), ("Tipo", 0.9), ("Descrição", 3.2), ("Responsável", 1.4), ("Estado", 1.3)], [[x["cod"], x["classe"], x["tipo"], (x["descr"] or "")[:160], x["respNome"], x["estado"]] for x in ab], 8, "Nenhuma NC/PAC por fechar.")
    pdf.titulo_secao("5. Verificações de eficácia pendentes")
    pend = [x for x in d["efic"] if x["estadoCalc"] != "Concluída"]
    pdf.tabela([("Ocorrência", 1), ("Ação", 2.6), ("Responsável", 1.4), ("Prazo", 1), ("Estado", 1.2)], [[x["ocorr"], "%s: %s" % (x["tipo"], (x["descr"] or "")[:110]), x["respNome"], fmt_data(x["prazo"]) if D.eh_data(x["prazo"]) else x["prazo"], x["estadoCalc"]] for x in pend], 8, "Nada pendente.")
    pdf.titulo_secao("6. Lacunas por fechar")
    lac = [x for x in d["lac"] if x["estado"] != "Fechada"]
    pdf.tabela([("Nº", 0.5), ("Lacuna", 3.4), ("Responsável", 1.4), ("Prazo", 1), ("Estado", 1.1)], [[x["num"] or "", (x["lacuna"] or "")[:150], x["respNome"], fmt_data(x["prazo"]) if D.eh_data(x["prazo"]) else x["prazo"], x["estado"]] for x in lac], 8, "Sem lacunas por fechar.")
    return pdf.bytes()


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import _permissoes
from sgq.comum.avisos.notificacoes import _notificar
from sgq.nucleo.bd_acesso import _meta, ligar
from sgq.nucleo.log import LOG
