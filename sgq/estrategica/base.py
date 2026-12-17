"""Gestão Estratégica › base: constantes e pequenas ajudas partilhadas (leitura, escrita e avisos)."""

import datetime
import json
import os
import re
import unicodedata

from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP

PASTA = os.path.dirname(os.path.abspath(__file__))
ANO_INICIO = 2023  # primeiro ano com histórico
DIA_DADOS_PADRAO = 5  # dia do mês a partir do qual se lembra quem ainda não preencheu os dados do mês anterior
REV_DIAS_PADRAO = 30  # quantos dias antes da data da revisão pela gestão começa o aviso
QUADRANTES = {"F": "Ponto forte", "W": "Ponto fraco", "O": "Oportunidade", "T": "Ameaça"}
FREQ = {"M": "Mensal", "T": "Trimestral", "S": "Semestral", "A": "Anual"}
# pontos da Revisão pela Gestão que se escrevem à mão (ISO 9001, 9.3.2) e os campos finais
REV_CAMPOS = (("ant", "Estado das ações da revisão anterior"), ("ctx", "Alterações no contexto e nas partes interessadas"),
              ("aud", "Resultados de auditorias (internas, externas e de clientes)"), ("sat", "Satisfação dos clientes e feedback das partes interessadas"),
              ("col", "Satisfação dos colaboradores"), ("frn", "Desempenho dos fornecedores"), ("rec", "Adequação dos recursos e investimentos"),
              ("ofi", "Saídas: política da qualidade, alterações ao SGQ e oportunidades de melhoria"))
REV_FINAIS = (("concl", "Conclusões e decisões da Administração"), ("pres", "Presentes"), ("elab", "Elaborado por"), ("dte", "Data de elaboração"),
              ("apr", "Aprovado por"), ("dta", "Data de aprovação"))


def txt(v):
    return "" if v is None else str(v).strip()


def meta_get(c, k, padrao=""):
    r = c.execute("SELECT valor FROM meta WHERE chave=?", (k,)).fetchone()
    return r[0] if r else padrao


def aud(c, u, acao, entidade, ref_id, titulo, detalhe=None):
    auditar(c, u["username"], acao, entidade, ref_id, titulo, json.dumps(detalhe, ensure_ascii=False) if isinstance(detalhe, (dict, list)) else (detalhe or ""))


def anos():
    """Anos do programa: do primeiro com histórico até ao próximo (em dezembro já se prepara o ano seguinte)."""
    return list(range(ANO_INICIO, max(datetime.date.today().year + 1, 2027) + 1))


def ano_padrao(hoje=None):
    """Ano que o programa abre: o próprio ano e, a partir de outubro, o ano seguinte (é quando se preparam as metas e a revisão)."""
    h = hoje or datetime.date.today()
    return min(max(h.year + (1 if h.month >= 10 else 0), ANO_INICIO), anos()[-1])


def numero(v, nome, minimo=None, maximo=None):
    """Converte «12,5» ou 12.5 em número; vazio = None. Recusa texto, infinitos e valores fora dos limites."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    try:
        n = float(str(v).strip().replace(",", ".").replace(" ", ""))
    except ValueError:
        raise ErroHTTP(400, "%s: «%s» não é um número." % (nome, str(v)[:30]))
    if n != n or abs(n) > 1e12:
        raise ErroHTTP(400, "%s: número fora do limite." % nome)
    if minimo is not None and n < minimo:
        raise ErroHTTP(400, "%s não pode ser inferior a %s." % (nome, minimo))
    if maximo is not None and n > maximo:
        raise ErroHTTP(400, "%s não pode ser superior a %s." % (nome, maximo))
    return n


def inteiro(v, nome, minimo=None, maximo=None, obrig=True):
    n = numero(v, nome, minimo, maximo)
    if n is None:
        if obrig:
            raise ErroHTTP(400, "%s é obrigatório." % nome)
        return None
    if n != int(n):
        raise ErroHTTP(400, "%s tem de ser um número inteiro." % nome)
    return int(n)


def sem_acentos(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", str(s or "").lower()) if not unicodedata.combining(ch))


def chave_nome(s):
    """Nome sem acentos, pontos nem espaços a mais (para comparar «Ana T.» com «ana t»)."""
    return re.sub(r"[^a-z0-9 ]", "", sem_acentos(s)).strip()


def achar_pessoa(texto, pessoas):
    """Pessoa do cadastro que corresponde ao texto (id) ou None. Aceita o nome completo, o cargo («Dir. Comercial») ou o nome abreviado
    («Ana T.» = primeiro nome + inicial do apelido) — só se houver uma única pessoa possível."""
    t = chave_nome(texto)
    if not t:
        return None
    iguais = [p for p in pessoas if chave_nome(p["nome"]) == t or (p.get("cargo") and chave_nome(p["cargo"]) == t)]
    if len(iguais) == 1:
        return iguais[0]["id"]
    if iguais:
        return None
    partes = t.split()
    if len(partes) == 2 and len(partes[1]) == 1:
        c = [p for p in pessoas if chave_nome(p["nome"]).split()[:1] == [partes[0]] and chave_nome(p["nome"]).split()[-1:][0][:1] == partes[1]]
        if len(c) == 1:
            return c[0]["id"]
    return None


def pessoas_ativas(c):
    return [{"id": r["id"], "nome": r["nome"], "cargo": r["cargo"] or ""} for r in c.execute("SELECT id, nome, cargo FROM pessoas WHERE ativo=1 ORDER BY lower(nome)")]


def fmt_data(s):
    return "/".join(reversed(s.split("-"))) if s else ""
