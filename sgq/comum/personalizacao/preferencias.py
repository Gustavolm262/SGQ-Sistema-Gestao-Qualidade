"""Preferências de cada utilizador (colunas visíveis, filtros, …)."""

import json
import re


PREF_COLS_DOC = {"tipo", "resp", "ver", "est", "normas"}


def _ler_pref(txt):
    """Preferências de cada utilizador (tema, colunas escondidas…), guardadas como JSON."""
    try:
        d = json.loads(txt or "{}")
    except ValueError:
        d = {}
    return d if isinstance(d, dict) else {}


def gravar_pref(c, u, d):
    """Junta as preferências recebidas às do utilizador (só aceita chaves e valores conhecidos)."""
    pref = _ler_pref(c.execute("SELECT preferencias FROM utilizadores WHERE id=?", (u["id"],)).fetchone()[0])
    if "tema" in d:
        if d["tema"] not in ("auto", "claro", "escuro"):
            raise ValueError("Tema inválido.")
        pref["tema"] = d["tema"]
    if "favoritos" in d:   # módulos e abas favoritos: lista de chaves curtas («doc», «t:docs»…)
        f = d["favoritos"]
        if not isinstance(f, list) or len(f) > 80 or any(not isinstance(x, str) or not re.match(r"^[a-z0-9_:]{1,30}$", x) for x in f):
            raise ValueError("Favoritos inválidos.")
        pref["favoritos"] = list(dict.fromkeys(f))
    if "guiaVisto" in d:
        if not isinstance(d["guiaVisto"], bool):
            raise ValueError("Valor inválido.")
        pref["guiaVisto"] = d["guiaVisto"]  # o guia de primeiro acesso já foi visto (ou saltado) por esta pessoa
    if "porPagina" in d:
        if d["porPagina"] not in (10, 25, 50, 100) or isinstance(d["porPagina"], bool):
            raise ValueError("Itens por página inválidos (10, 25, 50 ou 100).")
        pref["porPagina"] = d["porPagina"]
    if "porPaginaGq" in d:  # Documentos e Matriz de conformidade: 20, 50 ou 100
        if d["porPaginaGq"] not in (20, 50, 100) or isinstance(d["porPaginaGq"], bool):
            raise ValueError("Itens por página inválidos (15, 30, 50 ou 100).")
        pref["porPaginaGq"] = d["porPaginaGq"]
    if "colsDocs" in d:
        cols = d["colsDocs"]
        if not isinstance(cols, list) or any(x not in PREF_COLS_DOC for x in cols):
            raise ValueError("Colunas inválidas.")
        pref["colsDocs"] = sorted(set(cols))
    if "cols" in d:  # colunas de cada lista: {lista: {"chaves": [...]} | {"cenario": id} | null (repor o padrão)}
        cols = d["cols"]
        if not isinstance(cols, dict) or len(cols) > 40:
            raise ValueError("Colunas inválidas.")
        atual = pref.get("cols") if isinstance(pref.get("cols"), dict) else {}
        for lista, v in cols.items():
            if not isinstance(lista, str) or not re.match(r"^[a-z][a-z0-9_]{1,30}$", lista):
                raise ValueError("Lista inválida.")
            if v is None:
                atual.pop(lista, None)
            elif isinstance(v, dict) and isinstance(v.get("chaves"), list) and 0 < len(v["chaves"]) <= 80 and all(isinstance(k, str) and 0 < len(k) <= 80 for k in v["chaves"]):
                atual[lista] = {"chaves": list(dict.fromkeys(v["chaves"]))}
            elif isinstance(v, dict) and isinstance(v.get("cenario"), int) and not isinstance(v.get("cenario"), bool):
                atual[lista] = {"cenario": v["cenario"]}
            else:
                raise ValueError("Colunas inválidas.")
        pref["cols"] = atual
    with c:
        c.execute("UPDATE utilizadores SET preferencias=? WHERE id=?", (json.dumps(pref, ensure_ascii=False), u["id"]))
    return pref
