"""RMM › base: constantes e pequenas ajudas partilhadas pelos ficheiros de dados (RMMs, critérios, verificações)."""

import datetime
import json
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP


ESTADOS_EQ = ("Ativo", "Fora de serviço", "Em reparação", "Inativo")


TIPOS_CAL = ("Interna", "Externa", "Verificação")


CATEGORIAS_TIPO = ("inspecao", "verificacao")  # «Inspeção visual» (registo simples) e «Verificação interna/externa» (leituras, critério, certificado)


TIPOS_MOV = ("Troca", "Atribuição", "Devolução", "Reparação", "Abate")


CAMPOS_EQ = ("codigo", "designacao", "marca", "modelo", "n_serie", "localizacao", "obs")


# ---------------------------------------------------------------- pequenas ajudas
def txt(v):
    return "" if v is None else str(v).strip()


def num(v, nome="valor"):
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        raise ErroHTTP(400, "Número inválido em %s." % nome)


def inteiro(v, nome, minimo=None, maximo=None):
    n = num(v, nome)
    if n is None:
        return None
    if n != int(n) or (minimo is not None and n < minimo) or (maximo is not None and n > maximo):
        raise ErroHTTP(400, "Valor inválido em %s." % nome)
    return int(n)


def data_iso(v, nome="data", obrigatoria=False):
    v = txt(v)
    if not v:
        if obrigatoria:
            raise ErroHTTP(400, "Indique %s." % nome)
        return ""
    try:
        datetime.date.fromisoformat(v)
    except ValueError:
        raise ErroHTTP(400, "Data inválida em %s." % nome)
    return v


def meta_get(c, chave, padrao=None):
    r = c.execute("SELECT valor FROM meta WHERE chave=?", (chave,)).fetchone()
    return r["valor"] if r else padrao


def aud(c, u, acao, entidade, eid, ref, detalhe=None):
    auditar(c, u["username"], acao, entidade, eid, ref, detalhe if detalhe is None or isinstance(detalhe, str) else json.dumps(detalhe, ensure_ascii=False))


def pessoa(c, pid, nome_campo="pessoa"):
    """Linha da pessoa escolhida (ou None se não foi escolhida). Erro se não existir ou, havendo setores cadastrados, se não pertencer a um
    setor com acesso ao RMM (vis_rmm) — a mesma lógica usada em Máquinas e Soldadura."""
    pid = inteiro(pid, nome_campo)
    if not pid:
        return None
    r = c.execute("SELECT p.id, p.nome, p.setor, s.vis_rmm FROM pessoas p LEFT JOIN setores s ON s.id=p.setor_id WHERE p.id=?", (pid,)).fetchone()
    if not r:
        raise ErroHTTP(400, "A pessoa escolhida já não existe.")
    if c.execute("SELECT 1 FROM setores").fetchone() and not r["vis_rmm"]:
        raise ErroHTTP(400, "A pessoa escolhida não pertence a um setor com acesso ao RMM.")
    return r


def nome_utilizador(c, u):
    """Nome para assinar um registo: a pessoa ligada à conta (se houver) ou o nome da conta."""
    return u.get("nome") or u["username"]


# ---------------------------------------------------------------- configuração (tabela meta)
def avisos(c):
    return (int(meta_get(c, "rmm_aviso_dias", 30)), int(meta_get(c, "rmm_urgente_dias", 7)))


def config(c, completa=False):
    out = {"avisoDias": int(meta_get(c, "rmm_aviso_dias", 30)), "urgenteDias": int(meta_get(c, "rmm_urgente_dias", 7)),
           "reverMeses": int(meta_get(c, "rmm_rever_meses", 12))}
    if completa:
        out.update(alertasAtivos=meta_get(c, "rmm_alertas", "1") == "1", icsToken=meta_get(c, "rmm_ics_token", ""),
                   ultimoAlerta=meta_get(c, "rmm_alerta_dia", ""))
    return out
