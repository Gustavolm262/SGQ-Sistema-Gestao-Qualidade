"""Permissões das Auditorias. Níveis por módulo (ver comum/acesso/permissoes.py):
  «aut»     programa, constatações, eficácia, documentos, lacunas, roteiro e requisitos (ver = consultar; editar = alterar)
  «autadm»  administração (Reciclagem)
mais as opções extra «autCriar» (criar registos novos), «autApagar» (apagar; vai para a Reciclagem) e «autExportar» (exportar listas)."""

from sgq.comum.acesso.permissoes import nivel_modulo


def pode_apagar(u):
    return u["papel"] == "admin" or (bool((u.get("permissoes") or {}).get("autApagar")) and nivel_modulo(u, "aut") == "editar")


def pode_criar(u):
    return u["papel"] == "admin" or (bool((u.get("permissoes") or {}).get("autCriar")) and nivel_modulo(u, "aut") == "editar")
