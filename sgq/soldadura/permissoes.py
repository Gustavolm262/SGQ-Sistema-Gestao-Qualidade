"""Permissões da Soldadura. Níveis por módulo (ver comum/acesso/permissoes.py): «sol» (certificados, EPS, prazos e PDF), «solrel» (relatórios) e
«soladm» (administração: alertas e Reciclagem); mais as opções extra «solApagar» (apagar certificados e remover ficheiros) e «solManterValido»
(marcar um certificado para não entrar no cálculo automático de «substituído por»)."""

from sgq.comum.acesso.permissoes import nivel_modulo


def pode_apagar_sol(u):
    return u["papel"] == "admin" or (bool((u.get("permissoes") or {}).get("solApagar")) and nivel_modulo(u, "sol") == "editar")


def pode_manter_valido_sol(u):
    return u["papel"] == "admin" or (bool((u.get("permissoes") or {}).get("solManterValido")) and nivel_modulo(u, "sol") == "editar")
