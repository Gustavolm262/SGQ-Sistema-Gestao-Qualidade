"""Listas configuráveis (tipos de documento, estados, …): validar, ler, gravar e ver onde estão em uso."""

import json


# ---------------------------------------------------------------- listas editáveis (tipos e estados)
LISTAS_PADRAO = {
    "tiposDoc": ["Manual", "Política", "Procedimento (PGQ/PGA)", "Instrução de trabalho", "Plano", "Registo", "Impressos", "Documento externo"],
    "estadosDoc": ["A criar", "Rascunho", "Em revisão", "Em vigor", "Obsoleto"],
    "tiposTarefa": ["Revisão de documento", "Auditoria interna", "Formação", "Calibração", "Ação corretiva", "Revisão pela gestão", "Outra"],
    "estadosTarefa": ["Por iniciar", "Em curso", "Concluída"],
}

# valores que o programa usa (contas de cobertura, painéis, criação automática…): não se podem tirar nem renomear
LISTAS_FIXAS = {"tiposDoc": [], "estadosDoc": ["A criar", "Em vigor", "Obsoleto"], "tiposTarefa": [], "estadosTarefa": ["Por iniciar", "Em curso", "Concluída"]}

LISTAS_NOMES = {"tiposDoc": "Tipos de documento", "estadosDoc": "Estados de documento", "tiposTarefa": "Tipos de tarefa", "estadosTarefa": "Estados de tarefa"}

_LISTA_COL = {"tiposDoc": ("documentos", "tipo"), "estadosDoc": ("documentos", "estado"),
              "tiposTarefa": ("tarefas", "tipo"), "estadosTarefa": ("tarefas", "estado")}


def validar_listas(d):
    d = d if isinstance(d, dict) else {}
    out = {}
    for k, padrao in LISTAS_PADRAO.items():
        if k not in d:
            out[k] = list(padrao)
            continue
        itens, vistos = [], set()
        if not isinstance(d[k], list) or len(d[k]) > 40:
            raise ValueError("«%s»: no máximo 40 valores." % LISTAS_NOMES[k])
        for x in d[k]:
            t = " ".join(_txt(x).split())
            if not t:
                continue
            if len(t) > 60:
                raise ValueError("«%s»: cada valor pode ter no máximo 60 caracteres." % LISTAS_NOMES[k])
            if t.lower() in vistos:
                raise ValueError("«%s»: o valor «%s» está repetido." % (LISTAS_NOMES[k], t))
            vistos.add(t.lower())
            itens.append(t)
        faltam = [f for f in LISTAS_FIXAS[k] if f not in itens]
        if faltam:
            raise ValueError("«%s» tem de manter: %s." % (LISTAS_NOMES[k], ", ".join(faltam)))
        if not itens:
            raise ValueError("«%s» não pode ficar vazia." % LISTAS_NOMES[k])
        out[k] = itens
    return out


def ler_listas(c):
    try:
        r = c.execute("SELECT valor FROM meta WHERE chave='listas'").fetchone()
        return validar_listas(json.loads(r[0])) if r else validar_listas({})
    except (ValueError, TypeError):
        return validar_listas({})


def usos_listas(c):
    out = {}
    for k, (tab, col) in _LISTA_COL.items():
        out[k] = {(r[0] or ""): r[1] for r in c.execute("SELECT %s, COUNT(*) FROM %s GROUP BY %s" % (col, tab, col))}
    return out


def gravar_listas(c, u, d):
    novo = validar_listas(d.get("listas"))
    ren = d.get("renomear") if isinstance(d.get("renomear"), dict) else {}
    with c:
        antes = ler_listas(c)
        mudou_dados = False
        for k, mapa in ren.items():
            if k not in _LISTA_COL or not isinstance(mapa, dict):
                continue
            tab, col = _LISTA_COL[k]
            for velho, nome in mapa.items():
                nome = " ".join(_txt(nome).split())
                if velho in LISTAS_FIXAS[k] or nome not in novo[k] or velho == nome:
                    continue
                n = c.execute("UPDATE %s SET %s=? WHERE %s=?" % (tab, col, col), (nome, velho)).rowcount
                mudou_dados |= bool(n)
                auditar(c, u["username"], "alterar", "listas", None, LISTAS_NOMES[k], json.dumps({"Renomeado": [velho, nome + " (%d registo(s))" % n]}, ensure_ascii=False))
        _meta(c, "listas", json.dumps(novo, ensure_ascii=False))
        difs = {LISTAS_NOMES[k]: [", ".join(antes[k]), ", ".join(novo[k])] for k in novo if antes[k] != novo[k]}
        if difs:
            auditar(c, u["username"], "alterar", "listas", None, "Listas (tipos e estados)", json.dumps(difs, ensure_ascii=False))
        if difs or mudou_dados:
            _bump(c)
    return {"listas": novo, "usos": usos_listas(c)}


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.documental.normas import _bump
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.util import _txt
