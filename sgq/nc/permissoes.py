"""Permissões do módulo Não Conformidades e Ações. Níveis por módulo (ver comum/acesso/permissoes.py):
  «nc»     registos, causas e ações (ver = consultar; editar = criar, editar e concluir ações)
  «ncfec»  eficácia, fecho e arquivo (editar = decidir a eficácia, fechar e arquivar/restaurar registos)
  «nccfg»  configuração (tipos de registo, listas de opções e campos do formulário)
mais a opção extra «ncImportar» (importar registos do Excel ou do programa anterior)."""


def pode_fecho(u):
    """Pode alterar as fases Eficácia e Fecho e arquivar?"""
    return nivel_modulo(u, "ncfec") == "editar"


def pode_importar(u):
    return u["papel"] == "admin" or (bool((u.get("permissoes") or {}).get("ncImportar")) and nivel_modulo(u, "nc") == "editar")


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import nivel_modulo
