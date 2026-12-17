"""Permissões dos Dossiers. Níveis por módulo (ver comum/acesso/permissoes.py):
  «dos»     dossiers (ver = consultar; editar = alterar a identificação, o índice e carregar/remover documentos)
  «dosadm»  administração (modelo de índice dos dossiers novos e Reciclagem)
mais as opções extra «dosCriar» (criar dossiers novos), «dosApagar» (apagar; vai para a Reciclagem) e «dosExportar» (gerar e descarregar o PDF do dossier)."""

from sgq.comum.acesso.permissoes import nivel_modulo


def pode_apagar(u):
    return u["papel"] == "admin" or (bool((u.get("permissoes") or {}).get("dosApagar")) and nivel_modulo(u, "dos") == "editar")


def pode_criar(u):
    return u["papel"] == "admin" or (bool((u.get("permissoes") or {}).get("dosCriar")) and nivel_modulo(u, "dos") == "editar")
