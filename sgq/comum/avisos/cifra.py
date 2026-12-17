"""Cifra das palavras-passe das contas de e-mail (só biblioteca padrão do Python, nada a instalar).

Porquê: a base de dados e as cópias de segurança não devem guardar as senhas das contas de e-mail em texto legível.
Como: a chave (32 bytes aleatórios) fica num ficheiro SEPARADO da base, «dados/chave_email.key» (ou na variável de ambiente SGQ_CHAVE_EMAIL).
Cada senha é cifrada com um fluxo de bytes derivado por HMAC-SHA256 (modo contador) e um número aleatório novo, e leva uma etiqueta HMAC
(«cifrar e depois autenticar»): se alguém alterar o valor guardado, ou a chave for outra, a leitura falha em vez de devolver lixo.
Formato guardado: «enc1:» + base64(número aleatório de 16 bytes + texto cifrado + etiqueta de 32 bytes)."""

import base64
import hashlib
import hmac
import os
import secrets
import threading

PREFIXO = "enc1:"
_trinco = threading.Lock()
_chave_cache = None


def _chave():
    """A chave mestra: da variável SGQ_CHAVE_EMAIL, ou do ficheiro «dados/chave_email.key» (criado na primeira vez, só para o dono)."""
    global _chave_cache
    with _trinco:
        if _chave_cache:
            return _chave_cache
        env = os.environ.get("SGQ_CHAVE_EMAIL")
        if env:
            _chave_cache = hashlib.sha256(env.encode("utf-8")).digest()
            return _chave_cache
        from sgq.nucleo.constantes import DADOS
        caminho = os.path.join(DADOS, "chave_email.key")
        if os.path.exists(caminho):
            with open(caminho, "rb") as f:
                k = f.read()
            if len(k) >= 32:
                _chave_cache = k[:32]
                return _chave_cache
        os.makedirs(DADOS, exist_ok=True)
        k = secrets.token_bytes(32)
        fd = os.open(caminho, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(k)
        _chave_cache = k
        return k


def _subchaves():
    k = _chave()
    return hmac.new(k, b"sgq-cifra", hashlib.sha256).digest(), hmac.new(k, b"sgq-mac", hashlib.sha256).digest()


def _fluxo(chave, nonce, n):
    out = b""
    i = 0
    while len(out) < n:
        out += hmac.new(chave, nonce + i.to_bytes(8, "big"), hashlib.sha256).digest()
        i += 1
    return out[:n]


def cifrar(texto):
    """Texto -> «enc1:…». Texto vazio fica vazio; o que já está cifrado não se cifra duas vezes."""
    if not texto or texto.startswith(PREFIXO):
        return texto or ""
    kc, km = _subchaves()
    dados = texto.encode("utf-8")
    nonce = secrets.token_bytes(16)
    ct = bytes(a ^ b for a, b in zip(dados, _fluxo(kc, nonce, len(dados))))
    tag = hmac.new(km, nonce + ct, hashlib.sha256).digest()
    return PREFIXO + base64.b64encode(nonce + ct + tag).decode("ascii")


def decifrar(valor):
    """«enc1:…» -> texto. Um valor antigo, em texto simples, devolve-se tal e qual (a migração cifra-o). Valor adulterado ou chave errada: texto vazio."""
    if not valor or not valor.startswith(PREFIXO):
        return valor or ""
    try:
        raw = base64.b64decode(valor[len(PREFIXO):])
        nonce, ct, tag = raw[:16], raw[16:-32], raw[-32:]
        kc, km = _subchaves()
        if not hmac.compare_digest(tag, hmac.new(km, nonce + ct, hashlib.sha256).digest()):
            return ""
        return bytes(a ^ b for a, b in zip(ct, _fluxo(kc, nonce, len(ct)))).decode("utf-8")
    except Exception:
        return ""
