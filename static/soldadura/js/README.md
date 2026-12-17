# Soldadura — JavaScript

| Ficheiro | O que contém |
|---|---|
| `sol-eps.js` | EPS e habilitados (lista de todas as EPS, a EPS aberta com os soldadores habilitados, o anexo da EPS, criar/editar/apagar EPS). Carrega depois de `sol-base.js`. |
| `sol-admin.js` | Dados a corrigir (lista padrão), Administração (alertas e Reciclagem) e ligação de soldadores a pessoas. Carrega depois de `sol-eps.js`. |
| `sol-base.js` | Estado (`solS`), permissões, ajudas, comunicação com o servidor, eventos e as abas Prazos e Por soldador (as outras estão em `sol-eps.js` e `sol-admin.js`). |
| `sol-cert.js` | Aba Certificados: lista, ficha (ver/criar/editar), nova versão, histórico de versões e de alterações, apagar e PDF anexados. |

Convenção: tudo começa por `sol` (`solS` estado, `solA` ações dos botões `data-sol`, `solI` escrita `data-soli`, `solC` escolhas `data-solc`). Os cálculos são feitos no servidor (`sgq/soldadura/calculo.py`); o ecrã só mostra.
