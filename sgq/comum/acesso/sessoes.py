"""Sessões de login: criar, validar, listar e encerrar; cookies."""

import hashlib
import re
import secrets


# ---------------------------------------------------------------- sessões
def criar_sessao(c, uid, ip="", agente=""):
    token = secrets.token_urlsafe(32)
    c.execute("DELETE FROM sessoes WHERE expira_em < ?", (agora(),))
    # a mesma pessoa a entrar de novo no mesmo computador/navegador substitui a sessão anterior (senão ficavam várias «inativas» na lista)
    # (só as que estão paradas há mais de 5 minutos: outro navegador/perfil no mesmo computador, em uso, não é expulso)
    c.execute("DELETE FROM sessoes WHERE utilizador_id=? AND COALESCE(ip,'')=? AND COALESCE(agente,'')=? AND COALESCE(ultimo_uso, criado_em) < ?",
              (uid, ip[:60], agente[:200], daqui_horas(-5 / 60)))
    c.execute("INSERT INTO sessoes(token_hash,utilizador_id,criado_em,expira_em,ip,agente,ultimo_uso) VALUES(?,?,?,?,?,?,?)",
              (hashlib.sha256(token.encode()).hexdigest(), uid, agora(), daqui_horas(SESSAO_HORAS), ip[:60], agente[:200], agora()))
    return "%s=%s; Path=/; HttpOnly; SameSite=Strict; Max-Age=%d%s" % (COOKIE, token, SESSAO_HORAS * 3600, _cookie_seguro())


def _cookie_seguro():
    """Com HTTPS o cookie só viaja cifrado."""
    return "; Secure" if CFG.get("cookie_seguro") else ""


def cookie_limpo():
    return "%s=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0%s" % (COOKIE, _cookie_seguro())

_SQL_UTIL = ("SELECT u.id, u.username, u.papel, u.pessoa_id, u.preferencias, p.nome FROM utilizadores u "
             "LEFT JOIN pessoas p ON p.id=u.pessoa_id")


def _util_json(c, r):
    return {"id": r["id"], "username": r["username"], "papel": r["papel"],
            "pessoaId": r["pessoa_id"], "nome": r["nome"] or r["username"], "pref": _ler_pref(r["preferencias"]),
            "permissoes": _permissoes(c, r["id"], r["papel"])}


# «Ver como»: o suporte vê o programa com as permissões de outro utilizador, só em leitura. Fica na memória do servidor (token_hash -> id do utilizador visto):
# ao reiniciar o servidor, o modo termina e a pessoa do suporte volta a ser ela própria.
VER_COMO = {}


def iniciar_ver_como(c, token, alvo_id, por):
    r = c.execute(_SQL_UTIL + " WHERE u.id=? AND u.ativo=1", (alvo_id,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Utilizador não encontrado (ou inativo).")
    if r["username"].lower() == str(por).lower():
        raise ErroHTTP(400, "Escolha outro utilizador: este é o seu.")
    VER_COMO[hashlib.sha256(token.encode()).hexdigest()] = int(alvo_id)
    return r["username"]


def terminar_ver_como(token):
    return VER_COMO.pop(hashlib.sha256((token or "").encode()).hexdigest(), None) is not None


def sessao_valida(token):
    th = hashlib.sha256(token.encode()).hexdigest()
    c = ligar()
    try:
        r = c.execute(_SQL_UTIL.replace("FROM utilizadores u", ", s.expira_em, s.ultimo_uso FROM sessoes s JOIN utilizadores u ON u.id=s.utilizador_id")
                      + " WHERE s.token_hash=? AND u.ativo=1", (th,)).fetchone()
        if not r:
            return None
        if r["expira_em"] < agora():
            with c:
                c.execute("DELETE FROM sessoes WHERE token_hash=?", (th,))
            return None
        if r["expira_em"] < daqui_horas(SESSAO_HORAS - 1):  # sessão renovada ao fim de 1 h de uso
            with c:
                c.execute("UPDATE sessoes SET expira_em=? WHERE token_hash=?", (daqui_horas(SESSAO_HORAS), th))
        if _txt(r["ultimo_uso"])[:15] != agora()[:15]:  # regista a última atividade (de 10 em 10 minutos)
            with c:
                c.execute("UPDATE sessoes SET ultimo_uso=? WHERE token_hash=?", (agora(), th))
        alvo = VER_COMO.get(th)
        if alvo:
            v = c.execute(_SQL_UTIL + " WHERE u.id=? AND u.ativo=1", (alvo,)).fetchone()
            if v:
                return dict(_util_json(c, v), verComo={"por": r["username"], "porNome": r["nome"] or r["username"]})
            VER_COMO.pop(th, None)
        return _util_json(c, r)
    finally:
        c.close()


def listar_sessoes(c, token_hash_atual):
    out = []
    for r in c.execute("SELECT s.token_hash, s.criado_em, s.expira_em, s.ip, s.agente, s.ultimo_uso, u.id AS uid, u.username, p.nome AS pnome "
                       "FROM sessoes s JOIN utilizadores u ON u.id=s.utilizador_id LEFT JOIN pessoas p ON p.id=u.pessoa_id "
                       "WHERE s.expira_em >= ? ORDER BY COALESCE(s.ultimo_uso, s.criado_em) DESC", (agora(),)).fetchall():
        out.append({"id": r["token_hash"][:16], "utilizadorId": r["uid"], "utilizador": r["username"], "pessoa": r["pnome"] or "",
                    "ip": r["ip"] or "", "agente": r["agente"] or "", "inicio": r["criado_em"] or "",
                    "ultimoUso": r["ultimo_uso"] or r["criado_em"] or "", "atual": r["token_hash"] == token_hash_atual})
    return out


def encerrar_sessoes(c, adm, token_hash_atual, sid=None, uid=None):
    """Encerra uma sessão (pelo id) ou todas as de um utilizador (exceto a sessão de quem está a pedir)."""
    with c:
        if sid is not None:
            if not re.match(r"^[0-9a-f]{16}$", sid):
                raise ErroHTTP(400, "Identificador de sessão inválido.")
            r = c.execute("SELECT s.token_hash, s.ip, u.username FROM sessoes s JOIN utilizadores u ON u.id=s.utilizador_id "
                          "WHERE s.token_hash LIKE ?", (sid + "%",)).fetchone()
            if not r:
                raise ErroHTTP(404, "Sessão não encontrada (talvez já tenha terminado).")
            if r["token_hash"] == token_hash_atual:
                raise ErroHTTP(409, "Esta é a sua sessão atual: use «Terminar sessão» no menu do utilizador.")
            c.execute("DELETE FROM sessoes WHERE token_hash=?", (r["token_hash"],))
            auditar(c, adm["username"], "sessao_encerrada", "sessao", None, r["username"], "IP %s" % (r["ip"] or "?"))
            return 1
        alvo = c.execute("SELECT username FROM utilizadores WHERE id=?", (uid,)).fetchone()
        if not alvo:
            raise ErroHTTP(404, "Utilizador não encontrado.")
        n = c.execute("DELETE FROM sessoes WHERE utilizador_id=? AND token_hash<>?", (uid, token_hash_atual or "")).rowcount
        if n:
            auditar(c, adm["username"], "sessao_encerrada", "sessao", None, alvo["username"], "todas as sessões (%d)" % n)
        return n


def limpar_sessoes_inativas(c, adm, token_hash_atual, horas=1):
    """Encerra as sessões sem atividade há mais de `horas` (exceto a de quem pede). Devolve quantas."""
    limite = daqui_horas(-horas)
    with c:
        n = c.execute("DELETE FROM sessoes WHERE COALESCE(ultimo_uso, criado_em) < ? AND token_hash<>?", (limite, token_hash_atual or "")).rowcount
        if n:
            auditar(c, adm["username"], "sessao_encerrada", "sessao", None, "", "sessões inativas há mais de %d h (%d)" % (horas, n))
    return n


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import _permissoes
from sgq.comum.personalizacao.preferencias import _ler_pref
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import ligar
from sgq.nucleo.constantes import CFG, COOKIE, SESSAO_HORAS
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora, daqui_horas
