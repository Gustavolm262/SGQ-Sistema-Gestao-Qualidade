"""Gestão Estratégica › Relatórios: dados dos 3 pipelines (indicadores, objetivos, riscos e oportunidades) para o desenhador de relatórios
e os 3 modelos iniciais (criados uma vez, para o módulo nunca ficar sem eles). Mesmo mecanismo da Soldadura, do RMM e da gestão documental."""

from sgq.rmm.relatorio import _base, _it
from sgq.estrategica import dados as D
from sgq.estrategica import calculo as K
from sgq.estrategica.base import anos, ano_padrao, QUADRANTES, FREQ
from sgq.nucleo.bd_acesso import _meta

MESES = ("Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez")
ESTADO = {"c": "Cumpre", "n": "Não cumpre", "s": "Sem dados", "d": "A definir"}
SENT = {"<": "<", "<=": "≤", ">": ">", ">=": "≥"}
SEMAFORO = {"v": "Verde", "a": "Amarelo", "r": "Vermelho"}

_IND_CAMPOS = [("ano", "Ano", "n"), ("ano_ref", "Ano de referência do Painel (Sim/Não)", "t"), ("num", "Nº do indicador", "n"), ("nome", "Indicador", "t"), ("processo", "Processo", "t"),
               ("resp", "Responsável", "t"), ("monit", "Monitorização", "t"), ("sentido", "Sentido da meta", "t"), ("meta", "Meta", "n"), ("unidade", "Unidade", "t"),
               ("meta_txt", "Meta (com sentido e unidade)", "t"), ("calculo", "Como se obtém (calculado / à mão)", "t"), ("formula", "Fórmula", "t")] + \
              [("m%02d" % (k + 1), "Resultado de " + MESES[k], "n") for k in range(12)] + \
              [("media", "Resultado anual (média)", "n"), ("desvio", "Desvio face à meta", "n"), ("ultimo", "Último resultado lançado", "n"), ("ultimo_mes", "Mês do último resultado", "t"),
               ("estado", "Estado", "t"), ("estado_ref", "Estado (só no ano de referência)", "t"), ("tendencia", "Tendência dos últimos meses", "t"),
               ("semaforo", "Semáforo (cumpre e tendência)", "t"), ("n_meses", "Meses com resultado", "n"), ("nota", "Nota", "t")]

PIPES = {
    "ge_ind": ("Indicadores e resultados", "ge", _IND_CAMPOS),
    "ge_obj": ("Objetivos da qualidade", "ge", [
        ("ano_ref", "Ano de referência do Painel (Sim/Não)", "t"), ("ano", "Ano", "n"), ("obj_n", "Nº do objetivo", "n"), ("objetivo", "Objetivo", "t"), ("num", "Nº do indicador", "n"),
        ("indicador", "Indicador", "t"), ("processo", "Processo", "t"), ("resp", "Responsável", "t"), ("meta_txt", "Meta (com sentido e unidade)", "t"), ("media", "Resultado anual (média)", "n"),
        ("estado", "Estado", "t"), ("estado_ref", "Estado (só no ano de referência)", "t")]),
    "ge_ris": ("Riscos e oportunidades (contexto)", "ge", [
        ("ref", "Referência", "t"), ("tipo", "Tipo", "t"), ("texto", "Descrição", "t"), ("prob", "Probabilidade (1-5)", "n"), ("sev", "Severidade (1-5)", "n"), ("nivel", "Nível (prob. × sev.)", "n"),
        ("classe", "Classificação", "t"), ("resp", "Responsável", "t"), ("medida", "Medida / ação", "t"),
        ("indicador", "Indicador ligado", "t"), ("processo", "Processo", "t")]),
}
MODULO_PIPES = tuple(PIPES)


def _ano_ref(inds, la):
    ano = ano_padrao()
    if ano - 1 in la and not any(v is not None for i in inds for v in i["serie"][str(ano)]["v"]):
        ano -= 1  # igual ao Painel: o ano que abre por omissão ainda está vazio
    return ano


def _meta_txt(i):
    if i["meta"] is None or not i["sentido"]:
        return "A definir"
    m = ("%g" % round(i["meta"], 4)).replace(".", ",")
    return ("%s %s %s" % (SENT.get(i["sentido"], i["sentido"]), m, i["unidade"])).strip()


def _linhas_ind(c):
    la = anos()
    inds, _ = D.indicadores(c, la)
    ref = _ano_ref(inds, la)
    out = []
    for i in inds:
        if not i["ativo"]:
            continue
        for a in la:
            s = i["serie"][str(a)]
            if a != ref and not any(v is not None for v in s["v"]):
                continue  # só os anos com resultados (e o ano de referência, mesmo vazio)
            v = s["v"]
            feitos = [k for k in range(12) if v[k] is not None]
            r = {"id": "%s-%s" % (i["id"], a), "ind_id": i["id"], "ano": a, "ano_ref": "Sim" if a == ref else "Não", "num": i["num"], "nome": i["nome"], "processo": i["processo"] or "Sem processo",
                 "resp": i["resp"], "monit": FREQ.get(i["monit"], i["monit"]), "sentido": SENT.get(i["sentido"], i["sentido"]), "meta": i["meta"] if i["meta"] is not None else "",
                 "unidade": i["unidade"], "meta_txt": _meta_txt(i), "calculo": "Calculado dos dados de base" if i["calculado"] else "Preenchido à mão", "formula": i["formulaTxt"] if i["calculado"] else "",
                 "media": round(s["a"], 4) if s["a"] is not None else "", "estado": ESTADO[s["e"]], "estado_ref": ESTADO[s["e"]] if a == ref else "",
                 "ultimo": round(v[feitos[-1]], 4) if feitos else "", "ultimo_mes": MESES[feitos[-1]] if feitos else "", "n_meses": len(feitos), "nota": i["nota"],
                 "tendencia": {"melhora": "A melhorar", "piora": "A piorar", "igual": "Estável"}.get(s["t"], "—"), "semaforo": SEMAFORO.get(s["sm"], "—")}
            r["desvio"] = round(s["a"] - i["meta"], 4) if (s["a"] is not None and i["meta"] is not None) else ""
            for k in range(12):
                r["m%02d" % (k + 1)] = round(v[k], 4) if v[k] is not None else ""
            out.append(r)
    return out


def dados(c, u, pipe):
    if pipe == "ge_ind":
        return _linhas_ind(c)
    if pipe == "ge_obj":
        por = {(r["ind_id"], r["ano"]): r for r in _linhas_ind(c)}
        out = []
        for n, o in enumerate(c.execute("SELECT * FROM ge_objetivos ORDER BY ordem, id"), 1):
            for (iid, a), r in por.items():
                if iid == o["ind_id"]:
                    out.append({"id": "%s-%s" % (o["id"], a), "ano_ref": r["ano_ref"], "ano": a, "obj_n": n, "objetivo": o["texto"], "num": r["num"], "indicador": r["nome"], "processo": r["processo"],
                                "resp": r["resp"], "meta_txt": r["meta_txt"], "media": r["media"], "estado": r["estado"], "estado_ref": r["estado_ref"]})
        return out
    out = []
    for x in D.itens(c):
        out.append({"id": x["id"], "ref": x["ref"], "tipo": x["tipo"], "texto": x["texto"], "prob": x["p"], "sev": x["s"], "nivel": x["nivel"], "classe": x["classe"] if x["q"] != "F" else "—",
                    "resp": x["pessoa"] or x["resp"], "medida": x["medida"],
                    "indicador": ("%s – %s" % (x["indNum"], x["indNome"])) if x["indId"] else "", "processo": x["processo"]})
    return out


# ---------------------------------------------------------------- modelos iniciais
AZUL, AZUL_CLARO, CINZA = "#12394f", "#d6e6ee", "#f1f5f7"


def _cabecalho(d, titulo, subtitulo, largura):
    """Faixa de título a cor (azul-escuro) com o título a branco, o subtítulo e, à direita, a data de emissão e o utilizador."""
    d["h"]["tit"] = 70
    d["bp"]["tit"]["fundo"] = AZUL
    d["bp"]["cab"]["fundo"] = AZUL_CLARO
    d["bp"]["gh"]["fundo"] = CINZA
    d["bp"]["gf"]["linha"] = False
    d["bp"]["res"]["fundo"] = CINZA
    it = d["it"]
    n = len(it) + 1
    it.append(_it(n, "tit", "text", 14, 10, int(largura * 0.62), 30, text=titulo, fs=20, bd=True, cor="#ffffff")); n += 1
    it.append(_it(n, "tit", "text", 14, 40, int(largura * 0.62), 20, text=subtitulo, fs=11, cor="#cfe0ea")); n += 1
    it.append(_it(n, "tit", "sys", int(largura * 0.66), 12, int(largura * 0.34) - 14, 20, s="data", al="right", fs=11, cor="#ffffff")); n += 1
    it.append(_it(n, "tit", "sys", int(largura * 0.66), 40, int(largura * 0.34) - 14, 20, s="usr", al="right", fs=10, cor="#cfe0ea"))


def _colunas(d, colunas, largura, grupo=None, total=None):
    it = d["it"]
    n, x = len(it) + 1, 0
    if grupo:
        it.append(_it(n, "gh", "field", 6, 5, int(largura * 0.8), 22, k=grupo, fs=13, bd=True, cor=AZUL)); n += 1
        it.append(_it(n, "gf", "text", 6, 5, 170, 20, text="Total neste grupo:", fs=10)); n += 1
        it.append(_it(n, "gf", "field", 176, 5, 80, 20, k=grupo, fn="cnt", bd=True, fs=10)); n += 1
    for k, lab, f, fm, al in colunas:
        w = round(largura * f)
        it.append(_it(n, "cab", "text", x, 3, w - 4, 20, text=lab, bd=True, al=al, cor=AZUL)); n += 1
        extra = {"bd": True} if k in ("estado", "classe") else {}
        it.append(_it(n, "det", "field", x, 2, w - 4, 20, k=k, fmt=fm, al=al, **extra)); n += 1
        x += w
    if total:
        it.append(_it(n, "res", "text", 6, 14, 240, 20, text=total, fs=11, bd=True)); n += 1
        it.append(_it(n, "res", "field", 246, 14, 80, 20, k=colunas[0][0], fn="cnt", fs=11, bd=True))


def _modelo_por_processo():
    d = _base(grp="processo", ord="num", ff="ano_ref", fv="Sim")
    cols = [("num", "Nº", 0.05, "", "left"), ("nome", "Indicador", 0.31, "", "left"), ("resp", "Responsável", 0.15, "", "left"), ("monit", "Monit.", 0.08, "", "left"),
            ("meta_txt", "Meta", 0.12, "", "left"), ("media", "Resultado", 0.10, "n2", "right"), ("estado", "Estado", 0.12, "", "left")]
    _cabecalho(d, "Indicadores da qualidade por processo", "Gestão Estratégica · resultado anual face à meta (ano de referência do Painel)", 1047)
    _colunas(d, cols, 1047, "processo", "Total de indicadores:")
    return "Indicadores da qualidade por processo", "ge_ind", "a4", 297, 210, d


def _modelo_fora_meta():
    d = _base(grp="processo", ord="num", ff="estado_ref", fv="Não cumpre")
    cols = [("num", "Nº", 0.05, "", "left"), ("nome", "Indicador", 0.33, "", "left"), ("resp", "Responsável", 0.16, "", "left"), ("meta_txt", "Meta", 0.13, "", "left"),
            ("media", "Resultado", 0.11, "n2", "right"), ("desvio", "Desvio", 0.11, "n2", "right"), ("ultimo_mes", "Último mês", 0.11, "", "left")]
    _cabecalho(d, "Indicadores fora da meta", "Gestão Estratégica · para a revisão pela gestão (ano de referência do Painel)", 1047)
    _colunas(d, cols, 1047, "processo", "Total fora da meta:")
    return "Indicadores fora da meta", "ge_ind", "a4", 297, 210, d


def _modelo_riscos():
    d = _base(grp="tipo", ord="ref")
    cols = [("ref", "Ref.", 0.06, "", "left"), ("texto", "Descrição", 0.33, "", "left"), ("prob", "Prob.", 0.06, "n0", "right"), ("sev", "Sev.", 0.06, "n0", "right"),
            ("nivel", "Nível", 0.07, "n0", "right"), ("classe", "Classificação", 0.21, "", "left"), ("resp", "Responsável", 0.2, "", "left")]
    _cabecalho(d, "Riscos e oportunidades", "Gestão Estratégica · contexto da organização e registo de riscos e oportunidades", 718)
    _colunas(d, cols, 718, "tipo", "Total de registos:")
    return "Riscos e oportunidades", "ge_ris", "a4", 210, 297, d


def _modelo_evolucao():
    d = _base(grp="processo", ord="num", ff="ano_ref", fv="Sim")
    meses = [("m%02d" % (k + 1), MESES[k], 0.05, "n2", "right") for k in range(12)]
    cols = [("num", "Nº", 0.04, "", "left"), ("nome", "Indicador", 0.2, "", "left"), ("meta_txt", "Meta", 0.09, "", "left")] + meses + [("media", "Média", 0.07, "n2", "right")]
    _cabecalho(d, "Evolução mensal dos indicadores", "Gestão Estratégica · resultado de cada mês no ano de referência do Painel", 1047)
    _colunas(d, cols, 1047, "processo", "Total de indicadores:")
    for x in d["it"]:
        if x["b"] in ("cab", "det") and x["k" if x["t"] == "field" else "text"] in [m[0] if x["t"] == "field" else m[1] for m in meses]:
            x["fs"] = 10
    return "Evolução mensal dos indicadores", "ge_ind", "a4", 297, 210, d


SEMENTES = (("ge_rel_sementes", (_modelo_por_processo, _modelo_fora_meta, _modelo_riscos)), ("ge_rel_sementes_2", (_modelo_evolucao,)))


def sementes(c):
    """Cria uma vez (por base de dados) os 3 modelos iniciais. Quem os apagar ou alterar não os volta a ver recriados."""
    from sgq.comum.saidas.relatorios import rel_gravar
    for marca, modelos in SEMENTES:  # cada lote de modelos novos tem a sua marca: as bases que já tinham os primeiros recebem só os novos
        if D.meta_get(c, marca):
            continue
        for fn in modelos:
            nome, pipe, tipo, larg, alt, df = fn()
            if c.execute("SELECT 1 FROM eq_relatorios WHERE lower(nome)=lower(?)", (nome,)).fetchone():
                nome += " (Gestão Estratégica)"  # o nome dos relatórios é único em todo o sistema
            if not c.execute("SELECT 1 FROM eq_relatorios WHERE lower(nome)=lower(?)", (nome,)).fetchone():
                rel_gravar(c, {"username": "sistema"}, None, {"nome": nome, "pipe": pipe, "tipo": tipo, "larg": larg, "alt": alt, "def": df}, "ge")
        with c:
            _meta(c, marca, "1")
