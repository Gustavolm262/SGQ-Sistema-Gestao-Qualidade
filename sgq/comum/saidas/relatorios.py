"""Relatórios personalizados (desenhador): modelos, permissões, dados de cada pipeline (documental e materiais) e resolução de códigos."""

import datetime
import json
import re
from sgq.nucleo import bd


# ------------------------------------------------------------------ RELATÓRIOS PERSONALIZADOS (Máquinas › Equipamentos › Relatórios)
REL_BANDAS = ("tit", "cab", "gh", "det", "gf", "res")

REL_TIPOS_ITEM = ("text", "field", "img", "line", "rect", "qr", "barcode", "sys")

REL_PIPES = {
    "materiais": ("Materiais (stock)", "eqmt", [("codigo", "Código", "t"), ("nome", "Nome do material", "t"), ("grupo", "Família", "t"), ("familia", "Grupo", "t"),
                  ("unidade", "Unidade", "t"), ("qtd", "Quantidade (un. base)", "n"), ("qtd_kg", "Quantidade (kg)", "n"),
                  ("custo", "Custo unitário", "n"), ("valor_stock", "Valor em stock", "n"), ("fornecedor", "Fornecedor", "t"), ("local", "Localização", "t"),
                  ("ativo", "Ativo", "t"), ("situacao", "Situação do stock", "t"), ("cod_qr", "Código QR (valor)", "t"), ("cod_barras", "Código de barras (valor)", "t")]),
    "movimentos": ("Movimentos de stock", "eqmt", [("data", "Data", "d"), ("tipo", "Tipo", "t"), ("material", "Material", "t"), ("codigo", "Código do material", "t"),
                   ("grupo", "Família", "t"), ("familia", "Grupo", "t"), ("qtd", "Quantidade", "n"), ("unidade", "Unidade", "t"), ("saldo", "Saldo", "n"),
                   ("custo", "Custo unitário", "n"), ("valor", "Valor", "n"), ("motivo", "Motivo", "t"), ("usuario", "Utilizador", "t"), ("equipamento", "Equipamento", "t"), ("fornecedor", "Fornecedor", "t"), ("documento", "Documento", "t")]),
    "equipamentos": ("Equipamentos", "eqeq", [("codigo", "Código", "t"), ("descricao", "Descrição", "t"), ("marca", "Marca", "t"), ("serie", "Nº de série", "t"),
                     ("local", "Localização", "t"), ("area", "Setor", "t"), ("responsavel", "Responsável", "t"), ("ativo", "Ativo", "t"), ("foto", "Foto", "i"),
                     ("cod_qr", "Código QR (valor)", "t"), ("lig_qr", "Ligação ao programa (para o QR abrir a ficha)", "t"), ("cod_barras", "Código de barras (valor)", "t")]),
    "intervencoes": ("Intervenções concluídas", "equ", [("equipamento", "Equipamento (código)", "t"), ("descricao_eq", "Descrição do equipamento", "t"), ("data", "Data", "d"),
                     ("tipo", "Tipo", "t"), ("verificacoes", "Intervenções preventivas feitas", "t"), ("quem", "Quem executou", "t"), ("duracao_min", "Duração (min)", "n"),
                     ("materiais", "Materiais usados", "t"), ("obs", "Observações", "t")]),
}


REL_MOD_PIPES = {"maq": ("materiais", "movimentos", "equipamentos", "intervencoes"),
                 "doc": ("documentos", "tarefas", "requisitos", "matriz", "normas", "anexos"),
                 "rmm": ("rmm_equip", "rmm_cal"), "sol": ("sol_cert", "sol_eps"), "ge": ("ge_ind", "ge_obj", "ge_ris"), "aut": ("aut_prog", "aut_cons", "aut_efic", "aut_lac")}

REL_PIPES.update({k: (n, m, f) for k, (n, m, f) in __import__("sgq.rmm.relatorio", fromlist=["PIPES"]).PIPES.items()})
REL_PIPES.update({k: (n, m, f) for k, (n, m, f) in __import__("sgq.soldadura.relatorio", fromlist=["PIPES"]).PIPES.items()})
REL_PIPES.update({k: (n, m, f) for k, (n, m, f) in __import__("sgq.estrategica.relatorio", fromlist=["PIPES"]).PIPES.items()})
REL_PIPES.update({k: (n, m, f) for k, (n, m, f) in __import__("sgq.auditorias.relatorio", fromlist=["PIPES"]).PIPES.items()})
REL_PIPES.update({
    "documentos": ("Documentos", "docs", [("codigo", "Código", "t"), ("titulo", "Título", "t"), ("tipo", "Tipo", "t"), ("responsavel", "Responsável", "t"), ("versao", "Versão", "t"),
                   ("aprovacao", "Data de aprovação", "d"), ("revisao", "Próxima revisão", "d"), ("estado", "Estado", "t"), ("obrigacao", "Obrigação", "t"),
                   ("localizacao", "Localização", "t"), ("normas", "Normas cobertas", "t"), ("requisitos", "Requisitos cobertos", "t"), ("n_requisitos", "Nº de requisitos", "n"),
                   ("n_anexos", "Nº de anexos", "n"), ("dias_revisao", "Dias até à revisão", "n"), ("situacao_revisao", "Situação da revisão", "t"),
                   ("criado_por", "Criado por", "t"), ("criado_em", "Criado em", "d"), ("alterado_por", "Alterado por", "t"), ("alterado_em", "Alterado em", "d"),
                   ("cod_qr", "Código QR (valor)", "t"), ("cod_barras", "Código de barras (valor)", "t")]),
    "tarefas": ("Planeamento (tarefas)", "plan", [("id", "Referência", "t"), ("titulo", "Título", "t"), ("tipo", "Tipo", "t"), ("area", "Setor", "t"), ("documentos", "Documentos ligados", "t"),
                ("responsavel", "Responsável", "t"), ("prazo", "Prazo", "d"), ("estado", "Estado", "t"), ("dias_prazo", "Dias até ao prazo", "n"), ("situacao", "Situação do prazo", "t"),
                ("periodicidade", "Periodicidade", "t"), ("n_anexos", "Nº de anexos", "n"), ("n_comentarios", "Nº de comentários", "n"),
                ("criado_por", "Criado por", "t"), ("criado_em", "Criado em", "d"), ("alterado_por", "Alterado por", "t"), ("alterado_em", "Alterado em", "d")]),
    "requisitos": ("Requisitos (matriz de conformidade)", "req", [("norma", "Norma", "t"), ("edicao", "Edição da norma", "t"), ("codigo", "Código do requisito", "t"), ("titulo", "Requisito", "t"),
                   ("nota", "Nota", "t"), ("n_documentos", "Nº de documentos", "n"), ("documentos", "Documentos que o cobrem", "t"), ("cobertura", "Cobertura", "t")]),
    "matriz": ("Matriz: documento × requisito", "req", [("norma", "Norma", "t"), ("requisito", "Código do requisito", "t"), ("requisito_titulo", "Requisito", "t"), ("doc_codigo", "Código do documento", "t"),
               ("doc_titulo", "Título do documento", "t"), ("doc_tipo", "Tipo do documento", "t"), ("doc_estado", "Estado do documento", "t"), ("doc_responsavel", "Responsável", "t"),
               ("doc_versao", "Versão", "t")]),
    "normas": ("Normas", "nor", [("norma", "Norma", "t"), ("edicao", "Edição", "t"), ("prazos", "Prazos", "t"), ("acao", "Ação", "t"), ("n_requisitos", "Nº de requisitos", "n"),
              ("n_cobertos", "Requisitos cobertos", "n"), ("cobertura_pct", "Cobertura (%)", "n"), ("n_anexos", "Nº de ficheiros da norma", "n")]),
    "anexos": ("Anexos dos documentos", "docs", [("doc_codigo", "Código do documento", "t"), ("doc_titulo", "Título do documento", "t"), ("ficheiro", "Ficheiro", "t"), ("tipo_ficheiro", "Tipo de ficheiro", "t"),
               ("tamanho_kb", "Tamanho (KB)", "n"), ("versao_n", "Nº da versão", "n"), ("data", "Data", "d"), ("criado_por", "Enviado por", "t"), ("nota", "Nota da versão", "t")]),
})


def _rel_permitido(u, pipe):
    return nivel_modulo(u, REL_PIPES[pipe][1]) != "nada"


def rel_pipelines(u, modulo="maq"):
    return [{"id": k, "n": REL_PIPES[k][0], "campos": [{"k": a, "l": b, "t": t} for a, b, t in REL_PIPES[k][2]]} for k in REL_MOD_PIPES.get(modulo, ()) if _rel_permitido(u, k)]


def rel_pode_gerir(u, modulo):
    """Quem pode criar, editar e apagar modelos: quem tem «Pode editar» em Relatórios (de Máquinas, da gestão documental ou do RMM)."""
    if modulo == "rmm":
        return nivel_modulo(u, "rmm") == "editar"
    if modulo == "sol":
        return nivel_modulo(u, "solrel") == "editar" and nivel_modulo(u, "sol") != "nada"
    if modulo == "ge":
        return nivel_modulo(u, "gerel") == "editar" and nivel_modulo(u, "ge") != "nada"
    if modulo == "aut":
        return nivel_modulo(u, "autrel") == "editar" and nivel_modulo(u, "aut") != "nada"
    if modulo == "maq":
        return pode_gerir_equip(u) or nivel_modulo(u, "eqrel") == "editar"
    return nivel_modulo(u, "docrel") == "editar"


def rel_pode_ver(u, modulo):
    if modulo == "rmm":
        return nivel_modulo(u, "rmm") != "nada"
    if modulo == "sol":
        return nivel_modulo(u, "solrel") != "nada" and nivel_modulo(u, "sol") != "nada"
    if modulo == "ge":
        return nivel_modulo(u, "gerel") != "nada" and nivel_modulo(u, "ge") != "nada"
    if modulo == "aut":
        return nivel_modulo(u, "autrel") != "nada" and nivel_modulo(u, "aut") != "nada"
    if modulo == "maq":
        return nivel_modulo(u, "equ") != "nada" and (pode_gerir_equip(u) or nivel_modulo(u, "eqrel") != "nada")
    return nivel_modulo(u, "docrel") != "nada"


def _dias(s):
    """Dias entre hoje e uma data AAAA-MM-DD (None se a data não for válida)."""
    try:
        return (datetime.datetime.strptime(str(s)[:10], "%Y-%m-%d").date() - datetime.date.today()).days
    except (ValueError, TypeError):
        return None


def _rel_dados_doc(c, u, pipe):
    r2 = lambda x: round(float(x or 0), 4)
    if pipe == "documentos":
        reqs = {}
        for r in c.execute("SELECT dr.doc_id, q.codigo, n.nome FROM documento_requisito dr JOIN requisitos q ON q.id=dr.req_id JOIN normas n ON n.id=q.norma_id ORDER BY n.ordem, q.codigo"):
            reqs.setdefault(r["doc_id"], []).append((r["nome"], r["codigo"]))
        anexos = {r[0]: r[1] for r in c.execute("SELECT doc_id, COUNT(*) FROM ficheiros GROUP BY doc_id")}
        out = []
        for d in c.execute("SELECT d.*, p.nome AS pnome FROM documentos d LEFT JOIN pessoas p ON p.id=d.responsavel_id ORDER BY d.ordem"):
            rq = reqs.get(d["id"], [])
            dias = _dias(d["revisao"]) if d["revisao"] else None
            out.append({"id": d["id"], "codigo": d["cod"], "titulo": d["titulo"], "tipo": d["tipo"] or "", "responsavel": d["pnome"] or d["responsavel"] or "", "versao": d["versao"] or "",
                        "aprovacao": d["aprovacao"] or "", "revisao": d["revisao"] or "", "estado": d["estado"] or "", "obrigacao": d["obrigacao"] or "", "localizacao": d["localizacao"] or "",
                        "normas": ", ".join(dict.fromkeys(n for n, _ in rq)), "requisitos": ", ".join("%s %s" % (n, k) for n, k in rq), "n_requisitos": len(rq),
                        "n_anexos": anexos.get(d["id"], 0), "dias_revisao": dias,
                        "situacao_revisao": "Sem data" if dias is None else "Vencida" if dias < 0 else "A vencer (30 dias)" if dias <= 30 else "Em dia",
                        "criado_por": d["criado_por"] or "", "criado_em": (d["criado_em"] or "")[:10], "alterado_por": d["alterado_por"] or "", "alterado_em": (d["alterado_em"] or "")[:10],
                        "cod_qr": "SGQ:D:" + d["cod"], "cod_barras": d["cod"]})
        return out
    if pipe == "tarefas":
        vis, visp = ("1=1", ()) if u["papel"] == "admin" else (("t.responsavel_id=?", (u["pessoaId"],)) if u.get("pessoaId") else ("1=0", ()))
        nc = {r[0]: r[1] for r in c.execute("SELECT tarefa_id, COUNT(*) FROM tarefa_comentarios GROUP BY tarefa_id")}
        na = {r[0]: r[1] for r in c.execute("SELECT tarefa_id, COUNT(*) FROM tarefa_ficheiros GROUP BY tarefa_id")}
        out = []
        for t in c.execute("SELECT t.*, p.nome AS pnome FROM tarefas t LEFT JOIN pessoas p ON p.id=t.responsavel_id WHERE " + vis + " ORDER BY t.ordem", visp):
            dias = _dias(t["prazo"]) if t["prazo"] else None
            conc = (t["estado"] or "") == "Concluída"
            out.append({"id": t["id"], "titulo": t["titulo"], "tipo": t["tipo"] or "", "area": t["area"] or "", "documentos": "; ".join(x.strip() for x in (t["doc_cod"] or "").split(";") if x.strip()),
                        "responsavel": t["pnome"] or t["responsavel"] or "", "prazo": t["prazo"] or "", "estado": t["estado"] or "", "dias_prazo": dias,
                        "situacao": "Concluída" if conc else "Sem prazo" if dias is None else "Em atraso" if dias < 0 else "Hoje" if dias == 0 else "A vencer (7 dias)" if dias <= 7 else "No prazo",
                        "periodicidade": t["periodicidade"] or "", "n_anexos": na.get(t["id"], 0), "n_comentarios": nc.get(t["id"], 0),
                        "criado_por": t["criado_por"] or "", "criado_em": (t["criado_em"] or "")[:10], "alterado_por": t["alterado_por"] or "", "alterado_em": (t["alterado_em"] or "")[:10]})
        return out
    if pipe in ("requisitos", "matriz"):
        docs = {}
        for r in c.execute("SELECT dr.req_id, d.cod, d.titulo, d.tipo, d.estado, d.versao, p.nome AS pnome, d.responsavel AS resp FROM documento_requisito dr JOIN documentos d ON d.id=dr.doc_id "
                           "LEFT JOIN pessoas p ON p.id=d.responsavel_id ORDER BY d.ordem"):
            docs.setdefault(r["req_id"], []).append(r)
        out = []
        for q in c.execute("SELECT q.*, n.nome AS nnome, n.edicao AS nedicao FROM requisitos q JOIN normas n ON n.id=q.norma_id ORDER BY n.ordem, q.codigo"):
            ds = docs.get(q["id"], [])
            if pipe == "requisitos":
                out.append({"norma": q["nnome"], "edicao": q["nedicao"] or "", "codigo": q["codigo"], "titulo": q["titulo"], "nota": q["nota"] or "", "n_documentos": len(ds),
                            "documentos": "; ".join(d["cod"] for d in ds), "cobertura": "Coberto" if ds else "Sem documento"})
            else:
                for d in ds:
                    out.append({"norma": q["nnome"], "requisito": q["codigo"], "requisito_titulo": q["titulo"], "doc_codigo": d["cod"], "doc_titulo": d["titulo"], "doc_tipo": d["tipo"] or "",
                                "doc_estado": d["estado"] or "", "doc_responsavel": d["pnome"] or d["resp"] or "", "doc_versao": d["versao"] or ""})
        return out
    if pipe == "normas":
        cob = {r[0] for r in c.execute("SELECT DISTINCT req_id FROM documento_requisito")}
        nreq, ncob = {}, {}
        for q in c.execute("SELECT id, norma_id FROM requisitos"):
            nreq[q["norma_id"]] = nreq.get(q["norma_id"], 0) + 1
            if q["id"] in cob:
                ncob[q["norma_id"]] = ncob.get(q["norma_id"], 0) + 1
        nf = {r[0]: r[1] for r in c.execute("SELECT norma, COUNT(*) FROM normas_ficheiros GROUP BY norma")}
        return [{"norma": n["nome"], "edicao": n["edicao"] or "", "prazos": n["prazos"] or "", "acao": n["acao"] or "", "n_requisitos": nreq.get(n["id"], 0), "n_cobertos": ncob.get(n["id"], 0),
                 "cobertura_pct": round(100.0 * ncob.get(n["id"], 0) / nreq[n["id"]], 1) if nreq.get(n["id"]) else 0, "n_anexos": nf.get(n["id"], 0)}
                for n in c.execute("SELECT * FROM normas ORDER BY ordem, nome")]
    out = []  # anexos
    for f in c.execute("SELECT f.id, f.nome, f.mime, f.tamanho, f.criado_em, f.criado_por, f.numero, f.nota, d.cod, d.titulo FROM ficheiros f JOIN documentos d ON d.id=f.doc_id ORDER BY d.ordem, f.id"):
        out.append({"doc_codigo": f["cod"], "doc_titulo": f["titulo"], "ficheiro": f["nome"], "tipo_ficheiro": f["mime"] or "", "tamanho_kb": round((f["tamanho"] or 0) / 1024.0, 1),
                    "versao_n": f["numero"] or 1, "data": (f["criado_em"] or "")[:10], "criado_por": f["criado_por"] or "", "nota": f["nota"] or ""})
    return out


def _un_kg(nome, sigla):
    return (sigla or "").strip().lower() in ("kg", "quilo", "quilograma") or (nome or "").strip().lower() in ("kg", "quilo", "quilograma", "quilos", "quilogramas")


def rel_dados(c, u, pipe):
    """Linhas de um pipeline (os filtros, a ordem e os agrupamentos são feitos no cliente). Só se devolve o que o utilizador pode ver."""
    if pipe not in REL_PIPES:
        raise ValueError("Pipeline inválido.")
    if not _rel_permitido(u, pipe):
        raise ErroHTTP(403, "Não tem permissão para aceder a estes dados.")
    if pipe in REL_MOD_PIPES["doc"]:
        return _rel_dados_doc(c, u, pipe)
    if pipe in REL_MOD_PIPES["rmm"]:
        return rmm_dados(c, u, pipe)
    if pipe in REL_MOD_PIPES["sol"]:
        return sol_dados(c, u, pipe)
    if pipe in REL_MOD_PIPES["ge"]:
        from sgq.estrategica.relatorio import dados as ge_dados
        return ge_dados(c, u, pipe)
    if pipe in REL_MOD_PIPES["aut"]:
        from sgq.auditorias.relatorio import dados as aut_dados
        return aut_dados(c, u, pipe)
    r2 = lambda x: round(float(x or 0), 4)
    if pipe == "materiais":
        un = {r["id"]: (r["nome"], r["sigla"]) for r in c.execute("SELECT id, nome, sigla FROM eq_unidades")}
        conv = {}
        for r in c.execute("SELECT material_id, unidade_id, fator FROM eq_mat_conv"):
            conv.setdefault(r["material_id"], []).append((r["unidade_id"], r["fator"]))
        out = []
        for r in c.execute("SELECT * FROM eq_materiais ORDER BY lower(nome)"):
            nome_u, sig = un.get(r["unidade_id"], ("", ""))
            q = r["quantidade"] or 0
            kg = q if _un_kg(nome_u, sig) else 0
            if not kg:
                for uid, f in conv.get(r["id"], []):
                    if f and _un_kg(*un.get(uid, ("", ""))):
                        kg = q / f
                        break
            cod = r["codigo"] or ""
            out.append({"id": r["id"], "codigo": cod, "nome": r["nome"], "grupo": r["grupo"] or "", "familia": r["familia"] or "", "unidade": sig or nome_u,
                        "qtd": r2(q), "qtd_kg": r2(kg), "custo": r2(r["custo"]), "valor_stock": r2(q * (r["custo"] or 0)),
                        "fornecedor": r["fornecedor"] or "", "local": r["localizacao"] or "", "ativo": "Sim" if r["ativo"] else "Não",
                        "situacao": "Stock negativo" if q < 0 else "Normal",
                        "cod_qr": "SGQ:M:" + (cod or "#%d" % r["id"]), "cod_barras": cod or "M%d" % r["id"]})
        return out
    if pipe == "equipamentos":
        fotos = {r[0] for r in c.execute("SELECT equipamento_id FROM eq_fotos")}
        return [{"id": r["id"], "codigo": r["cod"], "descricao": r["descricao"] or "", "marca": r["marca"] or "", "serie": r["serie"] or "", "local": r["localizacao"] or "",
                 "area": r["anome"] or "", "responsavel": r["pnome"] or "", "ativo": "Sim" if r["ativo"] else "Não",
                 "foto": ("/api/equip/foto/%d" % r["id"]) if r["id"] in fotos else "", "cod_qr": "SGQ:E:" + r["cod"], "lig_qr": "#qr=equip:%d" % r["id"], "cod_barras": r["cod"]}
                for r in c.execute("SELECT e.*, a.nome AS anome, p.nome AS pnome FROM equipamentos e LEFT JOIN setores a ON a.id=e.setor_id LEFT JOIN pessoas p ON p.id=e.responsavel_id ORDER BY lower(e.cod)")]
    if pipe == "movimentos":
        mats = {r["id"]: r for r in c.execute("SELECT id, codigo, grupo, familia FROM eq_materiais")}
        out = []
        for r in c.execute("SELECT * FROM eq_mov ORDER BY id DESC LIMIT 20000"):
            m = mats.get(r["material_id"])
            out.append({"data": (r["quando"] or "")[:10], "tipo": {"entrada": "Entrada", "compra": "Compra", "saida": "Saída", "saida_man": "Saída", "ajuste": "Ajuste", "estorno": "Estorno", "estorno_man": "Estorno"}.get(r["tipo"], r["tipo"]),
                        "material": r["material"], "codigo": (m["codigo"] if m else "") or "", "grupo": (m["grupo"] if m else "") or "", "familia": (m["familia"] if m else "") or "",
                        "qtd": r2(r["qtd"]), "unidade": r["unidade"] or "", "saldo": r2(r["saldo"]), "custo": r2(r["custo"]), "valor": r2((r["qtd"] or 0) * (r["custo"] or 0)),
                        "motivo": r["motivo"] or "", "usuario": r["utilizador"] or "", "equipamento": r["equipamento"] or "", "fornecedor": r["fornecedor"] or "", "documento": r["documento"] or ""})
        return out
    out = []  # intervenções concluídas
    for r in c.execute("SELECT i.*, e.cod AS ecod, e.descricao AS edesc FROM eq_intervencoes i JOIN equipamentos e ON e.id=i.equipamento_id WHERE i.fim IS NOT NULL ORDER BY i.id DESC LIMIT 20000"):
        itens = _json_lista(r["itens"])
        mats = _json_lista(r["materiais"])
        out.append({"equipamento": r["ecod"], "descricao_eq": r["edesc"] or "", "data": r["data_exec"] or r["dia"] or "",
                    "tipo": (r["tipo_extra"] or "Intervenção preventiva (plano)") if r["extra"] else "Intervenção preventiva (plano)",
                    "verificacoes": "; ".join(str(i.get("x", "")) for i in itens if isinstance(i, dict) and i.get("f")) or (r["descricao"] or ""),
                    "quem": r["quem"] or "", "duracao_min": round((r["segundos"] or 0) / 60.0, 1),
                    "materiais": "; ".join("%s %s %s" % (m.get("n", ""), m.get("q", ""), m.get("u", "")) for m in mats if isinstance(m, dict)).strip(),
                    "obs": r["obs"] or ""})
    return out


_COR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

_IMG_RE = re.compile(r"^data:image/(png|jpeg|webp|gif);base64,[A-Za-z0-9+/=]+$")


def _rel_num(v, lo, hi, padrao):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return padrao
    if v != v:
        return padrao
    return max(lo, min(hi, v))


def _rel_validar(d, modulo="maq"):
    """Valida e normaliza um modelo de relatório (guarda só campos conhecidos; o conteúdo é mostrado a outros utilizadores)."""
    nome = _txt(d.get("nome")).strip()
    if not nome or len(nome) > 80:
        raise ValueError("Indique o nome do relatório (até 80 caracteres).")
    pipe = _txt(d.get("pipe"))
    if pipe not in REL_PIPES or pipe not in REL_MOD_PIPES.get(modulo, ()):
        raise ValueError("Pipeline inválido.")
    tipo = _txt(d.get("tipo"))
    if tipo not in ("a4", "etiqueta"):
        raise ValueError("Tipo inválido (folha ou etiqueta).")
    larg, alt = _rel_num(d.get("larg"), 10, 1000, 210), _rel_num(d.get("alt"), 10, 1500, 297)
    df = d.get("def")
    if not isinstance(df, dict):
        raise ValueError("Modelo inválido.")
    campos = {k for k, _, _ in REL_PIPES[pipe][2]}
    k_ok = lambda k: k if isinstance(k, str) and k in campos else ""
    def_ = {"grp": k_ok(df.get("grp")), "ord": k_ok(df.get("ord")), "ff": k_ok(df.get("ff")), "fo": df.get("fo") if df.get("fo") in ("=", "~", ">", "<") else "=",
            "fv": _txt(df.get("fv"))[:100], "z": _rel_num(df.get("z"), 0.5, 6, 1)}
    h, bp = {}, {}
    for b in REL_BANDAS:
        h[b] = _rel_num((df.get("h") or {}).get(b), 8, 3000, 40)
        p = (df.get("bp") or {}).get(b) or {}
        bp[b] = {"fundo": p.get("fundo") if _COR_RE.match(str(p.get("fundo") or "")) else "", "linha": bool(p.get("linha")), "zebra": bool(p.get("zebra")) and b == "det"}
    def_["h"], def_["bp"] = h, bp
    et = df.get("et") or {}
    def_["et"] = {"modo": "folha" if et.get("modo") == "folha" else "rolo", "cols": int(_rel_num(et.get("cols"), 1, 12, 2)), "gx": _rel_num(et.get("gx"), 0, 100, 2),
                  "gy": _rel_num(et.get("gy"), 0, 100, 2), "mg": _rel_num(et.get("mg"), 0, 60, 8)}
    its = df.get("it")
    if not isinstance(its, list) or len(its) > 600:
        raise ValueError("O relatório tem elementos a mais (máximo 600).")
    out, total_img = [], 0
    for i in its:
        if not isinstance(i, dict) or i.get("t") not in REL_TIPOS_ITEM or i.get("b") not in REL_BANDAS:
            continue
        n = {"id": int(_rel_num(i.get("id"), 0, 10**9, 0)), "b": i["b"], "t": i["t"], "x": _rel_num(i.get("x"), -50, 6000, 0), "y": _rel_num(i.get("y"), -50, 6000, 0),
             "w": _rel_num(i.get("w"), 1, 6000, 100), "h": _rel_num(i.get("h"), 1, 6000, 20), "fs": _rel_num(i.get("fs"), 4, 200, 12),
             "bd": bool(i.get("bd")), "it": bool(i.get("it")), "al": i.get("al") if i.get("al") in ("left", "center", "right") else "left",
             "cor": i.get("cor") if _COR_RE.match(str(i.get("cor") or "")) else "", "fundo": i.get("fundo") if _COR_RE.match(str(i.get("fundo") or "")) else "",
             "borda": i.get("borda") if _COR_RE.match(str(i.get("borda") or "")) else "", "esp": _rel_num(i.get("esp"), 0, 30, 1),
             "text": _txt(i.get("text"))[:2000], "k": k_ok(i.get("k")), "fn": i.get("fn") if i.get("fn") in ("sum", "cnt", "avg", "min", "max") else "",
             "fmt": i.get("fmt") if i.get("fmt") in ("n0", "n2", "eur", "d") else "", "s": i.get("s") if i.get("s") in ("data", "cont", "nome", "usr") else "", "ql": bool(i.get("ql")),
             "vert": bool(i.get("vert")), "txt": bool(i.get("txt")), "fit": "cover" if i.get("fit") == "cover" else "contain", "raio": _rel_num(i.get("raio"), 0, 200, 0)}
        if i["t"] in ("qr", "barcode"):  # texto por baixo do código
            n.update(leg=i.get("leg") if i.get("leg") in ("valor", "pers") else "", legt=_txt(i.get("legt"))[:300], legfs=_rel_num(i.get("legfs"), 4, 100, 12),
                     legal=i.get("legal") if i.get("legal") in ("left", "center", "right") else "center", legbd=bool(i.get("legbd")),
                     legcor=i.get("legcor") if _COR_RE.match(str(i.get("legcor") or "")) else "")
        if i["t"] == "field" and not n["k"]:
            continue  # campo que não existe neste pipeline
        if i["t"] in ("qr", "barcode") and not n["k"] and not n["text"]:
            continue
        if i["t"] == "img":
            src = i.get("src") if isinstance(i.get("src"), str) else ""
            if src and _IMG_RE.match(src) and len(src) <= 2_000_000:
                total_img += len(src)
                n["src"] = src
            elif i.get("k") and k_ok(i.get("k")):
                n["src"] = ""
            else:
                continue
        out.append(n)
    if total_img > 8_000_000:
        raise ValueError("As imagens do relatório são demasiado grandes.")
    def_["it"] = out
    return nome, pipe, tipo, larg, alt, json.dumps(def_, ensure_ascii=False)


def _maq_sementes(c):
    """Máquinas: cria uma vez a «Etiqueta QR do equipamento» (QR que abre a ficha). Quem a apagar ou alterar não a volta a ver recriada."""
    from sgq.nucleo.bd_acesso import _meta
    from sgq.rmm.relatorio import etiqueta_qr
    r = c.execute("SELECT valor FROM meta WHERE chave=?", ("maq_rel_sementes_qr",)).fetchone()
    if r:
        return
    nome, pipe, tipo, larg, alt, df = etiqueta_qr("codigo", "descricao", "Leia o QR com o telemóvel para abrir a ficha", "equipamentos", "Etiqueta QR do equipamento")
    if not c.execute("SELECT 1 FROM eq_relatorios WHERE lower(nome)=lower(?)", (nome,)).fetchone():
        rel_gravar(c, {"username": "sistema"}, None, {"nome": nome, "pipe": pipe, "tipo": tipo, "larg": larg, "alt": alt, "def": df}, "maq")
    with c:
        _meta(c, "maq_rel_sementes_qr", "1")


def rel_listar(c, modulo="maq"):
    if modulo == "maq":
        _maq_sementes(c)
    if modulo == "rmm":
        rmm_sementes(c)  # na primeira vez cria a etiqueta «CALIBRADO», o plano de calibrações e a lista de equipamentos
    if modulo == "ge":
        from sgq.estrategica.relatorio import sementes as ge_sementes
        ge_sementes(c)  # na primeira vez cria os 3 modelos iniciais da Gestão Estratégica
    if modulo == "sol":
        sol_sementes(c)  # na primeira vez cria os 3 modelos iniciais da Soldadura
    if modulo == "aut":
        from sgq.auditorias.relatorio import sementes as aut_sementes
        aut_sementes(c)  # na primeira vez cria os 3 modelos iniciais das Auditorias
    return [{"id": r["id"], "nome": r["nome"], "pipe": r["pipe"], "tipo": r["tipo"], "larg": r["larg"], "alt": r["alt"], "por": r["alterado_por"] or r["criado_por"] or "",
             "em": r["alterado_em"] or r["criado_em"] or ""}
            for r in c.execute("SELECT id, nome, pipe, tipo, larg, alt, criado_por, criado_em, alterado_por, alterado_em FROM eq_relatorios WHERE modulo=? ORDER BY lower(nome)", (modulo,))]


def rel_obter(c, rid, modulo="maq"):
    r = c.execute("SELECT * FROM eq_relatorios WHERE id=? AND modulo=?", (rid, modulo)).fetchone()
    if not r:
        raise ErroHTTP(404, "Relatório não encontrado.")
    try:
        df = json.loads(r["def"])
    except ValueError:
        df = {}
    return {"id": r["id"], "nome": r["nome"], "pipe": r["pipe"], "tipo": r["tipo"], "larg": r["larg"], "alt": r["alt"], "def": df}


def rel_gravar(c, u, rid, d, modulo="maq"):
    nome, pipe, tipo, larg, alt, df = _rel_validar(d, modulo)
    try:
        with c:
            if rid is None:
                rid = c.execute("INSERT INTO eq_relatorios(nome,pipe,tipo,larg,alt,def,modulo,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?,?)", (nome, pipe, tipo, larg, alt, df, modulo, u["username"], agora())).lastrowid
                auditar(c, u["username"], "criar", "eq_relatorio", rid, nome, None)
            else:
                if not c.execute("SELECT 1 FROM eq_relatorios WHERE id=? AND modulo=?", (rid, modulo)).fetchone():
                    raise ErroHTTP(404, "Relatório não encontrado.")
                c.execute("UPDATE eq_relatorios SET nome=?,pipe=?,tipo=?,larg=?,alt=?,def=?,alterado_por=?,alterado_em=? WHERE id=?", (nome, pipe, tipo, larg, alt, df, u["username"], agora(), rid))
                auditar(c, u["username"], "editar", "eq_relatorio", rid, nome, None)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe um relatório com esse nome.")
    return rid


def rel_apagar(c, u, rid, modulo="maq"):
    with c:
        r = c.execute("SELECT * FROM eq_relatorios WHERE id=? AND modulo=?", (rid, modulo)).fetchone()
        if not r:
            raise ErroHTTP(404, "Relatório não encontrado.")
        _lixo_registo(c, "relatorio", r, r["nome"], u["username"])
        c.execute("DELETE FROM eq_relatorios WHERE id=?", (rid,))
        auditar(c, u["username"], "apagar", "eq_relatorio", rid, r["nome"], None)


def resolver_codigo(c, u, cod):
    """Identifica o que um código lido (QR «SGQ:M:código», «SGQ:E:código» ou código de barras simples) representa: material e/ou equipamento."""
    cod = (cod or "").strip()
    if not cod or len(cod) > 200:
        raise ValueError("Código inválido.")
    alvo, val = None, cod
    m = re.match(r"^SGQ:([MEDR]):(.+)$", cod, re.I)
    if m:
        alvo, val = m.group(1).upper(), m.group(2).strip()
    achados = []
    if alvo in (None, "M") and nivel_modulo(u, "eqmt") != "nada":
        r = None
        if val.startswith("#") and val[1:].isdigit():
            r = c.execute("SELECT id, codigo, nome FROM eq_materiais WHERE id=?", (int(val[1:]),)).fetchone()
        else:
            r = c.execute("SELECT id, codigo, nome FROM eq_materiais WHERE lower(codigo)=lower(?) AND codigo<>''", (val,)).fetchone()
            if not r and alvo is None and re.match(r"^M\d+$", val):
                r = c.execute("SELECT id, codigo, nome FROM eq_materiais WHERE id=? AND codigo=''", (int(val[1:]),)).fetchone()
        if r:
            achados.append({"tipo": "material", "id": r["id"], "codigo": r["codigo"] or "", "nome": r["nome"]})
    if alvo in (None, "E") and nivel_modulo(u, "eqeq") != "nada":
        r = c.execute("SELECT id, cod, descricao FROM equipamentos WHERE lower(cod)=lower(?)", (val,)).fetchone()
        if r:
            achados.append({"tipo": "equipamento", "id": r["id"], "codigo": r["cod"], "nome": r["descricao"] or r["cod"]})
    if alvo in (None, "R") and nivel_modulo(u, "rmm") != "nada":
        r = c.execute("SELECT id, codigo, designacao FROM rmm_equipamentos WHERE lower(codigo)=lower(?)", (val,)).fetchone()
        if r:
            achados.append({"tipo": "rmm", "id": r["id"], "codigo": r["codigo"], "nome": r["designacao"]})
    if alvo in (None, "D") and nivel_modulo(u, "docs") != "nada":
        for r in c.execute("SELECT id, cod, titulo FROM documentos WHERE lower(cod)=lower(?) ORDER BY ordem LIMIT 5", (val,)):
            achados.append({"tipo": "documento", "id": r["id"], "codigo": r["cod"], "nome": r["titulo"]})
    return {"codigo": cod, "achados": achados}


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import nivel_modulo
from sgq.maquinas.equipamentos import _json_lista
from sgq.maquinas.permissoes import pode_gerir_equip
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
from sgq.comum.registos.lixeira import _lixo_registo
from sgq.rmm.relatorio import dados as rmm_dados, sementes as rmm_sementes
from sgq.soldadura.relatorio import dados as sol_dados, sementes as sol_sementes
