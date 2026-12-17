"""Importação de Excel: ler ficheiro, sugerir colunas, validar e gravar (pessoas, documentos, materiais, …)."""

import datetime
import json
import secrets
from sgq.comum.entrada_dados import importar
from sgq.nucleo import bd


# ---------------------------------------------------------------- importação a partir de Excel
IMP_PERM = {"tarefas": ("modulo", "plan"), "documentos": ("modulo", "docs"), "pessoas": ("cfg", "pessoas"), "areas": ("cfg", "pessoas"), "materiais": ("modulo", "eqmt")}


def _imp_campos(entidade):
    if entidade not in importar.CAMPOS:
        raise ValueError("Tipo de importação desconhecido.")
    return importar.CAMPOS[entidade]


def _imp_listas_modelo(c, entidade):
    L = ler_listas(c)
    L["areas"] = [r["nome"] for r in c.execute("SELECT nome FROM setores WHERE ativo=1 ORDER BY lower(nome)")]
    L["unidades"] = [r["nome"] for r in c.execute("SELECT nome FROM eq_unidades WHERE ativo=1 ORDER BY lower(nome)")]
    return L


def _imp_pode(u):
    """O que este utilizador pode criar «de caminho» durante a importação (valores novos nas listas, áreas, pessoas)."""
    return {"listas": nivel_cfg(u, "listas") == "editar", "areas": nivel_cfg(u, "pessoas") == "editar", "pessoas": nivel_cfg(u, "pessoas") == "editar"}


def importar_ler(c, u, entidade, dados):
    """Lê o .xlsx enviado e devolve as folhas com a sugestão de cabeçalho e de colunas."""
    campos = _imp_campos(entidade)
    folhas = []
    for f in importar.ler_xlsx(dados):
        linhas = f["linhas"]
        if not linhas:
            continue
        h = importar.linha_cabecalho(entidade, linhas)
        folhas.append({"nome": f["nome"], "linhas": linhas[:importar.MAX_LINHAS + 50], "cabecalho": h,
                       "sugestao": {str(i): k for i, k in importar.sugerir(entidade, linhas[h]).items()},
                       "pontos": len(importar.sugerir(entidade, linhas[h]))})
    if not folhas:
        raise ValueError("O ficheiro não tem dados.")
    melhor = max(range(len(folhas)), key=lambda i: folhas[i]["pontos"])
    return {"folhas": folhas, "folha": melhor,
            "campos": [{"k": x["k"], "rot": x["rot"], "obrig": bool(x.get("obrig")), "multi": x.get("tipo") == "multi", "ajuda": x["ajuda"]} for x in campos],
            "pode": _imp_pode(u)}


def _imp_melhor_valor(valor, existentes):
    """Valor existente igual a «valor» ignorando maiúsculas, acentos e pontuação; senão None."""
    n = importar.norm(valor)
    return next((e_ for e_ in existentes if importar.norm(e_) == n), None)


def _imp_processar(c, u, d, gravar):
    """Valida (e, se «gravar», cria) as linhas de uma importação. Devolve o relatório."""
    entidade = _txt(d.get("entidade"))
    campos = _imp_campos(entidade)
    por_k = {x["k"]: x for x in campos}
    cab = [_txt(x) for x in d.get("cabecalho", [])]
    linhas = d.get("linhas") if isinstance(d.get("linhas"), list) else []
    if len(linhas) > importar.MAX_LINHAS:
        raise ValueError("O ficheiro tem demasiadas linhas (máximo %d por importação)." % importar.MAX_LINHAS)
    mapa = {}
    for i, k in (d.get("mapa") or {}).items():
        if k and k in por_k and str(i).isdigit() and int(i) < len(cab):
            mapa[int(i)] = k
    usados = [k for k in mapa.values() if por_k[k].get("tipo") != "multi"]
    if len(usados) != len(set(usados)):
        raise ValueError("Há dois campos do programa associados à mesma coluna do tipo «%s»: cada campo só pode vir de uma coluna."
                         % next(por_k[k]["rot"] for k in usados if usados.count(k) > 1))
    faltam = [x["rot"] for x in campos if x.get("obrig") and x["k"] not in mapa.values()]
    if faltam:
        raise ValueError("Associe uma coluna aos campos obrigatórios: %s." % ", ".join(faltam))
    op = d.get("opcoes") if isinstance(d.get("opcoes"), dict) else {}
    dup_acao = "criar" if op.get("duplicadas") == "criar" else "ignorar"
    extras_com = op.get("extrasNoComentario", True) is not False
    res = d.get("resolucoes") if isinstance(d.get("resolucoes"), dict) else {}
    pode = _imp_pode(u)
    L = ler_listas(c)
    areas_ex = {r["nome"]: r["id"] for r in c.execute("SELECT id, nome FROM setores")}
    pessoas_ex = [(r["id"], r["nome"], bool(r["ativo"])) for r in c.execute("SELECT id, nome, ativo FROM pessoas ORDER BY lower(nome)")]
    docs_ex = {r["cod"]: r["id"] for r in c.execute("SELECT id, cod FROM documentos")}
    docs_tit = {importar.norm(r["titulo"]): r["cod"] for r in c.execute("SELECT cod, titulo FROM documentos")}
    pend = {k: {} for k in ("tipos", "estados", "periodos", "areas", "responsaveis", "docs")}
    aceites = {(_txt(x[0]), _txt(x[1])) for x in (d.get("aceites") or []) if isinstance(x, (list, tuple)) and len(x) == 2}

    def aviso(msgs, grupo, valor, texto):
        """Aviso sobre um valor pendente: já não aparece se o utilizador o validou («Validar avisos»)."""
        if (grupo, valor) not in aceites:
            msgs.append(texto)

    def acumular(grupo, valor):
        pend[grupo][valor] = pend[grupo].get(valor, 0) + 1

    def decisao(grupo, valor, sugestao):
        r = (res.get(grupo) or {}).get(valor)
        return r if isinstance(r, dict) and r.get("acao") else sugestao

    def sug_lista(valor, existentes, permitido):
        m = _imp_melhor_valor(valor, existentes)
        if m:
            return {"acao": "mapear", "para": m}
        return {"acao": "criar"} if permitido else {"acao": "vazio"}

    novos = {"tiposTarefa": [], "estadosTarefa": [], "tiposDoc": [], "estadosDoc": [], "areas": [], "pessoas": []}
    registos, relatorio = [], []
    ref_existentes = set()
    chaves_existentes = set()
    if entidade == "tarefas":
        for r in c.execute("SELECT titulo, prazo, area, ref_externa FROM tarefas"):
            if r["ref_externa"]:
                ref_existentes.add(importar.norm(r["ref_externa"]))
            chaves_existentes.add((importar.norm(r["titulo"]), r["prazo"] or "", importar.norm(r["area"])))
    elif entidade == "documentos":
        chaves_existentes = {importar.norm(k) for k in docs_ex}
    elif entidade == "pessoas":
        chaves_existentes = {r["codigo"].strip().lower() for r in c.execute("SELECT codigo FROM pessoas WHERE codigo IS NOT NULL AND codigo<>''")}
    elif entidade == "materiais":
        chaves_existentes = {importar.norm(r["nome"]) for r in c.execute("SELECT nome FROM eq_materiais")}
        cods_existentes = {importar.norm(r["codigo"]) for r in c.execute("SELECT codigo FROM eq_materiais WHERE codigo<>''")}
        un_ex = [(r["id"], r["nome"], r["sigla"] or "") for r in c.execute("SELECT id, nome, sigla FROM eq_unidades WHERE ativo=1 ORDER BY lower(nome)")]
    else:
        chaves_existentes = {importar.norm(n) for n in areas_ex}
    vistos = set()

    def resolver_area(bruto, msgs):
        """Nome da área (existente, a criar na importação, ou «» se ficar sem área). Áreas desconhecidas geram pendência."""
        if not bruto:
            return ""
        area = next((a for a in areas_ex if importar.norm(a) == importar.norm(bruto)), None) or next((a for a in novos["areas"] if importar.norm(a) == importar.norm(bruto)), None)
        if area is not None:
            return area
        acumular("areas", bruto)
        dec = decisao("areas", bruto, {"acao": "criar"} if pode["areas"] else {"acao": "vazio"})
        if dec["acao"] == "mapear" and dec.get("para") in areas_ex:
            return dec["para"]
        if dec["acao"] == "criar" and pode["areas"]:
            area = " ".join(bruto.split())[:80]
            if area.lower() not in {x.lower() for x in novos["areas"]}:
                novos["areas"].append(area)
            return area
        aviso(msgs, "areas", bruto, "Setor «%s» não existe: ficou sem setor" % bruto[:40])
        return ""

    def valor_lista(grupo, chave_lista, bruto, existentes, padrao, msgs):
        """Resolve um valor de lista (tipo/estado): devolve o valor final."""
        n_reais = len(L[chave_lista])
        if not bruto:
            return padrao
        achado = next((x for x in existentes if importar.norm(x) == importar.norm(bruto)), None)
        if achado:
            return achado
        acumular(grupo, bruto)
        dec = decisao(grupo, bruto, sug_lista(bruto, existentes[:n_reais], pode["listas"]))
        if dec["acao"] == "mapear" and dec.get("para") in existentes:
            return dec["para"]
        if dec["acao"] == "criar" and pode["listas"]:
            nv = " ".join(bruto.split())[:60]
            if nv.lower() not in {x.lower() for x in novos[chave_lista]}:
                novos[chave_lista].append(nv)
            return nv
        aviso(msgs, grupo, bruto, "%s «%s» não existe: usado «%s»" % (grupo[:-1].capitalize() if grupo != "estados" else "Estado", bruto, padrao))
        return padrao

    def resolver_resp(bruto, msgs):
        """(pessoa_id | None, texto, nova_pessoa_nome | None)"""
        if not bruto:
            return None, "", None
        n = importar.norm(bruto)
        for pid, nome, ativo in pessoas_ex:
            if ativo and importar.norm(nome) == n:
                return pid, nome, None
        acumular("responsaveis", bruto)
        dec = decisao("responsaveis", bruto, {"acao": "texto"})
        if dec["acao"] == "mapear" and any(p[0] == dec.get("para") for p in pessoas_ex):
            p = next(p for p in pessoas_ex if p[0] == dec["para"])
            return p[0], p[1], None
        if dec["acao"] == "criar" and pode["pessoas"]:
            nv = " ".join(bruto.split())[:120]
            if nv.lower() not in {x.lower() for x in novos["pessoas"]}:
                novos["pessoas"].append(nv)
            return None, nv, nv
        if dec["acao"] == "vazio":
            return None, "", None
        return None, bruto[:200], None

    for n_lin, lin in enumerate(linhas):
        lin = [(_txt(x) if x is not None else "").strip() for x in (lin if isinstance(lin, list) else [])]
        lin += [""] * (len(cab) - len(lin))
        if not any(lin):
            continue
        bruto, multi = {}, {"comentario": [], "extra": []}
        for i, k in mapa.items():
            v = lin[i] if i < len(lin) else ""
            if por_k[k].get("tipo") == "multi":
                if v:
                    multi[k].append((cab[i], v))
            else:
                bruto[k] = v
        msgs, estado, reg = [], "ok", None
        g = lambda k: bruto.get(k, "")

        def data_de(k, rot):
            v = g(k)
            if not v:
                return ""
            iso = importar.parse_data(v)
            if iso is None:
                msgs.append("%s «%s» não é uma data: ignorado" % (rot, v[:40]))
                if extras_com:
                    ignorados.append("%s: %s" % (rot, v))
            return iso or ""

        ignorados = []
        try:
            if entidade == "tarefas":
                tit = " ".join(g("titulo").split())
                if not tit:
                    raise ValueError("Sem título")
                if len(tit) > 300:
                    msgs.append("Título cortado aos 300 caracteres")
                    tit = tit[:300]
                tipo = valor_lista("tipos", "tiposTarefa", g("tipo"), L["tiposTarefa"] + novos["tiposTarefa"], "Outra" if "Outra" in L["tiposTarefa"] else L["tiposTarefa"][0], msgs)
                est = valor_lista("estados", "estadosTarefa", g("estado"), L["estadosTarefa"] + novos["estadosTarefa"], "Por iniciar", msgs)
                area = resolver_area(g("area"), msgs)
                codigos = []
                for item in importar.separar(g("docs")):
                    cod = next((k for k in docs_ex if importar.norm(k) == importar.norm(item)), None) or docs_tit.get(importar.norm(item))
                    if cod is None:
                        acumular("docs", item)
                        dec = decisao("docs", item, {"acao": "ignorar"})
                        if dec["acao"] == "mapear" and dec.get("para") in docs_ex:
                            cod = dec["para"]
                        else:
                            aviso(msgs, "docs", item, "Documento «%s» não encontrado" % item[:50])
                            if extras_com:
                                ignorados.append("Documento não encontrado: " + item)
                    if cod and cod not in codigos:
                        codigos.append(cod)
                rid, rtxt, nova = resolver_resp(g("resp"), msgs)
                prazo = data_de("prazo", "Prazo")
                per_txt = g("per")
                per = importar.parse_periodo(per_txt)
                if per is None:
                    acumular("periodos", per_txt)
                    dec = decisao("periodos", per_txt, {"acao": "mapear", "para": ""})
                    per = dec.get("para", "") if dec["acao"] == "mapear" and dec.get("para", "") in ("", *PERIODOS) else ""
                    if per == "":
                        aviso(msgs, "periodos", per_txt, "Periodicidade «%s» não reconhecida: sem repetição" % per_txt[:30])
                data_auto = prazo if per else ""
                if per and not prazo:
                    msgs.append("Periodicidade «%s» sem prazo válido: entra sem repetição" % per)
                    per = ""
                    data_auto = ""
                ref = g("ref")[:100]
                chave = ("ref", importar.norm(ref)) if ref else (importar.norm(tit), prazo, importar.norm(area))
                dup = (importar.norm(ref) in ref_existentes) if ref else (chave in chaves_existentes)
                dup = dup or chave in vistos
                vistos.add(chave)
                coment = [("%s: %s" % (h, t) if h else t)[:2000] for h, t in multi["comentario"]]
                if ignorados:
                    coment.append("Importação – não aplicado: " + "; ".join(ignorados))
                reg = {"titulo": tit, "tipo": tipo, "estado": est, "area": area, "docs": codigos, "rid": rid, "rtxt": rtxt, "prazo": prazo,
                       "per": per, "dataAuto": data_auto, "ref": ref, "comentarios": coment}
                prev = {"titulo": tit, "tipo": tipo, "area": area, "resp": rtxt, "prazo": prazo, "per": per, "estado": est}
            elif entidade == "documentos":
                cod, tit = " ".join(g("cod").split())[:100], " ".join(g("tit").split())[:300]
                if not cod or not tit:
                    raise ValueError("Sem código ou sem título")
                tipo = valor_lista("tipos", "tiposDoc", g("tipo"), L["tiposDoc"] + novos["tiposDoc"], L["tiposDoc"][0], msgs)
                est = valor_lista("estados", "estadosDoc", g("est"), L["estadosDoc"] + novos["estadosDoc"], "Em vigor" if "Em vigor" in L["estadosDoc"] else L["estadosDoc"][0], msgs)
                rid, rtxt, nova = resolver_resp(g("resp"), msgs)
                apr, rev = data_de("apr", "Data de aprovação"), data_de("rev", "Data de revisão")
                chave = importar.norm(cod)
                dup = chave in chaves_existentes or chave in vistos
                vistos.add(chave)
                reg = {"cod": cod, "tit": tit, "tipo": tipo, "est": est, "rid": rid, "rtxt": rtxt, "ver": g("ver")[:50], "apr": apr, "rev": rev,
                       "ob": g("ob")[:200], "loc": g("loc")[:300]}
                prev = {"titulo": "%s – %s" % (cod, tit), "tipo": tipo, "resp": rtxt, "estado": est, "revisao": rev}
            elif entidade == "pessoas":
                nome = " ".join(g("nome").split())[:120]
                if not nome:
                    raise ValueError("Sem nome")
                codigo = g("codigo").strip()
                if not codigo:
                    raise ValueError("Sem código")
                if not RE_CODIGO.match(codigo):
                    raise ValueError("Código «%s» inválido (até 20 letras/números, sem espaços)" % codigo[:25])
                cargo = " ".join(g("cargo").split())[:80]
                if not cargo:
                    raise ValueError("Sem cargo")
                email = g("email").strip().lower()
                if email and (len(email) > 120 or not RE_EMAIL.match(email)):
                    msgs.append("E-mail «%s» inválido: ficou sem e-mail" % email[:40])
                    email = ""
                ativo = importar.parse_bool(g("ativo"), True) if g("ativo") else True
                extra = {}
                for h, v in multi["extra"]:
                    if h.strip():
                        extra[h.strip()[:60]] = v[:500]
                chave = codigo.lower()
                dup = chave in chaves_existentes or chave in vistos
                vistos.add(chave)
                reg = {"nome": nome, "codigo": codigo, "cargo": cargo, "email": email, "obs": g("obs")[:1000], "setor": g("setor")[:60], "ativo": ativo, "extra": extra}
                prev = {"titulo": "%s – %s" % (codigo, nome), "cargo": cargo, "setor": g("setor"), "estado": "Ativa" if ativo else "Inativa"}
            elif entidade == "materiais":
                nome = " ".join(g("nome").split())
                if not nome:
                    raise ValueError("Sem nome")
                if len(nome) > 100:
                    msgs.append("Nome cortado aos 100 caracteres")
                    nome = nome[:100]
                bu = g("unidade")
                un = next((x for x in un_ex if importar.norm(x[1]) == importar.norm(bu) or (x[2] and importar.norm(x[2]) == importar.norm(bu))), None) if bu else (un_ex[0] if un_ex else None)
                if un is None:
                    raise ValueError(("Unidade «%s» não existe (crie-a em Cadastros › Unidades ou corrija a coluna)" % bu[:30]) if bu else "Não há unidades ativas: crie uma em Cadastros › Unidades")

                def numero(k, rot):
                    v = g(k)
                    if not v:
                        return 0.0
                    x = importar.parse_num(v)
                    if x is None or x < 0 or x >= 1e9:
                        msgs.append("%s «%s» inválido: ficou 0" % (rot, v[:20]))
                        return 0.0
                    return x
                qtd_, custo_ = numero("qtd", "Stock"), numero("custo", "Custo")
                codigo = " ".join(g("codigo").split())[:40]
                grupo, familia = " ".join(g("grupo").split())[:60], " ".join(g("familia").split())[:60]
                if familia and not grupo:
                    msgs.append("Grupo sem família: ficou sem grupo")
                    familia = ""
                ativo = importar.parse_bool(g("ativo"), True) if g("ativo") else True
                chave = importar.norm(nome)
                dup = chave in chaves_existentes or chave in vistos or bool(codigo and (importar.norm(codigo) in cods_existentes or ("cod", importar.norm(codigo)) in vistos))
                vistos.add(chave)
                if codigo:
                    vistos.add(("cod", importar.norm(codigo)))
                reg = {"nome": nome, "codigo": codigo, "grupo": grupo, "familia": familia, "unid": un[0], "qtd": round(qtd_, 3), "custo": round(custo_, 4),
                       "fornecedor": " ".join(g("fornecedor").split())[:100], "local": " ".join(g("local").split())[:100], "ativo": ativo, "obs": g("obs")[:1000]}
                prev = {"titulo": nome, "grupo": grupo, "familia": familia, "un": un[2] or un[1], "qtd": ("%g" % qtd_) if g("qtd") else "",
                        "custo": ("%g" % custo_) if g("custo") else "", "estado": "Ativo" if ativo else "Inativo"}
            else:  # áreas
                nome = " ".join(g("nome").split())[:80]
                if not nome:
                    raise ValueError("Sem nome")
                cor = g("cor").lower()
                if cor and not _COR.match(cor):
                    msgs.append("Cor «%s» inválida (use #rrggbb): ficou a cor do sistema" % cor[:20])
                    cor = ""
                ativo = importar.parse_bool(g("ativo"), True) if g("ativo") else True
                chave = importar.norm(nome)
                dup = chave in chaves_existentes or chave in vistos
                vistos.add(chave)
                reg = {"nome": nome, "cor": cor, "ativo": ativo}
                prev = {"titulo": nome, "cor": cor, "estado": "Ativa" if ativo else "Inativa"}
            if dup:
                estado = "dup"
                msgs.insert(0, "Já existe (ou repetida no ficheiro)")
            elif msgs:
                estado = "aviso"
            if dup and dup_acao == "criar":
                estado = "aviso"
        except ValueError as x:
            estado, prev, reg = "erro", {"titulo": next((v for v in lin if v), "")[:80]}, None
            msgs = [str(x)]
        relatorio.append({"n": n_lin + 1, "e": estado, "m": msgs, "d": prev})
        if reg is not None and (estado in ("ok", "aviso")):
            registos.append(reg)
    cont = {k: sum(1 for r in relatorio if r["e"] == k) for k in ("ok", "aviso", "erro", "dup")}
    out = {"total": len(relatorio), **cont, "linhas": relatorio}
    if not gravar:
        # pendências para o utilizador decidir (com a sugestão)
        op_listas = {"tipos": L["tiposTarefa"] if entidade == "tarefas" else L["tiposDoc"],
                     "estados": L["estadosTarefa"] if entidade == "tarefas" else L["estadosDoc"],
                     "periodos": ["", *PERIODOS], "areas": list(areas_ex), "pessoas": [{"id": p[0], "nome": p[1]} for p in pessoas_ex if p[2]],
                     "docs": [{"cod": k, "tit": ""} for k in docs_ex]}
        sug = {"tipos": lambda v: sug_lista(v, op_listas["tipos"], pode["listas"]), "estados": lambda v: sug_lista(v, op_listas["estados"], pode["listas"]),
               "periodos": lambda v: {"acao": "mapear", "para": ""}, "areas": lambda v: {"acao": "mapear", "para": _imp_melhor_valor(v, list(areas_ex))} if _imp_melhor_valor(v, list(areas_ex)) else ({"acao": "criar"} if pode["areas"] else {"acao": "vazio"}),
               "responsaveis": lambda v: {"acao": "texto"}, "docs": lambda v: {"acao": "ignorar"}}
        out["pendencias"] = {g_: [{"valor": v, "n": n, "sugestao": sug[g_](v)} for v, n in sorted(m.items(), key=lambda kv: -kv[1])] for g_, m in pend.items() if m}
        out["opcoesLista"] = op_listas
        out["pode"] = pode
        out["novos"] = {k: v for k, v in novos.items() if v}
        return out
    # ------------------------------------------------ gravar (tudo ou nada)
    quem = u["username"]
    ficheiro = _txt(d.get("ficheiro"))[:120]
    det = "importada de «%s»" % ficheiro if ficheiro else "importada de Excel"
    ts = agora()
    with c:
        for chave_lista, vals in novos.items():
            if chave_lista in ("areas", "pessoas") or not vals:
                continue
            atual = ler_listas(c)
            atual[chave_lista] = atual[chave_lista] + [v for v in vals if v.lower() not in {x.lower() for x in atual[chave_lista]}]
            _meta(c, "listas", json.dumps(validar_listas(atual), ensure_ascii=False))
            auditar(c, quem, "alterar", "listas", None, LISTAS_NOMES[chave_lista], json.dumps({"Valores acrescentados na importação": ["", ", ".join(vals)]}, ensure_ascii=False))
        for a in novos["areas"]:
            if not c.execute("SELECT 1 FROM setores WHERE lower(nome)=lower(?)", (a,)).fetchone():
                aid = c.execute("INSERT INTO setores(nome,ativo,criado_por,criado_em) VALUES(?,?,?,?)", (a[:60], 1, quem, ts)).lastrowid
                auditar(c, quem, "criar", "setor", aid, a, "criado na importação")
        novas_pessoas = {}
        for nm in novos["pessoas"]:
            pid = c.execute("INSERT INTO pessoas(nome,setor,ativo,extra,criado_por,criado_em) VALUES(?,?,?,?,?,?)", (nm, "", 1, "{}", quem, ts)).lastrowid
            novas_pessoas[nm] = pid
            auditar(c, quem, "criar", "pessoa", pid, nm, "criada na importação")
        if entidade in ("tarefas", "documentos"):
            _meta(c, "iniciado", "1")  # a base deixa de estar «vazia»: não se carregam os dados de exemplo por cima do importado
        n = 0
        criados_ids = []  # para «Desfazer importação»
        cfg_al = ler_alertas(c)
        ordem = c.execute("SELECT COALESCE(MAX(ordem), -1) + 1 FROM tarefas").fetchone()[0] if entidade == "tarefas" else c.execute("SELECT COALESCE(MAX(ordem), -1) + 1 FROM documentos").fetchone()[0]
        hoje = datetime.date.today()
        for reg in registos:
            id_ = "imp" + secrets.token_hex(6)
            if entidade == "tarefas":
                rid, rtxt = reg["rid"], reg["rtxt"]
                if rtxt in novas_pessoas and rid is None:
                    rid = novas_pessoas[rtxt]
                if u["papel"] != "admin" and rid is None and u.get("pessoaId") and not rtxt:
                    rid, rtxt = _responsavel(c, {"respId": u["pessoaId"]})
                per, dat = reg["per"], (datetime.date.fromisoformat(reg["dataAuto"]) if reg["dataAuto"] else None)
                prox = _primeiro_ym(per, dat, hoje) if per else None
                c.execute("""INSERT INTO tarefas(id,titulo,tipo,doc_cod,responsavel,responsavel_id,prazo,estado,ordem,criado_por,criado_em,
                             notificar,periodicidade,dia_auto,proxima_auto,data_auto,area,ref_externa) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                          (id_, reg["titulo"], reg["tipo"], ";".join(reg["docs"]), rtxt, rid, reg["prazo"], reg["estado"], ordem, quem, ts, 1,
                           per, dat.day if dat else None, prox, reg["dataAuto"] or None, reg["area"] or None, reg["ref"] or None))
                for t_ in reg["comentarios"]:
                    c.execute("INSERT INTO tarefa_comentarios(tarefa_id,utilizador,nome,texto,criado_em) VALUES(?,?,?,?,?)", (id_, quem, u["nome"], t_, ts))
                auditar(c, quem, "criar", "tarefa", id_, reg["titulo"], det + ((", repete: %s" % per) if per else ""))
                if op.get("avisar") and cfg_al["avisarCriacao"] and rid:
                    _notificar(c, id_, reg["titulo"], rid, rtxt, reg["prazo"], "Nova tarefa criada", quem)
            elif entidade == "documentos":
                rid, rtxt = reg["rid"], reg["rtxt"]
                if rtxt in novas_pessoas and rid is None:
                    rid = novas_pessoas[rtxt]
                c.execute("""INSERT INTO documentos(id,cod,titulo,tipo,responsavel,responsavel_id,versao,aprovacao,revisao,estado,obrigacao,localizacao,ordem,criado_por,criado_em)
                             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                          (id_, reg["cod"], reg["tit"], reg["tipo"], rtxt, rid, reg["ver"], reg["apr"], reg["rev"], reg["est"], reg["ob"], reg["loc"], ordem, quem, ts))
                auditar(c, quem, "criar", "documento", id_, "%s – %s" % (reg["cod"], reg["tit"]), det)
            elif entidade == "pessoas":
                _codigo_livre(c, reg["codigo"])  # outra pessoa pode ter ficado com o código entretanto
                sid_imp = _setor_por_nome(c, " ".join(_txt(reg["setor"]).split())[:60], "(importação)")[0] if _txt(reg["setor"]).strip() else None
                pid = c.execute("INSERT INTO pessoas(nome,setor,setor_id,ativo,extra,email,codigo,cargo,obs,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                                (reg["nome"], reg["setor"], sid_imp, 1 if reg["ativo"] else 0, json.dumps(limpar_extra(reg["extra"]), ensure_ascii=False), reg["email"] or None, reg["codigo"], reg["cargo"], reg["obs"] or None, quem, ts)).lastrowid
                auditar(c, quem, "criar", "pessoa", pid, reg["nome"],
                        _campos_txt(("Código", reg["codigo"]), ("Cargo", reg["cargo"]), ("Setor", reg["setor"]), ("E-mail", reg["email"]), ("Estado", "Ativa" if reg["ativo"] else "Inativa"), ("Origem", det)))
            elif entidade == "materiais":
                reg["grupo"], reg["familia"] = garantir_grupo_familia(c, quem, reg["grupo"], reg["familia"])  # grupos/famílias novos do ficheiro entram no cadastro
                try:
                    fr = c.execute("SELECT id, nome FROM eq_fornecedores WHERE lower(nome)=lower(?)", (reg["fornecedor"],)).fetchone() if reg["fornecedor"] else None
                    mid = c.execute("INSERT INTO eq_materiais(nome,unidade_id,quantidade,ativo,obs,codigo,fornecedor,fornecedor_id,localizacao,grupo,familia,custo,criado_por,criado_em) "
                                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                    (reg["nome"], reg["unid"], 0, 1 if reg["ativo"] else 0, reg["obs"], reg["codigo"], fr["nome"] if fr else reg["fornecedor"], fr["id"] if fr else None,
                                     reg["local"], reg["grupo"], reg["familia"], reg["custo"], quem, ts)).lastrowid
                except bd.ErroIntegridade:
                    raise ValueError("O material «%s» já existe (criado entretanto)." % reg["nome"])
                if reg["qtd"] > 0:
                    _mov(c, mid, "entrada", reg["qtd"], "Stock inicial (importação)", quem)
                auditar(c, quem, "criar", "eq_material", mid, reg["nome"],
                        _campos_txt(("Código", reg["codigo"]), ("Família", reg["grupo"]), ("Grupo", reg["familia"]), ("Quantidade", reg["qtd"] or ""), ("Origem", det)))
            else:
                aid = c.execute("INSERT INTO setores(nome,ativo,cor,criado_por,criado_em) VALUES(?,?,?,?,?)",
                                (reg["nome"][:60], 1 if reg["ativo"] else 0, reg["cor"] or None, quem, ts)).lastrowid
                auditar(c, quem, "criar", "setor", aid, reg["nome"], det)
            criados_ids.append(id_ if entidade in ("tarefas", "documentos") else (pid if entidade == "pessoas" else (mid if entidade == "materiais" else aid)))
            ordem += 1
            n += 1
        imp_id = None
        if criados_ids:
            imp_id = c.execute("INSERT INTO importacoes(quando,utilizador,entidade,ficheiro,ids) VALUES(?,?,?,?,?)", (ts, quem, entidade, ficheiro or None, json.dumps(criados_ids))).lastrowid
        resumo = "%d criado(s), %d já existente(s) ignorado(s), %d com erro" % (n, cont["dup"] if dup_acao == "ignorar" else 0, cont["erro"])
        auditar(c, quem, "criar", "importacao", None, importar.TITULOS[entidade], "%s — %s" % (ficheiro or "Excel", resumo))
        _bump(c)
        if entidade == "materiais":
            _bump_equip(c)
    return {"importacaoId": imp_id, "criados": n, "ignorados": cont["dup"] if dup_acao == "ignorar" else 0, "erros": cont["erro"], "avisos": cont["aviso"],
            "novos": {k: v for k, v in novos.items() if v}}


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.personalizacao.aparencia import _COR, RE_EMAIL
from sgq.comum.cadastros.listas import LISTAS_NOMES, ler_listas, validar_listas
from sgq.comum.avisos.notificacoes import _notificar
from sgq.comum.acesso.permissoes import nivel_cfg
from sgq.comum.cadastros.pessoas import RE_CODIGO, _codigo_livre, _setor_por_nome, limpar_extra
from sgq.documental.alertas import ler_alertas
from sgq.documental.estado import _campos_txt, _responsavel
from sgq.documental.normas import _bump
from sgq.documental.recorrencia import PERIODOS, _primeiro_ym
from sgq.maquinas.materiais import _mov
from sgq.maquinas.util import _bump_equip
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.util import _txt, agora
from sgq.maquinas.grupos import garantir_grupo_familia


def importacao_ultima(c, u, entidade):
    """A última importação desta entidade que ainda pode ser desfeita (ou None)."""
    r = c.execute("SELECT * FROM importacoes WHERE entidade=? AND desfeita_em IS NULL ORDER BY id DESC LIMIT 1", (entidade,)).fetchone()
    if not r or (u["papel"] != "admin" and r["utilizador"] != u["username"]):
        return None
    return {"id": r["id"], "quando": r["quando"], "utilizador": r["utilizador"], "ficheiro": r["ficheiro"] or "", "n": len(json.loads(r["ids"]))}


def importacao_desfazer(c, u, imp_id):
    """Apaga os registos criados por uma importação. Tudo ou nada: se algum já foi usado noutro sítio (tem registos ligados), nada é apagado."""
    r = c.execute("SELECT * FROM importacoes WHERE id=?", (imp_id,)).fetchone()
    if not r or r["desfeita_em"]:
        raise ValueError("Esta importação já foi desfeita ou não existe.")
    if u["papel"] != "admin" and r["utilizador"] != u["username"]:
        raise ValueError("Só quem importou (ou um administrador) pode desfazer esta importação.")
    ent, ids = r["entidade"], json.loads(r["ids"])
    quem, n = u["username"], 0
    try:
        with c:
            for i in ids:
                if ent == "tarefas":
                    c.execute("DELETE FROM tarefa_comentarios WHERE tarefa_id=?", (i,))
                    n += c.execute("DELETE FROM tarefas WHERE id=?", (i,)).rowcount
                elif ent == "documentos":
                    n += c.execute("DELETE FROM documentos WHERE id=?", (i,)).rowcount
                elif ent == "pessoas":
                    n += c.execute("DELETE FROM pessoas WHERE id=?", (i,)).rowcount
                elif ent == "materiais":
                    if c.execute("SELECT COUNT(*) FROM eq_mov WHERE material_id=? AND motivo NOT LIKE 'Stock inicial%'", (i,)).fetchone()[0]:
                        raise ValueError("Um dos materiais importados já teve movimentos de stock; não é possível desfazer.")
                    c.execute("DELETE FROM eq_mov WHERE material_id=?", (i,))
                    n += c.execute("DELETE FROM eq_materiais WHERE id=?", (i,)).rowcount
                else:
                    n += c.execute("DELETE FROM setores WHERE id=?", (i,)).rowcount
            c.execute("UPDATE importacoes SET desfeita_em=?, desfeita_por=? WHERE id=?", (agora(), quem, imp_id))
            auditar(c, quem, "apagar", "importacao", imp_id, importar.TITULOS[ent], "importação desfeita: %d registo(s) apagado(s)" % n)
            _bump(c)
            if ent == "materiais":
                _bump_equip(c)
    except bd.ErroIntegridade:
        raise ValueError("Alguns registos importados já estão a ser usados noutros sítios (por exemplo, pessoas ou setores com tarefas). Apague-os manualmente.")
    return {"apagados": n}
