# Orçamentação (servidor)

Módulo «orc»: orçamentos de fabrico e montagem de estruturas metálicas. Adaptado do programa original «Empresa Orçamentação».

| Ficheiro | O que faz |
|---|---|
| `esquema.py` | tabelas `orc_orcamentos` e `orc_linhas` (schema `orcamentacao`) |
| `base.py` | constantes do programa original: capítulos e mapa de trabalhos, tipos de fabrico, materiais, tratamentos, valores por defeito, notas e condições, folha de apoio, especificação do cliente |
| `perfis.py` | catálogo de 301 perfis (kg/m e m²/m) |
| `calculo.py` | **os cálculos** (custo de cada linha, margem, imprevistos, negociação, preço unitário, total). Conferidos contra o JavaScript original em `tests/orc_ouro.json` |
| `dados.py` | leitura: lista, painel, ficha, parâmetros, configuração dos avisos |
| `registos.py` | escrita: orçamento (cabeçalho + linhas), nova revisão, apagar (Reciclagem), parâmetros, avisos |
| `saidas.py` | avisos de validade (notificações diárias) |
| `permissoes.py` | `pode_criar`, `pode_apagar`, `ve_custos`, `edita_custos` |
| `rotas.py` | `/api/orc/…` |

**Regras:** quem não tem o módulo `orccus` nunca recebe custos nem margens (o servidor retira-os da resposta); os custos nunca se guardam: calculam-se sempre a partir das linhas e dos parâmetros; os parâmetros ficam na tabela `meta` (`orc_parametros`).
