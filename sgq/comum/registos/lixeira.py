"""Reciclagem: guardar o que se apaga (documentos, tarefas, equipamentos, …), listar, ver detalhe, restaurar e apagar de vez."""

import base64
import datetime
import json
import mimetypes


# ---------------------------------------------------------------- lixeira (documentos e tarefas apagados)
def _linha_dict(c, tabela, row):
    cols = c.colunas(tabela)
    out = {}
    for k in row.keys():
        if k in cols:
            v = row[k]
            if isinstance(v, (bytes, bytearray, memoryview)):
                v = {"b64": base64.b64encode(bytes(v)).decode("ascii")}
            out[k] = v
    return out


def _decode(v):
    return base64.b64decode(v["b64"]) if isinstance(v, dict) and "b64" in v else v


def _inserir(c, tabela, valores, sem=()):
    cols = [k for k in valores if k in c.colunas(tabela) and k not in sem]
    return c.execute("INSERT INTO %s(%s) VALUES(%s)" % (tabela, ",".join(cols), ",".join("?" * len(cols))),
                     tuple(_decode(valores[k]) for k in cols))


def _guardar_lixo(c, entidade, ref_id, titulo, dados, info, quem, lote=None):
    c.execute("INSERT INTO lixeira(entidade,ref_id,titulo,dados,info,lote,apagado_por,apagado_em) VALUES(?,?,?,?,?,?,?,?)",
              (entidade, str(ref_id), titulo, json.dumps(dados, ensure_ascii=False), json.dumps(info), lote, quem, agora()))


def _lixo_documento(c, id_, old, quem):
    fich = []
    for f in c.execute("SELECT * FROM ficheiros WHERE doc_id=?", (id_,)).fetchall():
        x = _linha_dict(c, "ficheiros", f)
        x["versoes"] = [_linha_dict(c, "ficheiro_versoes", v) for v in c.execute("SELECT * FROM ficheiro_versoes WHERE ficheiro_id=?", (f["id"],)).fetchall()]
        fich.append(x)
    dados = {"doc": _linha_dict(c, "documentos", old), "ficheiros": fich,
             "reqs": [r[0] for r in c.execute("SELECT req_id FROM documento_requisito WHERE doc_id=?", (id_,))]}
    _guardar_lixo(c, "documento", id_, "%s – %s" % (old["cod"], old["titulo"]), dados,
                  {"ficheiros": len(fich), "bytes": sum(f.get("tamanho") or 0 for f in fich)}, quem)


def _lixo_tarefa(c, id_, old, quem, lote):
    fich = [_linha_dict(c, "tarefa_ficheiros", f) for f in c.execute("SELECT * FROM tarefa_ficheiros WHERE tarefa_id=?", (id_,)).fetchall()]
    com = [_linha_dict(c, "tarefa_comentarios", x) for x in c.execute("SELECT * FROM tarefa_comentarios WHERE tarefa_id=? ORDER BY id", (id_,)).fetchall()]
    dados = {"tarefa": _linha_dict(c, "tarefas", old), "ficheiros": fich, "comentarios": com}
    _guardar_lixo(c, "tarefa", id_, old["titulo"], dados,
                  {"ficheiros": len(fich), "bytes": sum(f.get("tamanho") or 0 for f in fich), "comentarios": len(com), "prazo": old["prazo"] or ""}, quem, lote)


def _lixo_equip(c, eid, old, quem):
    """Equipamento apagado: guarda a ficha, o plano (com o texto de cada intervenção preventiva), a foto e os ficheiros."""
    plano = []
    for r in c.execute("SELECT p.*, t.texto AS ttexto FROM eq_plano p JOIN eq_tipos t ON t.id=p.tipo_id WHERE p.equipamento_id=? ORDER BY p.id", (eid,)):
        x = _linha_dict(c, "eq_plano", r)
        x["tipo_texto"] = r["ttexto"]
        plano.append(x)
    foto = c.execute("SELECT * FROM eq_fotos WHERE equipamento_id=?", (eid,)).fetchone()
    fich = [_linha_dict(c, "eq_ficheiros", f) for f in c.execute("SELECT * FROM eq_ficheiros WHERE equipamento_id=? ORDER BY id", (eid,))]
    hist = [_linha_dict(c, "eq_verif_hist", h) for h in c.execute("SELECT * FROM eq_verif_hist WHERE equipamento_id=? ORDER BY id", (eid,))]
    dados = {"equip": _linha_dict(c, "equipamentos", old), "plano": plano, "foto": _linha_dict(c, "eq_fotos", foto) if foto else None, "ficheiros": fich, "hist": hist}
    _guardar_lixo(c, "equipamento", eid, _eq_ref(old), dados,
                  {"ficheiros": len(fich), "bytes": sum(f.get("tamanho") or 0 for f in fich), "plano": len(plano), "foto": bool(foto)}, quem)


def _lixo_eq_tipo(c, old, quem):
    _guardar_lixo(c, "eq_tipo", old["id"], old["texto"], {"tipo": _linha_dict(c, "eq_tipos", old)}, {}, quem)


def _lixo_eq_intervencao(c, r, quem):
    _guardar_lixo(c, "eq_intervencao", r["id"], "%s · %s" % (_eq_ref(r), _fmt_data(r["data_exec"] or r["dia"])),
                  {"int": _linha_dict(c, "eq_intervencoes", r), "equip_ref": _eq_ref(r)},
                  {"prazo": "", "min": _min_txt(r["segundos"]) if r["fim"] else ""}, quem)


# ---------------------------------------------------------------- registos «simples» (anexos, fotos, comentários, cadastros)
# Cada entrada: tab = tabela; pai = (coluna, tabela do pai, mensagem) que tem de existir para restaurar; unico = colunas que não podem repetir;
# filhos = (tabela, coluna de ligação, manter o id); nulos = (coluna, tabela) → fica vazio se o registo ligado já não existir;
# ficheiro = o próprio registo é um anexo (aparece em «Anexos» e pode abrir-se); campos = (rótulo, coluna) mostrados em «Ver».
REGISTOS = {
    "eq_ficheiro": dict(rot="Anexo de equipamento", tab="eq_ficheiros", ficheiro=True, pai=("equipamento_id", "equipamentos", "O equipamento deste anexo já não existe."),
                        campos=(("Ficheiro", "nome"), ("Anexado por", "criado_por"), ("Anexado em", "criado_em"))),
    "eq_mov_ficheiro": dict(rot="Anexo de movimento de stock", tab="eq_mov_ficheiros", ficheiro=True, pai=("mov_id", "eq_mov", "O movimento deste anexo já não existe."),
                            campos=(("Ficheiro", "nome"), ("Anexado por", "criado_por"), ("Anexado em", "criado_em"))),
    "eq_mov": dict(rot="Movimento de stock", tab="eq_mov", pai=("material_id", "eq_materiais", "O material deste movimento já não existe."), nulos=(("fornecedor_id", "eq_fornecedores"),),
                   filhos=(("eq_mov", "estorno_de", True), ("eq_mov_ficheiros", "mov_id", False)),
                   campos=(("Material", "material"), ("Tipo", "tipo"), ("Quantidade", "qtd"), ("Unidade", "unidade"), ("Documento", "documento"), ("Motivo", "motivo"), ("Registado por", "utilizador"), ("Data", "quando"))),
    "eq_foto": dict(rot="Foto de equipamento", tab="eq_fotos", ficheiro=True, pk_pai=True, pai=("equipamento_id", "equipamentos", "O equipamento desta foto já não existe."),
                    campos=(("Tipo", "mime"), ("Atualizada em", "atualizado_em"))),
    "eq_interv_foto": dict(rot="Foto de intervenção", tab="eq_interv_fotos", ficheiro=True, pai=("interv_id", "eq_intervencoes", "A intervenção desta foto já não existe."),
                           campos=(("Ficheiro", "nome"), ("Acrescentada por", "por"), ("Acrescentada em", "em"))),
    "tarefa_ficheiro": dict(rot="Anexo de tarefa", tab="tarefa_ficheiros", ficheiro=True, pai=("tarefa_id", "tarefas", "A tarefa deste anexo já não existe."),
                            campos=(("Ficheiro", "nome"), ("Anexado por", "criado_por"), ("Anexado em", "criado_em"))),
    "tarefa_comentario": dict(rot="Comentário de tarefa", tab="tarefa_comentarios", pai=("tarefa_id", "tarefas", "A tarefa deste comentário já não existe."),
                              campos=(("Autor", "nome"), ("Comentário", "texto"), ("Escrito em", "criado_em"))),
    "norma_ficheiro": dict(rot="Anexo de norma", tab="normas_ficheiros", ficheiro=True, pai=("norma", "normas", "A norma deste anexo já não existe."),
                           campos=(("Ficheiro", "nome"), ("Anexado por", "criado_por"), ("Anexado em", "criado_em"))),
    "doc_versao": dict(rot="Versão anterior de documento", tab="ficheiro_versoes", ficheiro=True, pai=("ficheiro_id", "ficheiros", "O anexo desta versão já não existe."),
                       campos=(("Ficheiro", "nome"), ("Versão", "numero"), ("Nota", "nota"), ("Criada por", "criado_por"), ("Criada em", "criado_em"))),
    "material": dict(rot="Material", tab="eq_materiais", unico=("nome",), nulos=(), filhos=(("eq_mat_conv", "material_id", False), ("eq_mat_hab", "material_id", False)),
                     campos=(("Nome", "nome"), ("Código", "codigo"), ("Família", "grupo"), ("Grupo", "familia"), ("Fornecedor", "fornecedor"), ("Quantidade em stock", "quantidade"), ("Observações", "obs"))),
    "eq_grupo": dict(rot="Família de materiais", tab="eq_grupos", unico=("nome",), campos=(("Nome", "nome"), ("Estado", "ativo"))),
    "eq_familia": dict(rot="Grupo de materiais", tab="eq_familias", unico=("grupo_id", "nome"), pai=("grupo_id", "eq_grupos", "A família deste grupo já não existe."),
                       campos=(("Nome", "nome"), ("Estado", "ativo"))),
    "eq_fornecedor": dict(rot="Fornecedor", tab="eq_fornecedores", unico=("nome",), campos=(("Nome", "nome"), ("NIF", "nif"), ("Contacto", "contacto"), ("Telefone", "telefone"), ("E-mail", "email"), ("Estado", "ativo"))),
    "eq_unidade": dict(rot="Unidade", tab="eq_unidades", unico=("nome",), campos=(("Nome", "nome"), ("Sigla", "sigla"), ("Estado", "ativo"))),
    "relatorio": dict(rot="Relatório", tab="eq_relatorios", unico=("nome",), campos=(("Nome", "nome"), ("Tipo", "tipo"), ("Criado por", "criado_por"))),
    "norma": dict(rot="Norma", tab="normas", unico=("nome",), texto_id=True, filhos=(("requisitos", "norma_id", True), ("normas_ficheiros", "norma", False)),
                  campos=(("Nome", "nome"), ("Edição", "edicao"), ("Prazos", "prazos"), ("Ação", "acao"))),
    "requisito": dict(rot="Requisito", tab="requisitos", texto_id=True, unico=("norma_id", "codigo"), pai=("norma_id", "normas", "A norma deste requisito já não existe."),
                      campos=(("Código", "codigo"), ("Título", "titulo"), ("Nota", "nota"))),
    "pessoa": dict(rot="Pessoa", tab="pessoas", nulos=(("setor_id", "setores"), ("substituto_id", "pessoas")),
                   campos=(("Código", "codigo"), ("Nome", "nome"), ("Cargo", "cargo"), ("Setor", "setor"), ("E-mail", "email"), ("Estado", "ativo"))),
    "setor": dict(rot="Setor", tab="setores", unico=("nome",), campos=(("Nome", "nome"), ("Estado", "ativo"))),
    "perfil": dict(rot="Perfil de permissões", tab="perfis", unico=("nome",), campos=(("Nome", "nome"), ("Descrição", "descricao"))),
    # RMM (o resto do que o RMM guarda na Reciclagem está em sgq/rmm/reciclagem.py)
    "rmm_ficheiro": dict(rot="Anexo de RMM", tab="rmm_ficheiros", ficheiro=True, campos=(("Ficheiro", "nome"), ("Anexado por", "criado_por"), ("Anexado em", "criado_em"))),
    "rmm_foto": dict(rot="Foto de RMM", tab="rmm_fotos", ficheiro=True, pk_pai=True, pai=("equipamento_id", "rmm_equipamentos", "O RMM desta foto já não existe."),
                     campos=(("Tipo", "mime"), ("Atualizada em", "atualizado_em"))),
    "rmm_tipo": dict(rot="Tipo de RMM", tab="rmm_tipos", unico=("nome",), campos=(("Nome", "nome"), ("Periodicidade (meses)", "periodicidade"), ("Instrução", "instrucao"))),
    "rmm_grupo": dict(rot="Família de RMM", tab="rmm_grupos", unico=("nome",), campos=(("Nome", "nome"), ("Estado", "ativo"))),
    "sol_imagem": dict(rot="Imagem do cadastro de imagens (soldadura)", tab="sol_imagens", ficheiro=True, unico=("nome",),
                       campos=(("Nome", "nome"), ("Descrição", "descricao"), ("Adicionada por", "criado_por"), ("Adicionada em", "criado_em"))),
    "sol_ficheiro": dict(rot="Ficheiro de certificado de soldador", tab="sol_ficheiros", ficheiro=True, pai=("grupo", "sol_certificados", "O certificado deste ficheiro já não existe."),
                         campos=(("Ficheiro", "nome"), ("Anexado por", "criado_por"), ("Anexado em", "criado_em"))),
    "ge_item": dict(rot="Risco ou oportunidade (Gestão Estratégica)", tab="ge_itens", unico=("ref",), campos=(("Nº", "ref"), ("Descrição", "descricao"), ("Probabilidade", "prob"), ("Severidade", "sev"), ("Responsável", "resp_texto"), ("Medida", "medida"))),
    "ge_anexo": dict(rot="Anexo de indicador (Gestão Estratégica)", tab="ge_anexos", ficheiro=True, pai=("ind_id", "ge_indicadores", "O indicador deste anexo já não existe."),
                     campos=(("Ficheiro", "nome"), ("Nota", "nota"), ("Carregado por", "criado_por"), ("Carregado em", "criado_em"))),
    "ge_objetivo": dict(rot="Objetivo da qualidade (Gestão Estratégica)", tab="ge_objetivos", pai=("ind_id", "ge_indicadores", "O indicador deste objetivo já não existe."), campos=(("Objetivo", "texto"),)),
    "aut_anexo_p": dict(rot="Anexo de auditoria (Auditorias)", tab="aut_anexos", ficheiro=True, pai=("prog_id", "aut_programa", "A auditoria deste anexo já não existe."),
                        campos=(("Ficheiro", "nome"), ("Nota", "nota"), ("Carregado por", "criado_por"), ("Carregado em", "criado_em"))),
    "aut_anexo_c": dict(rot="Anexo de constatação (Auditorias)", tab="aut_anexos", ficheiro=True, pai=("cons_id", "aut_constatacoes", "A constatação deste anexo já não existe."),
                        campos=(("Ficheiro", "nome"), ("Nota", "nota"), ("Carregado por", "criado_por"), ("Carregado em", "criado_em"))),
    "aut_anexo_e": dict(rot="Anexo de verificação de eficácia (Auditorias)", tab="aut_anexos", ficheiro=True, pai=("efic_id", "aut_eficacia", "A verificação de eficácia deste anexo já não existe."),
                        campos=(("Ficheiro", "nome"), ("Nota", "nota"), ("Carregado por", "criado_por"), ("Carregado em", "criado_em"))),
    "aut_programa": dict(rot="Auditoria do programa (Auditorias)", tab="aut_programa", filhos=(("aut_anexos", "prog_id", False),), unico=("cod",), campos=(("Código", "cod"), ("Ano", "ano"), ("Tipo", "tipo"), ("Planeada", "planeada"), ("Realizada", "realizada"))),
    "aut_constatacao": dict(rot="Constatação (Auditorias)", tab="aut_constatacoes", filhos=(("aut_anexos", "cons_id", False),), unico=("cod",), campos=(("Referência", "cod"), ("Origem", "origem"), ("Tipo", "tipo"), ("Estado", "estado"))),
    "aut_eficacia": dict(rot="Verificação de eficácia (Auditorias)", tab="aut_eficacia", filhos=(("aut_anexos", "efic_id", False),), campos=(("Ocorrência", "ocorr"), ("Origem", "origem"), ("Prazo", "prazo"))),
    "aut_documento": dict(rot="Documento do dossiê de auditorias", tab="aut_documentos", unico=("cod",), campos=(("ID", "cod"), ("Ficheiro", "ficheiro"), ("Tipo", "tipo"), ("Ano", "ano"))),
    "aut_lacuna": dict(rot="Lacuna (Auditorias)", tab="aut_lacunas", campos=(("Nº", "num"), ("Lacuna", "lacuna"), ("Estado", "estado"))),
    "aut_roteiro": dict(rot="Tarefa do roteiro de certificação (Auditorias)", tab="aut_roteiro", campos=(("Fase", "fase"), ("Tarefa", "tarefa"), ("Estado", "estado"))),
    "aut_requisito": dict(rot="Requisito (Auditorias)", tab="aut_requisitos", campos=(("Cláusula", "clausula"), ("Tema", "tema"), ("Prioridade", "prioridade"))),
    "aut_fonte": dict(rot="Fonte de aspetos e perigos (Auditorias)", tab="aut_fontes", campos=(("Fonte", "fonte"), ("Aspetos e perigos", "aspetos"))),
    "dos_dossier": dict(rot="Dossier de qualidade (Dossiers)", tab="dos_dossiers", unico=("num", "rev"), filhos=(("dos_ficheiros", "dos_id", False),),
                        campos=(("Nº da obra", "num"), ("Revisão", "rev"), ("Cliente", "cli"), ("Obra", "obra"), ("Estado", "estado"))),
    "dos_ficheiro": dict(rot="Documento de dossier de qualidade", tab="dos_ficheiros", ficheiro=True, pai=("dos_id", "dos_dossiers", "O dossier deste documento já não existe."),
                         campos=(("Ficheiro", "nome"), ("Carregado por", "criado_por"), ("Carregado em", "criado_em"))),
    "orc_orcamento": dict(rot="Orçamento (Orçamentação)", tab="orc_orcamentos", unico=("num", "rev"), filhos=(("orc_linhas", "orc_id", False), ("orc_historico", "orc_id", False)),
                          campos=(("Nº", "num"), ("Revisão", "rev"), ("Cliente", "cliente"), ("Obra", "obra"), ("Local", "local"), ("Data", "data"), ("Estado", "estado"))),
    "rmm_familia": dict(rot="Grupo de RMM", tab="rmm_familias", unico=("grupo_id", "nome"), pai=("grupo_id", "rmm_grupos", "A família deste grupo já não existe."),
                        campos=(("Nome", "nome"), ("Estado", "ativo"))),
}


def _lixo_registo(c, entidade, row, titulo, quem, extra=None, ligacoes=None):
    """Guarda na Reciclagem um registo apagado (e o que dele depende) para poder ser restaurado tal como estava."""
    cfg = REGISTOS[entidade]
    dados = {"row": _linha_dict(c, cfg["tab"], row), "filhos": {}, "extra": extra or {}, "ligacoes": ligacoes or []}
    chave = row["equipamento_id"] if cfg.get("pk_pai") else row["id"]
    for tab, fk, _ in cfg.get("filhos", ()):
        dados["filhos"][tab] = [_linha_dict(c, tab, x) for x in c.execute("SELECT * FROM %s WHERE %s=?" % (tab, fk), (chave,)).fetchall()]
    info = {}
    if cfg.get("ficheiro"):
        if not dados["row"].get("nome"):  # as fotos não têm nome: dá-se um, com a extensão certa para se poder ver
            dados["row"]["nome"] = "Foto" + (mimetypes.guess_extension(dados["row"].get("mime") or "") or "")
        dados["row"].setdefault("tamanho", None)
        if not dados["row"]["tamanho"]:
            dados["row"]["tamanho"] = _tam_b64(dados["row"].get("conteudo"))
        dados["ficheiros"] = [dados["row"]]
        info = {"ficheiros": 1, "bytes": dados["row"]["tamanho"]}
    elif dados["filhos"].get("normas_ficheiros"):
        dados["ficheiros"] = dados["filhos"]["normas_ficheiros"]
        info = {"ficheiros": len(dados["ficheiros"]), "bytes": sum(f.get("tamanho") or 0 for f in dados["ficheiros"])}
    _guardar_lixo(c, entidade, chave, titulo, dados, info, quem)


def _tam_b64(v):
    return len(_decode(v)) if isinstance(v, dict) and "b64" in v else 0


def _existe(c, tab, col, val):
    return val is not None and c.execute("SELECT 1 FROM %s WHERE %s=?" % (tab, col), (val,)).fetchone() is not None


def _restaurar_registo(c, entidade, d, titulo):
    cfg = REGISTOS[entidade]
    row = dict(d["row"])
    tab = cfg["tab"]
    if cfg.get("pai"):
        col, tp, msg = cfg["pai"]
        pk = "id"
        if not _existe(c, tp, pk, row.get(col)):
            raise ErroHTTP(409, msg)
    for col, tn in cfg.get("nulos", ()):
        if row.get(col) is not None and not _existe(c, tn, "id", row[col]):
            row[col] = None
    if cfg.get("unico"):
        cond = " AND ".join("lower(%s)=lower(?)" % k if isinstance(row.get(k), str) else "%s=?" % k for k in cfg["unico"])
        if c.execute("SELECT 1 FROM %s WHERE %s" % (tab, cond), tuple(row.get(k) for k in cfg["unico"])).fetchone():
            raise ErroHTTP(409, "Já existe %s «%s» — não é possível restaurar enquanto existir." % (cfg["rot"].lower(), titulo))
    if entidade == "material" and row.get("codigo") and c.execute("SELECT 1 FROM eq_materiais WHERE lower(codigo)=lower(?)", (row["codigo"],)).fetchone():
        raise ErroHTTP(409, "Já existe outro material com o código «%s»." % row["codigo"])
    if entidade == "material" and row.get("fornecedor_id") is not None and not _existe(c, "eq_fornecedores", "id", row["fornecedor_id"]):
        row["fornecedor_id"] = None  # o fornecedor já não existe: o material volta só com o nome em texto
    if entidade == "material":
        if row.get("unidade_id") is None or not _existe(c, "eq_unidades", "id", row["unidade_id"]):
            raise ErroHTTP(409, "A unidade deste material já não existe. Restaure primeiro a unidade (Reciclagem) ou crie-a de novo.")
    if entidade == "pessoa" and row.get("codigo") and c.execute("SELECT 1 FROM pessoas WHERE lower(codigo)=lower(?)", (row["codigo"],)).fetchone():
        raise ErroHTTP(409, "Já existe outra pessoa com o código «%s» — não é possível restaurar enquanto existir." % row["codigo"])
    if entidade == "eq_foto" and _existe(c, "eq_fotos", "equipamento_id", row["equipamento_id"]):
        raise ErroHTTP(409, "Este equipamento já tem outra foto.")
    if entidade == "rmm_foto" and _existe(c, "rmm_fotos", "equipamento_id", row["equipamento_id"]):
        raise ErroHTTP(409, "Este RMM já tem outra foto.")
    if entidade == "eq_ficheiro" or entidade == "eq_mov_ficheiro" or entidade == "tarefa_ficheiro" or entidade == "norma_ficheiro" or entidade == "doc_versao" or entidade == "tarefa_comentario":
        novo = _inserir(c, tab, row, sem=("id",)).lastrowid
    elif cfg.get("texto_id") or cfg.get("pk_pai"):
        if cfg.get("texto_id") and _existe(c, tab, "id", row.get("id")):
            raise ErroHTTP(409, "Já existe um registo com este identificador.")
        _inserir(c, tab, row)
        novo = row.get("id")
    else:
        livre = _id_livre(c, tab, row.get("id"))
        novo = _inserir(c, tab, row, sem=() if livre else ("id",)).lastrowid or livre
    for ftab, fk, manter in cfg.get("filhos", ()):
        for f in d.get("filhos", {}).get(ftab, []):
            f = dict(f)
            f[fk] = novo
            if ftab == "eq_mat_conv" and not _existe(c, "eq_unidades", "id", f.get("unidade_id")):
                continue
            if ftab == "eq_mat_hab" and not (_existe(c, "eq_unidades", "id", f.get("unidade_id")) and (f.get("equipamento_id") is None or _existe(c, "equipamentos", "id", f.get("equipamento_id")))
                                              and (f.get("tipo_id") is None or _existe(c, "eq_tipos", "id", f.get("tipo_id")))):
                continue
            _inserir(c, ftab, f, sem=() if manter else ("id",))
    for doc_id, req_id in d.get("ligacoes", []):  # ligações de documentos a requisitos
        if _existe(c, "documentos", "id", doc_id) and _existe(c, "requisitos", "id", req_id) and not c.execute(
                "SELECT 1 FROM documento_requisito WHERE doc_id=? AND req_id=?", (doc_id, req_id)).fetchone():
            c.execute("INSERT INTO documento_requisito(doc_id,req_id) VALUES(?,?)", (doc_id, req_id))
    return novo


def _lixo_doc_ficheiro(c, f, quem, titulo):
    """Anexo de documento retirado (a versão em vigor): guarda o conteúdo; se havia versões anteriores a mais recente passa a vigorar."""
    _guardar_lixo(c, "doc_ficheiro", f["id"], titulo,
                  {"row": _linha_dict(c, "ficheiros", f), "filhos": {}, "extra": {}, "ligacoes": [], "ficheiros": [_linha_dict(c, "ficheiros", f)]},
                  {"ficheiros": 1, "bytes": f["tamanho"] or 0}, quem)


def _restaurar_doc_ficheiro(c, d):
    f = dict(d["row"])
    if not _existe(c, "documentos", "id", f.get("doc_id")):
        raise ErroHTTP(409, "O documento deste anexo já não existe.")
    atual = c.execute("SELECT id, numero FROM ficheiros WHERE id=?", (f.get("id"),)).fetchone()
    if atual:  # o anexo continua lá (a versão anterior passou a vigorar): volta como versão anterior
        _inserir(c, "ficheiro_versoes", dict(f, ficheiro_id=atual["id"], numero=f.get("numero") or 1, criado_por=f.get("criado_por"), nota=f.get("nota")), sem=("id",))
        return atual["id"]
    return _inserir(c, "ficheiros", f).lastrowid or f.get("id")



# Que tipos de registo da Reciclagem pertencem a cada secção (o mesmo filtro da Auditoria)
LIXO_SECOES = {"doc": ("documento", "tarefa", "doc_ficheiro", "doc_versao", "tarefa_ficheiro", "tarefa_comentario", "norma", "norma_ficheiro", "requisito"),
               "maq": ("equipamento", "eq_tipo", "eq_intervencao", "eq_ficheiro", "eq_mov_ficheiro", "eq_mov", "eq_foto", "eq_interv_foto", "material", "eq_grupo", "eq_familia", "eq_unidade", "eq_fornecedor", "relatorio"),
               "rmm": ("rmm_equipamento", "rmm_calibracao", "rmm_ficheiro", "rmm_foto", "rmm_tipo", "rmm_grupo", "rmm_familia", "rmm_criterio"), "nc": ("nc_registo",),
               "sol": ("sol_certificado", "sol_ficheiro", "sol_eps", "sol_imagem"), "ge": ("ge_item", "ge_objetivo", "ge_anexo"), "orc": ("orc_orcamento",), "aut": ("aut_programa", "aut_constatacao", "aut_eficacia", "aut_documento", "aut_lacuna", "aut_roteiro", "aut_requisito", "aut_fonte", "aut_anexo_p", "aut_anexo_c", "aut_anexo_e"), "dos": ("dos_dossier", "dos_ficheiro")}


def _lixo_filtro(secao):
    if not secao:
        return "", []
    if secao not in LIXO_SECOES:
        raise ValueError("Secção inválida.")
    ents = LIXO_SECOES[secao]
    return (" WHERE entidade IN (%s)" % ",".join("?" * len(ents))) if ents else " WHERE 1=0", list(ents)


LIXEIRA_DIAS_PADRAO = 30


def lixeira_dias(c):
    r = c.execute("SELECT valor FROM meta WHERE chave='lixeira_dias'").fetchone()
    try:
        return max(0, int(r[0])) if r else LIXEIRA_DIAS_PADRAO
    except (TypeError, ValueError):
        return LIXEIRA_DIAS_PADRAO


def listar_lixeira(c, secao="", tam=300):
    """Os `tam` itens mais recentes (50 a 5000) + «total» e «temMais»: a Reciclagem cresce sem parar, por isso o ecrã pede mais com «Carregar mais»."""
    tam = max(50, min(5000, tam))
    itens = []
    cond, par = _lixo_filtro(secao)
    for r in c.execute("SELECT id, entidade, ref_id, titulo, info, lote, apagado_por, apagado_em FROM lixeira" + cond + " ORDER BY id DESC LIMIT %d" % (tam + 1), tuple(par)).fetchall()[:tam]:
        try:
            info = json.loads(r["info"] or "{}")
        except ValueError:
            info = {}
        itens.append({"id": r["id"], "entidade": r["entidade"], "titulo": r["titulo"], "info": info, "lote": r["lote"] or "",
                      "por": r["apagado_por"] or "", "em": r["apagado_em"]})
    total = c.execute("SELECT COUNT(*) FROM lixeira" + cond, tuple(par)).fetchone()[0]
    return {"dias": lixeira_dias(c), "itens": itens, "secao": secao, "total": total, "temMais": total > len(itens)}


def gravar_lixeira_dias(c, u, d):
    dias = _int_entre(d.get("dias", LIXEIRA_DIAS_PADRAO), 0, 3650, "Dias na Reciclagem")
    with c:
        antes = lixeira_dias(c)
        _meta(c, "lixeira_dias", str(dias))
        if antes != dias:
            auditar(c, u["username"], "alterar", "lixeira", None, "Reciclagem",
                    json.dumps({"Dias até apagar definitivamente (0 = nunca)": [str(antes), str(dias)]}, ensure_ascii=False))
    return listar_lixeira(c)


def restaurar_lixeira(c, u, lid):
    with c:
        r = c.execute("SELECT * FROM lixeira WHERE id=?", (lid,)).fetchone()
        if not r:
            raise ErroHTTP(404, "Item não encontrado na Reciclagem.")
        d = json.loads(r["dados"])
        if r["entidade"] == "documento":
            doc = dict(d["doc"])
            if c.execute("SELECT 1 FROM documentos WHERE id=?", (doc["id"],)).fetchone():
                raise ErroHTTP(409, "Já existe um documento com este identificador.")
            if doc.get("responsavel_id") and not c.execute("SELECT 1 FROM pessoas WHERE id=?", (doc["responsavel_id"],)).fetchone():
                doc["responsavel_id"] = None  # a pessoa já não existe: fica o nome em texto
            _inserir(c, "documentos", doc)
            validos = {x[0] for x in c.execute("SELECT id FROM requisitos")}
            for rq in d.get("reqs", []):
                if rq in validos:
                    c.execute("INSERT INTO documento_requisito(doc_id,req_id) VALUES(?,?)", (doc["id"], rq))
            for f in d.get("ficheiros", []):
                nf = _inserir(c, "ficheiros", dict(f, doc_id=doc["id"]), sem=("id", "versoes")).lastrowid
                for v in f.get("versoes", []):
                    _inserir(c, "ficheiro_versoes", dict(v, ficheiro_id=nf), sem=("id",))
            ref = "%s – %s" % (doc["cod"], doc["titulo"])
        elif r["entidade"] == "equipamento":
            ref = _restaurar_equip(c, d)
        elif r["entidade"] == "eq_tipo":
            ref = _restaurar_eq_tipo(c, d)
        elif r["entidade"] == "eq_intervencao":
            ref = _restaurar_eq_intervencao(c, d)
        elif r["entidade"] == "doc_ficheiro":
            _restaurar_doc_ficheiro(c, d)
            ref = r["titulo"]
        elif r["entidade"] in LIXO_SECOES["rmm"]:
            from sgq.rmm.reciclagem import restaurar as _restaurar_rmm  # (import aqui para evitar importação circular)
            ref = _restaurar_rmm(c, r["entidade"], d, r["titulo"])
        elif r["entidade"] in LIXO_SECOES["nc"]:
            from sgq.nc.reciclagem import restaurar as _restaurar_nc  # (import aqui para evitar importação circular)
            ref = _restaurar_nc(c, d, r["titulo"])
        elif r["entidade"] == "sol_certificado":
            from sgq.soldadura.reciclagem import restaurar as _restaurar_sol  # (import aqui para evitar importação circular)
            ref = _restaurar_sol(c, d, r["titulo"])
        elif r["entidade"] == "sol_eps":
            from sgq.soldadura.reciclagem import restaurar_eps as _restaurar_sol_eps
            ref = _restaurar_sol_eps(c, d, r["titulo"])
        elif r["entidade"] in REGISTOS:
            _restaurar_registo(c, r["entidade"], d, r["titulo"])
            ref = r["titulo"]
        else:
            t = dict(d["tarefa"])
            if c.execute("SELECT 1 FROM tarefas WHERE id=?", (t["id"],)).fetchone():
                raise ErroHTTP(409, "Já existe uma tarefa com este identificador.")
            if t.get("responsavel_id") and not c.execute("SELECT 1 FROM pessoas WHERE id=?", (t["responsavel_id"],)).fetchone():
                t["responsavel_id"] = None
            _inserir(c, "tarefas", t)
            for f in d.get("ficheiros", []):
                _inserir(c, "tarefa_ficheiros", dict(f, tarefa_id=t["id"]), sem=("id",))
            for x in d.get("comentarios", []):
                _inserir(c, "tarefa_comentarios", dict(x, tarefa_id=t["id"]), sem=("id",))
            ref = t["titulo"]
        c.execute("DELETE FROM lixeira WHERE id=?", (lid,))
        auditar(c, u["username"], "restaurar", r["entidade"], r["ref_id"], ref, "restaurado da Reciclagem")
        if r["entidade"] in LIXO_SECOES["maq"]:
            _bump_equip(c)
        elif r["entidade"] not in LIXO_SECOES["rmm"] and r["entidade"] not in LIXO_SECOES["nc"] and r["entidade"] not in LIXO_SECOES["sol"] and r["entidade"] not in LIXO_SECOES["ge"] and r["entidade"] not in LIXO_SECOES["orc"] and r["entidade"] not in LIXO_SECOES["aut"] and r["entidade"] not in LIXO_SECOES["dos"]:
            _bump(c)


def _id_livre(c, tabela, id_):
    """O identificador antigo, se ainda estiver livre (assim as referências antigas continuam a apontar para o mesmo registo); senão None."""
    return id_ if id_ is not None and not c.execute("SELECT 1 FROM %s WHERE id=?" % tabela, (id_,)).fetchone() else None


def _restaurar_equip(c, d):
    eq = dict(d["equip"])
    if c.execute("SELECT 1 FROM equipamentos WHERE lower(cod)=lower(?)", (eq["cod"],)).fetchone():
        raise ErroHTTP(409, "Já existe um equipamento com o código «%s»." % eq["cod"])
    if eq.get("responsavel_id") and not c.execute("SELECT 1 FROM pessoas WHERE id=?", (eq["responsavel_id"],)).fetchone():
        eq["responsavel_id"] = None
    eq["area_id"] = None
    if eq.get("setor_id") and not c.execute("SELECT 1 FROM setores WHERE id=?", (eq["setor_id"],)).fetchone():
        eq["setor_id"] = None
    livre = _id_livre(c, "equipamentos", eq.get("id"))
    nid = _inserir(c, "equipamentos", eq, sem=() if livre else ("id",)).lastrowid or livre
    for l in d.get("plano", []):
        tid = l.get("tipo_id")
        if not c.execute("SELECT 1 FROM eq_tipos WHERE id=? AND lower(texto)=lower(?)", (tid, l.get("tipo_texto") or "")).fetchone():
            r = c.execute("SELECT id FROM eq_tipos WHERE lower(texto)=lower(?)", (l.get("tipo_texto") or "",)).fetchone()
            tid = r[0] if r else c.execute("INSERT INTO eq_tipos(texto,ativo,criado_por,criado_em) VALUES(?,1,?,?)", (l["tipo_texto"], "(Reciclagem)", agora())).lastrowid
        if not c.execute("SELECT 1 FROM eq_plano WHERE equipamento_id=? AND tipo_id=?", (nid, tid)).fetchone():
            c.execute("INSERT INTO eq_plano(equipamento_id,tipo_id,n,u,ultima) VALUES(?,?,?,?,?)", (nid, tid, l["n"], l["u"], l.get("ultima")))
    if d.get("foto"):
        _inserir(c, "eq_fotos", dict(d["foto"], equipamento_id=nid))
    for f in d.get("ficheiros", []):
        _inserir(c, "eq_ficheiros", dict(f, equipamento_id=nid), sem=("id",))
    for h in d.get("hist", []):
        _inserir(c, "eq_verif_hist", dict(h, equipamento_id=nid), sem=("id",))
    return _eq_ref({"cod": eq["cod"], "descricao": eq.get("descricao") or ""})


def _restaurar_eq_tipo(c, d):
    t = dict(d["tipo"])
    if c.execute("SELECT 1 FROM eq_tipos WHERE lower(texto)=lower(?)", (t["texto"],)).fetchone():
        raise ErroHTTP(409, "Já existe uma intervenção preventiva com este texto.")
    livre = _id_livre(c, "eq_tipos", t.get("id"))
    _inserir(c, "eq_tipos", t, sem=() if livre else ("id",))
    return t["texto"]


def _restaurar_eq_intervencao(c, d):
    i = dict(d["int"])
    if not c.execute("SELECT 1 FROM equipamentos WHERE id=?", (i["equipamento_id"],)).fetchone():
        raise ErroHTTP(409, "O equipamento desta intervenção já não existe.")
    livre = _id_livre(c, "eq_intervencoes", i.get("id"))
    _inserir(c, "eq_intervencoes", i, sem=() if livre else ("id",))
    if i.get("fim"):
        _baixa_stock(c, _json_lista(i.get("materiais")), -1, "(restauro)", i.get("id"), (i["equipamento_id"], d.get("equip_ref") or ""), "Intervenção restaurada da Reciclagem")  # restaurar volta a dar baixa
    return "%s · %s" % (d.get("equip_ref") or "", _fmt_data(i.get("data_exec") or i.get("dia")))


def _lixo_dados(c, lid):
    r = c.execute("SELECT * FROM lixeira WHERE id=?", (lid,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Item não encontrado na Reciclagem.")
    return r, json.loads(r["dados"])


def detalhe_lixeira(c, lid):
    """O que está guardado num item da Reciclagem (campos, anexos, comentários), para ver antes de restaurar."""
    r, d = _lixo_dados(c, lid)
    if r["entidade"] == "documento":
        x = d["doc"]
        pares = (("Código", x.get("cod")), ("Título", x.get("titulo")), ("Tipo", x.get("tipo")), ("Estado", x.get("estado")), ("Responsável", x.get("responsavel")),
                 ("Versão", x.get("versao")), ("Aprovação", x.get("aprovacao")), ("Revisão", x.get("revisao")), ("Obrigação", x.get("obrigacao")),
                 ("Localização", x.get("localizacao")), ("Requisitos ligados", len(d.get("reqs", [])) or ""))
    elif r["entidade"] == "equipamento":
        x = d["equip"]
        pares = (("Código", x.get("cod")), ("Descrição", x.get("descricao")), ("Marca", x.get("marca")), ("N.º de série", x.get("serie")),
                 ("Localização", x.get("localizacao")), ("Observações", x.get("obs")), ("Estado", "Ativo" if x.get("ativo") else "Inativo"),
                 ("Intervenções preventivas no plano", len(d.get("plano", [])) or ""), ("Foto", "sim" if d.get("foto") else ""))
    elif r["entidade"] == "eq_tipo":
        x = d["tipo"]
        pares = (("Intervenção preventiva", x.get("texto")), ("Estado", "Ativa" if x.get("ativo") else "Inativa"))
    elif r["entidade"] == "eq_intervencao":
        x = d["int"]
        pares = (("Equipamento", d.get("equip_ref")), ("Tipo", x.get("tipo_extra") or "Intervenção preventiva (plano)"), ("Descrição", x.get("descricao")),
                 ("Quem", x.get("quem")), ("Data da execução", _fmt_data(x.get("data_exec") or x.get("dia"))),
                 ("Duração", _min_txt(x.get("segundos")) if x.get("fim") else ""), ("Intervenções preventivas", "; ".join(i.get("x", "") for i in _json_lista(x.get("itens")))),
                 ("Observações", x.get("obs")))
    elif r["entidade"] == "doc_ficheiro":
        x = d["row"]
        pares = (("Ficheiro", x.get("nome")), ("Versão", x.get("numero")), ("Nota", x.get("nota")), ("Criado em", x.get("criado_em")))
    elif r["entidade"] in ("rmm_equipamento", "rmm_calibracao", "rmm_criterio"):
        from sgq.rmm.reciclagem import detalhe as _detalhe_rmm
        pares = _detalhe_rmm(r["entidade"], d)
    elif r["entidade"] in LIXO_SECOES["nc"]:
        from sgq.nc.reciclagem import detalhe as _detalhe_nc
        pares = _detalhe_nc(d)
    elif r["entidade"] == "sol_certificado":
        from sgq.soldadura.reciclagem import detalhe as _detalhe_sol
        pares = _detalhe_sol(d)
    elif r["entidade"] == "sol_eps":
        from sgq.soldadura.reciclagem import detalhe_eps as _detalhe_sol_eps
        pares = _detalhe_sol_eps(d)
    elif r["entidade"] in REGISTOS:
        x = d["row"]
        pares = tuple((rot, ("Ativo" if x.get(k) else "Inativo") if k == "ativo" else x.get(k)) for rot, k in REGISTOS[r["entidade"]]["campos"])
        if d.get("extra", {}).get("pai"):
            pares = (("Pertencia a", d["extra"]["pai"]),) + pares
        if d.get("filhos", {}).get("requisitos"):
            pares += (("Requisitos", len(d["filhos"]["requisitos"])),)
    else:
        x = d["tarefa"]
        pares = (("Título", x.get("titulo")), ("Tipo", x.get("tipo")), ("Setor", x.get("area")), ("Documentos", x.get("doc_cod")), ("Responsável", x.get("responsavel")),
                 ("Prazo", x.get("prazo")), ("Estado", x.get("estado")), ("Repete", x.get("periodicidade")))
    ficheiros = [{"n": i, "nome": f.get("nome") or "", "tamanho": f.get("tamanho") or 0,
                  "mime": f.get("mime") or mimetypes.guess_type(f.get("nome") or "")[0] or "", "versoes": len(f.get("versoes", []))}
                 for i, f in enumerate(d.get("ficheiros", []))]
    coms = [{"nome": k.get("nome") or k.get("utilizador") or "", "texto": k.get("texto") or "", "em": k.get("criado_em") or ""} for k in d.get("comentarios", [])[:200]]
    return {"id": r["id"], "entidade": r["entidade"], "titulo": r["titulo"], "por": r["apagado_por"] or "", "em": r["apagado_em"],
            "campos": [[k, _txt(v)] for k, v in pares if _txt(v).strip()], "ficheiros": ficheiros, "comentarios": coms}


def ficheiro_lixeira(c, lid, n):
    """(nome, mime, bytes) de um anexo guardado na Reciclagem."""
    r, d = _lixo_dados(c, lid)
    fs = d.get("ficheiros", [])
    if not 0 <= n < len(fs):
        raise ErroHTTP(404, "Anexo não encontrado.")
    f = fs[n]
    return f.get("nome") or "anexo", f.get("mime") or mimetypes.guess_type(f.get("nome") or "")[0] or "application/octet-stream", _decode(f["conteudo"])


def restaurar_lixeira_lote(c, u, ids):
    """Restaura vários itens; os que não podem (ex.: o identificador já existe) ficam na Reciclagem e vêm na lista de erros."""
    feitos, erros = 0, []
    for lid in ids[:500]:
        r = c.execute("SELECT titulo FROM lixeira WHERE id=?", (lid,)).fetchone()
        try:
            restaurar_lixeira(c, u, lid)
            feitos += 1
        except ErroHTTP as x:
            erros.append({"id": lid, "titulo": r["titulo"] if r else str(lid), "msg": x.msg})
        except Exception as x:   # um item com problema não impede os restantes
            LOG.error("Restaurar da Reciclagem (%s): %s", lid, x)
            erros.append({"id": lid, "titulo": r["titulo"] if r else str(lid), "msg": "Não foi possível restaurar este item."})
    return {"restaurados": feitos, "erros": erros}


def apagar_da_lixeira(c, u, lid=None, secao=""):
    with c:
        if lid is None:
            cond, par = _lixo_filtro(secao)
            n = c.execute("SELECT COUNT(*) FROM lixeira" + cond, tuple(par)).fetchone()[0]
            c.execute("DELETE FROM lixeira" + cond, tuple(par))
            auditar(c, u["username"], "eliminar", "lixeira", None, "Reciclagem",
                    "esvaziada%s (%d item(ns) apagados definitivamente)" % ((" · " + SECOES[secao]) if secao else "", n))
            return
        r = c.execute("SELECT entidade, titulo FROM lixeira WHERE id=?", (lid,)).fetchone()
        if not r:
            raise ErroHTTP(404, "Item não encontrado na Reciclagem.")
        c.execute("DELETE FROM lixeira WHERE id=?", (lid,))
        auditar(c, u["username"], "eliminar", "lixeira", lid, r["titulo"], "apagado definitivamente da Reciclagem (%s)" % r["entidade"])


def purgar_lixeira(c):
    dias = lixeira_dias(c)
    if not dias:
        return
    corte = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=dias)).strftime("%Y-%m-%d %H:%M:%S")
    n = c.execute("DELETE FROM lixeira WHERE apagado_em < ?", (corte,)).rowcount
    if n:
        auditar(c, "(automático)", "eliminar", "lixeira", None, "Reciclagem", "%d item(ns) com mais de %d dias apagados definitivamente" % (n, dias))


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import SECOES
from sgq.documental.normas import _bump
from sgq.maquinas.equipamentos import _eq_ref, _json_lista
from sgq.maquinas.intervencoes import _baixa_stock, _min_txt
from sgq.maquinas.util import _bump_equip, _fmt_data
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.copias import _int_entre
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.log import LOG
from sgq.nucleo.util import _txt, agora
