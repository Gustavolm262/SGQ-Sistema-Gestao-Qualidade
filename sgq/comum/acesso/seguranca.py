"""Palavras-passe (hash PBKDF2, validação) e bloqueio por tentativas falhadas de login."""

import hashlib
import hmac
import secrets
import threading
import time
from sgq.nucleo.constantes import PBKDF2_ITER  # usado já ao importar (HASH_FALSO)


def hash_senha(senha):
    sal = secrets.token_bytes(16)
    h = hashlib.pbkdf2_hmac("sha256", senha.encode(), sal, PBKDF2_ITER)
    return "pbkdf2_sha256$%d$%s$%s" % (PBKDF2_ITER, sal.hex(), h.hex())


def verificar_senha(senha, guardado):
    try:
        _, it, sal, h = guardado.split("$")
        novo = hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(sal), int(it))
        return hmac.compare_digest(novo.hex(), h)
    except Exception:
        return False


HASH_FALSO = hash_senha("sgi-falso")  # gasta o mesmo tempo quando o utilizador não existe


def validar_senha(s):
    if not isinstance(s, str) or len(s) < 8:
        raise ValueError("A palavra-passe tem de ter pelo menos 8 caracteres.")
    if len(s) > 200:
        raise ValueError("A palavra-passe é demasiado longa.")


_falhas, _trava = {}, threading.Lock()


def bloqueado(chave, limite):
    with _trava:
        n, t = _falhas.get(chave, (0, 0.0))
        if time.time() - t > 60:
            _falhas.pop(chave, None)
            return False
        return n >= limite


def regista_falha(chave):
    with _trava:
        n, t = _falhas.get(chave, (0, 0.0))
        if time.time() - t > 60:
            n = 0
        _falhas[chave] = (n + 1, time.time())


def limpa_falhas(chave):
    with _trava:
        _falhas.pop(chave, None)

