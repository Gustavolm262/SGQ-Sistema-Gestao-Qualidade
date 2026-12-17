"""Orçamentação › leitura: tudo o que o ecrã precisa (lista, painel, ficha de um orçamento, parâmetros e configuração dos avisos).
A escrita está em registos.py; os cálculos em calculo.py (o ecrã só mostra)."""

import datetime
import hashlib
import json

from sgq.comum.ajudas_modulo import json_ou, meta_get, pessoas_ativas
from sgq.orcamentacao import base as B
from sgq.orcamentacao import calculo as K
from sgq.orcamentacao.perfis import PERFIS
from sgq.orcamentacao.permissoes import edita_custos, pode_apagar, pode_criar, ve_custos

ESTADOS = ("Em elaboração", "Enviado", "Adjudicado", "Não adjudicado", "Substituído")
FECHADOS = ("Enviado", "Adjudicado", "Não adjudicado", "Substituído")  # com estes estados o conteúdo do orçamento fica bloqueado (só se muda o estado)
CAMPOS_CUSTO = ("marg", "ov", "cc", "custo", "aqm", "pm")  # campos de linha que só quem vê os custos pode ver (também no histórico)
DIAS_AVISO_PADRAO = 7
CHAVE_PARAM = "orc_parametros"
CHAVE_AVISOS = "orc_avisos"


# ---------------------------------------------------------------- estrutura (constantes que o ecrã usa para desenhar listas e formulários)
def estrutura():
    return {"caps": B.CAPS, "fabn": B.FABN, "matn": B.MATN, "mapa": B.MAPA, "trn": B.TRN, "prodn": B.PRODN, "caln": B.CALN, "unidades": B.UNIDADES, "desc": B.DESC,
            "lbl": B.LBL, "apoio": B.APOIO, "notas": B.NOTAS, "cond": B.COND, "capt": B.CAPT, "pg": B.PG, "spec": B.SPEC, "estados": list(ESTADOS),
            "perfis": [[n, kg, m2] for n, kg, m2 in PERFIS]}


# ---------------------------------------------------------------- parâmetros e avisos
def parametros(c):
    return K.fundir(json_ou(meta_get(c, CHAVE_PARAM, ""), None))


def parametros_completos(c):
    """Parâmetros para a página de parâmetros: os de cálculo + os adicionais (grupos e parâmetros livres) + a folha de apoio."""
    p = parametros(c)
    try:
        guardados = json.loads(meta_get(c, CHAVE_PARAM, "") or "{}") or {}
    except ValueError:
        guardados = {}
    p["custom"] = guardados.get("custom") if isinstance(guardados.get("custom"), list) else []
    p["cgrupos"] = guardados.get("cgrupos") if isinstance(guardados.get("cgrupos"), list) else []
    p["apoio"] = guardados.get("apoio") if isinstance(guardados.get("apoio"), dict) else {}
    return p


def hash_parametros(P):
    """Impressão digital dos parâmetros que entram no cálculo (não conta a folha de apoio nem os parâmetros adicionais, que não calculam nada)."""
    base = {k: v for k, v in P.items() if k not in ("custom", "cgrupos", "apoio")}
    return hashlib.sha1(json.dumps(base, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def config(c):
    g = json_ou(meta_get(c, CHAVE_AVISOS, ""), {}) or {}
    try:
        dias = max(0, min(365, int(g.get("diasAntes", DIAS_AVISO_PADRAO))))
    except (TypeError, ValueError):
        dias = DIAS_AVISO_PADRAO
    dest = [int(x) for x in (g.get("destinatariosIds") or []) if str(x).isdigit()]
    return {"alertasAtivos": g.get("alertasAtivos", True) is not False, "avisarValidade": g.get("avisarValidade", True) is not False,
            "avisarOrcamentista": g.get("avisarOrcamentista", True) is not False, "diasAntes": dias, "destinatariosIds": dest,
            "ultimoAlerta": meta_get(c, "orc_alerta_dia", ""), "pessoas": pessoas_ativas(c)}


# ---------------------------------------------------------------- orçamentos
def _cabecalho(r, com_img=False):
    d = {"id": r["id"], "num": r["num"], "rev": r["rev"], "cliente": r["cliente"] or "", "obra": r["obra"] or "", "local": r["local"] or "", "data": r["data"],
         "pessoaId": r["pessoa_id"], "por": r["por"] or "", "km": r["km"], "esq": r["esq"], "exc": r["exc"], "extra": r["extra"] or "", "valid": r["valid"],
         "montSel": r["mont_sel"], "contacto": r["contacto"] or "", "email": r["email"] or "", "prazoSem": r["prazo_sem"], "pag": r["pag"] or "", "desc": r["descr"] or "",
         "sec": json_ou(r["sec"], {}), "sp": json_ou(r["sp"], {}), "estado": r["estado"], "ajustes": json_ou(r["ajustes"], {}), "criadoPor": r["criado_por"] or "", "criadoEm": r["criado_em"] or "",
         "alteradoPor": r["alterado_por"] or "", "alteradoEm": r["alterado_em"] or "", "versao": "%s#%s" % (r["alterado_em"] or r["criado_em"] or "", r["ver"] or 0)}
    if com_img:
        d["img"] = r["img"] or ""
    return d


def linhas(c, orc_id):
    out = []
    for r in c.execute("SELECT id, dados FROM orc_linhas WHERE orc_id=? ORDER BY ordem, id", (orc_id,)):
        l = json_ou(r["dados"], {})
        l["id"] = r["id"]
        out.append(l)
    return out


def _sem_custos(calc):
    """Tira o que revela custos e margens (para quem não tem o módulo de custos)."""
    for k in calc["linhas"].values():
        for x in ("c", "custo", "mg", "imp", "ng"):
            k.pop(x, None)
    for x in ("cost", "margem", "margemPerc", "tt", "somaTt"):
        calc.pop(x, None)
    return calc


def ficha(c, u, id_):
    r = c.execute("SELECT * FROM orc_orcamentos WHERE id=?", (id_,)).fetchone()
    if not r:
        return None
    o = _cabecalho(r, True)
    o["lines"] = linhas(c, id_)
    calc = K.calcular(o, parametros(c))
    if not ve_custos(u):
        _sem_custos(calc)
        for l in o["lines"]:
            l.pop("ov", None)
            l.pop("cc", None)
            l.pop("marg", None)
    o["calc"] = calc
    P = parametros(c)
    o["fotoPar"] = {"mudou": bool(r["par_hash"]) and r["par_hash"] != hash_parametros(P), "total": r["total_env"], "em": r["par_em"] or ""} if r["par_hash"] else None
    o["historico"] = historico(c, id_, ve_custos(u))
    return o


def historico(c, orc_id, com_custos, limite=300):
    """O que mudou no orçamento, do mais recente para o mais antigo. Sem acesso aos custos, as linhas que mostram custos ou margens não aparecem."""
    out = []
    for r in c.execute("SELECT em, por, acao, campo, antes, depois FROM orc_historico WHERE orc_id=? ORDER BY id DESC LIMIT ?", (orc_id, limite + 200)):
        if not com_custos and (r["campo"] or "").split(": ")[-1] in ("Margem", "Valores manuais", "Calculadora", "Custo unitário", "Preço de aquisição", "Preço do material"):
            continue
        out.append({"em": r["em"], "por": r["por"] or "", "acao": r["acao"], "campo": r["campo"] or "", "antes": r["antes"] or "", "depois": r["depois"] or ""})
    return out[:limite]


def resumo(c, u, r, P, ls=None):
    """Uma linha da lista: cabeçalho + totais (sem as linhas). «ls» = as linhas já lidas (a lista lê-as todas de uma vez)."""
    o = _cabecalho(r)
    if ls is None:
        ls = linhas(c, r["id"])
    o["lines"] = ls
    k = K.calcular(o, P)
    hoje = datetime.date.today()
    v = datetime.date.fromisoformat(k["validade"]) if k["validade"] else None
    out = dict(o)
    out.pop("lines")
    out["parMudou"] = bool(r["par_hash"]) and r["par_hash"] != hash_parametros(P)
    out.update({"nLinhas": len(ls), "kg": k["C"]["kg"], "m2": k["C"]["m2"], "total": k["T"], "validade": k["validade"], "diasValidade": (v - hoje).days if v else None})
    if ve_custos(u):
        out.update({"custo": k["cost"], "margemPerc": k["margemPerc"]})
    return out


def lista(c, u):
    """Todos os orçamentos, com totais. Lê as linhas de todos de uma vez (uma só consulta) e marca «ultima» na revisão mais recente de cada Nº."""
    P = parametros(c)
    por = {}
    for r in c.execute("SELECT orc_id, id, dados FROM orc_linhas ORDER BY orc_id, ordem, id"):
        l = json_ou(r["dados"], {})
        l["id"] = r["id"]
        por.setdefault(r["orc_id"], []).append(l)
    rows = list(c.execute("SELECT * FROM orc_orcamentos ORDER BY data DESC, num DESC, rev DESC, id DESC"))
    maxrev = {}
    for r in rows:
        k = (r["num"] or "").lower()
        maxrev[k] = max(maxrev.get(k, -1), r["rev"])
    out = []
    for r in rows:
        x = resumo(c, u, r, P, por.get(r["id"], []))
        x["ultima"] = r["rev"] == maxrev[(r["num"] or "").lower()]
        out.append(x)
    return out


def painel(lst, dias):
    """Contagens e valores por estado, por ano e o que está a expirar (o painel e o ecrã inicial).
    Conta só a última revisão de cada Nº: uma obra com 3 revisões é um orçamento, não três."""
    por = {e: {"n": 0, "valor": 0.0} for e in ESTADOS}
    anos = {}
    expirar, expirados = [], []
    for o in lst:
        if not o.get("ultima", True):
            continue
        por[o["estado"]]["n"] += 1
        por[o["estado"]]["valor"] += o["total"]
        a = anos.setdefault(o["data"][:4], {"ano": int(o["data"][:4]), "n": 0, "enviados": 0, "adjudicados": 0, "naoAdjudicados": 0, "valor": 0.0, "valorAdjudicado": 0.0})
        a["n"] += 1
        a["valor"] += o["total"]
        if o["estado"] not in ("Em elaboração", "Substituído"):
            a["enviados"] += 1
        if o["estado"] == "Adjudicado":
            a["adjudicados"] += 1
            a["valorAdjudicado"] += o["total"]
        if o["estado"] == "Não adjudicado":
            a["naoAdjudicados"] += 1
        if o["estado"] in ("Em elaboração", "Enviado") and o["diasValidade"] is not None:
            if o["diasValidade"] < 0:
                expirados.append(o["id"])
            elif o["diasValidade"] <= dias:
                expirar.append(o["id"])
    for a in anos.values():
        dec = a["adjudicados"] + a["naoAdjudicados"]
        a["taxa"] = round(a["adjudicados"] / dec * 100) if dec else None
    return {"porEstado": por, "anos": sorted(anos.values(), key=lambda x: -x["ano"]), "expirar": expirar, "expirados": expirados, "total": sum(1 for o in lst if o.get("ultima", True))}


def _pessoa_pre(c, pid):
    """O «pessoaId» da conta (ligado em Pessoas) só serve de Orçamentista pré-selecionado em «Novo orçamento» se essa pessoa
    pertencer a um setor com acesso à Orçamentação — a mesma regra de pessoa_valida() (sgq/comum/ajudas_modulo.py), mas sem
    rejeitar: só não sugere, para «Criar» nunca recusar logo de início o valor que a própria tela já tinha posto por omissão."""
    if not pid or not c.execute("SELECT 1 FROM setores").fetchone():
        return pid
    r = c.execute("SELECT s.vis_orc AS vis FROM pessoas p LEFT JOIN setores s ON s.id=p.setor_id WHERE p.id=?", (pid,)).fetchone()
    return pid if r and r["vis"] else None


def tudo(c, u):
    cfg = config(c)
    lst = lista(c, u)
    pn = painel(lst, cfg["diasAntes"])
    return {"orcamentos": lst, "painel": pn, "diasAviso": cfg["diasAntes"], "pessoas": pessoas_ativas(c), "estados": list(ESTADOS),
            "pode": {"criar": pode_criar(u), "apagar": pode_apagar(u), "custos": ve_custos(u), "editarCustos": edita_custos(u)}, "pessoaId": _pessoa_pre(c, u.get("pessoaId")),
            "kpis": kpis_de(pn)}


def kpis_de(p):
    return {"enviados": p["porEstado"]["Enviado"]["n"], "aExpirar": len(p["expirar"]) + len(p["expirados"]), "emElaboracao": p["porEstado"]["Em elaboração"]["n"]}


def kpis_inicio(c, u):
    """Para o ecrã inicial: orçamentos enviados à espera de resposta e a expirar."""
    cfg = config(c)
    p = painel(lista(c, u), cfg["diasAntes"])
    return {"enviados": p["porEstado"]["Enviado"]["n"], "aExpirar": len(p["expirar"]) + len(p["expirados"]), "emElaboracao": p["porEstado"]["Em elaboração"]["n"]}
