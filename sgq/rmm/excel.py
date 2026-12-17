"""RMM: importação a partir de Excel (.xlsx) em cada aba (equipamentos, verificações, critérios, tipos) e modelos para descarregar.

Usa o leitor e o gerador de modelos já existentes em sgq/comum/entrada_dados/importar.py. O fluxo é sempre o mesmo: o ficheiro é lido e validado
(«pré-visualização», nada é gravado) e só depois, com a pessoa a confirmar, é gravado. Linhas com erro ficam de fora; as outras entram."""

from sgq.comum.entrada_dados import importar
from sgq.rmm.calculo import hoje, proxima_data
from sgq.rmm.dados import (CAT, ESTADOS_EQ, TIPOS_CAL, aud, guardar_equipamento, guardar_tipo, nome_utilizador, novo_criterio, txt)

MAX_LINHAS = 3000
ORIGEM = "Importado (Excel)"
# módulo do RMM exigido (editar) para importar cada tabela
PERMISSAO = {"rm_equip": "rmm", "rm_cal": "rmm", "rm_crit": "rmmcr", "rm_tipos": "rmmcr"}
NOMES = {"rm_equip": "RMMs", "rm_cal": "Verificações", "rm_crit": "Critérios", "rm_tipos": "Tipos de RMM"}
PERIODOS_MESES = {"mensal": 1, "trimestral": 3, "semestral": 6, "anual": 12, "bienal": 24}

_F = lambda k, rot, ajuda, ex, **kw: dict(k=k, rot=rot, alias=kw.pop("alias", []), ajuda=ajuda, ex=ex, **kw)
importar.CAMPOS["rm_tipos"] = [
    _F("nome", "Tipo de RMM", "Nome do tipo (único). Se já existir, é atualizado.", "Paquímetro", obrig=True, alias=["tipo", "nome", "designacao", "nome do tipo"]),
    _F("periodicidade", "Periodicidade (meses)", "Meses entre verificações, sugeridos para este tipo (1 a 240). Também aceita Mensal, Trimestral, Semestral ou Anual.", "12", alias=["periodicidade", "meses", "frequencia", "intervalo"]),
    _F("instrucao", "Instrução / procedimento", "Texto livre: instrução ou procedimento de verificação deste tipo.", "IT 12 – Verificação de paquímetros", alias=["instrucao", "procedimento", "notas", "obs", "observacoes"]),
]
importar.CAMPOS["rm_crit"] = [
    _F("nome", "Critério", "Nome do critério. Se já existir um com este nome, a linha é ignorada (para mudar o valor use «Nova versão» em Critérios).", "Paquímetro ±0,05 mm", obrig=True, alias=["criterio", "nome", "designacao"]),
    _F("tipo", "Tipo de RMM", "Tipo a que se aplica (opcional). Se não existir, é criado.", "Paquímetro", lista="tipos", alias=["tipo", "tipo de rmm", "tipo de equipamento", "categoria"]),
    _F("valor", "Valor do limite", "Número maior que zero (vírgula ou ponto). É o erro máximo aceite.", "0,05", obrig=True, alias=["valor", "limite", "valor do limite", "erro maximo", "tolerancia"]),
    _F("unidade", "Unidade", "Unidade do limite (mm, °, %, bar…).", "mm", alias=["unidade", "un", "unid"]),
    _F("relativo", "Em % da leitura (Sim/Não)", "Sim se o limite é uma percentagem da leitura. Se vazio e a unidade for «%», fica Sim.", "Não", lista="simnao", alias=["relativo", "em percentagem", "percentagem", "% da leitura"]),
    _F("regra", "Regra de decisão", "«Conservadora» (erro + erro do padrão + incerteza < limite) ou «Simples» (erro ≤ limite). Se vazio: conservadora.", "Conservadora", lista="regras", alias=["regra", "regra de decisao", "decisao"]),
    _F("fonte", "Fonte (norma / procedimento)", "De onde vem o limite: norma, cláusula ou procedimento.", "IT 12, ponto 4.2", obrig=True, alias=["fonte", "norma", "procedimento", "origem", "referencia"]),
    _F("desde", "Em vigor desde", "Data DD/MM/AAAA. Se vazia, é hoje.", "01/01/2026", tipo="data", alias=["em vigor desde", "valido desde", "vigencia", "desde", "data"]),
    _F("notas", "Notas", "Texto livre.", "", alias=["notas", "observacoes", "obs", "comentario"]),
]
importar.CAMPOS["rm_equip"] = [
    _F("codigo", "Código", "Código do RMM (único). Se já existir, o RMM é atualizado com o que estiver preenchido.", "101", obrig=True, alias=["codigo", "cod", "n", "numero", "id", "referencia", "ref", "n equipamento"]),
    _F("designacao", "Designação", "Nome do RMM.", "Paquímetro 150 mm", obrig=True, alias=["designacao", "descricao", "nome", "equipamento"]),
    _F("tipo", "Tipo", "Tipo de RMM. Se não existir, é criado (precisa da permissão de critérios).", "Paquímetro", lista="tipos", alias=["tipo", "tipo de rmm", "tipo de equipamento", "categoria"]),
    _F("grupo", "Família", "Família do RMM (Cadastros › Famílias e grupos). Se não existir, é criada.", "Medição dimensional", lista="grupos", alias=["familia", "familia de equipamentos"]),
    _F("familia", "Grupo", "Grupo dentro da família (exige Família). Se não existir, é criado.", "Paquímetros", alias=["grupo", "subgrupo", "grupo de equipamentos"]),
    _F("marca", "Marca", "Marca.", "Mitutoyo", alias=["marca", "fabricante"]),
    _F("modelo", "Modelo", "Modelo.", "500-196-30", alias=["modelo"]),
    _F("n_serie", "Nº de série", "Número de série.", "A123456", alias=["n de serie", "numero de serie", "n serie", "serie", "ns", "n/s"]),
    _F("detentor", "Detentor (pessoa)", "Código ou nome da pessoa, como em Configurações › Pessoas. Se não for encontrada, fica só como texto (depois liga-se em Administração › Pessoas e detentores).", "Maria Silva", alias=["detentor", "responsavel", "utilizador", "pessoa", "atribuido a"]),
    _F("localizacao", "Localização", "Onde está o RMM.", "Metrologia", alias=["localizacao", "local", "onde", "posto"]),
    _F("sujeito", "Sujeito a verificação (Sim/Não)", "Se vazio fica Sim.", "Sim", lista="simnao", alias=["sujeito a calibracao", "sujeito", "calibrar", "requer calibracao"]),
    _F("modo", "Verificação (Interna/Externa)", "Quem calibra: Interna (feita cá, com padrão) ou Externa (laboratório).", "Externa", lista="modos", alias=["calibracao", "modo", "modo de calibracao", "interna externa", "tipo de calibracao"]),
    _F("periodicidade", "Periodicidade (meses)", "Meses entre verificações (1 a 240; também Mensal, Trimestral, Semestral, Anual). Se vazio usa a do tipo.", "12", alias=["periodicidade", "meses", "frequencia", "intervalo"]),
    _F("estado", "Estado", "Ativo, Fora de serviço, Em reparação ou Inativo. Se vazio fica Ativo.", "Ativo", lista="estados", alias=["estado", "situacao", "status"]),
    _F("e_padrao", "É padrão (Sim/Não)", "Sim se este RMM serve de padrão para calibrar outros.", "Não", lista="simnao", alias=["e padrao", "padrao", "serve de padrao", "eh padrao"]),
    _F("erro_padrao", "Erro do padrão", "Só para padrões: erro do certificado (número).", "0,001", alias=["erro do padrao", "erro padrao"]),
    _F("incerteza_padrao", "Incerteza do padrão", "Só para padrões: incerteza do certificado (número).", "0,002", alias=["incerteza do padrao", "incerteza padrao", "incerteza"]),
    _F("padrao", "Padrão usado (código)", "Código do RMM padrão usado nas verificações internas deste RMM (pode estar na mesma folha).", "9001", alias=["padrao usado", "equipamento padrao", "padrao utilizado", "cod padrao"]),
    _F("criterio", "Critério (nome)", "Nome de um critério de aceitação já criado em Critérios.", "Paquímetro ±0,05 mm", alias=["criterio", "criterio de aceitacao", "criterio aceitacao"]),
    _F("obs", "Observações", "Texto livre.", "", alias=["observacoes", "observacao", "notas", "nota", "obs", "comentario"]),
]
importar.CAMPOS["rm_cal"] = [
    _F("equipamento", "RMM (código)", "Código de um RMM já existente.", "101", obrig=True, alias=["equipamento", "rmm", "codigo", "cod", "n", "numero", "equipamento codigo", "rmm codigo"]),
    _F("data", "Data da verificação", "Data DD/MM/AAAA (não pode ser futura).", "20/04/2026", obrig=True, tipo="data", alias=["data da calibracao", "data", "data calibracao", "calibrado em", "ultima calibracao", "data da ultima calibracao"]),
    _F("tipo", "Tipo", "Interna, Externa ou Verificação. Se vazio usa o modo do RMM.", "Externa", lista="tiposcal", alias=["tipo", "tipo de calibracao", "modo"]),
    _F("resultado", "Resultado", "Aprovado ou Não aprovado. Se vazio fica Aprovado. Atenção: é o resultado que consta do certificado ou registo.", "Aprovado", lista="resultados", alias=["resultado", "conformidade", "conforme", "estado"]),
    _F("proxima", "Próxima verificação", "Data DD/MM/AAAA. Se vazia, calcula-se pela periodicidade do RMM.", "20/04/2027", tipo="data", alias=["proxima calibracao", "proxima", "validade", "valido ate", "proxima data", "data proxima"]),
    _F("entidade", "Laboratório / entidade", "Quem calibrou (verificações externas).", "IPQ", alias=["laboratorio", "entidade", "entidade calibradora", "fornecedor"]),
    _F("certificado", "Nº do certificado", "Número do certificado ou relatório.", "C-2026-123", alias=["certificado", "n certificado", "numero do certificado", "relatorio", "n do certificado"]),
    _F("executante", "Executante", "Código ou nome da pessoa (como em Pessoas) ou texto livre. Se vazio fica quem importa.", "Maria Silva", alias=["executante", "executado por", "calibrado por", "responsavel", "tecnico"]),
    _F("obs", "Observações", "Texto livre.", "", alias=["observacoes", "observacao", "notas", "nota", "obs", "comentario"]),
]
importar.TITULOS.update({k: v for k, v in NOMES.items()})


def listas_modelo(c):
    return {"tipos": [r["nome"] for r in c.execute("SELECT nome FROM rmm_tipos ORDER BY lower(nome)")],
            "grupos": [r["nome"] for r in c.execute("SELECT nome FROM rmm_grupos WHERE ativo=1 ORDER BY lower(nome)")], "simnao": ["Sim", "Não"], "modos": ["Interna", "Externa"],
            "estados": list(ESTADOS_EQ), "regras": ["Conservadora", "Simples"], "tiposcal": list(TIPOS_CAL), "resultados": ["Aprovado", "Não aprovado"]}


# ---------------------------------------------------------------- ler e interpretar o ficheiro
def previa(ent, dados):
    """Passo «Colunas»: as folhas do ficheiro (primeiras linhas), a linha de títulos e a associação sugerida coluna → campo."""
    folhas = []
    for f in importar.ler_xlsx(dados):
        if not f["linhas"]:
            continue
        h = importar.linha_cabecalho(ent, f["linhas"])
        sug = importar.sugerir(ent, f["linhas"][h])
        folhas.append({"nome": f["nome"], "linhas": f["linhas"][:40], "total": len(f["linhas"]), "cabecalho": h, "sugestao": {str(i): k for i, k in sug.items()}, "pontos": len(sug)})
    if not folhas:
        raise ValueError("O ficheiro não tem dados.")
    return {"folhas": folhas, "folha": max(range(len(folhas)), key=lambda i: folhas[i]["pontos"]),
            "campos": [{"k": x["k"], "rot": x["rot"], "obrig": bool(x.get("obrig")), "ajuda": x["ajuda"]} for x in importar.CAMPOS[ent]]}


def ler(ent, dados, escolha=None):
    """(cabeçalho, linhas, mapa{índice: campo}, folha) da folha que melhor corresponde, ou da que a pessoa escolheu
    («escolha» = {folha, cab, mapa}); erro claro se faltar algo obrigatório."""
    melhor = None
    folhas = [f for f in importar.ler_xlsx(dados) if f["linhas"]]
    if escolha:
        try:
            f = folhas[int(escolha["folha"])]
            h = int(escolha["cab"])
            validos = {x["k"] for x in importar.CAMPOS[ent]}
            mapa = {int(i): k for i, k in (escolha.get("mapa") or {}).items() if k in validos}
            if not 0 <= h < len(f["linhas"]):
                raise IndexError
        except (IndexError, KeyError, TypeError, ValueError):
            raise ValueError("A escolha de folha, linha de títulos ou colunas não é válida. Volte atrás e escolha de novo.")
        melhor = (h, f, mapa)
    else:
        for f in folhas:
            h = importar.linha_cabecalho(ent, f["linhas"])
            mapa = importar.sugerir(ent, f["linhas"][h])
            if melhor is None or len(mapa) > len(melhor[2]):
                melhor = (h, f, mapa)
    if not melhor:
        raise ValueError("O ficheiro não tem dados.")
    h, f, mapa = melhor
    faltam = [x["rot"] for x in importar.CAMPOS[ent] if x.get("obrig") and x["k"] not in mapa.values()]
    if faltam:
        raise ValueError("Não encontrei as colunas obrigatórias: %s. Associe-as no passo «Colunas»." % ", ".join(faltam))
    linhas = f["linhas"][h + 1:]
    if len(linhas) > MAX_LINHAS:
        raise ValueError("O ficheiro tem demasiadas linhas (máximo %d por importação)." % MAX_LINHAS)
    return f["linhas"][h], linhas, mapa, f["nome"], h


def _valores(linha, mapa):
    return {k: txt(linha[i]) if i < len(linha) else "" for i, k in mapa.items()}


def _pessoas(c):
    cod, nom = {}, {}
    for r in c.execute("SELECT id, codigo, nome, ativo FROM pessoas ORDER BY ativo"):
        if r["codigo"]:
            cod[str(r["codigo"]).strip().lower()] = r
        nom[importar.norm(r["nome"])] = r
    return cod, nom


def _achar_pessoa(pes, v):
    cod, nom = pes
    return cod.get(v.strip().lower()) or nom.get(importar.norm(v)) if v else None


def _meses(v):
    n = importar.norm(v)
    if n in PERIODOS_MESES:
        return PERIODOS_MESES[n]
    x = importar.parse_num(v)
    return int(x) if x is not None and x == int(x) and 1 <= x <= 240 else None


def _escolha(v, opcoes):
    n = importar.norm(v)
    return next((o for o in opcoes if importar.norm(o) == n), None)


# ---------------------------------------------------------------- processamento (cada linha: estado + mensagens)
def processar(c, u, ent, dados, existentes="atualizar", pode_tipos=True, escolha=None):
    """Valida e GRAVA. Para só validar, chame dentro de uma transação que depois se desfaz (ver rotas)."""
    cab, linhas, mapa, folha, h0 = ler(ent, dados, escolha)
    fn = {"rm_equip": _equipamentos, "rm_cal": _calibracoes, "rm_crit": _criterios, "rm_tipos": _tipos}[ent]
    out = []
    ctx = {"u": u, "existentes": existentes, "pes": _pessoas(c), "tipos": {importar.norm(r["nome"]): dict(r) for r in c.execute("SELECT * FROM rmm_tipos")},
           "pode_tipos": pode_tipos, "pendente_padrao": []}
    for n, l in enumerate(linhas, h0 + 2):
        if not any(txt(x) for x in l):
            continue
        v = _valores(l, mapa)
        r = {"linha": n, "ref": "", "estado": "erro", "msgs": []}
        try:
            fn(c, ctx, v, r)
        except ValueError as x:
            r["estado"], r["msgs"] = "erro", r["msgs"] + [str(x)]
        except Exception as x:  # ErroHTTP das funções de gravação: mensagem já em português
            r["estado"], r["msgs"] = "erro", r["msgs"] + [getattr(x, "msg", None) or str(x)]
        out.append(r)
    if ent == "rm_equip":
        _ligar_padroes(c, ctx, out)
    res = {"folha": folha, "linhas": out, "colunas": [{"rot": next(x["rot"] for x in importar.CAMPOS[ent] if x["k"] == k), "titulo": cab[i]} for i, k in sorted(mapa.items())],
           "resumo": {}}
    for r in out:
        res["resumo"][r["estado"]] = res["resumo"].get(r["estado"], 0) + 1
    gravados = sum(res["resumo"].get(k, 0) for k in ("novo", "atualizado"))
    aud(c, u, "importar", "rmm_importacao", None, NOMES[ent], "%s: %d gravadas, %s" % (folha, gravados, {k: v for k, v in res["resumo"].items() if k not in ("novo", "atualizado")}))
    return res


def _tipo_id(c, ctx, nome, r, pode_criar=True):
    if not nome:
        return None
    t = ctx["tipos"].get(importar.norm(nome))
    if t:
        return t["id"]
    if not pode_criar:
        raise ValueError("O tipo «%s» não existe." % nome)
    tid = guardar_tipo(c, ctx["u"], {"nome": nome})
    ctx["tipos"][importar.norm(nome)] = {"id": tid, "nome": nome, "periodicidade": None}
    r["msgs"].append("Tipo «%s» criado." % nome)
    return tid


def _tipos(c, ctx, v, r):
    nome = v.get("nome", "")
    r["ref"] = nome
    if not nome:
        raise ValueError("Falta o nome do tipo.")
    per = None
    if v.get("periodicidade"):
        per = _meses(v["periodicidade"])
        if per is None:
            r["msgs"].append("Periodicidade «%s» não reconhecida: ignorada." % v["periodicidade"])
    ex = ctx["tipos"].get(importar.norm(nome))
    if ex:
        if ctx["existentes"] == "ignorar":
            r["estado"], r["msgs"] = "existe", ["Já existe: ignorado."]
            return
        d = {"nome": ex["nome"], "periodicidade": per if per is not None else ex["periodicidade"], "instrucao": v.get("instrucao") or ex.get("instrucao") or ""}
        guardar_tipo(c, ctx["u"], d, ex["id"])
        ctx["tipos"][importar.norm(nome)] = dict(ex, periodicidade=d["periodicidade"], instrucao=d["instrucao"])
        r["estado"] = "atualizado"
        return
    tid = guardar_tipo(c, ctx["u"], {"nome": nome, "periodicidade": per, "instrucao": v.get("instrucao", "")})
    ctx["tipos"][importar.norm(nome)] = {"id": tid, "nome": nome, "periodicidade": per, "instrucao": v.get("instrucao", "")}
    r["estado"] = "novo"


def _criterios(c, ctx, v, r):
    nome = v.get("nome", "")
    r["ref"] = nome
    if not nome:
        raise ValueError("Falta o nome do critério.")
    if c.execute("SELECT 1 FROM rmm_criterios WHERE ativo=1 AND lower(nome)=lower(?)", (nome,)).fetchone():
        r["estado"], r["msgs"] = "existe", ["Já existe um critério com este nome: ignorado (para mudar o valor use «Nova versão»)."]
        return
    valor = importar.parse_num(v.get("valor"))
    if valor is None or valor <= 0:
        raise ValueError("O valor do limite tem de ser um número maior que zero.")
    if not v.get("fonte"):
        raise ValueError("Falta a fonte (norma ou procedimento).")
    rel = importar.parse_bool(v.get("relativo"), None)
    if rel is None:
        rel = "%" in v.get("unidade", "")
    regra = "conservadora"
    if v.get("regra"):
        regra = {"conservadora": "conservadora", "simples": "simples"}.get(importar.norm(v["regra"]))
        if not regra:
            raise ValueError("Regra de decisão «%s» inválida (use Conservadora ou Simples)." % v["regra"])
    desde = importar.parse_data(v.get("desde")) if v.get("desde") else hoje().isoformat()
    if not desde:
        raise ValueError("Data «Em vigor desde» inválida (use DD/MM/AAAA).")
    d = {"nome": nome, "tipo_id": _tipo_id(c, ctx, v.get("tipo", ""), r), "valor": valor, "unidade": v.get("unidade", ""), "relativo": 1 if rel else 0,
         "regra": regra, "fonte": v["fonte"], "notas": v.get("notas", ""), "valido_desde": desde}
    novo_criterio(c, ctx["u"], d)
    r["estado"] = "novo"


def _equipamentos(c, ctx, v, r):
    u = ctx["u"]
    cod, des = v.get("codigo", ""), v.get("designacao", "")
    r["ref"] = cod
    if not cod:
        raise ValueError("Falta o código.")
    ex = c.execute("SELECT * FROM rmm_equipamentos WHERE codigo=?", (cod,)).fetchone()
    if ex and ctx["existentes"] == "ignorar":
        r["estado"], r["msgs"] = "existe", ["Já existe: ignorado."]
        return
    if not ex and not des:
        raise ValueError("Falta a designação.")
    d = dict(ex) if ex else {"estado": "Ativo", "sujeito": 1}
    d["codigo"] = cod
    for k in ("designacao", "marca", "modelo", "n_serie", "localizacao", "obs"):
        if v.get(k):
            d[k] = v[k]
    if v.get("tipo"):
        d["tipo_id"] = _tipo_id(c, ctx, v["tipo"], r, pode_criar=_pode_criar_tipo(ctx))
    if v.get("grupo"):
        d["grupo"], d["familia"] = CAT.garantir(c, u["username"], v["grupo"], v.get("familia", ""))
    elif v.get("familia"):
        r["msgs"].append("Grupo «%s» sem família: ignorado." % v["familia"])
    if v.get("detentor"):
        p = _achar_pessoa(ctx["pes"], v["detentor"])
        if p:
            d["detentor_id"], d["detentor"] = p["id"], None
        else:
            d["detentor_id"], d["detentor"] = None, v["detentor"]
            r["msgs"].append("Detentor «%s» não está em Pessoas: guardado só como texto." % v["detentor"])
    if v.get("sujeito"):
        b = importar.parse_bool(v["sujeito"], None)
        if b is None:
            r["msgs"].append("«Sujeito a verificação» deve ser Sim ou Não: ignorado.")
        else:
            d["sujeito"] = 1 if b else 0
    if v.get("modo"):
        m = _escolha(v["modo"], ("Interna", "Externa"))
        if m:
            d["modo"] = m
        else:
            r["msgs"].append("Verificação «%s» não reconhecida (use Interna ou Externa): ignorada." % v["modo"])
    if v.get("periodicidade"):
        per = _meses(v["periodicidade"])
        if per:
            d["periodicidade"] = per
        else:
            r["msgs"].append("Periodicidade «%s» não reconhecida: ignorada." % v["periodicidade"])
    if not d.get("periodicidade") and d.get("tipo_id") and d.get("sujeito"):
        t = next((x for x in ctx["tipos"].values() if x["id"] == d["tipo_id"]), None)
        if t and t.get("periodicidade"):
            d["periodicidade"] = t["periodicidade"]
    if v.get("estado"):
        e_ = _escolha(v["estado"], ESTADOS_EQ)
        if e_:
            d["estado"] = e_
        else:
            r["msgs"].append("Estado «%s» não reconhecido: ignorado." % v["estado"])
    if v.get("e_padrao"):
        b = importar.parse_bool(v["e_padrao"], None)
        if b is None:
            r["msgs"].append("«É padrão» deve ser Sim ou Não: ignorado.")
        else:
            d["e_padrao"] = 1 if b else 0
    for k, rot in (("erro_padrao", "Erro do padrão"), ("incerteza_padrao", "Incerteza do padrão")):
        if v.get(k):
            x = importar.parse_num(v[k])
            if x is None:
                r["msgs"].append("%s «%s» não é um número: ignorado." % (rot, v[k]))
            else:
                d[k] = x
    if v.get("criterio"):
        k = c.execute("SELECT id FROM rmm_criterios WHERE ativo=1 AND lower(nome)=lower(?)", (v["criterio"],)).fetchone()
        if k:
            d["criterio_id"] = k["id"]
        else:
            r["msgs"].append("Critério «%s» não existe (crie-o em Critérios): ignorado." % v["criterio"])
    eid = guardar_equipamento(c, u, d, ex["id"] if ex else None)
    if not ex:
        c.execute("UPDATE rmm_equipamentos SET origem=? WHERE id=?", (ORIGEM, eid))
    if v.get("padrao"):
        ctx["pendente_padrao"].append((eid, v["padrao"], r))
    r["estado"] = "atualizado" if ex else "novo"
    if r["msgs"] and r["estado"] != "erro":
        r["aviso"] = True


def _pode_criar_tipo(ctx):
    return ctx["pode_tipos"]


def _ligar_padroes(c, ctx, out):
    for eid, cod, r in ctx["pendente_padrao"]:
        p = c.execute("SELECT id FROM rmm_equipamentos WHERE codigo=?", (cod,)).fetchone()
        if not p or p["id"] == eid:
            r["msgs"].append("Padrão «%s» não existe (ou é o próprio RMM): ignorado." % cod)
            r["aviso"] = True
            continue
        row = dict(c.execute("SELECT * FROM rmm_equipamentos WHERE id=?", (eid,)).fetchone())
        row["padrao_id"] = p["id"]
        guardar_equipamento(c, ctx["u"], row, eid)


def _calibracoes(c, ctx, v, r):
    u = ctx["u"]
    cod = v.get("equipamento", "")
    r["ref"] = cod
    eq = c.execute("SELECT * FROM rmm_equipamentos WHERE codigo=?", (cod,)).fetchone()
    if not eq:
        raise ValueError("O RMM «%s» não existe (importe-o antes, na lista de RMMs)." % cod)
    data = importar.parse_data(v.get("data"))
    if not data:
        raise ValueError("Data da verificação inválida (use DD/MM/AAAA).")
    if data > hoje().isoformat():
        raise ValueError("A data da verificação não pode ser futura.")
    tipo = _escolha(v.get("tipo", ""), TIPOS_CAL) if v.get("tipo") else (eq["modo"] or "Externa")
    if not tipo:
        raise ValueError("Tipo «%s» inválido (Interna, Externa ou Verificação)." % v["tipo"])
    res = "Aprovado"
    if v.get("resultado"):
        n = importar.norm(v["resultado"])
        res = "Aprovado" if n in ("aprovado", "conforme", "ok", "sim") else "Não aprovado" if n in ("naoaprovado", "naoconforme", "reprovado", "nok", "nao") else None
        if not res:
            raise ValueError("Resultado «%s» inválido (Aprovado ou Não aprovado)." % v["resultado"])
    if c.execute("SELECT 1 FROM rmm_calibracoes WHERE equipamento_id=? AND data=? AND tipo=? AND estado='Concluída'", (eq["id"], data, tipo)).fetchone():
        r["estado"], r["msgs"] = "existe", ["Já existe uma verificação deste RMM nessa data: ignorada."]
        return
    prox = importar.parse_data(v.get("proxima")) if v.get("proxima") else ""
    if v.get("proxima") and not prox:
        raise ValueError("Data da próxima verificação inválida (use DD/MM/AAAA).")
    if not prox:
        prox = proxima_data(data, eq["periodicidade"]) if eq["periodicidade"] else ""
        if not prox:
            r["msgs"].append("Sem próxima data e o RMM não tem periodicidade: ficará sem validade calculada.")
    elif prox <= data:
        raise ValueError("A próxima data tem de ser posterior à data da verificação.")
    ex_p = _achar_pessoa(ctx["pes"], v.get("executante", ""))
    exec_nome = ex_p["nome"] if ex_p else (v.get("executante") or nome_utilizador(c, u))
    obs = (v.get("obs", "") + ("\n" if v.get("obs") else "") + "Registo importado de Excel por %s." % nome_utilizador(c, u)).strip()
    if res == "Não aprovado":
        obs += " Resultado não aprovado declarado no ficheiro: confirme a ação e o impacto no registo original."
    cid = c.execute("INSERT INTO rmm_calibracoes(equipamento_id,tipo,data,estado,resultado,proxima,entidade,certificado,executante,executante_id,obs,origem,"
                    "criado_por,criado_em,concluido_por,concluido_em) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (eq["id"], tipo, data, "Concluída", res, prox or None, v.get("entidade", ""), v.get("certificado", ""), exec_nome, ex_p["id"] if ex_p else None,
                     obs, ORIGEM, u["username"], _agora(), u["username"], _agora())).lastrowid
    aud(c, u, "importar", "rmm_calibracao", cid, eq["codigo"], "%s: %s (%s)" % (tipo, res, data))
    r["estado"] = "novo"
    if res == "Não aprovado":
        r["msgs"].append("Resultado não aprovado: o RMM aparece como «Não conforme» até haver nova verificação.")


from sgq.nucleo.util import agora as _agora  # noqa: E402
