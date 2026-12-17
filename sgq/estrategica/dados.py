"""Gestão Estratégica › dados: leitura de tudo o que o ecrã precisa, configuração dos avisos e dados iniciais.
A escrita (resultados, dados de base, riscos, revisão e cadastros) está em registos.py."""

import datetime
import json
import os

from sgq.comum.acesso.permissoes import nivel_modulo
from sgq.estrategica import calculo as K
from sgq.estrategica.base import (DIA_DADOS_PADRAO, FREQ, PASTA, QUADRANTES, REV_CAMPOS, REV_DIAS_PADRAO, REV_FINAIS, achar_pessoa, ano_padrao, anos, aud, meta_get, pessoas_ativas)
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora


# ---------------------------------------------------------------- leitura
def _json(s):
    try:
        return json.loads(s) if s else None
    except ValueError:
        return None


def _aux(c):
    """{ano: {chave: {mes: valor}}} de todos os dados de base."""
    aux = {}
    for r in c.execute("SELECT chave, ano, mes, valor FROM ge_dados"):
        aux.setdefault(r["ano"], {}).setdefault(r["chave"], {})[r["mes"]] = r["valor"]
    return aux


def _manual(c):
    return {(r["ind_id"], r["ano"], r["mes"]): r["valor"] for r in c.execute("SELECT ind_id, ano, mes, valor FROM ge_resultados")}


def vn_config(c):
    """Volume de negócios do ano anterior indicado à mão em Dados de base: {ano: valor}."""
    out = {}
    for r in c.execute("SELECT chave, valor FROM meta WHERE chave LIKE 'ge_vnref_%'"):
        try:
            out[int(r["chave"][len("ge_vnref_"):])] = float(r["valor"])
        except ValueError:
            pass
    return out


def formula_texto(ind, nomes):
    """Frase que explica como o indicador se calcula (para a ficha)."""
    f = ind.get("formula")
    if not f:
        return ""
    n = lambda k: nomes.get(k, k)
    t = f[0]
    mult = " × %s" % ("100 (%)" if f[3] == 100 else f[3]) if t == "r" and f[3] != 1 else ""
    return {"r": lambda: "«%s» ÷ «%s»%s" % (n(f[1]), n(f[2]), mult),
            "m": lambda: "(valor orçado − custo de execução) ÷ valor orçado × 100",
            "a": lambda: "média de «%s» no período" % n(f[1]), "s": lambda: "soma de «%s» no período" % n(f[1]),
            "v": lambda: "volume de negócios do ano ÷ do ano anterior − 1 (em %), com a média mensal acumulada até ao mês",
            "c": lambda: "«%s» ÷ média mensal do volume de negócios do ano anterior" % n("cart"),
            "h": lambda: "«%s» ÷ «%s» (no ano)" % (n("hf_int"), n("colab"))}.get(t, lambda: "")()


def _calculo(f):
    """A fórmula em forma de formulário: {tipo, a, b, mult} (tipo vazio = preenchido à mão)."""
    if not f:
        return {"tipo": "", "a": "", "b": "", "mult": ""}
    t = f[0]
    return {"tipo": t, "a": f[1] if t in ("r", "a", "s") else "", "b": f[2] if t == "r" else "", "mult": f[3] if t == "r" else ""}


def indicadores(c, lista_anos):
    """Todos os indicadores com a série (resultado de cada mês, média anual e estado) de cada ano."""
    aux, manual = _aux(c), _manual(c)
    tipos, nomes = {}, {}
    for r in c.execute("SELECT chave, descricao, tipo FROM ge_dados_def"):
        tipos[r["chave"]], nomes[r["chave"]] = r["tipo"], r["descricao"]
    refs = {a: K.referencia_vn(aux, a, vn_config(c)) for a in lista_anos}
    out = []
    pessoas = {r["id"]: r["nome"] for r in c.execute("SELECT id, nome FROM pessoas")}
    anexos = {r["ind_id"]: r["n"] for r in c.execute("SELECT ind_id, COUNT(*) AS n FROM ge_anexos GROUP BY ind_id")}
    for r in c.execute("SELECT i.*, p.nome AS pnome FROM ge_indicadores i LEFT JOIN ge_processos p ON p.id=i.processo_id ORDER BY i.ordem, i.num"):
        ind = {"id": r["id"], "num": r["num"], "processoId": r["processo_id"], "processo": r["pnome"] or "", "nome": r["nome"], "sentido": r["sentido"] or "",
               "unidade": r["unidade"] or "", "meta": r["meta"], "monit": r["monit"], "formula": _json(r["formula"]), "nota": r["nota"] or "", "ordem": r["ordem"], "ativo": bool(r["ativo"]),
               "pessoaId": r["pessoa_id"], "resp": pessoas.get(r["pessoa_id"], ""), "calculo": _calculo(_json(r["formula"])), "nAnexos": anexos.get(r["id"], 0)}
        s = K.serie_indicador(ind, lista_anos, aux, tipos, manual, refs)
        ind["calculado"] = bool(ind["formula"])
        ind["formulaTxt"] = formula_texto(ind, nomes)
        ind["serie"] = {str(a): s[a] for a in lista_anos}
        ind["tend"] = K.tendencia(ind, s, lista_anos)
        del ind["formula"]
        out.append(ind)
    return out, refs


def dados_base(c, ano, u):
    """Os dados de base do ano, com quem os preenche e se o utilizador pode editar cada linha."""
    por_pessoa = {r["id"]: r["nome"] for r in c.execute("SELECT id, nome FROM pessoas")}
    vals = {}
    for r in c.execute("SELECT chave, mes, valor FROM ge_dados WHERE ano=?", (ano,)):
        vals.setdefault(r["chave"], {})[r["mes"]] = r["valor"]
    todos = pode_todos(u)
    out = []
    for r in c.execute("SELECT * FROM ge_dados_def ORDER BY ordem, chave"):
        v = [vals.get(r["chave"], {}).get(k) for k in range(12)]
        pid = r["pessoa_id"]
        out.append({"chave": r["chave"], "descricao": r["descricao"], "unidade": r["unidade"] or "", "tipo": r["tipo"], "freq": r["freq"], "pessoaId": pid,
                    "pessoa": por_pessoa.get(pid, ""), "resp": por_pessoa.get(pid) or r["resp_texto"] or "", "respTexto": r["resp_texto"] or "", "ordem": r["ordem"],
                    "ativo": bool(r["ativo"]), "v": v, "n": sum(1 for x in v if x is not None), "esperados": meses_esperados(r["freq"]),
                    "meu": bool(pid and u.get("pessoaId") == pid), "editavel": todos or bool(pid and u.get("pessoaId") == pid), "media": K.media(v)})
    return out


def meses_esperados(freq):
    """Meses (0 = janeiro) em que o dado tem de ter valor, conforme a periodicidade."""
    return [k for k in range(12) if K.intervalo(freq, k) is not None]


def pode_todos(u):
    """Pode preencher os dados de qualquer responsável? (administrador, quem administra a Gestão Estratégica ou tem a opção «geDadosTodos»)."""
    return u["papel"] == "admin" or nivel_modulo(u, "geadm") == "editar" or bool((u.get("permissoes") or {}).get("geDadosTodos"))


def fechos(c):
    """Anos fechados: {ano: {por, em, nota}}."""
    return {r["ano"]: {"por": r["por"], "em": r["em"], "nota": r["nota"] or ""} for r in c.execute("SELECT * FROM ge_fecho ORDER BY ano")}


def itens(c):
    por_pessoa = {r["id"]: r["nome"] for r in c.execute("SELECT id, nome FROM pessoas")}
    por_ind = {r["id"]: (r["num"], r["nome"]) for r in c.execute("SELECT id, num, nome FROM ge_indicadores")}
    por_proc = {r["id"]: r["nome"] for r in c.execute("SELECT id, nome FROM ge_processos")}
    out = []
    for r in c.execute("SELECT * FROM ge_itens ORDER BY id"):
        v = K.nivel(r["prob"], r["sev"])
        o = r["quadrante"] == "O"
        out.append({"id": r["id"], "ref": r["ref"], "q": r["quadrante"], "tipo": QUADRANTES.get(r["quadrante"], r["quadrante"]), "texto": r["descricao"], "p": r["prob"], "s": r["sev"],
                    "nivel": v, "classe": "" if r["quadrante"] == "F" else (K.classe_nivel(o, v) if v else "Por avaliar"), "resp": r["resp_texto"] or "", "pessoaId": r["pessoa_id"],
                    "pessoa": por_pessoa.get(r["pessoa_id"], ""), "medida": r["medida"] or "",
                    "indId": r["ind_id"], "indNum": por_ind.get(r["ind_id"], (None, ""))[0], "indNome": por_ind.get(r["ind_id"], (None, ""))[1],
                    "processoId": r["processo_id"], "processo": por_proc.get(r["processo_id"], "")})
    return out


def revisao(c, ano):
    return {r["chave"]: r["texto"] or "" for r in c.execute("SELECT chave, texto FROM ge_revisao WHERE ano=?", (ano,))}


def bloco_nc(c, u):
    """Números das não conformidades (módulo NC) para o Painel e a Revisão pela Gestão; None se a pessoa não tem acesso às NC."""
    if nivel_modulo(u, "nc") == "nada":
        return None
    from sgq.nc import registos as R
    L = [n for n in R.listar(c, u) if not n["arquivada"] and n["categoria"] == "nc"]
    por = {}
    for n in L:
        a = ("20" + n["ref"][:2]) if n["ref"][:2].isdigit() and n["ref"][2:3] == "_" else (n["dataAbertura"] or "")[:4]
        if not a.isdigit():
            continue
        o = por.setdefault(int(a), {"ano": int(a), "emitidas": 0, "noPrazo": 0, "foraPrazo": 0, "abertas": 0, "atrasadas": 0})
        o["emitidas"] += 1
        e = n["c"]["e"]
        if e == "Fechada":
            o["noPrazo"] += 1
        elif e == "Fechada fora do prazo":
            o["foraPrazo"] += 1
        elif e in ("Aberta", "Atrasada"):
            o["abertas"] += 1
            if e == "Atrasada":
                o["atrasadas"] += 1
    r = R.resumo(c, u)
    return {"anos": [por[a] for a in sorted(por)], "abertos": r["abertos"], "atrasados": r["atrasados"], "acoesAtrasadas": r["acoesAtrasadas"]}


def tudo(c, u, ano=None):
    """O que o ecrã precisa: indicadores com todas as séries, dados de base do ano, riscos, revisão, objetivos e a situação das NC."""
    la = anos()
    pedido = ano in la
    ano = ano if pedido else ano_padrao()
    inds, refs = indicadores(c, la)
    if not pedido and ano - 1 in la and not any(v is not None for i in inds for v in i["serie"][str(ano)]["v"]):
        ano -= 1  # o ano que abre por omissão ainda não tem nenhum resultado (em dezembro já se prepara o seguinte): abre o último com dados
    todos = pode_todos(u)
    for i in inds:
        i["meu"] = bool(i["pessoaId"] and u.get("pessoaId") == i["pessoaId"])
        i["editavel"] = todos or not i["pessoaId"] or i["meu"]
    por_id = {i["id"]: i for i in inds}
    cfg = config(c)
    return {"ano": ano, "anos": la, "hoje": datetime.date.today().isoformat(), "indicadores": inds,
            "processos": [{"id": r["id"], "nome": r["nome"], "ordem": r["ordem"], "ativo": bool(r["ativo"])} for r in c.execute("SELECT * FROM ge_processos ORDER BY ordem, nome")],
            "objetivos": [{"id": r["id"], "indId": r["ind_id"], "num": por_id[r["ind_id"]]["num"] if r["ind_id"] in por_id else None, "texto": r["texto"], "ordem": r["ordem"]}
                          for r in c.execute("SELECT * FROM ge_objetivos ORDER BY ordem, id")],
            "dados": dados_base(c, ano, u), "itens": itens(c), "revisao": revisao(c, ano), "revCampos": [list(x) for x in REV_CAMPOS], "revFinais": [list(x) for x in REV_FINAIS],
            "vnRef": {"manual": vn_config(c).get(ano), "usado": refs.get(ano) or 0},
            "nc": bloco_nc(c, u), "pessoas": pessoas_ativas(c), "fechos": {str(a): f for a, f in fechos(c).items()}, "anoFechado": ano in fechos(c), "dataRevisao": cfg["revisaoData"], "freq": FREQ,
            "kpis": kpis(inds, ano)}


def kpis(inds, ano):
    """Números para o ecrã inicial e o Painel: quantos indicadores cumprem, não cumprem, sem dados."""
    ativos = [i for i in inds if i["ativo"]]
    es = [i["serie"][str(ano)]["e"] for i in ativos]
    sm = [i["serie"][str(ano)]["sm"] for i in ativos]
    return {"cumprem": es.count("c"), "naoCumprem": es.count("n"), "semDados": es.count("s"), "aDefinir": es.count("d"), "eficacia": K.eficacia(es),
            "semaforo": {"v": sm.count("v"), "a": sm.count("a"), "r": sm.count("r")}}


# ---------------------------------------------------------------- configuração dos avisos
def config(c):
    def n(k, p):
        try:
            return max(1, min(28, int(meta_get(c, k, str(p)))))
        except ValueError:
            return p
    try:
        dest = [int(x) for x in json.loads(meta_get(c, "ge_dest", "[]") or "[]")]
    except (ValueError, TypeError):
        dest = []
    try:
        dias = max(0, min(365, int(meta_get(c, "ge_rev_dias", str(REV_DIAS_PADRAO)))))
    except ValueError:
        dias = REV_DIAS_PADRAO
    flag = lambda k: meta_get(c, k, "1") == "1"
    return {"alertasAtivos": flag("ge_alertas"), "diaDados": n("ge_dia_dados", DIA_DADOS_PADRAO), "avisarDados": flag("ge_av_dados"), "avisarResponsaveis": flag("ge_av_resp"),
            "avisarIndicadores": flag("ge_av_ind"), "avisarResultados": flag("ge_av_res"), "avisarRiscos": flag("ge_av_risco"), "avisarRevisao": flag("ge_av_rev"), "revisaoData": meta_get(c, "ge_rev_data", ""),
            "revisaoDias": dias, "destinatariosIds": dest, "ultimoAlerta": meta_get(c, "ge_alerta_dia", ""), "pessoas": pessoas_ativas(c)}


def guardar_config(c, u, d):
    dia = d.get("diaDados")
    try:
        dia = int(dia)
        dias = int(d.get("revisaoDias"))
    except (TypeError, ValueError):
        raise ErroHTTP(400, "O dia do mês e os dias de aviso têm de ser números inteiros.")
    if not 1 <= dia <= 28:
        raise ErroHTTP(400, "O dia do mês para lembrar os dados tem de estar entre 1 e 28.")
    if not 0 <= dias <= 365:
        raise ErroHTTP(400, "Os dias de aviso da revisão têm de estar entre 0 e 365.")
    rd = str(d.get("revisaoData") or "").strip()
    if rd:
        try:
            datetime.date.fromisoformat(rd)
        except ValueError:
            raise ErroHTTP(400, "Data da revisão pela gestão inválida.")
    _meta(c, "ge_dia_dados", str(dia))
    _meta(c, "ge_rev_dias", str(dias))
    _meta(c, "ge_rev_data", rd)
    for k, chave in (("alertasAtivos", "ge_alertas"), ("avisarDados", "ge_av_dados"), ("avisarResponsaveis", "ge_av_resp"), ("avisarIndicadores", "ge_av_ind"), ("avisarResultados", "ge_av_res"),
                     ("avisarRiscos", "ge_av_risco"), ("avisarRevisao", "ge_av_rev")):
        if k in d:
            _meta(c, chave, "1" if d.get(k) not in (False, 0, "0", None, "") else "0")
    if "destinatariosIds" in d:
        _meta(c, "ge_dest", json.dumps(sorted({int(x) for x in (d.get("destinatariosIds") or []) if str(x).isdigit()})))
    aud(c, u, "alterar", "ge_config", None, "avisos", {k: d.get(k) for k in ("alertasAtivos", "diaDados", "avisarDados", "avisarResponsaveis", "avisarIndicadores", "avisarResultados", "avisarRiscos", "avisarRevisao", "revisaoData", "revisaoDias")})


# ---------------------------------------------------------------- ligação dos responsáveis às Pessoas
def por_ligar(c):
    """Dados de base e riscos cujo responsável ainda está só em texto (sem pessoa do cadastro)."""
    return {"dados": [{"chave": r["chave"], "descricao": r["descricao"], "resp": r["resp_texto"] or "", "sugestao": achar_pessoa(r["resp_texto"], pessoas_ativas(c))}
                      for r in c.execute("SELECT * FROM ge_dados_def WHERE pessoa_id IS NULL AND ativo=1 ORDER BY ordem")],
            "itens": [{"id": r["id"], "ref": r["ref"], "descricao": r["descricao"], "resp": r["resp_texto"] or "", "sugestao": achar_pessoa(r["resp_texto"], pessoas_ativas(c))}
                      for r in c.execute("SELECT * FROM ge_itens WHERE pessoa_id IS NULL AND quadrante<>'F' AND COALESCE(resp_texto,'')<>'' ORDER BY id")],
            "pessoas": pessoas_ativas(c)}


def ligar_automatico(c, u):
    """Liga a uma pessoa tudo o que tem uma única correspondência (nome, nome abreviado ou cargo). Devolve quantos ligou."""
    pes = pessoas_ativas(c)
    n = 0
    for r in c.execute("SELECT chave, resp_texto FROM ge_dados_def WHERE pessoa_id IS NULL").fetchall():
        p = achar_pessoa(r["resp_texto"], pes)
        if p:
            c.execute("UPDATE ge_dados_def SET pessoa_id=? WHERE chave=?", (p, r["chave"]))
            n += 1
    for r in c.execute("SELECT id, resp_texto FROM ge_itens WHERE pessoa_id IS NULL").fetchall():
        p = achar_pessoa(r["resp_texto"], pes)
        if p:
            c.execute("UPDATE ge_itens SET pessoa_id=? WHERE id=?", (p, r["id"]))
            n += 1
    if u:
        aud(c, u, "alterar", "ge_ligacoes", None, "responsáveis ligados às Pessoas", {"ligados": n})
    return n


# ---------------------------------------------------------------- dados iniciais (uma só vez)
def _usos(formulas):
    """{dado: periodicidade mais frequente entre os indicadores que o usam}."""
    ordem = "MTSA"
    out = {}
    for ind in formulas:
        f, m = ind["formula"], ind["monit"]
        if not f:
            continue
        ks = {"r": f[1:3], "m": ("orc", "custo"), "a": f[1:2], "s": f[1:2], "v": ("vn",), "c": ("cart",), "h": ("hf_int", "colab")}.get(f[0], ())
        for k in ks:
            if k not in out or ordem.index(m) < ordem.index(out[k]):
                out[k] = m
    return out


def semear(c):
    """Traz, na primeira vez, os indicadores, dados de base, histórico 2023-2026, riscos e revisão do programa anterior (dados_iniciais.json)."""
    if meta_get(c, "ge_semeado") == "1" or c.execute("SELECT 1 FROM ge_indicadores LIMIT 1").fetchone():
        return 0
    with open(os.path.join(PASTA, "dados_iniciais.json"), encoding="utf-8") as f:
        d = json.load(f)
    agora_ = agora()
    pes = pessoas_ativas(c)
    pid = {}
    for k, nome in enumerate(d["processos"]):
        pid[nome] = c.execute("INSERT INTO ge_processos(nome, ordem) VALUES(?,?)", (nome, k + 1)).lastrowid
    ids = {}
    for k, i in enumerate(d["indicadores"]):
        ids[i["num"]] = c.execute("INSERT INTO ge_indicadores(num, processo_id, nome, sentido, unidade, meta, monit, formula, nota, ordem, criado_por, criado_em) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                                  (i["num"], pid[i["processo"]], i["nome"], i["sentido"], i["unidade"], i["meta"], i["monit"], json.dumps(i["formula"]) if i["formula"] else None,
                                   d["notasLacunas"].get(str(i["num"])), k + 1, "sistema", agora_)).lastrowid
    for ano, num, mes, v in d["historico"]:
        if num in ids:
            c.execute("INSERT INTO ge_resultados(ind_id, ano, mes, valor, origem) VALUES(?,?,?,?,?)", (ids[num], ano, mes, v, "historico"))
    freq = _usos(d["indicadores"])
    for x in d["dados"]:
        c.execute("INSERT INTO ge_dados_def(chave, descricao, unidade, pessoa_id, resp_texto, tipo, freq, ordem, criado_por, criado_em) VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (x["chave"], x["descricao"], x["unidade"], achar_pessoa(x["resp"], pes), x["resp"], x["tipo"], freq.get(x["chave"], "M"), x["ordem"], "sistema", agora_))
    for k, o in enumerate(d["objetivos"]):
        c.execute("INSERT INTO ge_objetivos(ind_id, texto, ordem) VALUES(?,?,?)", (ids[o["ind"]], o["texto"], k + 1))
    for it in d["itens"]:
        c.execute("INSERT INTO ge_itens(ref, quadrante, descricao, prob, sev, resp_texto, pessoa_id, origem, criado_por, criado_em) VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (it["ref"], it["q"], it["texto"], it["p"], it["s"], it["resp"], achar_pessoa(it["resp"], pes), "swot", "sistema", agora_))
    for ano, campos in d["revisao"].items():
        for k, v in campos.items():
            c.execute("INSERT INTO ge_revisao(ano, chave, texto, alterado_por, alterado_em) VALUES(?,?,?,?,?)", (int(ano), "concl" if k == "concl" else k, v, "sistema", agora_))
    _meta(c, "ge_semeado", "1")
    return len(d["indicadores"])
