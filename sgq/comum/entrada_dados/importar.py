"""Importação a partir de Excel (.xlsx): leitura do ficheiro, modelo para descarregar, campos de cada tabela e
interpretação de valores (datas, sim/não, periodicidade…).

Usa só a biblioteca padrão do Python (zipfile + xml), como o resto do programa. A parte que mexe na base de dados
(validar e gravar) fica no server.py, que usa as definições daqui.
"""
import datetime
import io
import re
import unicodedata
import zipfile
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

MAX_LINHAS = 5000
MAX_COLUNAS = 60
_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
       "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
       "pr": "http://schemas.openxmlformats.org/package/2006/relationships"}


def norm(s):
    """Minúsculas, sem acentos nem pontuação: para comparar cabeçalhos e valores."""
    s = unicodedata.normalize("NFD", str(s or "")).lower()
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "", s)


# ---------------------------------------------------------------- leitura de .xlsx
def _col_idx(ref):
    letras = re.match(r"[A-Z]+", ref or "")
    n = 0
    for ch in (letras.group(0) if letras else "A"):
        n = n * 26 + ord(ch) - 64
    return n - 1


def _formato_data(codigo, fmt):
    if codigo in (14, 15, 16, 17, 18, 19, 20, 21, 22, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 45, 46, 47, 50, 51, 52, 53, 54, 55, 56, 57, 58):
        return True
    if codigo < 164 or not fmt:
        return False
    f = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", fmt.lower())
    return bool(re.search(r"[dmyhs]", f)) and not re.search(r"[#0]", f.replace("0.0", ""))


def _txt_celula(el):
    return "".join(t.text or "" for t in el.iter("{%s}t" % _NS["m"]))


def ler_xlsx(dados):
    """Devolve [{"nome": str, "linhas": [[texto, …], …]}]. Datas do Excel viram AAAA-MM-DD; números sem «.0» inútil."""
    try:
        z = zipfile.ZipFile(io.BytesIO(dados))
    except zipfile.BadZipFile:
        raise ValueError("O ficheiro não é um Excel (.xlsx) válido. Se for .xls ou .csv, abra-o no Excel e grave como .xlsx.")
    if sum(i.file_size for i in z.infolist()) > 150 * 1024 * 1024:
        raise ValueError("O ficheiro é demasiado grande.")
    nomes = set(z.namelist())
    if "xl/workbook.xml" not in nomes:
        raise ValueError("O ficheiro não parece ser uma folha de cálculo do Excel (.xlsx).")
    # textos partilhados
    partilhados = []
    if "xl/sharedStrings.xml" in nomes:
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", _NS):
            partilhados.append(_txt_celula(si))
    # estilos: quais são datas
    datas = set()
    if "xl/styles.xml" in nomes:
        st = ET.fromstring(z.read("xl/styles.xml"))
        fmts = {int(n.get("numFmtId")): n.get("formatCode") for n in st.findall("m:numFmts/m:numFmt", _NS)}
        for i, xf in enumerate(st.findall("m:cellXfs/m:xf", _NS)):
            cod = int(xf.get("numFmtId") or 0)
            if _formato_data(cod, fmts.get(cod)):
                datas.add(i)
    base = datetime.date(1899, 12, 30)
    # folhas
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")).findall("pr:Relationship", _NS)}
    out = []
    for sh in ET.fromstring(z.read("xl/workbook.xml")).findall("m:sheets/m:sheet", _NS):
        alvo = rels.get(sh.get("{%s}id" % _NS["r"]), "")
        alvo = alvo.lstrip("/")
        caminho = alvo if alvo.startswith("xl/") else "xl/" + alvo
        if caminho not in nomes:
            continue
        linhas = []
        for row in ET.fromstring(z.read(caminho)).iter("{%s}row" % _NS["m"]):
            n_lin = int(row.get("r") or len(linhas) + 1) - 1
            if n_lin >= MAX_LINHAS + 50:
                break
            while len(linhas) < n_lin:
                linhas.append([])
            cel = {}
            for c in row.findall("m:c", _NS):
                i = _col_idx(c.get("r"))
                if i >= MAX_COLUNAS:
                    continue
                t, v = c.get("t"), c.find("m:v", _NS)
                if t == "inlineStr":
                    val = _txt_celula(c.find("m:is", _NS)) if c.find("m:is", _NS) is not None else ""
                elif v is None or v.text is None:
                    val = ""
                elif t == "s":
                    k = int(v.text)
                    val = partilhados[k] if 0 <= k < len(partilhados) else ""
                elif t == "b":
                    val = "Sim" if v.text.strip() == "1" else "Não"
                elif t in ("str", "e"):
                    val = "" if t == "e" else v.text
                else:  # número (ou data)
                    try:
                        x = float(v.text)
                    except ValueError:
                        x = None
                    if x is None:
                        val = v.text
                    elif int(c.get("s") or 0) in datas and 0 < x < 2958466:
                        val = (base + datetime.timedelta(days=int(x))).isoformat()
                    else:
                        val = str(int(x)) if x == int(x) and abs(x) < 1e15 else repr(x)
                cel[i] = val.strip() if isinstance(val, str) else val
            if cel:
                linha = [""] * (max(cel) + 1)
                for i, val in cel.items():
                    linha[i] = val
                linhas.append(linha)
            else:
                linhas.append([])
        while linhas and not any(linhas[-1]):
            linhas.pop()
        n_col = max((len(l) for l in linhas), default=0)
        linhas = [l + [""] * (n_col - len(l)) for l in linhas]
        out.append({"nome": sh.get("name") or "Folha", "linhas": linhas})
    if not out:
        raise ValueError("Não encontrei nenhuma folha com dados no ficheiro.")
    return out


# ---------------------------------------------------------------- interpretação de valores
def parse_data(s):
    """Texto -> 'AAAA-MM-DD' ou None. Aceita AAAA-MM-DD, DD/MM/AAAA, DD-MM-AAAA, DD.MM.AAAA e DD/MM/AA."""
    s = str(s or "").strip()
    if not s:
        return None
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].*)?$", s)
    if m:
        a, mes, d = map(int, m.groups())
    else:
        m = re.match(r"^(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2}|\d{4})$", s)
        if not m:
            return None
        d, mes, a = map(int, m.groups())
        if a < 100:
            a += 2000
    try:
        return datetime.date(a, mes, d).isoformat() if 2000 <= a <= 2100 else None
    except ValueError:
        return None


def parse_bool(s, padrao=None):
    n = norm(s)
    if n in ("sim", "s", "yes", "y", "true", "1", "ativo", "ativa", "x"):
        return True
    if n in ("nao", "n", "no", "false", "0", "inativo", "inativa"):
        return False
    return padrao


PERIODOS_ALIAS = {"mensal": "mensal", "mes": "mensal", "todososmeses": "mensal", "mensalmente": "mensal", "1mes": "mensal",
                  "trimestral": "trimestral", "trimestre": "trimestral", "3meses": "trimestral", "trimestralmente": "trimestral",
                  "semestral": "semestral", "semestre": "semestral", "6meses": "semestral", "semestralmente": "semestral",
                  "anual": "anual", "ano": "anual", "anualmente": "anual", "12meses": "anual", "todososanos": "anual"}
SEM_REPETICAO = {"", "semrepeticao", "nao", "nenhuma", "nenhum", "naorepetir", "unica", "unico", "pontual", "n", "nao", "-", "na", "nan"}


def parse_num(s):
    """Número com vírgula ou ponto decimal («12,5», «1.234,56», «1234.5»). None se não for um número."""
    t = re.sub(r"[^\d,.\-]", "", str(s or "").replace("\u00a0", ""))
    if not t or t in ("-", ".", ","):
        return None
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", ".")
    elif t.count(".") > 1:
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None


def parse_periodo(s):
    """('mensal'|…|'' , reconhecido). '' + True = sem repetição; None = não reconhecido."""
    n = norm(s)
    if n in SEM_REPETICAO:
        return ""
    return PERIODOS_ALIAS.get(n)


def separar(s):
    """Divide uma célula com vários valores (; , quebras de linha ou |)."""
    return [x.strip() for x in re.split(r"[;\n|]+", str(s or "")) if x.strip()]


# ---------------------------------------------------------------- campos de cada tabela
# tipo: texto | lista | data | sim_nao | cor | multi (várias colunas podem ir para o mesmo campo)
CAMPOS = {
    "tarefas": [
        {"k": "titulo", "rot": "Tarefa", "obrig": True, "alias": ["tarefa", "titulo", "nome da tarefa", "atividade", "accao", "acao"],
         "ajuda": "Título da tarefa.", "ex": "Rever a política da qualidade"},
        {"k": "tipo", "rot": "Tipo", "alias": ["tipo", "tipo de tarefa", "categoria"],
         "ajuda": "Tipo de tarefa. Se vazio fica «Outra». Valores novos podem ser criados na importação.", "ex": "Revisão de documento", "lista": "tiposTarefa"},
        {"k": "area", "rot": "Setor", "alias": ["setor", "area", "area responsavel", "processo"],
         "ajuda": "Setor da tarefa. Setores novos podem ser criados na importação.", "ex": "Qualidade", "lista": "areas"},
        {"k": "docs", "rot": "Documentos ligados", "alias": ["documentos ligados", "documentos", "documento", "docs", "documentos associados"],
         "ajuda": "Códigos dos documentos já existentes no programa, separados por «;». O que não for encontrado é ignorado.", "ex": "PGQ 56.1; Imp. 541.01"},
        {"k": "resp", "rot": "Responsável", "alias": ["responsavel", "resp", "atribuido a", "encarregado", "executor"],
         "ajuda": "Nome da pessoa (como está em Configurações › Pessoas). Pode manter-se como texto.", "ex": "Maria Silva"},
        {"k": "prazo", "rot": "Prazo", "tipo": "data", "alias": ["prazo", "data limite", "data prevista", "vencimento", "data de conclusao", "data"],
         "ajuda": "Data limite: DD/MM/AAAA. Textos que não sejam datas são ignorados.", "ex": "31/01/2027"},
        {"k": "estado", "rot": "Estado", "alias": ["estado", "situacao", "status"],
         "ajuda": "Estado da tarefa. Se vazio fica «Por iniciar».", "ex": "Por iniciar", "lista": "estadosTarefa"},
        {"k": "per", "rot": "Periodicidade", "alias": ["periodicidade", "frequencia", "repeticao"],
         "ajuda": "Mensal, Trimestral, Semestral ou Anual (exige Prazo). As repetições são criadas no dia 1 do mês, com o mesmo dia de prazo. «Sem repetição» ou vazio = não repete.", "ex": "Anual", "lista": "periodicidade"},
        {"k": "ref", "rot": "Referência (ID externo)", "alias": ["id", "ref", "referencia", "codigo", "n", "numero", "identificador"],
         "ajuda": "Identificador da linha no seu ficheiro. Serve para não importar duas vezes a mesma tarefa.", "ex": "B01.01"},
        {"k": "comentario", "rot": "Comentário (texto livre)", "tipo": "multi",
         "alias": ["descricao", "observacoes", "observacao", "notas", "nota", "comentario", "comentarios", "evidencia", "detalhes"],
         "ajuda": "Texto que fica como comentário da tarefa. Pode associar várias colunas (cada uma vira um comentário).", "ex": "Confirmar adequação da política."},
    ],
    "documentos": [
        {"k": "cod", "rot": "Código", "obrig": True, "alias": ["codigo", "cod", "referencia", "ref", "n doc", "numero"], "ajuda": "Código do documento (único).", "ex": "PGQ 56.1"},
        {"k": "tit", "rot": "Título", "obrig": True, "alias": ["titulo", "designacao", "nome", "descricao", "documento"], "ajuda": "Título do documento.", "ex": "Procedimento de controlo documental"},
        {"k": "tipo", "rot": "Tipo", "alias": ["tipo", "tipo de documento", "categoria"], "ajuda": "Tipo de documento. Se vazio fica o primeiro da lista.", "ex": "Procedimento (PGQ/PGA)", "lista": "tiposDoc"},
        {"k": "resp", "rot": "Responsável", "alias": ["responsavel", "resp", "autor", "dono"], "ajuda": "Nome da pessoa (como em Configurações › Pessoas). Pode manter-se como texto.", "ex": "Maria Silva"},
        {"k": "ver", "rot": "Versão", "alias": ["versao", "edicao", "rev n", "revisao n"], "ajuda": "Versão/edição em vigor.", "ex": "3"},
        {"k": "apr", "rot": "Data de aprovação", "tipo": "data", "alias": ["data de aprovacao", "aprovacao", "aprovado em"], "ajuda": "DD/MM/AAAA.", "ex": "15/03/2025"},
        {"k": "rev", "rot": "Data de revisão", "tipo": "data", "alias": ["data de revisao", "proxima revisao", "revisao", "rever em"], "ajuda": "Próxima revisão: DD/MM/AAAA.", "ex": "15/03/2027"},
        {"k": "est", "rot": "Estado", "alias": ["estado", "situacao", "status"], "ajuda": "Estado do documento. Se vazio fica «Em vigor».", "ex": "Em vigor", "lista": "estadosDoc"},
        {"k": "ob", "rot": "Obrigação", "alias": ["obrigacao", "obrigatoriedade", "obrigatorio"], "ajuda": "Texto livre (ex.: obrigatório pela norma).", "ex": "Obrigatório"},
        {"k": "loc", "rot": "Localização", "alias": ["localizacao", "local", "onde", "arquivo", "pasta"], "ajuda": "Onde se encontra o documento.", "ex": "\\\\servidor\\qualidade\\PGQ"},
    ],
    "pessoas": [
        {"k": "codigo", "rot": "Código", "obrig": True, "alias": ["codigo", "cod", "n colaborador", "numero", "n mecanografico", "id"], "ajuda": "Código da pessoa (único). Até 20 letras ou números, sem espaços.", "ex": "343"},
        {"k": "nome", "rot": "Nome", "obrig": True, "alias": ["nome", "pessoa", "colaborador", "funcionario", "nome completo"], "ajuda": "Nome da pessoa.", "ex": "Maria Silva"},
        {"k": "cargo", "rot": "Cargo", "obrig": True, "alias": ["cargo", "funcao", "categoria profissional", "posto"], "ajuda": "Cargo ou função da pessoa.", "ex": "Soldador"},
        {"k": "setor", "rot": "Setor", "alias": ["setor", "area", "area da pessoa", "departamento", "seccao", "processo"], "ajuda": "Setor da pessoa (como em Configurações › Setores). Setores novos são criados na importação.", "ex": "Qualidade"},
        {"k": "email", "rot": "E-mail", "alias": ["email", "e mail", "correio", "correio eletronico"], "ajuda": "E-mail da pessoa (opcional).", "ex": "maria@empresa.pt"},
        {"k": "obs", "rot": "Observações", "alias": ["obs", "observacoes", "observacao", "notas", "nota"], "ajuda": "Observações livres (opcional).", "ex": "Responsável de projeto"},
        {"k": "ativo", "rot": "Ativa (Sim/Não)", "tipo": "sim_nao", "alias": ["ativo", "ativa", "estado", "situacao"], "ajuda": "Sim ou Não. Se vazio fica ativa.", "ex": "Sim"},
        {"k": "extra", "rot": "Campo adicional", "tipo": "multi", "alias": ["telefone", "telemovel", "contacto", "pst", "abv", "abreviatura"],
         "ajuda": "Cada coluna associada vira um «campo adicional» da pessoa, com o nome da coluna.", "ex": "912 345 678"},
    ],
    "areas": [
        {"k": "nome", "rot": "Setor", "obrig": True, "alias": ["setor", "area", "nome", "nome do setor", "nome da area", "designacao"], "ajuda": "Nome do setor.", "ex": "Qualidade"},
        {"k": "cor", "rot": "Cor", "tipo": "cor", "alias": ["cor", "colour", "color"], "ajuda": "Cor em hexadecimal (#rrggbb). Vazio = cor do sistema.", "ex": "#c0792a"},
        {"k": "ativo", "rot": "Ativa (Sim/Não)", "tipo": "sim_nao", "alias": ["ativo", "ativa", "estado", "situacao"], "ajuda": "Sim ou Não. Se vazio fica ativa.", "ex": "Sim"},
    ],
}
CAMPOS["materiais"] = [
    {"k": "nome", "rot": "Material", "obrig": True, "alias": ["material", "nome", "produto", "designacao", "descricao", "artigo", "nome do material"],
     "ajuda": "Nome do material (único).", "ex": "Óleo hidráulico ISO 46"},
    {"k": "codigo", "rot": "Código", "alias": ["codigo", "cod", "referencia", "ref", "sku", "n artigo", "codigo do produto"],
     "ajuda": "Código ou referência do material (único, se indicado).", "ex": "OLH-046"},
    {"k": "grupo", "rot": "Família", "alias": ["familia", "categoria", "tipo de material"],
     "ajuda": "Família do material (ex.: Lubrificantes). Quando é novo, é criado com o material.", "ex": "Lubrificantes"},
    {"k": "familia", "rot": "Grupo", "alias": ["grupo", "subgrupo", "subcategoria"],
     "ajuda": "Grupo dentro da família (ex.: Óleos hidráulicos). Exige Família.", "ex": "Óleos hidráulicos"},
    {"k": "unidade", "rot": "Unidade", "alias": ["unidade", "un", "unid", "unidade de medida", "medida", "ud"],
     "ajuda": "Unidade de medida, como em Cadastros › Unidades (nome ou abreviatura). Se vazia, usa a primeira unidade ativa.", "ex": "Litro", "lista": "unidades"},
    {"k": "qtd", "rot": "Stock inicial", "alias": ["stock inicial", "stock", "stock atual", "quantidade", "qtd", "existencias", "em stock"],
     "ajuda": "Quantidade em stock, na unidade acima. Fica registada como «Entrada — Stock inicial».", "ex": "20"},
    {"k": "custo", "rot": "Custo unitário", "alias": ["custo unitario", "custo", "preco", "preco unitario", "valor", "pvp"],
     "ajuda": "Custo de uma unidade (número, com vírgula ou ponto).", "ex": "4,80"},
    {"k": "fornecedor", "rot": "Fornecedor", "alias": ["fornecedor", "marca", "supplier"], "ajuda": "Fornecedor habitual. Se o nome já existir em Cadastros › Fornecedores, o material fica ligado a ele.", "ex": "Lubrisul"},
    {"k": "local", "rot": "Localização", "alias": ["localizacao", "local", "prateleira", "armazem", "posicao", "arrumacao"], "ajuda": "Onde está arrumado.", "ex": "Armário 2, prateleira B"},
    {"k": "ativo", "rot": "Ativo (Sim/Não)", "tipo": "sim_nao", "alias": ["ativo", "ativa", "estado", "situacao"], "ajuda": "Sim ou Não. Se vazio fica ativo.", "ex": "Sim"},
    {"k": "obs", "rot": "Observações", "alias": ["observacoes", "observacao", "notas", "nota", "comentario", "obs"], "ajuda": "Texto livre.", "ex": "Usar só em prensas"},
]
TITULOS = {"tarefas": "Tarefas", "documentos": "Documentos", "pessoas": "Pessoas", "areas": "Setores", "materiais": "Materiais"}


def rotulo_modelo(campo):
    return campo["rot"] + (" *" if campo.get("obrig") else "")


def sugerir(entidade, cabecalho):
    """{indice_coluna: campo} a partir do nome das colunas (cada campo só uma vez, exceto os «multi»)."""
    campos = CAMPOS[entidade]
    res, usados = {}, set()
    cab = [norm(h) for h in cabecalho]
    for passo in ("exato", "contem"):
        for i, h in enumerate(cab):
            if i in res or not h:
                continue
            for c in campos:
                if c["k"] in usados and c.get("tipo") != "multi":
                    continue
                for a in [norm(c["rot"])] + [norm(x) for x in c["alias"]]:
                    if (passo == "exato" and h == a) or (passo == "contem" and len(a) >= 5 and a in h):
                        res[i] = c["k"]
                        usados.add(c["k"])
                        break
                if i in res:
                    break
    return res


def linha_cabecalho(entidade, linhas):
    """Índice da linha que parece ser o cabeçalho (entre as 15 primeiras): a que mais colunas reconhece."""
    melhor, pts = 0, -1
    for i, l in enumerate(linhas[:15]):
        n = len(sugerir(entidade, l)) if any(l) else 0
        if n > pts:
            melhor, pts = i, n
    return melhor


# ---------------------------------------------------------------- escrever o modelo .xlsx
def _col_letra(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _cel_txt(ref, texto, estilo=0):
    return '<c r="%s" t="inlineStr" s="%d"><is><t xml:space="preserve">%s</t></is></c>' % (ref, estilo, escape(str(texto)))


def escrever_modelo(entidade, listas):
    """Gera o .xlsx modelo da tabela: folha «Modelo» (cabeçalhos; * = obrigatório), «Instruções» e «Listas»."""
    campos = CAMPOS[entidade]
    # --- folha «Listas»: colunas com os valores aceites (alimentam as listas pendentes da folha «Modelo»)
    cols_lista, dv = [], []
    for c in campos:
        k = c.get("lista")
        if not k:
            continue
        vals = list(listas.get(k, []))
        if k == "periodicidade":
            vals = ["Mensal", "Trimestral", "Semestral", "Anual", "Sem repetição"]
        if vals:
            cols_lista.append((c, k, vals))
    listas_xml = []
    max_l = max([len(v) for _, _, v in cols_lista] + [1])
    for r in range(max_l + 1):
        cel = []
        for j, (c, k, vals) in enumerate(cols_lista):
            ref = "%s%d" % (_col_letra(j), r + 1)
            if r == 0:
                cel.append(_cel_txt(ref, c["rot"], 1))
            elif r - 1 < len(vals):
                cel.append(_cel_txt(ref, vals[r - 1]))
        listas_xml.append('<row r="%d">%s</row>' % (r + 1, "".join(cel)))
    # --- folha «Modelo»
    cab = "".join(_cel_txt("%s1" % _col_letra(i), rotulo_modelo(c), 2 if c.get("obrig") else 1) for i, c in enumerate(campos))
    larg = "".join('<col min="%d" max="%d" width="%d" customWidth="1"/>' % (i + 1, i + 1, max(16, min(44, len(rotulo_modelo(c)) + 8))) for i, c in enumerate(campos))
    validacoes = []
    for j, (c, k, vals) in enumerate(cols_lista):
        i = campos.index(c)
        validacoes.append('<dataValidation type="list" errorStyle="warning" allowBlank="1" showErrorMessage="1" errorTitle="Valor novo" '
                          'error="Este valor não está na lista; pode ser criado na importação." sqref="%s2:%s1000">'
                          '<formula1>Listas!$%s$2:$%s$%d</formula1></dataValidation>'
                          % (_col_letra(i), _col_letra(i), _col_letra(j), _col_letra(j), len(vals) + 1))
    # colunas de data com formato de data
    for i, c in enumerate(campos):
        if c.get("tipo") == "data":
            pass
    folha_modelo = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="%s">'
                    '<sheetViews><sheetView workbookViewId="0" tabSelected="1"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
                    '<cols>%s</cols><sheetData><row r="1" ht="22" customHeight="1">%s</row></sheetData>%s</worksheet>'
                    % (_NS["m"], larg, cab, ("<dataValidations count=\"%d\">%s</dataValidations>" % (len(validacoes), "".join(validacoes))) if validacoes else ""))
    # --- folha «Instruções»
    ins = [("Campo", "Obrigatório?", "Como preencher", "Exemplo")]
    for c in campos:
        ins.append((c["rot"], "SIM (*)" if c.get("obrig") else "não", c["ajuda"], c["ex"]))
    notas = ["", "Como usar este modelo",
             "1. Preencha a folha «Modelo» a partir da linha 2 (uma linha por registo). Pode apagar as colunas que não precisar; as marcadas com * têm de existir e de estar preenchidas.",
             "2. A ordem das colunas não importa e pode apagar as que não precisar (menos as obrigatórias). Mantenha os títulos: o programa reconhece cada coluna pelo nome.",
             "3. Datas no formato DD/MM/AAAA. As listas pendentes ajudam, mas pode escrever outros valores (o programa pergunta se os cria).",
             "4. No programa: abra o ecrã correspondente e use «Importar Excel» para carregar o ficheiro."]
    ins_xml = []
    for r, l in enumerate(ins):
        ins_xml.append('<row r="%d">%s</row>' % (r + 1, "".join(_cel_txt("%s%d" % (_col_letra(j), r + 1), v, 1 if r == 0 else 3) for j, v in enumerate(l))))
    for k, n in enumerate(notas):
        r = len(ins) + k + 1
        ins_xml.append('<row r="%d">%s</row>' % (r, _cel_txt("A%d" % r, n, 1 if n == "Como usar este modelo" else 0) if n else ""))
    folha_ins = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="%s"><cols><col min="1" max="1" width="28" customWidth="1"/>'
                 '<col min="2" max="2" width="14" customWidth="1"/><col min="3" max="3" width="80" customWidth="1"/><col min="4" max="4" width="32" customWidth="1"/></cols>'
                 '<sheetData>%s</sheetData></worksheet>' % (_NS["m"], "".join(ins_xml)))
    folha_listas = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="%s"><cols><col min="1" max="%d" width="28" customWidth="1"/></cols>'
                    '<sheetData>%s</sheetData></worksheet>' % (_NS["m"], max(1, len(cols_lista)), "".join(listas_xml)))
    estilos = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="%s">'
               '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
               '<fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
               '<fill><patternFill patternType="solid"><fgColor rgb="FFE3EBEF"/></patternFill></fill>'
               '<fill><patternFill patternType="solid"><fgColor rgb="FFFFD966"/></patternFill></fill></fills>'
               '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
               '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
               '<cellXfs count="4"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
               '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
               '<xf numFmtId="0" fontId="1" fillId="3" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
               '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment wrapText="1" vertical="top"/></xf></cellXfs>'
               '</styleSheet>' % _NS["m"])
    partes = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        + "".join('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % n for n in (1, 2, 3))
        + '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>',
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="%s" xmlns:r="%s"><sheets>'
        '<sheet name="Modelo" sheetId="1" r:id="rId1"/><sheet name="Instruções" sheetId="2" r:id="rId2"/><sheet name="Listas" sheetId="3" r:id="rId3"/></sheets></workbook>' % (_NS["m"], _NS["r"]),
        "xl/_rels/workbook.xml.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>' % (n, n) for n in (1, 2, 3))
        + '<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": estilos,
        "xl/worksheets/sheet1.xml": folha_modelo,
        "xl/worksheets/sheet2.xml": folha_ins,
        "xl/worksheets/sheet3.xml": folha_listas,
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for nome, conteudo in partes.items():
            z.writestr(nome, conteudo)
    return buf.getvalue()
