"""Auditorias › escrita: criar, alterar e apagar registos das oito listas (uma só lógica, guiada por entidades.py), fechar e reabrir constatações,
histórico de alterações, textos editáveis e configuração dos avisos. Tudo o que se apaga vai para a Reciclagem."""

import datetime
import json

from sgq.auditorias import dados as D
from sgq.auditorias.entidades import DECISOES, ENT
from sgq.comum.ajudas_modulo import aud, data_iso, inteiro, pessoa_valida, texto, txt
from sgq.comum.registos.lixeira import _lixo_registo
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora


def _valor(c, campo, v):
    t, nome = campo["t"], campo["rot"]
    if t == "i":
        return inteiro(v, nome, -1000000, 1000000, obrig=campo["ob"]) if txt(v) != "" or campo["ob"] else None
    if t == "p":
        return pessoa_valida(c, v, nome, setor="aud")
    if t == "r":
        n = inteiro(v, nome, 1, 2147483647, obrig=False) if txt(v) != "" else None
        if n is not None and not c.execute("SELECT 1 FROM %s WHERE id=?" % ENT[campo["ref"]]["tab"], (n,)).fetchone():
            raise ErroHTTP(400, "%s: o registo escolhido já não existe." % nome)
        return n
    if t == "dl":
        s = txt(v)
        if not s:
            return None
        if len(s) == 10 and s[4] == "-":
            try:
                datetime.date.fromisoformat(s)
            except ValueError:
                raise ErroHTTP(400, "%s: data inválida." % nome)
            return s
        return texto(s, nome, campo["mx"])
    s = texto(v, nome, campo["mx"], campo["ob"])
    if campo["fixa"] and s and s not in campo["ops"]:
        raise ErroHTTP(400, "%s: valor inválido." % nome)
    return s if s != "" or campo["ob"] else ""


def limpar(c, ent, d):
    """Valores validados dos campos que o formulário pode alterar (os «ro» só mudam por ações próprias)."""
    if not isinstance(d, dict):
        raise ErroHTTP(400, "Dados inválidos.")
    return {k["k"]: _valor(c, k, d.get(k["k"])) for k in ENT[ent]["campos"] if not k["ro"]}


def _repetido(c, ent, v, id_=None):
    u = ENT[ent]["unico"]
    if u and v.get(u) is not None:
        q = "SELECT id FROM %s WHERE lower(%s)=lower(?)" % (ENT[ent]["tab"], u) + (" AND id<>?" if id_ else "")
        if c.execute(q, (v[u],) + ((id_,) if id_ else ())).fetchone():
            raise ErroHTTP(409, "Já existe um registo com %s «%s»." % (next(x["rot"] for x in ENT[ent]["campos"] if x["k"] == u), v[u]))


# ---------------------------------------------------------------- histórico
def _legivel(c, campo, v):
    """Valor para mostrar no histórico: a Pessoa e as ligações aparecem pelo nome/código, não pelo número."""
    if v is None or v == "":
        return ""
    if campo["t"] == "p":
        r = c.execute("SELECT nome FROM pessoas WHERE id=?", (v,)).fetchone()
        return r["nome"] if r else "#%s" % v
    if campo["t"] == "r":
        E = ENT[campo["ref"]]
        r = c.execute("SELECT %s FROM %s WHERE id=?" % (E["titulo"], E["tab"]), (v,)).fetchone()
        return str(r[0]) if r else "#%s" % v
    return str(v)


def _hist(c, u, ent, id_, acao, campo="", antes="", depois="", motivo=""):
    c.execute("INSERT INTO aut_historico(ent, reg_id, em, por, acao, campo, antes, depois, motivo) VALUES(?,?,?,?,?,?,?,?,?)",
              (ent, id_, agora(), u["username"], acao, campo, str(antes or "")[:2000], str(depois or "")[:2000], str(motivo or "")[:500]))


def historico(c, ent, id_):
    if ent not in ENT:
        raise ErroHTTP(400, "Lista inválida.")
    rot = {k["k"]: k["rot"] for k in ENT[ent]["campos"]}
    return [{"em": r["em"] or "", "por": r["por"] or "", "acao": r["acao"] or "", "campo": rot.get(r["campo"], r["campo"] or ""), "antes": r["antes"] or "", "depois": r["depois"] or "", "motivo": r["motivo"] or ""}
            for r in c.execute("SELECT * FROM aut_historico WHERE ent=? AND reg_id=? ORDER BY id DESC LIMIT 300", (ent, id_))]


# ---------------------------------------------------------------- criar, alterar e apagar
def guardar(c, u, ent, d, id_=None):
    E = ENT[ent]
    v = limpar(c, ent, d)
    cols = list(v)
    if id_ is None:
        _repetido(c, ent, v)
        id_ = c.execute("INSERT INTO %s(%s, criado_por, criado_em) VALUES(%s)" % (E["tab"], ", ".join(cols), ", ".join("?" * (len(cols) + 2))), tuple(v.values()) + (u["username"], agora())).lastrowid
        aud(c, u, "criar", E["ent"], id_, str(v[E["titulo"]] or "")[:120])
        _hist(c, u, ent, id_, "criar")
        return id_
    atual = c.execute("SELECT * FROM %s WHERE id=?" % E["tab"], (id_,)).fetchone()
    if not atual:
        raise ErroHTTP(404, "Registo não encontrado.")
    ver = txt(d.get("versao"))
    n_hist = c.execute("SELECT COUNT(*) FROM aut_historico WHERE ent=? AND reg_id=?", (ent, id_)).fetchone()[0]
    if ver and ver != D.versao(atual["alterado_em"] or atual["criado_em"], n_hist):
        raise ErroHTTP(409, "Este registo foi alterado por %s em %s depois de o abrir. Feche a janela e abra-o de novo para ver a versão atual (nada foi gravado)." % (
            atual["alterado_por"] or atual["criado_por"] or "outra pessoa", (atual["alterado_em"] or atual["criado_em"] or "")[:16].replace("T", " ")))
    _repetido(c, ent, v, id_)
    c.execute("UPDATE %s SET %s, alterado_por=?, alterado_em=? WHERE id=?" % (E["tab"], ", ".join(k + "=?" for k in cols)), tuple(v.values()) + (u["username"], agora(), id_))
    campos = {k["k"]: k for k in E["campos"]}
    dif = {k: [atual[k], v[k]] for k in cols if (atual[k] if atual[k] is not None else "") != (v[k] if v[k] is not None else "")}
    if dif:
        aud(c, u, "alterar", E["ent"], id_, str(v[E["titulo"]] or "")[:120], dif)
        for k, (a, b) in dif.items():
            _hist(c, u, ent, id_, "alterar", k, _legivel(c, campos[k], a), _legivel(c, campos[k], b))
    return id_


def apagar(c, u, ent, id_):
    E = ENT[ent]
    r = c.execute("SELECT * FROM %s WHERE id=?" % E["tab"], (id_,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Registo não encontrado.")
    titulo = str(r[E["titulo"]] or "")[:120]
    _lixo_registo(c, E["ent"], r, titulo, u["username"])  # os anexos vão juntos (e voltam ao restaurar)
    c.execute("DELETE FROM %s WHERE id=?" % E["tab"], (id_,))
    aud(c, u, "apagar", E["ent"], id_, titulo, "enviado para a Reciclagem")
    _hist(c, u, ent, id_, "apagar")


# ---------------------------------------------------------------- fechar e reabrir uma constatação
def _cons(c, id_):
    r = c.execute("SELECT * FROM aut_constatacoes WHERE id=?", (id_,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Constatação não encontrada.")
    return r


def fechar_constatacao(c, u, id_, d):
    """Fecha a constatação com a decisão de eficácia (Eficaz / Não eficaz) e a data. Fica no histórico."""
    r = _cons(c, id_)
    if r["decisao"]:
        raise ErroHTTP(409, "Esta constatação já está fechada (%s, em %s). Reabra-a primeiro se for preciso alterar." % (r["decisao"], r["fechada_em"] or "?"))
    dec = txt(d.get("decisao"))
    if dec not in DECISOES:
        raise ErroHTTP(400, "Escolha a decisão de eficácia: Eficaz ou Não eficaz.")
    data = data_iso(d.get("data"), "Data do fecho") or datetime.date.today().isoformat()
    nota = texto(d.get("nota"), "Nota", 500)
    estado = "Fechada – eficaz" if dec == "Eficaz" else "Fechada – não eficaz"
    c.execute("UPDATE aut_constatacoes SET estado=?, decisao=?, fechada_em=?, alterado_por=?, alterado_em=? WHERE id=?", (estado, dec, data, u["username"], agora(), id_))
    _hist(c, u, "cons", id_, "fechar", "estado", r["estado"], estado, ("%s · %s" % (data, nota)) if nota else data)
    aud(c, u, "fechar", "aut_constatacao", id_, r["cod"], {"decisao": dec, "data": data})


def reabrir_constatacao(c, u, id_, d):
    r = _cons(c, id_)
    if not r["decisao"] and not (r["estado"] or "").startswith("Fechada"):
        raise ErroHTTP(409, "Esta constatação não está fechada.")
    motivo = texto(d.get("motivo"), "Motivo da reabertura", 500, True)
    c.execute("UPDATE aut_constatacoes SET estado='Reaberta', decisao=NULL, fechada_em=NULL, alterado_por=?, alterado_em=? WHERE id=?", (u["username"], agora(), id_))
    _hist(c, u, "cons", id_, "reabrir", "estado", r["estado"], "Reaberta", motivo)
    aud(c, u, "reabrir", "aut_constatacao", id_, r["cod"], motivo)


# ---------------------------------------------------------------- textos editáveis (Administração › Textos)
def guardar_texto(c, u, d):
    chave = txt(d.get("chave"))
    if chave not in D.TEXTOS:
        raise ErroHTTP(400, "Texto desconhecido.")
    t = texto(d.get("texto"), D.TEXTOS[chave][0], 4000)
    if not t or t == D.TEXTOS[chave][1]:  # vazio ou igual ao de origem = voltar ao de origem
        c.execute("DELETE FROM aut_textos WHERE chave=?", (chave,))
        aud(c, u, "repor", "aut_texto", None, D.TEXTOS[chave][0], "texto de origem")
        return
    if c.execute("SELECT 1 FROM aut_textos WHERE chave=?", (chave,)).fetchone():
        c.execute("UPDATE aut_textos SET texto=?, alterado_por=?, alterado_em=? WHERE chave=?", (t, u["username"], agora(), chave))
    else:
        c.execute("INSERT INTO aut_textos(chave, texto, alterado_por, alterado_em) VALUES(?,?,?,?)", (chave, t, u["username"], agora()))
    aud(c, u, "alterar", "aut_texto", None, D.TEXTOS[chave][0], {"texto": t[:200]})


# ---------------------------------------------------------------- configuração dos avisos
def guardar_config(c, u, d):
    try:
        dias = int(d.get("diasAntes"))
    except (TypeError, ValueError):
        raise ErroHTTP(400, "Os dias de aviso têm de ser um número inteiro.")
    if not 0 <= dias <= 365:
        raise ErroHTTP(400, "Os dias de aviso têm de estar entre 0 e 365.")
    atual = D.config(c)
    novo = {k: bool(d.get(k, atual[k])) for k in ("alertasAtivos", "avisarAuditorias", "avisarEficacia", "avisarLacunas", "avisarConstatacoes", "avisarResponsaveis")}
    novo["diasAntes"] = dias
    novo["destinatariosIds"] = sorted({int(x) for x in (d.get("destinatariosIds", atual["destinatariosIds"]) or []) if str(x).isdigit()})
    _meta(c, D.CHAVE_AVISOS, json.dumps(novo))
    aud(c, u, "alterar", "aut_config", None, "avisos", novo)
