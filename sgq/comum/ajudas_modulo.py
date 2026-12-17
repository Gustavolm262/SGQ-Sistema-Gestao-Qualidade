"""Ajudas partilhadas pelos módulos novos (Orçamentação, Auditorias, Dossiers): ler e validar valores, auditar, ler a tabela «meta» e listar as pessoas ativas."""

import json
import re
import unicodedata

from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP


def txt(v):
    return "" if v is None else str(v).strip()


def texto(v, nome, maximo, obrig=False):
    """Texto limpo: até 200 caracteres fica numa só linha; recusa vazio (se obrigatório) e excesso."""
    v = " ".join(txt(v).split()) if maximo <= 200 else txt(v)
    if obrig and not v:
        raise ErroHTTP(400, "%s é obrigatório." % nome)
    if len(v) > maximo:
        raise ErroHTTP(400, "%s: no máximo %d caracteres." % (nome, maximo))
    return v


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


def data_iso(v, nome, obrig=False):
    import datetime
    v = txt(v)
    if not v:
        if obrig:
            raise ErroHTTP(400, "%s é obrigatória." % nome)
        return ""
    try:
        datetime.date.fromisoformat(v)
    except ValueError:
        raise ErroHTTP(400, "%s: data inválida." % nome)
    return v


def escolha(v, validos, nome, vazio_ok=False):
    v = txt(v)
    if not v and vazio_ok:
        return ""
    if v not in validos:
        raise ErroHTTP(400, "%s: valor inválido." % nome)
    return v


def aud(c, u, acao, entidade, ref_id, titulo, detalhe=None):
    auditar(c, u["username"], acao, entidade, ref_id, titulo, json.dumps(detalhe, ensure_ascii=False) if isinstance(detalhe, (dict, list)) else (detalhe or ""))


def meta_get(c, k, padrao=""):
    r = c.execute("SELECT valor FROM meta WHERE chave=?", (k,)).fetchone()
    return r[0] if r else padrao


def json_ou(s, padrao=None):
    try:
        v = json.loads(s) if s else None
    except ValueError:
        v = None
    return padrao if v is None else v


def pessoas_ativas(c):
    return [{"id": r["id"], "nome": r["nome"], "cargo": r["cargo"] or ""} for r in c.execute("SELECT id, nome, cargo FROM pessoas WHERE ativo=1 ORDER BY lower(nome)")]


# setor (chave do módulo) → coluna de visibilidade em «setores» (igual à filtragem usada nas listas de escolha, em static/comum/js/pessoas.js:pessoasSecao)
VIS_SETOR = {"doc": "vis_doc", "maq": "vis_maq", "rmm": "vis_rmm", "sol": "vis_sol", "est": "vis_est", "orc": "vis_orc", "aud": "vis_aud"}


def pessoa_valida(c, pid, nome="Pessoa", setor=None):
    """Pessoa existente e, se indicado «setor» (chave de VIS_SETOR) e houver setores cadastrados, pertencente a um setor com acesso a esse módulo —
    a mesma lógica usada em Máquinas («Quem executa») e Soldadura (certificados): sem nenhum setor cadastrado, não restringe nada."""
    p = inteiro(pid, nome, obrig=False)
    if p is None:
        return None
    if not c.execute("SELECT 1 FROM pessoas WHERE id=?", (p,)).fetchone():
        raise ErroHTTP(400, "%s inexistente." % nome)
    if setor and c.execute("SELECT 1 FROM setores").fetchone():
        col = VIS_SETOR[setor]
        r = c.execute("SELECT s.%s AS vis FROM pessoas p LEFT JOIN setores s ON s.id=p.setor_id WHERE p.id=?" % col, (p,)).fetchone()
        if not r or not r["vis"]:
            raise ErroHTTP(400, "%s não pertence a um setor com acesso a este módulo." % nome)
    return p


def sem_acentos(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", str(s or "").lower()) if not unicodedata.combining(ch))


def fmt_data(s):
    return "/".join(reversed(s.split("-"))) if s else ""
