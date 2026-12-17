# Gestão Estratégica — JavaScript

Convenção: tudo o que é do módulo começa por `ge` (`geS` = estado, `geA` = ações dos botões `data-ge="…"`, `geC` = escolhas `data-gec="…"`). Os cálculos (resultado de cada mês, média anual, estado, tendência) são feitos no servidor ([`sgq/estrategica/calculo.py`](../../../sgq/estrategica/README.md)): aqui só se mostram.

| Ficheiro | O que contém |
|---|---|
| `estrategica.js` | Estado, permissões, ajudas, comunicação com o servidor, janelas, eventos e `vGe()` (a aba em que se está) |
| `ge-painel.js` | Painel: eficácia, indicadores por processo, objetivos, eficácia por ano, não conformidades por ano |
| `ge-indicadores.js` | Lista de indicadores (LP), ficha com os 12 meses, gráfico de linhas (`geGrafico`) e gravação dos resultados |
| `ge-dados.js` | Dados de base: lista (LP), ficha, «Preencher um mês» e volume de negócios de referência |
| `ge-evolucao.js` | Evolução e análise: gráfico de todos os anos, quadro por ano, tendência, lacunas |
| `ge-riscos.js` | Riscos e oportunidades (SWOT): mapas de calor, lista (LP), criar/editar/apagar |
| `ge-revisao.js` | Revisão pela gestão: pontos automáticos, textos por ano, PDF |
| `ge-admin.js` | Administração: avisos, cadastros (indicadores, dados de base, processos, objetivos), responsáveis e Pessoas, Reciclagem |

Ligados no `static/index.html` (antes de `nc/js/nc-base.js`). O ecrã é pedido por `navegacao.js` (`vGe`).
