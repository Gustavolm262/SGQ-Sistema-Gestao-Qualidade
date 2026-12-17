"""Permissões da Gestão Estratégica. Níveis por módulo (ver comum/acesso/permissoes.py):
  «ge»     indicadores, dados de base, evolução, riscos e oportunidades (ver = consultar; editar = escrever resultados e dados, e gerir riscos)
  «gerev»  revisão pela gestão (editar = escrever a revisão; ver = só consultar)
  «gerel»  relatórios (editar = criar, editar e apagar modelos; ver = só gerar)
  «geadm»  administração (metas e indicadores, dados de base, processos, objetivos, avisos, ligação às Pessoas e Reciclagem)
mais as opções extra «geCriar» (criar riscos e oportunidades), «geApagar» (apagar, vai para a Reciclagem), «geExportar» (Excel e PDF) e
«geDadosTodos» (preencher os dados de base de qualquer responsável: sem ela, cada pessoa só preenche os que lhe estão atribuídos)."""

from sgq.comum.acesso.permissoes import nivel_modulo


def pode_apagar(u):
    return u["papel"] == "admin" or (bool((u.get("permissoes") or {}).get("geApagar")) and nivel_modulo(u, "ge") == "editar")


def pode_criar(u):
    return u["papel"] == "admin" or (bool((u.get("permissoes") or {}).get("geCriar")) and nivel_modulo(u, "ge") == "editar")
