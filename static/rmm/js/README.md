# RMM (JavaScript)

Prefixo `rm` em tudo (estado `rmS`, ações `rmA`, escrita `rmI`, escolhas `rmC`). Entrada: `vRmm()`.

| Ficheiro | O que contém |
|---|---|
| `rmm-base.js` | Estado, permissões, utilitários, pedidos, diálogos, eventos, cabeçalho e Painel (verificações vencidas, rascunhos por concluir e padrões em risco). |
| `rmm-equip.js` | Lista de RMMs com filtros e a ficha do RMM (Dados, Verificações, Ficheiros, Movimentos). |
| `rmm-calib.js` | Lista e editor de verificações (rascunho, cálculo ao escrever, concluir/anular), volta à ficha do RMM ao fechar, impressão pelo modelo comum (`nucleo/js/impressao.js`). |
| `rmm-criterios.js` | Aba Cadastros: grupos e famílias, tipos de RMM e critérios de aceitação (versões e padrões). |
| `rmm-excel.js` | «Modelo Excel» e «Importar Excel» de cada aba (pré-visualização e confirmação). |
| `rmm-admin.js` | Alertas e prazos, Pessoas e detentores, Auditoria, Manutenção. |

Os termos («RMM», nomes das abas) vêm de `nucleo/js/textos.js`. Os relatórios e as etiquetas do RMM (aba Relatórios) usam o desenhador comum de `static/maquinas/js/equip-relatorios.js` (módulo `rmm`).
