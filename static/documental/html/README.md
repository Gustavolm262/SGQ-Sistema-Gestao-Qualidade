# Gestão documental — HTML (corpo das páginas)

Aqui ficam os **modelos de página** deste módulo: ficheiros `.html` escritos à mão, com marcadores `{{nome}}` (texto protegido) e `{{{nome}}}` (HTML já pronto) onde entram os dados. O código que preenche cada modelo está em [`../js/`](../js/README.md) e o aspeto em [`../css/`](../css/README.md).

Como se usa: `modelo('documental/<nome do modelo>', { marcador: valor, … })` devolve o HTML pronto (função em `nucleo/js/modelos.js`). O servidor entrega todos os modelos num só pedido (`/modelos.json`) quando o site arranca, por isso **um ficheiro novo aqui é apanhado sozinho** (não é preciso mexer no `index.html`). Os comentários `<!-- … -->` não vão para o ecrã.

**Vários modelos num só ficheiro:** os modelos pequenos ficam juntos por assunto. Cada um começa numa linha `<!--# nome -->` e é chamado por esse `nome` (`modelo('documental/nome', …)`), por isso o ficheiro onde está não importa. O nome do modelo costuma ser o da função do `.js` que o usa (`v-set` = `vSet()`), e cada modelo traz no topo um comentário com a função e a lista de marcadores.

| Modelo (nome de uso) | Ficheiro | O que é |
|---|---|---|
| `documentos` | `documentos.html` | Aba «Documentos»: botões de ação, barra de filtros e a tabela de documentos |
| `documento-form` | `documentos.html` | Janela «Novo documento» / ficha do documento |
| `massa-barra` | `documentos.html` | Barra de ações em massa (Documentos e Planeamento, depois de «Selecionar») |
| `matriz-requisitos` | `matriz.html` | Matriz de conformidade — vista «Por requisito» |
| `matriz-documentos` | `matriz.html` | Matriz de conformidade — vista «Por documento» |
| `normas` | `normas.html` | Aba «Normas e prazos»: lista das normas |
| `norma-detalhe` | `normas.html` | Detalhe de uma norma: os requisitos dela |
| `norma-form` | `normas.html` | Janela «Nova norma» / «Editar norma» |
| `planeamento` | `planeamento.html` | Aba «Planeamento»: botões de vista, a vista escolhida e a lista das tarefas periódicas dos próximos 60 dias |
| `plan-mes` | `planeamento.html` | Navegação por mês (Lista e Calendário) |
| `plan-filtros-cal` | `planeamento.html` | Filtros do calendário |
| `plan-lista` | `planeamento.html` | Planeamento › vista Lista: dois painéis («Em atraso e pendentes» e «Concluídas») com a mesma barra de filtros |
| `plan-geral` | `planeamento.html` | Planeamento › vista Geral: todas as tarefas, com barra de filtros |
| `plan-dia` | `planeamento.html` | Janela das tarefas de um dia do calendário |
| `plan-painel` | `planeamento.html` | Planeamento › vista «Por área» (quadro de tarefas por setor ou responsável) |
| `tarefa-form` | `planeamento.html` | Janela «Nova tarefa» / «Editar tarefa» |
| `resumo` | `resumo.html` | Aba «Painel» (antes «Resumo»): números principais, cobertura por norma, indicadores, listas de tarefas e tarefas em atraso |
