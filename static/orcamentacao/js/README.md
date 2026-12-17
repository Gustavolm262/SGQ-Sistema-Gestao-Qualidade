# Orçamentação — JavaScript

| Ficheiro | O que contém |
|---|---|
| `orcamentacao.js` | Estado (`orcS`), permissões, carregamento, abas, ficha do orçamento e gravação com controlo de versão. |
| `orc-lista.js` | A lista de orçamentos (lista padrão `orc_lt`) e o editor de linhas. |
| `orc-custos.js` | Especificação, custos, documento, proposta ao cliente (imprimir / copiar email). Só mostra custos a quem tem `orccus`. |
| `orc-param.js` | Parâmetros, Administração, avisos e Reciclagem. |

Convenção: tudo começa por `orc` (`orcS` estado, `orcA` ações `[data-orc]`, `orcC` escolhas `[data-orcc]`). Os cálculos vêm sempre do servidor.
