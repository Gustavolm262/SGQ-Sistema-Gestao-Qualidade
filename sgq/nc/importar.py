"""Importação de registos para Não Conformidades e Ações, a partir de:
  • o Excel do controlo de registos (folhas «Ações», «Ações Anteriores» e «Lista Ocorrências Audit. Int.»);
  • a base de dados do programa anterior («Guardar BD (.sqlite)»), ou o seu ficheiro .json.
Dois passos: a pré-visualização só lê o ficheiro e conta (nada é gravado); a importação grava. Por omissão só entram os registos novos
(número de referência que ainda não existe); com «substituir» os que já existem são atualizados."""

import datetime
import io
import json
import os
import re
import sqlite3
import tempfile
import unicodedata

from sgq.nc import configuracao, registos
from sgq.nc.constantes import DECISOES

MAX_REGISTOS = 5000
_RE_REF = re.compile(r"^\d{2}_\d+")
ORIGEM_XLSX = "Importado (Excel)"
ORIGEM_BD = "Importado (programa anterior)"


# ---------------------------------------------------------------- conversões (as mesmas do programa anterior)
def T(v):
    return "" if v is None or str(v).strip() == "-" else str(v).strip()


def N(v):
    try:
        return float(str(v if v is not None else "").replace(",", "."))
    except ValueError:
        return 0.0


def D(v):
    """Data ISO a partir de uma data do Excel, de um número de série ou de texto (AAAA-MM-DD ou D/M/AAAA); None se não for data."""
    if isinstance(v, datetime.datetime):
        return v.date().isoformat()
    if isinstance(v, datetime.date):
        return v.isoformat()
    if isinstance(v, (int, float)) and not isinstance(v, bool) and 20000 < v < 80000:
        return (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(round(v)))).isoformat()
    if isinstance(v, str):
        m = re.match(r"^(\d{4})-(\d\d)-(\d\d)", v)
        if not m:
            m2 = re.match(r"^(\d\d?)/(\d\d?)/(\d{4})", v)
            if m2:
                m = re.match(r"^(\d{4})-(\d\d)-(\d\d)$", "%s-%02d-%02d" % (m2.group(3), int(m2.group(2)), int(m2.group(1))))
        if m:
            ano, mes, dia = int(m.group(1)), int(m.group(2)), int(m.group(3))
            try:
                return datetime.date(ano, mes, dia).isoformat()
            except ValueError:
                # dia que não existe no mês (por exemplo 31 de setembro): usa o último dia desse mês
                if 1 <= mes <= 12 and 1 <= ano <= 9999 and dia > 28:
                    return (datetime.date(ano + (mes == 12), mes % 12 + 1, 1) - datetime.timedelta(days=1)).isoformat()
                return None
    return None


def _sem_acentos(t):
    return "".join(ch for ch in unicodedata.normalize("NFD", str(t)) if unicodedata.category(ch) != "Mn").lower()


def ajustar_decisao(n):
    """A decisão da eficácia só pode ser «Eficaz» ou «Não Eficaz». Variações de maiúsculas/acentos são reconhecidas; outro texto
    (por exemplo «Em acompanhamento») deixa a decisão vazia e passa para a justificação, para não se perder. Devolve 1 se mudou algo."""
    v = " ".join(str(n.get("eficDecisao") or "").split())
    if not v or v in DECISOES:
        n["eficDecisao"] = v
        return 0
    for d in DECISOES:
        if _sem_acentos(d) == _sem_acentos(v):
            n["eficDecisao"] = d
            return 1
    n["eficDecisao"] = ""
    n["eficJust"] = ("Decisão no ficheiro original: " + v + (". " + n["eficJust"] if n.get("eficJust") else "")).strip()
    return 1


def corrigir_datas(n):
    """Garante datas válidas num registo vindo de um ficheiro: corrige o dia que não existe no mês e apaga o que não é data.
    Devolve quantas datas foram alteradas (uma data má não deve impedir a importação do ficheiro todo)."""
    alteradas = 0

    def um(o, k):
        nonlocal alteradas
        v = o.get(k)
        if v in (None, ""):
            return
        novo = D(v) or ""
        if novo != v:
            alteradas += 1
        o[k] = novo

    for k, (_col, t) in registos.REG.items():
        if t == "d":
            um(n, k)
    for a in n.get("acoes") or []:
        for k, (_col, t) in registos.ACAO.items():
            if t == "d":
                um(a, k)
    return alteradas


def DEP(v):
    return [x.strip() for x in re.split(r"\s*[/\n,]\s*", T(v)) if x.strip()]


def TA(v):
    v = T(v)
    return "Ação Melhoria" if re.search("melhor", v, re.I) else "Ação Preventiva" if re.search("prevent", v, re.I) else "Ação Corretiva" if re.search("corre", v, re.I) else v


def is_ref(v):
    return isinstance(v, str) and bool(_RE_REF.match(v.strip()))


def _g(r, i):
    return r[i] if i < len(r) else None


def _base(r):
    return {"ref": str(r[0]).strip(), "obra": T(_g(r, 1)), "dataAbertura": D(_g(r, 2)), "identificadoPor": T(_g(r, 3)), "tipo": T(_g(r, 4)) or "Não Conformidade",
            "descricao": T(_g(r, 5)), "departamento": DEP(_g(r, 6)), "causas": [], "acoes": [], "arquivada": False}


# ---------------------------------------------------------------- Excel (port fiel do programa anterior)
def mapear_folhas(acoes, ant, lista):
    """acoes / ant / lista = linhas (listas de células) das 3 folhas. Devolve os registos na forma da API."""
    out = {}
    for r in acoes[5:]:  # 1) folha «Ações»: registos atuais, uma linha por registo
        if not is_ref(_g(r, 1)):
            continue
        o = _base([r[1], _g(r, 2), _g(r, 3), _g(r, 4), _g(r, 5), _g(r, 6), _g(r, 7)])
        o.update({"entidade": T(_g(r, 8)), "reclAssoc": T(_g(r, 9)), "ncSimilares": T(_g(r, 10)), "corrDesc": T(_g(r, 11)), "corrCusto": N(_g(r, 12)),
                  "corrResp": T(_g(r, 13)), "corrData": D(_g(r, 14)), "corrObs": T(_g(r, 15)),
                  "eficForma": T(_g(r, 28)), "eficResp": T(_g(r, 29)), "eficPrazo": D(_g(r, 30)), "eficData": D(_g(r, 31)), "eficDecisao": T(_g(r, 32)), "eficJust": T(_g(r, 33)),
                  "respOrigem": T(_g(r, 34)), "respDest": T(_g(r, 35)), "respProposta": T(_g(r, 36)), "respForn": T(_g(r, 37)), "respResp": T(_g(r, 38)),
                  "respData": D(_g(r, 39)), "respObs": T(_g(r, 40)), "dataFecho": D(_g(r, 42)), "fechoObs": ""})
        if T(_g(r, 18)) or T(_g(r, 17)):
            o["causas"].append({"n": str(_g(r, 16) or 1), "m": T(_g(r, 17)), "desc": T(_g(r, 18)), "colab": T(_g(r, 19))})
        if T(_g(r, 22)):
            o["acoes"].append({"causa": str(_g(r, 20) or 1), "tipo": TA(_g(r, 21)), "desc": T(_g(r, 22)), "custo": N(_g(r, 23)), "resp": T(_g(r, 24)),
                               "prazo": D(_g(r, 25)), "conc": D(_g(r, 26)), "obs": T(_g(r, 27))})
        calc = o["corrCusto"] + sum(a["custo"] for a in o["acoes"])
        o["custoOutros"] = max(0.0, N(_g(r, 41)) - calc)
        out[o["ref"]] = o
    for r in ant[2:]:  # 2) «Ações Anteriores»: várias linhas por registo
        if not is_ref(_g(r, 0)):
            continue
        k = str(r[0]).strip()
        if k not in out:
            out[k] = {**_base(r), "corrCusto": 0.0, "custoOutros": 0.0}
        o = out[k]
        if not o["descricao"] and T(_g(r, 5)):
            o.update({"obra": T(_g(r, 1)), "dataAbertura": D(_g(r, 2)), "identificadoPor": T(_g(r, 3)), "tipo": T(_g(r, 4)) or o["tipo"], "descricao": T(_g(r, 5)),
                      "departamento": DEP(_g(r, 6))})
        if T(_g(r, 8)) and not any(c["n"] == str(_g(r, 7)) for c in o["causas"]):
            o["causas"].append({"n": str(_g(r, 7) or len(o["causas"]) + 1), "m": "", "desc": T(_g(r, 8)), "colab": ""})
        if T(_g(r, 11)):
            pz = D(_g(r, 13))
            o["acoes"].append({"causa": str(_g(r, 9) or 1), "tipo": TA(_g(r, 10)), "desc": T(_g(r, 11)), "custo": 0.0, "resp": T(_g(r, 12)), "prazo": pz, "conc": D(_g(r, 14)),
                               "obs": "Prazo original: " + T(_g(r, 13)) if not pz and T(_g(r, 13)) else ""})
        if T(_g(r, 15)):
            o["eficResp"] = T(_g(r, 15))
        if T(_g(r, 16)):
            o["eficForma"] = T(_g(r, 16))
        if D(_g(r, 17)):
            o["eficPrazo"] = D(_g(r, 17))
        if re.match("sim", T(_g(r, 18)), re.I):
            o["eficDecisao"] = "Eficaz"
        elif re.match("n", T(_g(r, 18)), re.I):
            o["eficDecisao"] = "Não Eficaz"
        if D(_g(r, 19)):
            o["dataFecho"] = D(_g(r, 19))
        if T(_g(r, 20)):
            o["fechoObs"] = T(_g(r, 20))
        if T(_g(r, 21)) and T(_g(r, 21)) != "N/A":
            o["respProposta"] = T(_g(r, 21))
        if T(_g(r, 22)) and T(_g(r, 22)) != "N/A":
            o["respResp"] = T(_g(r, 22))
        if D(_g(r, 23)):
            o["respData"] = D(_g(r, 23))
        if N(_g(r, 25)):
            o["custoOutros"] = max(o.get("custoOutros") or 0.0, N(_g(r, 25)))
    for r in lista[5:]:  # 3) «Lista Ocorrências Audit. Int.»: só identificação; não sobrepõe registos já existentes
        if not is_ref(_g(r, 1)):
            continue
        k = str(r[1]).strip()
        if k in out or (not _g(r, 3) and not T(_g(r, 6))):
            continue
        o = _base([r[1], _g(r, 2), _g(r, 3), _g(r, 4), _g(r, 5), _g(r, 6), _g(r, 7)])
        o.update({"legado": True, "corrCusto": 0.0, "custoOutros": 0.0})
        out[k] = o
    return list(out.values())


def _ler_xlsx(dados):
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(dados), read_only=True, data_only=True)
    folhas = {ws.title: [list(r) for r in ws.iter_rows(values_only=True)] for ws in wb.worksheets}
    wb.close()
    a, b, c = folhas.get("Ações"), folhas.get("Ações Anteriores"), folhas.get("Lista Ocorrências Audit. Int.")
    if a is None and b is None and c is None:
        raise ValueError("Não encontrei registos: o Excel deve ter as folhas «Ações», «Ações Anteriores» ou «Lista Ocorrências Audit. Int.».")
    return mapear_folhas(a or [], b or [], c or []), None


# ---------------------------------------------------------------- programa anterior (.sqlite ou .json)
def _de_docs(docs):
    regs, cfg = [], None
    for path, v in docs.items():
        if path.startswith("nc/") and isinstance(v, dict) and v.get("ref"):
            regs.append(v)
        elif path == "cfg/main" and isinstance(v, dict):
            cfg = v
    return regs, cfg


def _ler_sqlite(dados):
    fd, nome = tempfile.mkstemp(suffix=".sqlite")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(dados)
        con = sqlite3.connect(nome)
        try:
            tabelas = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if "docs" in tabelas:
                docs = {}
                for p, d in con.execute("SELECT path, data FROM docs"):
                    try:
                        docs[p] = json.loads(d)
                    except ValueError:
                        pass
                regs, cfg = _de_docs(docs)
                if regs:
                    return regs, cfg
            if "registos" in tabelas:  # sem o JSON completo: reconstrói a partir das tabelas relacionais
                return _de_tabelas(con), None
        finally:
            con.close()
    except sqlite3.DatabaseError:
        raise ValueError("O ficheiro não é uma base de dados SQLite válida.")
    finally:
        try:
            os.remove(nome)
        except OSError:
            pass
    raise ValueError("Não encontrei registos nesta base de dados.")


def _de_tabelas(con):
    con.row_factory = sqlite3.Row
    causas, acoes = {}, {}
    for r in con.execute("SELECT * FROM causas"):
        causas.setdefault(r["ref"], []).append({"n": T(r["n"]), "m": T(r["m"]), "desc": T(r["causa"]), "colab": T(r["colaborador"])})
    for r in con.execute("SELECT * FROM acoes"):
        acoes.setdefault(r["ref"], []).append({"causa": T(r["causa"]), "tipo": T(r["tipo"]), "desc": T(r["descricao"]), "custo": N(r["custo"]), "resp": T(r["responsavel"]),
                                               "prazo": D(r["prazo"]), "conc": D(r["conclusao"]), "obs": T(r["observacoes"])})
    out = []
    for r in con.execute("SELECT * FROM registos"):
        out.append({"ref": r["ref"], "tipo": T(r["tipo"]), "obra": T(r["obra"]), "dataAbertura": D(r["data_abertura"]), "identificadoPor": T(r["identificado_por"]),
                    "departamento": DEP(r["departamento"]), "entidade": T(r["entidade"]), "descricao": T(r["descricao"]), "reclAssoc": T(r["reclamacao_associada"]),
                    "ncSimilares": T(r["nc_similares"]), "corrDesc": T(r["correcao"]), "corrCusto": N(r["custo_correcao"]), "corrResp": T(r["resp_correcao"]),
                    "corrData": D(r["data_correcao"]), "eficForma": T(r["forma_eficacia"]), "eficResp": T(r["resp_verificacao"]), "eficPrazo": D(r["prazo_verificacao"]),
                    "eficData": D(r["data_verificacao"]), "eficDecisao": T(r["decisao_eficacia"]), "eficJust": T(r["justificacao_eficacia"]),
                    "respOrigem": T(r["origem_resposta"]), "respDest": T(r["destinatario_resposta"]), "respProposta": T(r["proposta"]), "respForn": T(r["resposta_fornecedor"]),
                    "respResp": T(r["resp_resposta"]), "respData": D(r["data_resposta"]), "custoOutros": N(r["outros_custos"]), "dataFecho": D(r["data_fecho"]),
                    "fechoObs": T(r["obs_fecho"]), "arquivada": bool(r["arquivada"]), "legado": bool(r["so_identificacao"]),
                    "causas": causas.get(r["ref"], []), "acoes": acoes.get(r["ref"], [])})
    return out


def _ler_json(dados):
    try:
        v = json.loads(dados.decode("utf-8-sig"))
    except ValueError:
        raise ValueError("O ficheiro não é um JSON válido.")
    if isinstance(v, list):
        regs, cfg = [x for x in v if isinstance(x, dict) and x.get("ref")], None
    elif isinstance(v, dict):
        regs, cfg = _de_docs(v)
    else:
        regs, cfg = [], None
    if not regs:
        raise ValueError("Não encontrei registos neste ficheiro.")
    return regs, cfg


def ler(dados):
    """Deteta o formato e devolve (registos, configuração do programa anterior ou None)."""
    if dados[:2] == b"PK":
        regs, cfg = _ler_xlsx(dados)
    elif dados[:15] == b"SQLite format 3":
        regs, cfg = _ler_sqlite(dados)
    elif dados.lstrip()[:1] in (b"{", b"["):
        regs, cfg = _ler_json(dados)
    else:
        raise ValueError("Formato não reconhecido: use o Excel (.xlsx), a base de dados .sqlite ou o .json do programa anterior.")
    if not regs:
        raise ValueError("Não encontrei registos no ficheiro.")
    if len(regs) > MAX_REGISTOS:
        raise ValueError("O ficheiro tem mais de %d registos." % MAX_REGISTOS)
    vistos = set()
    for n in regs:
        n["ref"] = str(n["ref"]).strip()
        if not re.fullmatch(r"\d{2}_\d{1,6}", n["ref"]):
            raise ValueError("Referência inválida no ficheiro: «%s» (o formato é 25_24)." % n["ref"])
        if n["ref"] in vistos:
            raise ValueError("A referência %s aparece repetida no ficheiro." % n["ref"])
        vistos.add(n["ref"])
    return regs, cfg


# ---------------------------------------------------------------- pré-visualização e gravação
def _categoria_do_nome(nome):
    n = nome.lower()
    return "melhoria" if "melhor" in n else "rc" if "cliente" in n else "rf" if "fornecedor" in n else "alteracao" if "altera" in n else "nc"


def previa(c, dados):
    regs, cfg = ler(dados)
    existentes = {r["ref"] for r in c.execute("SELECT ref FROM nc_registos")}
    tipos = {t["nome"].lower() for t in configuracao.tipos(c)}
    novos = [n for n in regs if n["ref"] not in existentes]
    por_tipo = {}
    for n in regs:
        por_tipo[T(n.get("tipo")) or "Não Conformidade"] = por_tipo.get(T(n.get("tipo")) or "Não Conformidade", 0) + 1
    return {"total": len(regs), "novos": len(novos), "existentes": len(regs) - len(novos), "porTipo": por_tipo,
            "tiposNovos": sorted(t for t in por_tipo if t.lower() not in tipos), "comConfiguracao": bool(cfg),
            "exemplo": [{"ref": n["ref"], "tipo": n.get("tipo") or "", "descricao": (n.get("descricao") or "")[:100]} for n in regs[:5]]}


def _garantir_tipos(c, regs):
    """Cria os tipos de registo que o ficheiro usa e ainda não existem (a categoria deduz-se do nome)."""
    ids = {t["nome"].lower(): t for t in configuracao.tipos(c)}
    n = len(ids)
    for r in regs:
        nome = T(r.get("tipo")) or "Não Conformidade"
        r["tipo"] = nome
        if nome.lower() in ids:
            r["tipo"] = ids[nome.lower()]["nome"]
            continue
        c.execute("INSERT INTO nc_tipos(nome, categoria, ordem, ativo) VALUES(?,?,?,1)", (nome[:60], _categoria_do_nome(nome), n))
        n += 1
        ids[nome.lower()] = {"nome": nome[:60]}
        r["tipo"] = nome[:60]


def _aplicar_configuracao(c, cfg):
    """Do programa anterior: acrescenta opções que faltam nas listas e recria os campos personalizados (chave «x_…»)."""
    if not isinstance(cfg, dict):
        return 0
    n = 0
    atuais = configuracao.listas(c)
    for lista, vals in (cfg.get("listas") or {}).items():
        if lista in atuais and isinstance(vals, list):
            for v in vals:
                v = T(v)
                if v and v not in atuais[lista] and len(v) <= 100:
                    c.execute("INSERT INTO nc_listas(lista, valor, ordem) VALUES(?,?,?)", (lista, v, len(atuais[lista])))
                    atuais[lista].append(v)
                    n += 1
    chaves = {(x["k"], x["g"]) for x in configuracao.campos(c)}
    maxo = (c.execute("SELECT COALESCE(MAX(ordem),0) AS m FROM nc_campos").fetchone()["m"] or 0)
    for f in cfg.get("campos") or []:
        if isinstance(f, dict) and str(f.get("k", "")).startswith("x_") and not f.get("g") and re.fullmatch(r"x_[a-z0-9]{1,16}", f["k"]) \
                and (f["k"], "") not in chaves and f.get("t") in configuracao.TIPOS_CAMPO_NOVO and f.get("s") in ("Identificação", "Ocorrência", "Correção", "Eficácia", "Resposta", "Fecho"):
            maxo += 1
            c.execute("INSERT INTO nc_campos(chave, rotulo, tipo, seccao, grupo, obrigatorio, ordem) VALUES(?,?,?,?,?,?,?)",
                      (f["k"], T(f.get("l"))[:80] or f["k"], f["t"], f["s"], "", 1, maxo))
            n += 1
    return n


def importar(c, u, dados, substituir=False):
    regs, cfg = ler(dados)
    origem = ORIGEM_XLSX if dados[:2] == b"PK" else ORIGEM_BD
    existentes = {r["ref"] for r in c.execute("SELECT ref FROM nc_registos")}
    lista = [n for n in regs if substituir or n["ref"] not in existentes]
    extra = _aplicar_configuracao(c, cfg)
    _garantir_tipos(c, lista)
    criados = atualizados = corrigidas = decisoes = 0
    for n in lista:
        n = dict(n)
        n["acoes"] = [dict(a) for a in n.get("acoes") or []]
        corrigidas += corrigir_datas(n)
        decisoes += ajustar_decisao(n)
        arq = bool(n.get("arquivada"))
        if n["ref"] in existentes:
            registos.guardar(c, u, n, n["ref"], True, "Atualizado pela importação", origem, arq)
            atualizados += 1
        else:
            registos.guardar(c, u, n, None, True, "Importado", origem, arq)
            criados += 1
    auditar(c, u["username"], "importar", "nc_registo", None, "Importação", "%d criado(s), %d atualizado(s), %d ignorado(s) (já existiam)" % (criados, atualizados, len(regs) - len(lista)))
    return {"criados": criados, "atualizados": atualizados, "ignorados": len(regs) - len(lista), "configuracao": extra, "datasCorrigidas": corrigidas, "decisoesAjustadas": decisoes}


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos

def carregar_dados_iniciais(c):
    """Na primeira vez que o módulo arranca com a tabela de registos vazia, importa os registos do programa anterior que seguem
    no pacote (dados_iniciais.json). Corre uma só vez (marca na tabela «meta»): se apagar os registos depois, não voltam."""
    if os.environ.get("SGQ_NC_SEM_DADOS_INICIAIS") or c.execute("SELECT 1 FROM meta WHERE chave='nc_dados_iniciais'").fetchone():  # (a variável serve aos testes)
        return 0
    c.execute("INSERT INTO meta(chave,valor) VALUES('nc_dados_iniciais','1') ON CONFLICT(chave) DO NOTHING")
    caminho = os.path.join(os.path.dirname(__file__), "dados_iniciais.json")
    if c.execute("SELECT 1 FROM nc_registos LIMIT 1").fetchone() or not os.path.exists(caminho):
        return 0
    with open(caminho, "rb") as f:
        r = importar(c, {"username": "sistema"}, f.read(), False)
    return r["criados"]


from sgq.nucleo.auditoria import auditar
