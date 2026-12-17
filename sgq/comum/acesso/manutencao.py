"""Área «Manutenção» (Backup e Diagnóstico): só o utilizador «suporte» entra direto; os restantes (mesmo administradores) têm de indicar a
palavra-passe do suporte, que fica ativa 30 minutos nessa sessão. A palavra-passe guarda-se na base de dados só como hash (meta «manutencao_senha»)."""

import hashlib
import json
import os
import threading
import time
from sgq.comum.acesso.seguranca import bloqueado, hash_senha, regista_falha, validar_senha, verificar_senha
from sgq.nucleo import bd, config
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta, ligar
from sgq.nucleo.constantes import BASE
from sgq.nucleo.erros import ErroHTTP

SUPORTE = "suporte"  # nome do utilizador de suporte (pode mudar-se com a variável SGQ_UTILIZADOR_SUPORTE)
MINUTOS = 30
# hash da palavra-passe inicial (a palavra-passe em si não está no código); o suporte pode mudá-la
HASH_INICIAL = "pbkdf2_sha256$240000$2009749410a76b50964cb6475fac7ffb$8527dc037499094953d34d9843d6fe883ed9418a780c2ba5e47923eda31986b7"
# pedidos que só se atendem com a manutenção liberada
PREFIXOS = ("/api/backup", "/api/servidor", "/api/diagnostico", "/api/sessoes", "/api/basedados", "/api/suporte")
LIVRES = ("/api/servidor/atualizacoes/lido",)

_liberadas, _trava = {}, threading.Lock()


def e_suporte(u):
    return bool(u) and u.get("papel") == "admin" and str(u.get("username", "")).lower() == os.environ.get("SGQ_UTILIZADOR_SUPORTE", SUPORTE).lower()


def _th(token):
    return hashlib.sha256((token or "").encode()).hexdigest()


def liberada(u, token):
    """True para o suporte, ou para quem indicou a palavra-passe há menos de 30 minutos (renova a cada uso)."""
    if e_suporte(u):
        return True
    th = _th(token)
    with _trava:
        for k in [k for k, t in _liberadas.items() if t < time.time()]:
            _liberadas.pop(k, None)
        if th in _liberadas:
            _liberadas[th] = time.time() + MINUTOS * 60
            return True
    return False


def exigir(p, u, token):
    if not p.startswith(PREFIXOS) or p in LIVRES:
        return
    if not liberada(u, token):
        raise ErroHTTP(403, "A área de Manutenção está bloqueada: indique a palavra-passe do suporte.")


def _hash_guardado(c):
    r = c.execute("SELECT valor FROM meta WHERE chave='manutencao_senha'").fetchone()
    return r["valor"] if r else HASH_INICIAL


def desbloquear(u, token, senha, ip=""):
    if e_suporte(u):
        return {"ok": True}
    chave = "manut:" + str(u["username"]).lower()
    if bloqueado(chave, 5):
        raise ErroHTTP(429, "Demasiadas tentativas. Aguarde um minuto.")
    c = ligar()
    try:
        certa = verificar_senha(senha if isinstance(senha, str) else "", _hash_guardado(c))
        with c:
            auditar(c, u["username"], "manutenção", "acesso", None, "Manutenção", "palavra-passe correta" if certa else "palavra-passe errada (%s)" % ip)
    finally:
        c.close()
    if not certa:
        regista_falha(chave)
        raise ErroHTTP(403, "Palavra-passe do suporte incorreta.")
    with _trava:
        _liberadas[_th(token)] = time.time() + MINUTOS * 60
    return {"ok": True}


def bloquear(token):
    with _trava:
        _liberadas.pop(_th(token), None)
    return {"ok": True}


def mudar_senha(u, nova):
    """Só o suporte muda a palavra-passe da manutenção."""
    if not e_suporte(u):
        raise ErroHTTP(403, "Só o utilizador suporte pode mudar esta palavra-passe.")
    try:
        validar_senha(nova)
    except ValueError as x:
        raise ErroHTTP(400, str(x))
    c = ligar()
    try:
        with c:
            _meta(c, "manutencao_senha", hash_senha(nova))
            auditar(c, u["username"], "manutenção", "senha", None, "Manutenção", "palavra-passe da manutenção alterada")
    finally:
        c.close()
    with _trava:
        _liberadas.clear()  # quem tinha a antiga volta a ter de a indicar
    return {"ok": True}


# ---------------------------------------------------------------- aviso de atualização / modo manutenção
# O suporte avisa que o sistema vai fechar dentro de N minutos; depois só o suporte fica com acesso até encerrar a manutenção.
# O estado fica na base de dados (meta «manutencao_aviso»), por isso sobrevive ao reinício do servidor feito na atualização.
_cache = {"t": 0.0, "v": None}


def _ler_aviso():
    if time.time() - _cache["t"] < 2:
        return _cache["v"]
    v = None
    try:
        c = ligar()
        try:
            r = c.execute("SELECT valor FROM meta WHERE chave='manutencao_aviso'").fetchone()
        finally:
            c.close()
        v = json.loads(r["valor"]) if r else None
    except Exception:
        v = _cache["v"]
    _cache.update(t=time.time(), v=v)
    return v


def estado_aviso():
    """{fase: nenhuma|aviso|manutencao, fim, agora (ms), minutos, mensagem, por}. Público: o ecrã de bloqueio precisa de o ler."""
    a = _ler_aviso()
    agora = int(time.time() * 1000)
    if not a:
        return {"fase": "nenhuma", "agora": agora}
    return {"fase": "aviso" if agora < a["fim"] else "manutencao", "fim": a["fim"], "agora": agora, "minutos": a.get("minutos", 0),
            "mensagem": a.get("mensagem", ""), "por": a.get("por", "")}


def em_manutencao():
    return estado_aviso()["fase"] == "manutencao"


def definir_aviso(u, minutos, mensagem=""):
    if not e_suporte(u):
        raise ErroHTTP(403, "Só o utilizador suporte pode avisar a atualização.")
    try:
        minutos = int(minutos)
    except (TypeError, ValueError):
        raise ErroHTTP(400, "Indique os minutos (0 a 180).")
    if not 0 <= minutos <= 180:
        raise ErroHTTP(400, "Os minutos têm de estar entre 0 e 180.")
    msg = (mensagem if isinstance(mensagem, str) else "").strip()[:300]
    a = {"fim": int(time.time() * 1000) + minutos * 60000, "minutos": minutos, "mensagem": msg, "por": u["username"]}
    c = ligar()
    try:
        with c:
            _meta(c, "manutencao_aviso", json.dumps(a))
            auditar(c, u["username"], "manutenção", "aviso", None, "Manutenção", "aviso de atualização: manutenção em %d min" % minutos)
    finally:
        c.close()
    _cache["t"] = 0.0
    return estado_aviso()


def cancelar_aviso(u):
    """Cancela o aviso ou encerra a manutenção: o acesso volta a todos."""
    if not e_suporte(u):
        raise ErroHTTP(403, "Só o utilizador suporte pode encerrar a manutenção.")
    c = ligar()
    try:
        with c:
            c.execute("DELETE FROM meta WHERE chave='manutencao_aviso'")
            auditar(c, u["username"], "manutenção", "aviso", None, "Manutenção", "aviso cancelado / manutenção encerrada")
    finally:
        c.close()
    _cache["t"] = 0.0
    return estado_aviso()


# ---------------------------------------------------------------- ligação à base de dados (config.ini → [banco])
# Só o utilizador «suporte»: mexer aqui pode impedir o servidor de arrancar, por isso exige a palavra-passe de suporte,
# não chega a Manutenção estar liberada para um administrador qualquer. Grava-se no config.ini; só entra em vigor ao reiniciar
# (Configurações › Cópias › Servidor tem o botão de reiniciar). «Testar ligação» liga sem gravar nem mexer na ligação ativa.
def info_banco(u):
    if not e_suporte(u):
        raise ErroHTTP(403, "Só o utilizador suporte vê a ligação à base de dados.")
    info = config.ler_banco(BASE)
    info["motorAtivo"] = "PostgreSQL" if bd.usa_postgres() else "SQLite local"
    return info


def testar_banco(u, d):
    if not e_suporte(u):
        raise ErroHTTP(403, "Só o utilizador suporte testa a ligação à base de dados.")
    if not isinstance(d, dict):
        raise ErroHTTP(400, "Dados inválidos.")
    if d.get("sqlite"):
        return {"ok": True}
    url = config.montar_url_teste(BASE, d)
    if not url:
        raise ErroHTTP(400, "Indique pelo menos o nome da base de dados, ou escreva o URL direto.")
    ok, erro = bd.testar_url(url)
    if not ok:
        raise ErroHTTP(400, "Não foi possível ligar: %s" % erro[:300])
    return {"ok": True}


def gravar_banco(u, d):
    if not e_suporte(u):
        raise ErroHTTP(403, "Só o utilizador suporte altera a ligação à base de dados.")
    if not isinstance(d, dict):
        raise ErroHTTP(400, "Dados inválidos.")
    if not d.get("sqlite") and not config.montar_url_teste(BASE, d):
        raise ErroHTTP(400, "Indique pelo menos o nome da base de dados, ou escreva o URL direto.")
    desc = "SQLite local" if d.get("sqlite") else ("URL direto" if (d.get("url") or "").strip() else "%s@%s:%s/%s" % (d.get("utilizador") or "sgi", d.get("host") or "localhost", d.get("porta") or "5432", d.get("nome") or ""))
    c = ligar()
    try:
        with c:
            auditar(c, u["username"], "manutenção", "ligação à base de dados", None, "Servidor SGQ", "nova ligação configurada (só entra em vigor ao reiniciar): %s" % desc)
    finally:
        c.close()
    config.gravar_banco(BASE, d)
    return {"ok": True}
