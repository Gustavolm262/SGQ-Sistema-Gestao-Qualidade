# Máquinas — HTML (corpo das páginas)

Aqui ficam os **modelos de página** deste módulo: ficheiros `.html` escritos à mão, com marcadores `{{nome}}` (texto protegido) e `{{{nome}}}` (HTML já pronto) onde entram os dados. O código que preenche cada modelo está em [`../js/`](../js/README.md) e o aspeto em [`../css/`](../css/README.md).

Como se usa: `modelo('maquinas/<nome do modelo>', { marcador: valor, … })` devolve o HTML pronto (função em `nucleo/js/modelos.js`). O servidor entrega todos os modelos num só pedido (`/modelos.json`) quando o site arranca, por isso **um ficheiro novo aqui é apanhado sozinho** (não é preciso mexer no `index.html`). Os comentários `<!-- … -->` não vão para o ecrã.

**Vários modelos num só ficheiro:** os modelos pequenos ficam juntos por assunto. Cada um começa numa linha `<!--# nome -->` e é chamado por esse `nome` (`modelo('maquinas/nome', …)`), por isso o ficheiro onde está não importa. O nome do modelo costuma ser o da função do `.js` que o usa (`v-set` = `vSet()`), e cada modelo traz no topo um comentário com a função e a lista de marcadores.

| Modelo (nome de uso) | Ficheiro | O que é |
|---|---|---|
| `materiais-lote` | `cadastros.html` | Janela «Editar vários materiais» (lote) |
| `unidade-form` | `cadastros.html` | Janela «Nova / Editar unidade de medida» |
| `unidades` | `cadastros.html` | Cadastros › Unidades de medida |
| `habituais` | `cadastros.html` | Materiais habituais (numa verificação ou equipamento) |
| `consumos` | `cadastros.html` | Cadastros › Consumos de materiais |
| `movimentos` | `cadastros.html` | Cadastros › Movimentos de stock |
| `stock-form` | `cadastros.html` | Janela «Registar entrada» / «Ajustar stock» de um material |
| `material-form` | `cadastros.html` | Janela «Novo / Editar material» |
| `materiais` | `cadastros.html` | Cadastros › Materiais: barra, filtros e tabela |
| `familia-form` | `cadastros.html` | Janela «Nova / Editar família ou grupo» |
| `familias-grupos` | `cadastros.html` | Cadastros › Famílias e grupos |
| `ler-codigo` | `designer.html` | Janela «Ler código» |
| `preview` | `designer.html` | Pré-visualização / impressão de um relatório ou etiqueta |
| `imprimir-selecionados` | `designer.html` | Janela «Imprimir selecionados» (escolha do relatório) |
| `imagem` | `designer.html` | Janela «Imagem» do designer |
| `editor` | `designer.html` | Moldura do editor visual de relatórios e etiquetas |
| `nova-etiqueta` | `designer.html` | Janela «Nova etiqueta: escolha um modelo» |
| `hoje` | `equipamentos.html` | Máquinas › Hoje: pesquisa, filtros, totais, verificações a vencer e intervenções |
| `lista` | `equipamentos.html` | Máquinas › Equipamentos (lista): barra, filtros e tabela |
| `registo` | `equipamentos.html` | Máquinas › Registo de tempos: período, o que foi feito e tempo por equipamento |
| `matriz-topo` | `equipamentos.html` | Máquinas › Matriz: pesquisa, botão lista/grelha e total |
| `matriz-grelha` | `equipamentos.html` | Máquinas › Matriz (grelha): verificações nas linhas, equipamentos nas colunas |
| `avisos` | `equipamentos.html` | Máquinas › Avisos automáticos (definições) |
| `tipos` | `equipamentos.html` | Máquinas › Tipos de verificação: barra, filtros e tabela |
| `relatorio-equip` | `janelas.html` | Janela do relatório de um equipamento (ano e conteúdo) |
| `intervencao-extra` | `janelas.html` | Janela «Intervenção extra» |
| `intervencao-editar` | `janelas.html` | Janela «Editar intervenção» |
| `intervencao-detalhe` | `janelas.html` | Janela «Detalhes da intervenção» |
| `folha-manutencao` | `janelas.html` | Janela «Folha de manutenção» (concluir uma intervenção) |
| `verificacao-registar` | `janelas.html` | Janela de registo de verificações de um equipamento |
| `equipamento-ficha` | `janelas.html` | Janela da ficha de um equipamento (Máquinas) |
| `equipamento-form` | `janelas.html` | Janela «Novo / Editar / Duplicar equipamento» (Máquinas) |
| `material-novo` | `janelas.html` | Formulário «Novo material» dentro da janela de intervenção |
| `painel` | `painel.html` | Painel de Máquinas (função eqPainelV) |
