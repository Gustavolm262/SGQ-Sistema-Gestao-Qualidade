"""Permissões do RMM. Níveis por módulo (ver comum/acesso/permissoes.py): «rmm» (equipamentos e verificações), «rmmcr» (critérios) e «rmmadm» (administração);
mais a opção extra «rmmAnular» (anular verificações concluídas, forçar um padrão fora de validade, remover ficheiros e apagar equipamentos)."""


def pode_anular_rmm(u):
    return u["papel"] == "admin" or (bool((u.get("permissoes") or {}).get("rmmAnular")) and nivel_modulo(u, "rmm") == "editar")


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import nivel_modulo
