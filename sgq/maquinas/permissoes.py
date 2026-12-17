"""Permissões de equipamentos/materiais (gerir, ajustar stock, editar o tempo das intervenções)."""


def pode_gerir_equip(u):
    """Administradores e quem tem a «Gestão completa de Máquinas» (com acesso de edição ao módulo)."""
    return u["papel"] == "admin" or bool((u.get("permissoes") or {}).get("gerirEquipamentos"))


def pode_ajustar_stock(u):
    """Ajustar (contar/corrigir) o stock de um material: administradores, gestão completa ou a opção «ajustar stock»."""
    return pode_gerir_equip(u) or bool((u.get("permissoes") or {}).get("eqAjustarStock"))


def pode_editar_tempo(u):
    """Indicar ou corrigir à mão o tempo de uma intervenção (por omissão o tempo conta-se sozinho): administradores, gestão completa ou a opção «editar o tempo»."""
    return pode_gerir_equip(u) or bool((u.get("permissoes") or {}).get("eqEditarTempo"))


def pode_eq(u, k):
    """Permissão fina de Máquinas: «equip», «tipos», «mat», «un» (nível «editar» no respetivo cadastro) ou «int» (apagar intervenções concluídas).
    Administradores e a gestão completa podem tudo."""
    if pode_gerir_equip(u):
        return True
    if k == "int":
        return bool((u.get("permissoes") or {}).get("eqApagarInterv"))
    return nivel_modulo(u, EQ_CAD_MODS[k]) == "editar"


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import EQ_CAD_MODS, nivel_modulo
