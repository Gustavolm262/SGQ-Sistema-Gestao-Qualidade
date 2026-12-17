"""Registos (não conformidades, reclamações, ações de melhoria, alterações de obra): ler, criar, editar, concluir ações, fechar e arquivar.

Na API cada registo tem a forma «plana» do formulário (chaves camelCase: dataAbertura, corrDesc, eficDecisao…), com as causas e as ações dentro.
Os campos criados pela pessoa (chave «x_…») vão para a coluna «extras» (JSON) e voltam ao nível do registo, da causa ou da ação."""

import datetime
import hashlib
import json
import re

from sgq.nc import configuracao
from sgq.nc.calculo import calcular, hoje
from sgq.nc.constantes import DECISOES, SECCOES_FECHO

_RE_REF = re.compile(r"^\d{2}_\d{1,6}$")

# chave da API -> (coluna, tipo: t texto · d data · n número)
REG = {"obra": ("obra", "t"), "dataAbertura": ("data_abertura", "d"), "identificadoPor": ("identificado_por", "t"), "entidade": ("entidade", "t"),
       "descricao": ("descricao", "t"), "reclAssoc": ("recl_associada", "t"), "ncSimilares": ("nc_similares", "t"),
       "corrDesc": ("corr_desc", "t"), "corrCusto": ("corr_custo", "n"), "corrResp": ("corr_resp", "t"), "corrData": ("corr_data", "d"), "corrObs": ("corr_obs", "t"),
       "eficForma": ("efic_forma", "t"), "eficResp": ("efic_resp", "t"), "eficPrazo": ("efic_prazo", "d"), "eficData": ("efic_data", "d"),
       "eficDecisao": ("efic_decisao", "t"), "eficJust": ("efic_just", "t"),
       "respOrigem": ("resp_origem", "t"), "respDest": ("resp_dest", "t"), "respProposta": ("resp_proposta", "t"), "respForn": ("resp_forn", "t"),
       "respResp": ("resp_resp", "t"), "respData": ("resp_data", "d"), "respObs": ("resp_obs", "t"),
       "custoOutros": ("custo_outros", "n"), "dataFecho": ("data_fecho", "d"), "fechoObs": ("fecho_obs", "t")}
CAUSA = {"n": ("n", "t"), "m": ("m", "t"), "desc": ("descricao", "t"), "colab": ("colaborador", "t")}
ACAO = {"causa": ("causa", "t"), "tipo": ("tipo", "t"), "desc": ("descricao", "t"), "custo": ("custo", "n"), "resp": ("responsavel", "t"),
        "prazo": ("prazo", "d"), "conc": ("conclusao", "d"), "obs": ("obs", "t")}
FECHO = {"eficForma", "eficResp", "eficPrazo", "eficData", "eficDecisao", "eficJust", "custoOutros", "dataFecho", "fechoObs"}  # fixos das fases Eficácia e Fecho
LIMITE_TEXTO = 20000


# ---------------------------------------------------------------- pequenas ajudas
def txt(v):
    return "" if v is None else str(v).strip()


def _valor(v, tipo, rot):
    """Valida e converte um valor do formulário (texto, data ISO ou número)."""
    if tipo == "d":
        v = txt(v)
        if not v:
            return None
        try:
            datetime.date.fromisoformat(v)
        except ValueError:
            raise ErroHTTP(400, "Data inválida em «%s»." % rot)
        return v
    if tipo == "n":
        if v is None or (isinstance(v, str) and not v.strip()):
            return None
        try:
            n = float(str(v).replace(",", "."))
        except ValueError:
            raise ErroHTTP(400, "Número inválido em «%s»." % rot)
        if n != n or abs(n) > 1e12:
            raise ErroHTTP(400, "Número inválido em «%s»." % rot)
        return n
    v = txt(v)
    if len(v) > LIMITE_TEXTO:
        raise ErroHTTP(400, "Texto demasiado longo em «%s» (máximo %d letras)." % (rot, LIMITE_TEXTO))
    return v


def _extras_json(d, personalizados, grupo):
    """Valores dos campos criados pela pessoa para este grupo ('' = registo, 'causa', 'acao'), validados pelo tipo do campo."""
    out = {}
    for (k, g), t in personalizados.items():
        if g == grupo and k in d and txt(d[k]) != "":
            out[k] = _valor(d[k], t if t in ("d", "n") else "t", k)
    return json.dumps(out, ensure_ascii=False) if out else None


def _extras_dict(s):
    try:
        v = json.loads(s) if s else {}
    except ValueError:
        v = {}
    return v if isinstance(v, dict) else {}


# ---------------------------------------------------------------- leitura
_SQL_REG = ("SELECT r.*, t.nome AS tipo_nome, t.categoria AS categoria FROM nc_registos r JOIN nc_tipos t ON t.id=r.tipo_id")


def _montar(c, linhas, hj=None):
    """Transforma linhas de nc_registos em registos da API (com departamentos, causas, ações e estado calculado)."""
    hj = hj or hoje()
    if not linhas:
        return []
    ids = [r["id"] for r in linhas]
    deps, causas, acoes = {}, {}, {}
    todos = len(ids) > 50
    filtro, par = ("", ()) if todos else (" WHERE registo_id IN (%s)" % ",".join("?" * len(ids)), tuple(ids))
    for r in c.execute("SELECT registo_id, departamento FROM nc_registo_dep" + filtro + " ORDER BY departamento", par):
        deps.setdefault(r["registo_id"], []).append(r["departamento"])
    for r in c.execute("SELECT * FROM nc_causas" + filtro + " ORDER BY registo_id, ordem, id", par):
        causas.setdefault(r["registo_id"], []).append(r)
    for r in c.execute("SELECT * FROM nc_acoes" + filtro + " ORDER BY registo_id, ordem, id", par):
        acoes.setdefault(r["registo_id"], []).append(r)
    out = []
    for r in linhas:
        n = {"id": r["id"], "ref": r["ref"], "tipo": r["tipo_nome"], "tipoId": r["tipo_id"], "categoria": r["categoria"],
             "departamento": deps.get(r["id"], []), "arquivada": bool(r["arquivada"]), "legado": bool(r["so_identificacao"]), "origem": r["origem"] or "",
             "criadoPor": r["criado_por"] or "", "criadoEm": r["criado_em"] or "", "alteradoPor": r["alterado_por"] or "", "alteradoEm": r["alterado_em"] or ""}
        for k, (col, _t) in REG.items():
            v = r[col]
            n[k] = v if v is not None else ("" if _t != "n" else None)
        n.update(_extras_dict(r["extras"]))
        n["causas"] = []
        for x in causas.get(r["id"], []):
            o = {k: (x[col] if x[col] is not None else "") for k, (col, _t) in CAUSA.items()}
            o.update(_extras_dict(x["extras"]))
            n["causas"].append(o)
        n["acoes"] = []
        for x in acoes.get(r["id"], []):
            o = {k: (x[col] if x[col] is not None else ("" if _t != "n" else None)) for k, (col, _t) in ACAO.items()}
            o.update(_extras_dict(x["extras"]))
            n["acoes"].append(o)
        calc = calcular(n, hj)
        for a, ca in zip(n["acoes"], calc.pop("A")):
            a["e"], a["atraso"] = ca["e"], ca["atraso"]
        n["c"] = calc
        out.append(n)
    return out


def listar(c, u=None):
    """Todos os registos (o parâmetro `u` não é usado: fica por compatibilidade com quem o passa)."""
    return _montar(c, c.execute(_SQL_REG + " ORDER BY r.id").fetchall())


def assinatura(c, config, u=None):
    """Impressão digital barata dos dados das NC (contagens, última alteração, configuração e o dia de hoje, que muda os atrasos).
    O ecrã envia a que já tem: se for igual, o servidor responde «igual» em vez de reenviar todos os registos."""
    a = c.execute("SELECT COUNT(*), COALESCE(MAX(id),0), COALESCE(MAX(COALESCE(alterado_em, criado_em)),'') FROM nc_registos").fetchone()
    b = c.execute("SELECT COUNT(*), COALESCE(SUM(LENGTH(COALESCE(conclusao,''))),0) FROM nc_acoes").fetchone()
    d = c.execute("SELECT COUNT(*) FROM nc_causas").fetchone()
    base = json.dumps([list(a), list(b), list(d), config, hoje()], sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.md5(base.encode("utf-8")).hexdigest()


def obter(c, ref):
    r = c.execute(_SQL_REG + " WHERE r.ref=?", (ref,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Registo não encontrado.")
    return _montar(c, [r])[0]


def proxima_ref(c):
    """Próxima referência: os 2 últimos dígitos do ano de hoje, «_» e o próximo número livre desse ano (26_43 → 26_44…).
    Em cada ano novo a contagem recomeça (27_01, 27_02…) e não tem limite (27_100, 27_1000…)."""
    yy = hoje()[2:4]
    n = 0
    for r in c.execute("SELECT ref FROM nc_registos WHERE ref LIKE ?", (yy + "\\_%",)):
        m = re.fullmatch(r"%s_(\d+)" % yy, r["ref"])
        if m:
            n = max(n, int(m.group(1)))
    return "%s_%02d" % (yy, n + 1)


def historico(c, ref=None, limite=80, u=None):
    where, par = ("WHERE r.ref=?", (ref,)) if ref else ("", ())
    return [{"ref": r["ref"], "quando": r["quando"], "utilizador": r["utilizador"] or "", "texto": r["texto"]}
            for r in c.execute("SELECT h.quando, h.utilizador, h.texto, r.ref FROM nc_historico h JOIN nc_registos r ON r.id=h.registo_id %s "
                               "ORDER BY h.id DESC LIMIT %d" % (where, int(limite)), par)]


def resumo(c, u=None):
    """Números para o ecrã inicial (só registos não arquivados e com a ficha completa, isto é, que não são «Histórico»)."""
    L = [n for n in listar(c, u) if not n["arquivada"] and not n["legado"]]
    return {"abertos": sum(1 for n in L if n["c"]["e"] in ("Aberta", "Atrasada")), "atrasados": sum(1 for n in L if n["c"]["e"] == "Atrasada"),
            "acoesAtrasadas": sum(1 for n in L if not n["c"]["e"].startswith("Fechada") for a in n["acoes"] if a["e"] == "Atrasada"),
            "eficaciaAtrasada": sum(1 for n in L if n["c"]["vOver"] and not n["dataFecho"])}


# ---------------------------------------------------------------- escrita
def _editavel(n):
    """Só o que a pessoa pode editar (sem campos calculados), para comparar antes/depois."""
    e = {k: v for k, v in n.items() if k not in ("id", "c", "causas", "acoes", "tipoId", "categoria", "criadoPor", "criadoEm", "alteradoPor", "alteradoEm", "origem", "legado")}
    e["causas"] = [dict(x) for x in n["causas"]]
    e["acoes"] = [{k: v for k, v in a.items() if k not in ("e", "atraso")} for a in n["acoes"]]
    return e


def _texto_alteracao(antes, depois, rotulos):
    if antes is None:
        return "Registo criado"
    a, b = _editavel(antes), _editavel(depois)
    difs = [k for k in dict.fromkeys(list(a) + list(b)) if json.dumps(a.get(k, ""), sort_keys=True, ensure_ascii=False) != json.dumps(b.get(k, ""), sort_keys=True, ensure_ascii=False)]
    nomes = {"causas": "Causas", "acoes": "Ações", "arquivada": "Arquivo", "departamento": "Departamento / Sector"}
    return "Editado: " + ", ".join(rotulos.get(k) or nomes.get(k, k) for k in difs) if difs else "Guardado sem alterações"


def _escrever_filhos(c, rid, n, personalizados):
    c.execute("DELETE FROM nc_registo_dep WHERE registo_id=?", (rid,))
    for dep in n["departamento"]:
        c.execute("INSERT INTO nc_registo_dep(registo_id, departamento) VALUES(?,?)", (rid, dep))
    c.execute("DELETE FROM nc_causas WHERE registo_id=?", (rid,))
    for i, x in enumerate(n["causas"]):
        c.execute("INSERT INTO nc_causas(registo_id, ordem, n, m, descricao, colaborador, extras) VALUES(?,?,?,?,?,?,?)",
                  (rid, i, x["n"], x["m"], x["desc"], x["colab"], x["_extras"]))
    c.execute("DELETE FROM nc_acoes WHERE registo_id=?", (rid,))
    for i, a in enumerate(n["acoes"]):
        c.execute("INSERT INTO nc_acoes(registo_id, ordem, causa, tipo, descricao, custo, responsavel, prazo, conclusao, obs, extras) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                  (rid, i, a["causa"], a["tipo"], a["desc"], a["custo"], a["resp"], a["prazo"], a["conc"], a["obs"], a["_extras"]))


def _normalizar(c, d, cfg_campos):
    """Valida o que veio do formulário e devolve colunas (por chave) + causas + ações + departamentos + extras já tratados."""
    rot = {(x["k"], x["g"]): x["l"] for x in cfg_campos}
    pers = configuracao.chaves_personalizadas(c)
    cols = {k: _valor(d.get(k), t, rot.get((k, ""), k)) for k, (_col, t) in REG.items()}
    if cols["eficDecisao"] and cols["eficDecisao"] not in DECISOES:
        raise ErroHTTP(400, "Decisão da eficácia inválida.")
    deps = d.get("departamento") or []
    if not isinstance(deps, list):
        raise ErroHTTP(400, "Departamentos inválidos.")
    deps = list(dict.fromkeys(txt(x)[:100] for x in deps if txt(x)))
    causas, acoes = [], []
    for x in d.get("causas") or []:
        if not isinstance(x, dict):
            continue
        o = {k: _valor(x.get(k), t, rot.get((k, "causa"), k)) for k, (_col, t) in CAUSA.items()}
        o["_extras"] = _extras_json(x, pers, "causa")
        causas.append(o)
    for x in d.get("acoes") or []:
        if not isinstance(x, dict):
            continue
        o = {k: _valor(x.get(k), t, rot.get((k, "acao"), k)) for k, (_col, t) in ACAO.items()}
        o["_extras"] = _extras_json(x, pers, "acao")
        acoes.append(o)
    if len(causas) > 60 or len(acoes) > 100:
        raise ErroHTTP(400, "Demasiadas causas ou ações num só registo.")
    return cols, causas, acoes, deps, _extras_json(d, pers, ""), pers


def guardar(c, u, d, ref_url=None, pode_fecho=True, texto=None, origem=None, arquivada=None):
    """Cria (ref_url None) ou atualiza o registo. Sem «pode_fecho» as fases Eficácia e Fecho (e o arquivo) mantêm o que já estava gravado.
    «texto», «origem» e «arquivada» só os usa a importação (texto do histórico, de onde veio o registo e se já vem arquivado)."""
    cfg = configuracao.ler(c)
    ref = ref_url if ref_url else txt(d.get("ref"))
    if not _RE_REF.match(ref):
        raise ErroHTTP(400, "O Nº de referência deve ter o formato 25_24 (ano com 2 algarismos, «_» e o número).")
    tipos = {t["nome"]: t for t in cfg["tipos"]}
    tipo = txt(d.get("tipo"))
    antes = None
    if ref_url:
        antes = obter(c, ref)
    elif c.execute("SELECT 1 FROM nc_registos WHERE ref=?", (ref,)).fetchone():
        raise ErroHTTP(409, "Já existe um registo %s." % ref)
    if tipo not in tipos or (not tipos[tipo]["ativo"] and not (antes and antes["tipo"] == tipo)):
        raise ErroHTTP(400, "Escolha o tipo de registo.")
    cols, causas, acoes, deps, extras, pers = _normalizar(c, d, cfg["campos"])
    if antes and not pode_fecho:  # eficácia e fecho: só quem tem esse módulo em «editar»
        for k in FECHO:
            cols[k] = _valor(antes.get(k), REG[k][1], k)
        ext = _extras_dict(extras)
        sec_fecho = {x["k"] for x in cfg["campos"] if x["s"] in SECCOES_FECHO and not x["g"] and not x["sis"]}
        for k in sec_fecho:
            if k in antes and txt(antes[k]) != "":
                ext[k] = antes[k]
            else:
                ext.pop(k, None)
        extras = json.dumps(ext, ensure_ascii=False) if ext else None
    elif not antes and not pode_fecho:
        for k in FECHO:
            cols[k] = None
    quem, ts = u["username"], agora()
    valores = [cols[k] for k in REG]
    nomes = [REG[k][0] for k in REG]
    so_id = 1 if d.get("legado") else 0
    if antes is None:
        rid = c.execute("INSERT INTO nc_registos(ref, tipo_id, %s, extras, so_identificacao, arquivada, origem, criado_por, criado_em, alterado_por, alterado_em) "
                        "VALUES(?,?,%s,?,?,?,?,?,?,?,?)" % (",".join(nomes), ",".join("?" * len(nomes))),
                        [ref, tipos[tipo]["id"], *valores, extras, so_id, 1 if arquivada else 0, origem, quem, ts, quem, ts]).lastrowid
    else:
        rid = antes["id"]
        extra_sql, extra_par = "", []
        if arquivada is not None:
            extra_sql, extra_par = ", arquivada=?", [1 if arquivada else 0]
        c.execute("UPDATE nc_registos SET tipo_id=?, %s, extras=?, so_identificacao=?%s, alterado_por=?, alterado_em=? WHERE id=?" % (",".join(n + "=?" for n in nomes), extra_sql),
                  [tipos[tipo]["id"], *valores, extras, so_id, *extra_par, quem, ts, rid])
    _escrever_filhos(c, rid, {"departamento": deps, "causas": causas, "acoes": acoes}, pers)
    depois = obter(c, ref)
    texto = texto or _texto_alteracao(antes, depois, {x["k"]: x["l"] for x in cfg["campos"] if not x["g"]})
    c.execute("INSERT INTO nc_historico(registo_id, quando, utilizador, texto) VALUES(?,?,?,?)", (rid, ts, quem, texto))
    auditar(c, quem, "criar" if antes is None else "alterar", "nc_registo", rid, ref, texto)
    return depois


def _mudar(c, u, ref, colunas, texto, acao_aud="alterar"):
    r = c.execute("SELECT id FROM nc_registos WHERE ref=?", (ref,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Registo não encontrado.")
    ts = agora()
    sets = ",".join(k + "=?" for k in colunas)
    c.execute("UPDATE nc_registos SET %s, alterado_por=?, alterado_em=? WHERE id=?" % sets, [*colunas.values(), u["username"], ts, r["id"]])
    c.execute("INSERT INTO nc_historico(registo_id, quando, utilizador, texto) VALUES(?,?,?,?)", (r["id"], ts, u["username"], texto))
    auditar(c, u["username"], acao_aud, "nc_registo", r["id"], ref, texto)
    return r["id"]


def concluir_acao(c, u, ref, i):
    """Marca a ação n.º i (a partir de 0) como concluída hoje."""
    r = c.execute("SELECT id FROM nc_registos WHERE ref=?", (ref,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Registo não encontrado.")
    a = c.execute("SELECT id, conclusao FROM nc_acoes WHERE registo_id=? ORDER BY ordem, id LIMIT 1 OFFSET ?", (r["id"], int(i))).fetchone()
    if not a:
        raise ErroHTTP(404, "Ação não encontrada.")
    if a["conclusao"]:
        raise ErroHTTP(400, "Essa ação já está concluída.")
    ts = agora()
    c.execute("UPDATE nc_acoes SET conclusao=? WHERE id=?", (hoje(), a["id"]))
    c.execute("UPDATE nc_registos SET alterado_por=?, alterado_em=? WHERE id=?", (u["username"], ts, r["id"]))
    texto = "Ação %d concluída" % (int(i) + 1)
    c.execute("INSERT INTO nc_historico(registo_id, quando, utilizador, texto) VALUES(?,?,?,?)", (r["id"], ts, u["username"], texto))
    auditar(c, u["username"], "alterar", "nc_registo", r["id"], ref, texto)
    return obter(c, ref)


_VAZIO = (None, "", [])
_SO_AO_FECHAR = ("ref", "tipo", "dataFecho")  # a referência e o tipo já existem; a data de fecho é posta pelo próprio fecho


def em_falta(c, n):
    """O que ainda falta preencher para se poder fechar o registo: todos os campos obrigatórios (da configuração) que aparecem no
    tipo do registo, em todas as fases, e pelo menos uma linha em cada fase de linhas (Causas, Ações) que tenha campos obrigatórios.
    Devolve a lista de frases («Fase › Campo»)."""
    falta = []
    campos = [x for x in configuracao.campos(c) if x["o"] and (not x["tp"] or n["tipo"] in x["tp"])]
    for x in campos:
        if not x["g"] and x["k"] not in _SO_AO_FECHAR and n.get(x["k"]) in _VAZIO:
            falta.append("%s › %s" % (x["s"], x["l"]))
    for grupo, chave, nome, um in (("causa", "causas", "Causas", "Causa"), ("acao", "acoes", "Ações", "Ação")):
        cs = [x for x in campos if x["g"] == grupo]
        if not cs:
            continue
        linhas = n.get(chave) or []
        if not linhas:
            falta.append("%s › registe pelo menos %s" % (nome, "uma causa" if grupo == "causa" else "uma ação"))
        for i, ln in enumerate(linhas, 1):
            for x in cs:
                if ln.get(x["k"]) in _VAZIO:
                    falta.append("%s %d › %s" % (um, i, x["l"]))
    if not n["acoes"] and not any(f.startswith("Ações") for f in falta):
        falta.append("Ações › registe pelo menos uma ação")
    for i, a in enumerate(n["acoes"], 1):
        if not a.get("conc") and not any(f.startswith("Ação %d › " % i) and "conclusão" in f.lower() for f in falta):
            falta.append("Ação %d › data de conclusão (ação por concluir)" % i)
    if not n.get("eficDecisao") and not any("Decisão" in f for f in falta):
        falta.append("Eficácia › Decisão")
    return falta


def fechar(c, u, ref):
    """Fecha o registo (data de fecho = hoje). Só fecha com tudo preenchido: se faltar algo, recusa e diz o quê."""
    n = obter(c, ref)
    if n["dataFecho"]:
        raise ErroHTTP(400, "Este registo já está fechado.")
    falta = em_falta(c, n)
    if falta:
        raise ErroHTTP(409, "Não é possível fechar o registo %s. Falta preencher:\n" % ref + "\n".join("• " + f for f in falta))
    _mudar(c, u, ref, {"data_fecho": hoje()}, "Registo fechado")
    return obter(c, ref)


def arquivar(c, u, ref, arquivar=True):
    _mudar(c, u, ref, {"arquivada": 1 if arquivar else 0}, "Arquivado" if arquivar else "Restaurado")
    return obter(c, ref)


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora

