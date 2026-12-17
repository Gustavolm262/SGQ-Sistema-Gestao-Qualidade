"""Permissões da Orçamentação. Níveis por módulo (ver comum/acesso/permissoes.py):
  «orc»     orçamentos (ver = consultar e ver o documento do cliente; editar = escrever orçamentos, linhas e especificação)
  «orccus»  custos e parâmetros (ver = ver custos, margens e parâmetros; editar = alterar a margem das linhas, os valores manuais e os parâmetros).
            Sem este acesso só se veem preços unitários e totais: nunca custos nem margens.
  «orcadm»  administração (avisos de validade, destinatários e Reciclagem)
mais as opções extra «orcCriar» (criar orçamentos e revisões), «orcApagar» (apagar, vai para a Reciclagem) e «orcExportar» (imprimir o documento do cliente e exportar)."""

from sgq.comum.acesso.permissoes import nivel_modulo


def pode_apagar(u):
    return u["papel"] == "admin" or (bool((u.get("permissoes") or {}).get("orcApagar")) and nivel_modulo(u, "orc") == "editar")


def pode_criar(u):
    return u["papel"] == "admin" or (bool((u.get("permissoes") or {}).get("orcCriar")) and nivel_modulo(u, "orc") == "editar")


def ve_custos(u):
    return nivel_modulo(u, "orccus") != "nada"


def edita_custos(u):
    return nivel_modulo(u, "orccus") == "editar"
