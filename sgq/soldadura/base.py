"""Soldadura › base: constantes e pequenas ajudas partilhadas pelos ficheiros de dados (certificados, validações, juntar, imagens)."""

import datetime
import json
import os

from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP

PASTA = os.path.dirname(os.path.abspath(__file__))


LE_PADRAO, LI_PADRAO = 30, 20  # dias de aviso: certificado externo / revalidação interna


ORIGENS = {"excel": "Folha de cálculo", "pdf": "Só no PDF", "registo": "Registo (arquivo)", "manual": "Criado no programa"}


CAMPOS_TXT = ("soldador_num", "soldador_nome", "codigo", "processo", "junta", "posicoes", "obs")


# ---------------------------------------------------------------- pequenas ajudas
def txt(v):
    return "" if v is None else str(v).strip()


def meta_get(c, k, padrao=""):
    r = c.execute("SELECT valor FROM meta WHERE chave=?", (k,)).fetchone()
    return r[0] if r else padrao


def aud(c, u, acao, entidade, ref_id, titulo, detalhe=None):
    auditar(c, u["username"], acao, entidade, ref_id, titulo, json.dumps(detalhe, ensure_ascii=False) if isinstance(detalhe, (dict, list)) else (detalhe or ""))


ROTULOS = {"soldador_num": "Nº do soldador", "soldador_nome": "Nome do soldador", "codigo": "Nº do certificado", "processo": "Processo", "junta": "Junta", "posicoes": "Posições",
           "execucao": "Execução do ensaio", "vencimento": "Vencimento", "ult_validacao": "Última validação", "prox_validacao": "Próxima validação", "obs": "Observações",
           "em_prazos": "Controlar prazos", "qual": "Qualificação (gama)", "pessoa_id": "Pessoa ligada", "manter_valido": "Manter válido mesmo que outro o substitua"}


def hist(c, u, grupo, acao, campo="", antes="", depois="", motivo=""):
    """Uma linha no histórico do certificado (quem, quando, o quê e o motivo). Serve de rasto para as auditorias."""
    from sgq.nucleo.util import agora
    c.execute("INSERT INTO sol_historico(grupo,em,por,acao,campo,antes,depois,motivo) VALUES(?,?,?,?,?,?,?,?)",
              (grupo, agora(), u["username"] if u else "", acao, campo or "", "" if antes is None else str(antes)[:300], "" if depois is None else str(depois)[:300], motivo or ""))


def historico_cert(c, grupo, limite=300):
    return [{"id": r["id"], "em": r["em"] or "", "por": r["por"] or "", "acao": r["acao"], "campo": r["campo"] or "", "antes": r["antes"] or "", "depois": r["depois"] or "", "motivo": r["motivo"] or ""}
            for r in c.execute("SELECT * FROM sol_historico WHERE grupo=? ORDER BY id DESC LIMIT ?", (grupo, limite))]


def _data(v, nome, obrig=False):
    v = txt(v)
    if not v:
        if obrig:
            raise ErroHTTP(400, "%s é obrigatório." % nome)
        return ""
    try:
        datetime.date.fromisoformat(v)
    except ValueError:
        raise ErroHTTP(400, "%s: data inválida (use o formato dia/mês/ano)." % nome)
    return v


def _lista(v):
    if isinstance(v, str):
        v = [x for x in v.replace(";", ",").replace("+", ",").split(",")]
    return [txt(x) for x in (v or []) if txt(x)]


def _numero(v, nome):
    if v is None or txt(v) == "":
        return None
    try:
        n = float(str(v).replace(",", "."))
    except ValueError:
        raise ErroHTTP(400, "%s: número inválido." % nome)
    if n < 0:
        raise ErroHTTP(400, "%s não pode ser negativo." % nome)
    return n
