"""Máquinas › Cadastros: o que já foi usado não se apaga.
Equipamentos com intervenções, intervenções preventivas já feitas, materiais com movimentos de stock e famílias/grupos em uso ficam protegidos:
o histórico não perde o seu significado. A solução normal é pôr o registo «Inativo». Só o suporte pode levantar esta proteção, em
Manutenção › Geral (opção «Permitir apagar cadastros de Máquinas que já foram usados»). Guardada na tabela «meta»."""

from sgq.nucleo.erros import ErroHTTP

CHAVE = "eq_apagar_usados"


def apagar_usados_permitido(c):
    """True se o suporte levantou a proteção (por omissão está ligada, isto é, não se apaga o que já foi usado)."""
    r = c.execute("SELECT valor FROM meta WHERE chave=?", (CHAVE,)).fetchone()
    return bool(r) and str(r[0]) == "1"


def proteger(c, descricao, n, sugestao="Ponha-o Inativo em vez de o apagar."):
    """Recusa (409) apagar algo que já foi usado «n» vezes, a não ser que o suporte tenha levantado a proteção. Devolve n (0 = nunca usado)."""
    if n and not apagar_usados_permitido(c):
        raise ErroHTTP(409, "%s Por segurança o que já foi usado não se apaga, para o histórico ficar intacto. %s Se for mesmo necessário, o suporte pode permitir apagar em Manutenção › Geral." % (descricao, sugestao))
    return n
