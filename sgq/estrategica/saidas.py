"""Gestão Estratégica › avisos: o que pede atenção (notificações) e o PDF da Revisão pela Gestão.

Os avisos são criados 1 vez por dia (a partir das 07:00), às segundas-feiras e no dia do mês escolhido em Administração › Avisos. Cada pessoa recebe:
· as pessoas escolhidas (ou, sem escolha, as contas que editam a Gestão Estratégica ou a administram) → o resumo completo;
· cada responsável por dados de base ou por indicadores (se marcado) → só as suas linhas em falta."""

import datetime
import threading
import time

from sgq.estrategica import calculo as K
from sgq.estrategica import dados as D
from sgq.estrategica.base import REV_CAMPOS, REV_FINAIS, fmt_data, meta_get
from sgq.nucleo.pdf import Pdf

LIMITE_LINHAS = 40
GRUPOS = (("dados", "DADOS DE BASE POR PREENCHER"), ("res", "RESULTADOS DE INDICADORES POR LANÇAR"), ("ind", "INDICADORES QUE NÃO CUMPREM A META"), ("risco", "RISCOS NÃO ACEITES SEM MEDIDA DEFINIDA"), ("rev", "REVISÃO PELA GESTÃO"))


def _mes_devido(hoje, dia):
    """(ano, índice do mês 0-11) do último mês cujos dados já deviam estar preenchidos: o mês anterior, a partir do dia indicado; antes disso, o mês antes desse."""
    m = hoje.year * 12 + hoje.month - 1 - (1 if hoje.day >= dia else 2)
    return m // 12, m % 12


def dados_em_falta(c, hoje, dia):
    """Dados de base ativos com meses (já devidos) sem valor. Só conta o ano em que já há dados preenchidos (um ano por começar não enche a lista)."""
    ano, ate = _mes_devido(hoje, dia)
    if not c.execute("SELECT 1 FROM ge_dados WHERE ano=? LIMIT 1", (ano,)).fetchone():
        return []
    preenchidos = {}
    for r in c.execute("SELECT chave, mes FROM ge_dados WHERE ano=?", (ano,)):
        preenchidos.setdefault(r["chave"], set()).add(r["mes"])
    nomes = {r["id"]: r["nome"] for r in c.execute("SELECT id, nome FROM pessoas")}
    out = []
    for r in c.execute("SELECT * FROM ge_dados_def WHERE ativo=1 ORDER BY ordem"):
        falta = [k for k in D.meses_esperados(r["freq"]) if k <= ate and k not in preenchidos.get(r["chave"], set())]
        if falta:
            out.append({"chave": r["chave"], "descricao": r["descricao"], "pessoaId": r["pessoa_id"], "resp": nomes.get(r["pessoa_id"]) or r["resp_texto"] or "", "meses": falta, "ano": ano})
    return out


def resultados_em_falta(c, hoje, dia):
    """Indicadores ativos com meses (já devidos, conforme a periodicidade) sem resultado. Só conta o ano em que já há resultados lançados (um ano por começar não enche a lista).
    Os indicadores calculados ficam sem resultado quando faltam dados de base; os preenchidos à mão, quando ninguém lançou o valor."""
    ano, ate = _mes_devido(hoje, dia)
    inds, _ = D.indicadores(c, [ano])
    ativos = [i for i in inds if i["ativo"]]
    if not any(v is not None for i in ativos for v in i["serie"][str(ano)]["v"]):
        return []
    out = []
    for i in ativos:
        v = i["serie"][str(ano)]["v"]
        falta = [k for k in range(ate + 1) if K.intervalo(i["monit"], k) is not None and v[k] is None]
        if falta:
            out.append({"num": i["num"], "nome": i["nome"], "pessoaId": i["pessoaId"], "resp": i["resp"], "meses": falta, "ano": ano, "calculado": i["calculado"]})
    return out


def digest(c, hoje=None):
    """O que pede atenção, por grupo (dados / ind / risco / rev), já filtrado pelo que está marcado em Administração › Avisos."""
    hoje = hoje or datetime.date.today()
    cfg = D.config(c)
    g = {"dados": [], "res": [], "ind": [], "risco": [], "rev": []}
    if cfg["avisarDados"]:
        g["dados"] = dados_em_falta(c, hoje, cfg["diaDados"])
    if cfg["avisarResultados"]:
        g["res"] = resultados_em_falta(c, hoje, cfg["diaDados"])
    if cfg["avisarIndicadores"]:
        inds, _ = D.indicadores(c, [hoje.year])
        g["ind"] = [{"num": i["num"], "nome": i["nome"], "processo": i["processo"], "anual": i["serie"][str(hoje.year)]["a"], "meta": i["meta"], "sentido": i["sentido"], "unidade": i["unidade"]}
                    for i in inds if i["ativo"] and i["serie"][str(hoje.year)]["e"] == "n"]
    if cfg["avisarRiscos"]:
        g["risco"] = [x for x in D.itens(c) if x["q"] in ("W", "T") and x["nivel"] >= 15 and not x["medida"]]
        g["porAvaliar"] = sum(1 for x in D.itens(c) if x["q"] != "F" and not x["nivel"])
    if cfg["avisarRevisao"] and cfg["revisaoData"]:
        d = datetime.date.fromisoformat(cfg["revisaoData"])
        dias = (d - hoje).days
        if -60 <= dias <= cfg["revisaoDias"]:
            tem = D.revisao(c, d.year)
            g["rev"] = [{"data": cfg["revisaoData"], "dias": dias, "faltam": [t for k, t in REV_CAMPOS if not tem.get(k, "").strip()]}]
    return g


def _mes_txt(ms):
    return ", ".join(K.MESES[k] for k in ms)


def texto(g, so_pessoa=None):
    """(n de itens, corpo do aviso). Com «so_pessoa», só os dados de base dessa pessoa."""
    linhas, n = [], 0
    for k, titulo in GRUPOS:
        lista = g.get(k) or []
        if k in ("dados", "res") and so_pessoa is not None:
            lista = [x for x in lista if x["pessoaId"] == so_pessoa]
        elif so_pessoa is not None:
            continue
        if not lista:
            continue
        n += len(lista)
        linhas.append("%s (%d)" % (titulo, len(lista)))
        for x in lista[:LIMITE_LINHAS]:
            if k == "dados":
                linhas.append("  - %s  (%s: %s %d)%s" % (x["descricao"], x["resp"] or "sem responsável", _mes_txt(x["meses"]), x["ano"], "" if so_pessoa is not None else ""))
            elif k == "res":
                linhas.append("  - %d  %s  (%s: %s %d)%s" % (x["num"], x["nome"], x["resp"] or "sem responsável", _mes_txt(x["meses"]), x["ano"], "  [calculado: faltam dados de base]" if x["calculado"] else ""))
            elif k == "ind":
                linhas.append("  - %d  %s  (resultado %s, meta %s %s %s)" % (x["num"], x["nome"], _n(x["anual"]), x["sentido"], _n(x["meta"]), x["unidade"]))
            elif k == "risco":
                linhas.append("  - %s  %s  (nível %d, %s)" % (x["ref"], x["texto"], x["nivel"], x["classe"]))
            else:
                d = x["dias"]
                linhas.append("  - Data prevista: %s (%s)" % (fmt_data(x["data"]), "hoje" if d == 0 else "faltam %d dias" % d if d > 0 else "há %d dias" % -d))
                if x["faltam"]:
                    linhas.append("  - Pontos por preencher: %s" % "; ".join(x["faltam"]))
        if len(lista) > LIMITE_LINHAS:
            linhas.append("  … e mais %d (veja na Gestão Estratégica)" % (len(lista) - LIMITE_LINHAS))
        linhas.append("")
    if g.get("porAvaliar") and so_pessoa is None:
        linhas.append("Riscos e oportunidades por avaliar (sem probabilidade e severidade): %d" % g["porAvaliar"])
    return n, "\n".join(linhas).strip()


def _n(v):
    return "—" if v is None else (("%.2f" % v).rstrip("0").rstrip(".")).replace(".", ",")


def destinatarios(c):
    """Quem recebe o resumo completo: as pessoas escolhidas; sem escolha, as contas ativas ligadas a uma pessoa que editam os indicadores ou têm acesso à administração."""
    escolhidas = D.config(c)["destinatariosIds"]
    if escolhidas:
        return [{"pessoaId": r["id"], "nome": r["nome"], "username": ""} for r in c.execute("SELECT id, nome FROM pessoas WHERE ativo=1 ORDER BY nome") if r["id"] in escolhidas]
    out = []
    for r in c.execute("SELECT u.id, u.username, u.papel, u.pessoa_id, p.nome FROM utilizadores u JOIN pessoas p ON p.id=u.pessoa_id WHERE u.ativo=1 AND p.ativo=1"):
        mods = _permissoes(c, r["id"], r["papel"])["modulos"]
        if mods.get("ge") == "editar" or mods.get("geadm", "nada") != "nada":
            out.append({"pessoaId": r["pessoa_id"], "nome": r["nome"], "username": r["username"]})
    return out


def _resumo_curto(g):
    nomes = (("dados", "%d dado(s) por preencher"), ("res", "%d resultado(s) de indicador por lançar"), ("ind", "%d indicador(es) fora da meta"), ("risco", "%d risco(s) sem medida"), ("rev", "revisão pela gestão a aproximar-se"))
    return [(t % len(g[k])) if "%d" in t else t for k, t in nomes if g.get(k)]


def gerar_alertas(c, forcar=False):
    """Cria as notificações do dia. Devolve quantas criou."""
    g = digest(c)
    n, corpo = texto(g)
    cfg = D.config(c)
    criadas, ja = 0, set()
    if n or forcar:
        titulo = "Gestão Estratégica: " + ("; ".join(_resumo_curto(g)) if n else "sem avisos")
        for p in destinatarios(c):
            _notificar(c, None, titulo, p["pessoaId"], p["nome"], None, corpo or "Sem avisos.", "(Gestão Estratégica)", "ge_alerta")
            ja.add(p["pessoaId"])
            criadas += 1
    if cfg["avisarResponsaveis"] and (cfg["avisarDados"] or cfg["avisarResultados"]):
        pessoas = {x["pessoaId"] for k in ("dados", "res") for x in g[k] if x["pessoaId"]}
        for pid in sorted(pessoas - ja):
            nn, txt_ = texto(g, pid)
            if nn:
                nome = next((r["nome"] for r in c.execute("SELECT nome FROM pessoas WHERE id=? AND ativo=1", (pid,))), None)
                if nome:
                    parte = [t % len([x for x in g[k] if x["pessoaId"] == pid]) for k, t in (("dados", "%d dado(s) de base por preencher"), ("res", "%d resultado(s) de indicador por lançar")) if any(x["pessoaId"] == pid for x in g[k])]
                    _notificar(c, None, "Gestão Estratégica: " + "; ".join(parte), pid, nome, None, txt_, "(Gestão Estratégica)", "ge_alerta")
                    criadas += 1
    return criadas


def _ciclo_alertas():
    while True:
        try:
            agora_ = datetime.datetime.now()
            c = ligar()
            try:
                hoje = datetime.date.today()
                cfg = D.config(c)
                if (agora_.hour >= 7 and cfg["alertasAtivos"] and meta_get(c, "ge_alerta_dia") != hoje.isoformat() and (hoje.weekday() == 0 or hoje.day == cfg["diaDados"])):
                    with c:
                        gerar_alertas(c)
                        _meta(c, "ge_alerta_dia", hoje.isoformat())
            finally:
                c.close()
        except Exception as x:
            LOG.error("Avisos da Gestão Estratégica: %s", x)
        time.sleep(1800)


def iniciar_ciclo():
    threading.Thread(target=_ciclo_alertas, daemon=True).start()


# ---------------------------------------------------------------- PDF da Revisão pela Gestão
def _anual(i, ano):
    return i["serie"][str(ano)]["a"]


def revisao_pdf(c, u, ano):
    """A Revisão pela Gestão do ano em PDF: contexto, riscos, objetivos, indicadores, NC, pontos escritos à mão, conclusões e aprovação."""
    t = D.tudo(c, u, ano)
    inds = [i for i in t["indicadores"] if i["ativo"]]
    itens = t["itens"]
    rev = t["revisao"]
    pdf = Pdf("SGQ · Gestão Estratégica · revisão pela gestão %d" % ano)
    pdf.cabecalho("Revisão pela Gestão – %d" % ano, "Gerado em %s a partir dos dados do programa" % fmt_data(datetime.date.today().isoformat()))
    cnt = lambda q: sum(1 for x in itens if x["q"] == q)
    pdf.titulo_secao("1. Contexto (SWOT)")
    pdf.paragrafo("%d pontos fortes, %d pontos fracos, %d oportunidades e %d ameaças identificados." % (cnt("F"), cnt("W"), cnt("O"), cnt("T")), 10)
    riscos = sorted([x for x in itens if x["q"] in ("W", "T") and x["nivel"] >= 15], key=lambda x: -x["nivel"])
    ops = [x for x in itens if x["q"] == "O" and x["nivel"] >= 15]
    pdf.titulo_secao("2. Riscos e oportunidades prioritários (nível 15 ou mais)")
    pdf.paragrafo("Riscos não aceites", 10, True)
    pdf.tabela([("Risco", 4), ("Nível", 0.8), ("Responsável", 1.6), ("Medida", 3)], [[x["texto"], "%d (%s)" % (x["nivel"], x["classe"]), x["pessoa"] or x["resp"], x["medida"] or "sem medida definida"] for x in riscos], 8.5, "Nenhum.")
    pdf.paragrafo("Oportunidades significativas ou estratégicas", 10, True)
    pdf.tabela([("Oportunidade", 4.8), ("Nível", 1.2), ("Responsável", 1.6)], [[x["texto"], "%d (%s)" % (x["nivel"], x["classe"]), x["pessoa"] or x["resp"]] for x in ops], 8.5, "Nenhuma.")
    pdf.titulo_secao("3. Objetivos gerais da qualidade")
    est = {"c": "Cumpre", "n": "Não cumpre", "s": "Sem dados", "d": "A definir"}
    por_id = {i["id"]: i for i in inds}
    pdf.tabela([("Objetivo", 4), ("Resultado", 1.4), ("Estado", 1.2)], [[o["texto"], "%s %s" % (_n(_anual(por_id[o["indId"]], ano)), por_id[o["indId"]]["unidade"]), est[por_id[o["indId"]]["serie"][str(ano)]["e"]]]
                                                                       for o in t["objetivos"] if o["indId"] in por_id], 8.5)
    k = t["kpis"]
    py = ano - 1
    ef_ant = K.eficacia([i["serie"][str(py)]["e"] for i in inds]) if py in t["anos"] else None
    pdf.titulo_secao("4. Desempenho dos indicadores")
    pdf.paragrafo("Eficácia do SGQ: %s%% (%d: %s%%). %d cumprem e %d não cumprem a meta." % ("—" if k["eficacia"] is None else k["eficacia"], py, "—" if ef_ant is None else ef_ant, k["cumprem"], k["naoCumprem"]), 10)
    pdf.tabela([("Nº", 0.5), ("Indicador", 4), ("Meta", 1.2), ("%d" % ano, 1), ("%d" % py, 1)],
               [[i["num"], i["nome"], "%s %s %s" % (i["sentido"], _n(i["meta"]), i["unidade"]), _n(_anual(i, ano)), _n(_anual(i, py)) if py in t["anos"] else "—"] for i in inds if i["serie"][str(ano)]["e"] == "n"],
               8.5, "Todos os indicadores com dados cumprem a meta.")
    pdf.titulo_secao("5. Não conformidades, ações e registos")
    if t["nc"] is None:
        pdf.paragrafo("Sem acesso ao módulo Não conformidades e ações.", 10, cinza=0.4)
    else:
        a = next((x for x in t["nc"]["anos"] if x["ano"] == ano), None)
        pdf.paragrafo(("%d não conformidades emitidas em %d: %d fechadas no prazo, %d fora do prazo e %d abertas (%d em atraso)." % (a["emitidas"], ano, a["noPrazo"], a["foraPrazo"], a["abertas"], a["atrasadas"])) if a
                      else "Sem não conformidades emitidas em %d." % ano, 10)
    pdf.titulo_secao("6. Restantes entradas da revisão (ISO 9001, 9.3.2)")
    for k_, tit in REV_CAMPOS:
        pdf.paragrafo(tit + ("" if rev.get(k_, "").strip() else "  (por preencher)"), 10, True)
        pdf.paragrafo(rev.get(k_, "").strip() or "—", 9.5, recuo=8)
    pdf.titulo_secao("7. Conclusões e decisões da Administração")
    pdf.paragrafo(rev.get("concl", "").strip() or "—", 10)
    pdf.titulo_secao("8. Participantes e aprovação")
    for k_, tit in REV_FINAIS[1:]:
        v = rev.get(k_, "")
        pdf.par(tit + ":", fmt_data(v) if k_ in ("dte", "dta") else v)
    return pdf.bytes()


# ---------------------------------------------------------------- PDF do Painel
def _barras_processo(pdf, linhas):
    """Uma barra por processo: escuro = cumprem, médio = não cumprem, claro = sem dados / a definir (a escala é o nº de indicadores do processo)."""
    from sgq.nucleo.pdf import A4, MARGEM
    larg, x0 = 220.0, MARGEM + 150
    for nome, c, n, o in linhas:
        pdf.garantir(18)
        tot = max(c + n + o, 1)
        y = pdf.y - 12
        pdf.texto(MARGEM, y, nome[:28], 9)
        x = x0
        for q, cinza in ((c, 0.25), (n, 0.55), (o, 0.85)):
            if q:
                pdf.retangulo(x, y - 2, larg * q / tot, 10, cinza)
                x += larg * q / tot
        pdf.texto(x0 + larg + 8, y, "%d cumprem · %d não cumprem · %d sem dados/a definir" % (c, n, o), 8.5)
        pdf.y -= 17
    pdf.espaco(2)


def painel_pdf(c, u, ano):
    """O Painel do ano em PDF (para as reuniões de revisão pela gestão): eficácia, processos, objetivos, indicadores fora da meta, eficácia por ano, NC e riscos."""
    t = D.tudo(c, u, ano)
    ano = t["ano"]
    inds = [i for i in t["indicadores"] if i["ativo"]]
    k = t["kpis"]
    est = {"c": "Cumpre", "n": "Não cumpre", "s": "Sem dados", "d": "A definir"}
    pdf = Pdf("SGQ · Gestão Estratégica · painel %d" % ano)
    pdf.cabecalho("Painel da Gestão Estratégica – %d" % ano, "Gerado em %s a partir dos dados do programa" % fmt_data(datetime.date.today().isoformat()))
    py = ano - 1
    ef_ant = K.eficacia([i["serie"][str(py)]["e"] for i in inds]) if py in t["anos"] else None
    pdf.titulo_secao("1. Eficácia do SGQ")
    pdf.paragrafo("Eficácia: %s%% (%d: %s%%). Eficácia = indicadores que cumprem ÷ (cumprem + não cumprem); os que estão sem meta definida ficam de fora." % (
        "—" if k["eficacia"] is None else k["eficacia"], py, "—" if ef_ant is None else ef_ant), 10)
    pdf.tabela([("Cumprem", 1), ("Não cumprem", 1), ("Sem dados", 1), ("A definir", 1)], [[k["cumprem"], k["naoCumprem"], k["semDados"], k["aDefinir"]]], 9)
    pdf.titulo_secao("2. Indicadores por processo")
    linhas = []
    for p_ in t["processos"]:
        L = [i for i in inds if i["processoId"] == p_["id"]]
        if p_["ativo"] and L:
            es = [i["serie"][str(ano)]["e"] for i in L]
            linhas.append((p_["nome"], es.count("c"), es.count("n"), es.count("s") + es.count("d")))
    _barras_processo(pdf, linhas) if linhas else pdf.paragrafo("Sem processos.", 9.5, cinza=0.35)
    pdf.titulo_secao("3. Objetivos gerais da qualidade")
    por_id = {i["id"]: i for i in inds}
    pdf.tabela([("Objetivo", 4), ("Resultado", 1.4), ("Estado", 1.2)],
               [[o["texto"], "%s %s" % (_n(_anual(por_id[o["indId"]], ano)), por_id[o["indId"]]["unidade"]), est[por_id[o["indId"]]["serie"][str(ano)]["e"]]] for o in t["objetivos"] if o["indId"] in por_id], 8.5, "Sem objetivos definidos.")
    pdf.titulo_secao("4. Indicadores que não cumprem a meta")
    pdf.tabela([("Nº", 0.5), ("Indicador", 3.6), ("Responsável", 1.6), ("Meta", 1.3), ("Resultado", 1)],
               [[i["num"], i["nome"], i["resp"], "%s %s %s" % (i["sentido"], _n(i["meta"]), i["unidade"]), _n(_anual(i, ano))] for i in inds if i["serie"][str(ano)]["e"] == "n"], 8.5, "Nenhum indicador fora da meta.")
    sem = [i for i in inds if i["serie"][str(ano)]["e"] == "s"]
    if sem:
        pdf.paragrafo("Sem resultados em %d: %s." % (ano, "; ".join("%d %s" % (i["num"], i["nome"]) for i in sem[:30]) + (" …" if len(sem) > 30 else "")), 9, cinza=0.3)
    pdf.titulo_secao("5. Tendência dos indicadores")
    sm = k["semaforo"]
    pdf.paragrafo("Compara os 3 resultados mais recentes de %d com os 3 anteriores. Verde: cumprem e não pioram (%d). Amarelo: a vigiar (cumprem mas pioram) ou a recuperar (não cumprem mas melhoram) (%d). "
                  "Vermelho: não cumprem e não melhoram (%d)." % (ano, sm["v"], sm["a"], sm["r"]), 9.5)
    nome_sm, nome_t = {"a": "Amarelo", "r": "Vermelho"}, {"melhora": "A melhorar", "piora": "A piorar", "igual": "Estável"}
    atenc = sorted((i for i in inds if i["serie"][str(ano)]["sm"] in ("a", "r")), key=lambda i: (i["serie"][str(ano)]["sm"] != "r", i["num"]))
    pdf.tabela([("Nº", 0.5), ("Indicador", 3.4), ("Meta", 1.3), ("Resultado", 1), ("Tendência", 1.2), ("Semáforo", 1)],
               [[i["num"], i["nome"], "%s %s %s" % (i["sentido"], _n(i["meta"]), i["unidade"]), _n(_anual(i, ano)), nome_t.get(i["serie"][str(ano)]["t"], "—"), nome_sm[i["serie"][str(ano)]["sm"]]] for i in atenc],
               8.5, "Nenhum indicador a exigir atenção.")
    pdf.titulo_secao("6. Eficácia do SGQ por ano")
    anos_ = []
    for a in t["anos"]:
        es = [i["serie"][str(a)]["e"] for i in inds]
        if es.count("c") + es.count("n"):
            anos_.append([a, es.count("c"), es.count("n"), "%s%%" % K.eficacia(es)])
    pdf.tabela([("Ano", 1), ("Cumprem", 1), ("Não cumprem", 1), ("Eficácia", 1)], anos_, 9, "Ainda sem resultados.")
    pdf.titulo_secao("7. Não conformidades por ano")
    if t["nc"] is None:
        pdf.paragrafo("Sem acesso ao módulo Não conformidades e ações.", 10, cinza=0.4)
    else:
        pdf.tabela([("Ano", 0.8), ("Emitidas", 1), ("Fechadas no prazo", 1.4), ("Fechadas fora do prazo", 1.6), ("Abertas", 1), ("Em atraso", 1)],
                   [[a["ano"], a["emitidas"], a["noPrazo"], a["foraPrazo"], a["abertas"], a["atrasadas"]] for a in t["nc"]["anos"]], 9, "Sem registos.")
    pdf.titulo_secao("8. Riscos e oportunidades")
    itens = t["itens"]
    risc = [x for x in itens if x["q"] in ("W", "T")]
    pdf.paragrafo("%d riscos (pontos fracos e ameaças): %d não aceites ou prioritários, %d deles sem medida definida. %d oportunidades." % (
        len(risc), sum(1 for x in risc if x["nivel"] >= 15), sum(1 for x in risc if x["nivel"] >= 15 and not x["medida"]), sum(1 for x in itens if x["q"] == "O")), 10)
    return pdf.bytes()


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import _permissoes
from sgq.comum.avisos.notificacoes import _notificar
from sgq.nucleo.bd_acesso import _meta, ligar
from sgq.nucleo.log import LOG
