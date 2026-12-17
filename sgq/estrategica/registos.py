"""Gestão Estratégica › escrita: resultados dos indicadores, dados de base, riscos e oportunidades, revisão pela gestão e cadastros
(indicadores, dados de base, processos, objetivos). Tudo o que se apaga vai para a Reciclagem."""

import datetime
import json
import re

from sgq.comum.acesso.permissoes import nivel_modulo
from sgq.comum.ajudas_modulo import pessoa_valida
from sgq.comum.registos.lixeira import _lixo_registo
from sgq.estrategica import calculo as K
from sgq.estrategica import dados as D
from sgq.estrategica import historico as H
from sgq.estrategica.base import FREQ, QUADRANTES, REV_CAMPOS, REV_FINAIS, anos, aud, inteiro, numero, sem_acentos, txt
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora


def _texto(v, nome, maximo, obrig=False):
    v = " ".join(txt(v).split()) if maximo <= 200 else txt(v)
    if obrig and not v:
        raise ErroHTTP(400, "%s é obrigatório." % nome)
    if len(v) > maximo:
        raise ErroHTTP(400, "%s: no máximo %d caracteres." % (nome, maximo))
    return v


def _ano(v):
    a = inteiro(v, "Ano", 1990, 2100)
    if a not in anos():
        raise ErroHTTP(400, "Ano fora do intervalo do programa (%d a %d)." % (anos()[0], anos()[-1]))
    return a


def _meses(valores, nome):
    """{mes: número ou None} validado (meses 0 a 11)."""
    if not isinstance(valores, dict):
        raise ErroHTTP(400, "Valores inválidos.")
    out = {}
    for k, v in valores.items():
        m = inteiro(k, "Mês", 0, 11)
        out[m] = numero(v, "%s (%s)" % (nome, K.MESES[m]))
    return out


# ---------------------------------------------------------------- resultados dos indicadores (os que não se calculam)
# ---------------------------------------------------------------- fecho do ano
def _checar_fecho(c, u, ano, o_que):
    """Num ano fechado só a administração do módulo («geadm» editar) altera resultados, dados de base e a revisão; essa alteração fica na auditoria."""
    f = c.execute("SELECT * FROM ge_fecho WHERE ano=?", (ano,)).fetchone()
    if not f:
        return
    if nivel_modulo(u, "geadm") != "editar":
        raise ErroHTTP(409, "O ano %d está fechado (por %s em %s). Só a administração pode alterar %s; peça-lhe para o reabrir em Administração › Fecho do ano." % (ano, f["por"], f["em"][:10], o_que))
    aud(c, u, "alterar em ano fechado", "ge_fecho", ano, "%s (%d)" % (o_que, ano), {"fechado_por": f["por"], "fechado_em": f["em"]})


def fechar_ano(c, u, d):
    ano = _ano(d.get("ano"))
    if c.execute("SELECT 1 FROM ge_fecho WHERE ano=?", (ano,)).fetchone():
        raise ErroHTTP(409, "O ano %d já está fechado." % ano)
    nota = _texto(d.get("nota"), "Nota", 500)
    c.execute("INSERT INTO ge_fecho(ano, por, em, nota) VALUES(?,?,?,?)", (ano, u["username"], agora(), nota))
    aud(c, u, "fechar", "ge_fecho", ano, "Fecho do ano %d" % ano, {"nota": nota})
    return ano


def reabrir_ano(c, u, d):
    ano = _ano(d.get("ano"))
    if not c.execute("SELECT 1 FROM ge_fecho WHERE ano=?", (ano,)).fetchone():
        raise ErroHTTP(409, "O ano %d não está fechado." % ano)
    motivo = _texto(d.get("motivo"), "Motivo", 500, True)
    c.execute("DELETE FROM ge_fecho WHERE ano=?", (ano,))
    aud(c, u, "reabrir", "ge_fecho", ano, "Reabertura do ano %d" % ano, {"motivo": motivo})
    return ano


def gravar_resultados(c, u, d):
    ano = _ano(d.get("ano"))
    ind = c.execute("SELECT * FROM ge_indicadores WHERE id=?", (inteiro(d.get("indId"), "Indicador"),)).fetchone()
    if not ind:
        raise ErroHTTP(404, "Indicador não encontrado.")
    valores = _meses(d.get("valores"), "Resultado")
    _checar_fecho(c, u, ano, "os resultados dos indicadores")
    if ind["pessoa_id"] and not D.pode_todos(u) and u.get("pessoaId") != ind["pessoa_id"]:
        raise ErroHTTP(403, "O indicador %d tem outro responsável. Só o responsável lança os resultados (peça ao administrador a opção «preencher os dados de qualquer responsável»)." % ind["num"])
    for m, v in valores.items():
        if v is not None and K.intervalo(ind["monit"], m) is None:
            raise ErroHTTP(400, "O indicador %d tem monitorização %s: %s não tem resultado." % (ind["num"], K.MONIT[ind["monit"]].lower(), K.MESES[m]))
    atuais = D._manual(c)
    aux = D._aux(c)
    tipos = {r["chave"]: r["tipo"] for r in c.execute("SELECT chave, tipo FROM ge_dados_def")}
    refs = D.vn_config(c)
    ind_d = {"id": ind["id"], "monit": ind["monit"], "formula": D._json(ind["formula"])}
    dif = {}
    for m, v in valores.items():
        if K.calcular_mes(ind_d, ano, m, aux, tipos, K.referencia_vn(aux, ano, refs)) is not None:
            raise ErroHTTP(400, "O resultado de %s é calculado a partir dos dados de base: preencha-os em «Dados de base»." % K.MESES[m])
        antes = atuais.get((ind["id"], ano, m))
        if antes == v:
            continue
        if v is None:
            c.execute("DELETE FROM ge_resultados WHERE ind_id=? AND ano=? AND mes=?", (ind["id"], ano, m))
        else:
            c.execute("INSERT INTO ge_resultados(ind_id, ano, mes, valor, origem, alterado_por, alterado_em) VALUES(?,?,?,?,?,?,?) "
                      "ON CONFLICT(ind_id, ano, mes) DO UPDATE SET valor=excluded.valor, origem=excluded.origem, alterado_por=excluded.alterado_por, alterado_em=excluded.alterado_em",
                      (ind["id"], ano, m, v, "manual", u["username"], agora()))
        dif[K.MESES[m]] = [antes, v]
    if dif:
        aud(c, u, "alterar", "ge_resultado", ind["id"], "Indicador %d – %s (%d)" % (ind["num"], ind["nome"], ano), dif)
    return len(dif)


# ---------------------------------------------------------------- dados de base
def gravar_dados(c, u, d):
    """Grava vários dados de base de uma vez: {ano, linhas: [{chave, valores: {mes: valor}}]}. Cada pessoa só altera as suas linhas, a menos que possa preencher todas."""
    ano = _ano(d.get("ano"))
    linhas = d.get("linhas")
    if not isinstance(linhas, list) or not linhas or len(linhas) > 100:
        raise ErroHTTP(400, "Nada para gravar.")
    _checar_fecho(c, u, ano, "os dados de base")
    todos = D.pode_todos(u)
    total = 0
    for ln in linhas:
        r = c.execute("SELECT * FROM ge_dados_def WHERE chave=?", (txt(ln.get("chave")),)).fetchone()
        if not r:
            raise ErroHTTP(404, "Dado «%s» não encontrado." % txt(ln.get("chave"))[:40])
        if not todos and not (r["pessoa_id"] and u.get("pessoaId") == r["pessoa_id"]):
            raise ErroHTTP(403, "«%s» é preenchido por outra pessoa. Só pode alterar os seus dados (peça ao administrador a opção «preencher os dados de qualquer responsável»)." % r["descricao"])
        valores = _meses(ln.get("valores"), r["descricao"])
        antes = {m: v for m, v in ((x["mes"], x["valor"]) for x in c.execute("SELECT mes, valor FROM ge_dados WHERE chave=? AND ano=?", (r["chave"], ano)))}
        dif = {}
        for m, v in valores.items():
            if antes.get(m) == v:
                continue
            if v is None:
                c.execute("DELETE FROM ge_dados WHERE chave=? AND ano=? AND mes=?", (r["chave"], ano, m))
            else:
                c.execute("INSERT INTO ge_dados(chave, ano, mes, valor, alterado_por, alterado_em) VALUES(?,?,?,?,?,?) "
                          "ON CONFLICT(chave, ano, mes) DO UPDATE SET valor=excluded.valor, alterado_por=excluded.alterado_por, alterado_em=excluded.alterado_em",
                          (r["chave"], ano, m, v, u["username"], agora()))
            dif[K.MESES[m]] = [antes.get(m), v]
        if dif:
            aud(c, u, "alterar", "ge_dado", r["chave"], "%s (%d)" % (r["descricao"], ano), dif)
            total += len(dif)
    return total


def gravar_vn_ref(c, u, d):
    """Volume de negócios do ano anterior (referência dos indicadores de crescimento e de carteira). Vazio = usar a soma dos meses do ano anterior."""
    ano = _ano(d.get("ano"))
    v = numero(d.get("valor"), "Volume de negócios", 0)
    c.execute("DELETE FROM meta WHERE chave=?", ("ge_vnref_%d" % ano,))
    if v:
        _meta(c, "ge_vnref_%d" % ano, repr(v))
    aud(c, u, "alterar", "ge_config", None, "VN de referência de %d" % ano, {"valor": v})


# ---------------------------------------------------------------- riscos e oportunidades
def _item_dados(c, d, atual=None):
    q = txt(d.get("q")) or (atual["quadrante"] if atual else "")
    if q not in QUADRANTES:
        raise ErroHTTP(400, "Escolha o tipo (ponto forte, ponto fraco, oportunidade ou ameaça).")
    descr = _texto(d.get("texto"), "Descrição", 500, True)
    p, s = (0, 0) if q == "F" else (inteiro(d.get("p"), "Probabilidade", 0, 5), inteiro(d.get("s"), "Severidade / impacto", 0, 5))
    pessoa = d.get("pessoaId")
    pessoa = None if pessoa in (None, "", 0, "0") else pessoa_valida(c, pessoa, "Pessoa", setor="est")
    ind, proc = d.get("indId"), d.get("processoId")
    ind = None if ind in (None, "", 0, "0") else inteiro(ind, "Indicador")
    proc = None if proc in (None, "", 0, "0") else inteiro(proc, "Processo")
    if ind is not None:
        r = c.execute("SELECT processo_id FROM ge_indicadores WHERE id=?", (ind,)).fetchone()
        if not r:
            raise ErroHTTP(400, "O indicador escolhido já não existe.")
        if proc is None:
            proc = r["processo_id"]  # o processo do indicador, se não se escolheu outro
    if proc is not None and not c.execute("SELECT 1 FROM ge_processos WHERE id=?", (proc,)).fetchone():
        raise ErroHTTP(400, "O processo escolhido já não existe.")
    return {"quadrante": q, "descricao": descr, "prob": p, "sev": s, "resp_texto": _texto(d.get("resp"), "Função / responsável", 80), "pessoa_id": pessoa, "medida": _texto(d.get("medida"), "Medida / ação", 1000),
            "ind_id": ind, "processo_id": proc}


def guardar_item(c, u, d, id_=None):
    atual = None
    if id_ is not None:
        atual = c.execute("SELECT * FROM ge_itens WHERE id=?", (id_,)).fetchone()
        if not atual:
            raise ErroHTTP(404, "Item não encontrado.")
    v = _item_dados(c, d, atual)
    if atual is None:
        nums = [int(r[0]) for r in c.execute("SELECT ref FROM ge_itens") if str(r[0]).isdigit()]
        ref = str(max(nums or [0]) + 1)
        id_ = c.execute("INSERT INTO ge_itens(ref, quadrante, descricao, prob, sev, resp_texto, pessoa_id, medida, origem, ind_id, processo_id, criado_por, criado_em) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (ref, v["quadrante"], v["descricao"], v["prob"], v["sev"], v["resp_texto"], v["pessoa_id"], v["medida"], "manual", v["ind_id"], v["processo_id"], u["username"], agora())).lastrowid
        aud(c, u, "criar", "ge_item", id_, "%s – %s" % (ref, v["descricao"][:80]), {"tipo": QUADRANTES[v["quadrante"]], "p": v["prob"], "s": v["sev"]})
    else:
        c.execute("UPDATE ge_itens SET quadrante=?, descricao=?, prob=?, sev=?, resp_texto=?, pessoa_id=?, medida=?, ind_id=?, processo_id=?, alterado_por=?, alterado_em=? WHERE id=?",
                  (v["quadrante"], v["descricao"], v["prob"], v["sev"], v["resp_texto"], v["pessoa_id"], v["medida"], v["ind_id"], v["processo_id"], u["username"], agora(), id_))
        dif = {k: [atual[k], v[k]] for k in v if atual[k] != v[k]}
        aud(c, u, "alterar", "ge_item", id_, "%s – %s" % (atual["ref"], v["descricao"][:80]), dif)
    return next(x for x in D.itens(c) if x["id"] == id_)


def apagar_item(c, u, id_):
    r = c.execute("SELECT * FROM ge_itens WHERE id=?", (id_,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Item não encontrado.")
    _lixo_registo(c, "ge_item", r, "%s – %s" % (r["ref"], r["descricao"][:80]), u["username"])
    c.execute("DELETE FROM ge_itens WHERE id=?", (id_,))
    aud(c, u, "apagar", "ge_item", id_, "%s – %s" % (r["ref"], r["descricao"][:80]), "enviado para a Reciclagem")


# ---------------------------------------------------------------- revisão pela gestão
def guardar_revisao(c, u, d):
    ano = _ano(d.get("ano"))
    campos = d.get("campos")
    validos = {k for k, _ in REV_CAMPOS} | {k for k, _ in REV_FINAIS}
    if not isinstance(campos, dict) or not campos:
        raise ErroHTTP(400, "Nada para gravar.")
    _checar_fecho(c, u, ano, "a revisão pela gestão")
    antes = D.revisao(c, ano)
    dif = []
    for k, v in campos.items():
        if k not in validos:
            raise ErroHTTP(400, "Campo desconhecido: %s." % txt(k)[:30])
        v = txt(v)
        if len(v) > 20000:
            raise ErroHTTP(400, "O texto de «%s» é demasiado longo (máx. 20 000 caracteres)." % k)
        if k in ("dte", "dta") and v:
            try:
                datetime.date.fromisoformat(v)
            except ValueError:
                raise ErroHTTP(400, "Data inválida.")
        if antes.get(k, "") == v:
            continue
        c.execute("INSERT INTO ge_revisao(ano, chave, texto, alterado_por, alterado_em) VALUES(?,?,?,?,?) "
                  "ON CONFLICT(ano, chave) DO UPDATE SET texto=excluded.texto, alterado_por=excluded.alterado_por, alterado_em=excluded.alterado_em", (ano, k, v, u["username"], agora()))
        dif.append(k)
    if dif:
        aud(c, u, "alterar", "ge_revisao", ano, "Revisão pela gestão %d" % ano, {"pontos": dif})
    return len(dif)


# ---------------------------------------------------------------- cadastros (Administração)
def _usado_em_formulas(c, chave):
    """Números dos indicadores ativos cujo cálculo usa este dado de base."""
    out = []
    for r in c.execute("SELECT num, formula FROM ge_indicadores WHERE ativo=1 AND formula IS NOT NULL ORDER BY num"):
        f = D._json(r["formula"]) or []
        if chave in (f[1:3] if f and f[0] == "r" else ("orc", "custo") if f and f[0] == "m" else ("vn",) if f and f[0] == "v" else ("cart",) if f and f[0] == "c"
                     else ("hf_int", "colab") if f and f[0] == "h" else f[1:2]):
            out.append(r["num"])
    return out


TIPOS_CALCULO = {"": "à mão", "r": "razão", "m": "rentabilidade", "a": "média", "s": "soma", "v": "crescimento", "c": "carteira", "h": "formação"}


def _formula(c, d, atual):
    """Fórmula pedida em {calculo: {tipo, a, b, mult}} como lista JSON (ver calculo.py), None = preenchido à mão. Sem «calculo» no pedido, mantém a atual."""
    if "calculo" not in d:
        return D._json(atual["formula"]) if atual else None
    cal = d.get("calculo") or {}
    tipo = txt(cal.get("tipo"))
    if tipo not in TIPOS_CALCULO:
        raise ErroHTTP(400, "Tipo de cálculo inválido.")
    if not tipo:
        return None
    def dado(k, rot):
        ch = txt(cal.get(k))
        if not c.execute("SELECT 1 FROM ge_dados_def WHERE chave=?", (ch,)).fetchone():
            raise ErroHTTP(400, "%s: escolha um dado de base." % rot)
        return ch
    if tipo == "r":
        mult = numero(cal.get("mult"), "Multiplicador", 0.000001, 1000000) or 1
        return ["r", dado("a", "Dado A (numerador)"), dado("b", "Dado B (denominador)"), int(mult) if mult == int(mult) else mult]
    if tipo in ("a", "s"):
        return [tipo, dado("a", "Dado de base")]
    return [tipo]


def guardar_indicador(c, u, d, id_=None):
    atual = c.execute("SELECT * FROM ge_indicadores WHERE id=?", (id_,)).fetchone() if id_ is not None else None
    if id_ is not None and not atual:
        raise ErroHTTP(404, "Indicador não encontrado.")
    nome = _texto(d.get("nome"), "Nome do indicador", 200, True)
    proc = inteiro(d.get("processoId"), "Processo")
    if not c.execute("SELECT 1 FROM ge_processos WHERE id=?", (proc,)).fetchone():
        raise ErroHTTP(400, "Escolha o processo do indicador.")
    sentido = txt(d.get("sentido"))
    if sentido not in K.SENTIDOS:
        raise ErroHTTP(400, "Sentido da meta inválido.")
    meta = numero(d.get("meta"), "Meta") if sentido else None
    unidade = _texto(d.get("unidade"), "Unidade", 20)
    monit = txt(d.get("monit")) or (atual["monit"] if atual else "M")
    if monit not in K.MONIT:
        raise ErroHTTP(400, "Periodicidade inválida.")
    formula = _formula(c, d, atual)
    if atual and atual["formula"] and "calculo" not in d:
        monit = atual["monit"]  # sem o editor de cálculo, nos calculados a periodicidade faz parte da fórmula
    ativo = 0 if d.get("ativo") in (False, 0, "0") else 1
    nota = _texto(d.get("nota"), "Nota", 500)
    motivo = _texto(d.get("motivo"), "Motivo da alteração", 200)
    pessoa = d.get("pessoaId")
    pessoa = None if pessoa in (None, "", 0, "0") else pessoa_valida(c, pessoa, "Responsável", setor="est")
    if atual and atual["ativo"] and not ativo:
        ob = [r["texto"] for r in c.execute("SELECT texto FROM ge_objetivos WHERE ind_id=?", (id_,))]
        if ob:
            raise ErroHTTP(409, "Este indicador tem objetivos ligados (%s): mude-os para outro indicador antes de o desativar." % "; ".join(x[:40] for x in ob[:3]))
    nomes = H._nomes_dados(c)
    fj = json.dumps(formula) if formula else None
    if atual is None:
        num = inteiro(d.get("num"), "Nº", 1, 999, obrig=False) or (c.execute("SELECT COALESCE(MAX(num),0)+1 FROM ge_indicadores").fetchone()[0])
        if c.execute("SELECT 1 FROM ge_indicadores WHERE num=?", (num,)).fetchone():
            raise ErroHTTP(409, "Já existe o indicador nº %d." % num)
        id_ = c.execute("INSERT INTO ge_indicadores(num, processo_id, nome, sentido, unidade, meta, monit, formula, nota, ordem, ativo, pessoa_id, criado_por, criado_em) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (num, proc, nome, sentido, unidade, meta, monit, fj, nota, num, ativo, pessoa, u["username"], agora())).lastrowid
        novo = c.execute("SELECT * FROM ge_indicadores WHERE id=?", (id_,)).fetchone()
        H.situacao_inicial(c, u, id_, H.visivel(c, novo, formula, nomes), "criação")
        aud(c, u, "criar", "ge_indicador", id_, "Indicador %d – %s" % (num, nome), {"meta": meta, "sentido": sentido})
    else:
        antes = H.visivel(c, atual, D._json(atual["formula"]), nomes)
        c.execute("UPDATE ge_indicadores SET processo_id=?, nome=?, sentido=?, unidade=?, meta=?, monit=?, formula=?, nota=?, ativo=?, pessoa_id=?, alterado_por=?, alterado_em=? WHERE id=?",
                  (proc, nome, sentido, unidade, meta, monit, fj, nota, ativo, pessoa, u["username"], agora(), id_))
        novo = c.execute("SELECT * FROM ge_indicadores WHERE id=?", (id_,)).fetchone()
        depois = H.visivel(c, novo, formula, nomes)
        n_hist = H.registar(c, u, id_, antes, depois, motivo)
        dif = {k: [antes[k], depois[k]] for k in depois if antes[k] != depois[k]}
        aud(c, u, "alterar", "ge_indicador", id_, "Indicador %d – %s" % (atual["num"], nome), dif)
    return id_


def guardar_dado_def(c, u, d, chave=None):
    atual = c.execute("SELECT * FROM ge_dados_def WHERE chave=?", (chave,)).fetchone() if chave else None
    if chave and not atual:
        raise ErroHTTP(404, "Dado não encontrado.")
    desc = _texto(d.get("descricao"), "Descrição", 200, True)
    tipo = txt(d.get("tipo")) or "s"
    freq = txt(d.get("freq")) or "M"
    if tipo not in ("s", "a") or freq not in FREQ:
        raise ErroHTTP(400, "Tipo ou periodicidade inválidos.")
    pessoa = d.get("pessoaId")
    pessoa = None if pessoa in (None, "", 0, "0") else pessoa_valida(c, pessoa, "Responsável", setor="est")
    resp_texto = _texto(d.get("respTexto"), "Responsável (texto)", 80) if pessoa is None else (atual["resp_texto"] if atual else "")
    ativo = 0 if d.get("ativo") in (False, 0, "0") else 1
    if atual and atual["ativo"] and not ativo:
        usado = _usado_em_formulas(c, chave)
        if usado:
            raise ErroHTTP(409, "Este dado entra no cálculo dos indicadores %s: não se pode desativar." % ", ".join(map(str, usado)))
    ordem = inteiro(d.get("ordem"), "Ordem", 0, 9999, obrig=False)
    if atual is None:
        base = re.sub(r"[^a-z0-9]+", "_", sem_acentos(desc)).strip("_")[:24] or "dado"
        chave, n = base, 2
        while c.execute("SELECT 1 FROM ge_dados_def WHERE chave=?", (chave,)).fetchone():
            chave, n = "%s_%d" % (base, n), n + 1
        ordem = ordem or (c.execute("SELECT COALESCE(MAX(ordem),0)+1 FROM ge_dados_def").fetchone()[0])
        c.execute("INSERT INTO ge_dados_def(chave, descricao, unidade, pessoa_id, resp_texto, tipo, freq, ordem, ativo, criado_por, criado_em) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                  (chave, desc, _texto(d.get("unidade"), "Unidade", 20), pessoa, resp_texto, tipo, freq, ordem, ativo, u["username"], agora()))
        aud(c, u, "criar", "ge_dado_def", chave, desc, {"responsavel": pessoa or resp_texto})
    else:
        c.execute("UPDATE ge_dados_def SET descricao=?, unidade=?, pessoa_id=?, resp_texto=?, tipo=?, freq=?, ordem=?, ativo=?, alterado_por=?, alterado_em=? WHERE chave=?",
                  (desc, _texto(d.get("unidade"), "Unidade", 20), pessoa, resp_texto, tipo, freq, ordem if ordem is not None else atual["ordem"], ativo, u["username"], agora(), chave))
        aud(c, u, "alterar", "ge_dado_def", chave, desc, {"responsavel": [atual["pessoa_id"], pessoa], "ativo": [atual["ativo"], ativo]})
    return chave


def guardar_processo(c, u, d, id_=None):
    nome = _texto(d.get("nome"), "Nome do processo", 80, True)
    if c.execute("SELECT 1 FROM ge_processos WHERE lower(nome)=lower(?) AND id<>?", (nome, id_ or -1)).fetchone():
        raise ErroHTTP(409, "Já existe o processo «%s»." % nome)
    ativo = 0 if d.get("ativo") in (False, 0, "0") else 1
    if id_ is not None and not ativo and c.execute("SELECT 1 FROM ge_indicadores WHERE processo_id=? AND ativo=1", (id_,)).fetchone():
        raise ErroHTTP(409, "Há indicadores ativos neste processo: mude-os de processo antes de o desativar.")
    if id_ is None:
        id_ = c.execute("INSERT INTO ge_processos(nome, ordem, ativo) VALUES(?,?,?)", (nome, c.execute("SELECT COALESCE(MAX(ordem),0)+1 FROM ge_processos").fetchone()[0], ativo)).lastrowid
        aud(c, u, "criar", "ge_processo", id_, nome)
    else:
        if not c.execute("SELECT 1 FROM ge_processos WHERE id=?", (id_,)).fetchone():
            raise ErroHTTP(404, "Processo não encontrado.")
        c.execute("UPDATE ge_processos SET nome=?, ativo=? WHERE id=?", (nome, ativo, id_))
        aud(c, u, "alterar", "ge_processo", id_, nome)
    return id_


def guardar_objetivo(c, u, d, id_=None):
    ind = inteiro(d.get("indId"), "Indicador")
    if not c.execute("SELECT 1 FROM ge_indicadores WHERE id=?", (ind,)).fetchone():
        raise ErroHTTP(400, "Escolha o indicador do objetivo.")
    texto = _texto(d.get("texto"), "Objetivo", 200, True)
    if id_ is None:
        id_ = c.execute("INSERT INTO ge_objetivos(ind_id, texto, ordem) VALUES(?,?,?)", (ind, texto, c.execute("SELECT COALESCE(MAX(ordem),0)+1 FROM ge_objetivos").fetchone()[0])).lastrowid
        aud(c, u, "criar", "ge_objetivo", id_, texto)
    else:
        if not c.execute("SELECT 1 FROM ge_objetivos WHERE id=?", (id_,)).fetchone():
            raise ErroHTTP(404, "Objetivo não encontrado.")
        c.execute("UPDATE ge_objetivos SET ind_id=?, texto=? WHERE id=?", (ind, texto, id_))
        aud(c, u, "alterar", "ge_objetivo", id_, texto)
    return id_


def apagar_objetivo(c, u, id_):
    r = c.execute("SELECT * FROM ge_objetivos WHERE id=?", (id_,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Objetivo não encontrado.")
    _lixo_registo(c, "ge_objetivo", r, r["texto"], u["username"])
    c.execute("DELETE FROM ge_objetivos WHERE id=?", (id_,))
    aud(c, u, "apagar", "ge_objetivo", id_, r["texto"], "enviado para a Reciclagem")


def ligar(c, u, d):
    """Liga responsáveis às Pessoas do cadastro: {dados: [{chave, pessoaId}], itens: [{id, pessoaId}]}. É uma ferramenta de arrumação de responsáveis
    antigos (só texto): não filtra por setor, para não impedir de ligar a pessoas que ainda não têm setor atribuído."""
    n = 0
    for x in d.get("dados") or []:
        p = pessoa_valida(c, x.get("pessoaId"), "Pessoa")
        c.execute("UPDATE ge_dados_def SET pessoa_id=? WHERE chave=?", (p, txt(x.get("chave"))))
        n += 1
    for x in d.get("itens") or []:
        p = pessoa_valida(c, x.get("pessoaId"), "Pessoa")
        c.execute("UPDATE ge_itens SET pessoa_id=? WHERE id=?", (p, inteiro(x.get("id"), "Item")))
        n += 1
    aud(c, u, "alterar", "ge_ligacoes", None, "responsáveis ligados às Pessoas", {"ligados": n})
    return n


# ---------------------------------------------------------------- anexos do indicador (evidências para as auditorias)
MAX_ANEXO = 15 * 1024 * 1024
MAX_ANEXOS_IND = 30
_MIME_EXT = {".pdf": "application/pdf", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".csv": "text/csv", ".txt": "text/plain",
             ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
             ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation", ".xls": "application/vnd.ms-excel", ".doc": "application/msword"}


def _tipo_anexo(nome, dados):
    """Confere o tipo pelo conteúdo (não pelo nome): PDF, JPG, PNG, Office (xlsx, docx, pptx, xls, doc) e texto (csv, txt)."""
    ext = "." + nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    if dados[:5] == b"%PDF-":
        return "application/pdf"
    if dados[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if dados[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if dados[:4] == b"PK\x03\x04" and ext in (".xlsx", ".docx", ".pptx"):
        return _MIME_EXT[ext]
    if dados[:4] == b"\xd0\xcf\x11\xe0" and ext in (".xls", ".doc"):
        return _MIME_EXT[ext]
    if ext in (".csv", ".txt") and b"\x00" not in dados[:4096]:
        return _MIME_EXT[ext]
    raise ErroHTTP(400, "Tipo de ficheiro não aceite. Aceitam-se PDF, JPG, PNG, Excel (xlsx, xls), Word (docx, doc), PowerPoint (pptx), CSV e TXT.")


def listar_anexos(c, ind_id):
    return [{"id": r["id"], "nome": r["nome"], "mime": r["mime"] or "", "tamanho": r["tamanho"] or 0, "nota": r["nota"] or "", "por": r["criado_por"] or "", "em": r["criado_em"] or ""}
            for r in c.execute("SELECT id, nome, mime, tamanho, nota, criado_por, criado_em FROM ge_anexos WHERE ind_id=? ORDER BY id DESC", (ind_id,))]


def anexar(c, u, ind_id, nome, nota, dados):
    ind = c.execute("SELECT * FROM ge_indicadores WHERE id=?", (ind_id,)).fetchone()
    if not ind:
        raise ErroHTTP(404, "Indicador não encontrado.")
    if not dados:
        raise ErroHTTP(400, "O ficheiro está vazio.")
    if len(dados) > MAX_ANEXO:
        raise ErroHTTP(413, "O ficheiro é demasiado grande (máximo 15 MB).")
    nome = (nome or "ficheiro").replace("\\", "/").split("/")[-1][:200] or "ficheiro"
    if c.execute("SELECT COUNT(*) FROM ge_anexos WHERE ind_id=?", (ind_id,)).fetchone()[0] >= MAX_ANEXOS_IND:
        raise ErroHTTP(400, "Um indicador tem no máximo %d anexos." % MAX_ANEXOS_IND)
    mime = _tipo_anexo(nome, dados)
    nota = _texto(nota, "Nota", 300)
    fid = c.execute("INSERT INTO ge_anexos(ind_id, nome, mime, tamanho, conteudo, nota, criado_por, criado_em) VALUES(?,?,?,?,?,?,?,?)",
                    (ind_id, nome, mime, len(dados), dados, nota, u["username"], agora())).lastrowid
    aud(c, u, "anexar", "ge_anexo", fid, "Indicador %d – %s · %s" % (ind["num"], ind["nome"], nome), {"tamanho": len(dados)})
    return fid


def remover_anexo(c, u, fid):
    f = c.execute("SELECT * FROM ge_anexos WHERE id=?", (fid,)).fetchone()
    if not f:
        raise ErroHTTP(404, "Anexo não encontrado.")
    ind = c.execute("SELECT num, nome FROM ge_indicadores WHERE id=?", (f["ind_id"],)).fetchone()
    titulo = "Indicador %s · %s" % (ind["num"] if ind else "?", f["nome"])
    _lixo_registo(c, "ge_anexo", f, titulo, u["username"], {"pai": ind["nome"] if ind else ""})
    c.execute("DELETE FROM ge_anexos WHERE id=?", (fid,))
    aud(c, u, "remover", "ge_anexo", fid, titulo, "enviado para a Reciclagem")


def verificar_resultados(c, d):
    """Valores a lançar que parecem fora do normal (para o ecrã pedir confirmação antes de gravar). Não grava nada."""
    ano = _ano(d.get("ano"))
    inds, _ = D.indicadores(c, anos())
    ind = next((i for i in inds if i["id"] == inteiro(d.get("indId"), "Indicador")), None)
    if not ind:
        raise ErroHTTP(404, "Indicador não encontrado.")
    valores = _meses(d.get("valores"), "Resultado")
    atual = ind["serie"][str(ano)]["v"]
    antes = ind["serie"][str(ano - 1)]["v"] if str(ano - 1) in ind["serie"] else []
    out = []
    for m, v in sorted(valores.items()):
        if v is None:
            continue
        outros = [x for k, x in enumerate(atual) if k != m and x is not None and k not in valores]
        if len(outros) < 3:
            outros += [x for x in antes if x is not None]
        txt = K.suspeito(v, outros, ind["meta"])
        if txt:
            out.append({"mes": m, "valor": v, "motivo": txt})
    return out
