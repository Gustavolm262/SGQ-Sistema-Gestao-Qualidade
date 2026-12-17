# Não conformidades e ações — HTML (corpo das páginas)

Aqui ficam os **modelos de página** deste módulo: ficheiros `.html` escritos à mão, com marcadores `{{nome}}` (texto protegido) e `{{{nome}}}` (HTML já pronto) onde entram os dados. O código que preenche cada modelo está em [`../js/`](../js/README.md) e o aspeto em [`../css/`](../css/README.md).

Como se usa: `modelo('nc/<nome do modelo>', { marcador: valor, … })` devolve o HTML pronto (função em `nucleo/js/modelos.js`). O servidor entrega todos os modelos num só pedido (`/modelos.json`) quando o site arranca, por isso **um ficheiro novo aqui é apanhado sozinho** (não é preciso mexer no `index.html`). Os comentários `<!-- … -->` não vão para o ecrã.

**Vários modelos num só ficheiro:** os modelos pequenos ficam juntos por assunto. Cada um começa numa linha `<!--# nome -->` e é chamado por esse `nome` (`modelo('nc/nome', …)`), por isso o ficheiro onde está não importa. O nome do modelo costuma ser o da função do `.js` que o usa (`v-set` = `vSet()`), e cada modelo traz no topo um comentário com a função e a lista de marcadores.

| Modelo (nome de uso) | Ficheiro | O que é |
|---|---|---|
| `acoes` | `acoes.html` | Ações (aba «Ações»): cabeçalho, barra de filtros e a tabela de todas as ações |
| `cabecalho` | `cabecalho.html` | Cabeçalho de cada ecrã das Não conformidades: título, frase de ajuda e botões à direita |
| `cfg` | `configuracao.html` | Configuração das Não conformidades (moldura das 4 abas: Tipos, Listas, Campos, Importar) |
| `cfg-tipos` | `configuracao.html` | Configuração › Tipos de registo |
| `cfg-listas` | `configuracao.html` | Configuração › Listas de opções |
| `cfg-campos` | `configuracao.html` | Configuração › Campos das fichas |
| `cfg-campo-novo` | `configuracao.html` | Formulário «Novo campo» (Configuração › Campos) |
| `cfg-importar` | `configuracao.html` | Configuração › Importar registos (Excel, cópia do programa anterior ou .json) |
| `cfg-importar-previa` | `configuracao.html` | Pré-visualização da importação |
| `custos` | `custos.html` | Aba Custos das Não conformidades |
| `ficha-historico` | `ficha.html` | Fase «Histórico» da ficha |
| `ficha-linha` | `ficha.html` | Uma causa ou uma ação na ficha |
| `ficha-impressao` | `ficha.html` | Corpo da página de impressão / PDF de um registo (a moldura com logótipo, título e rodapé vem de nucleo/impressao) |
| `painel` | `painel.html` | Painel das Não conformidades |
| `painel-atencao` | `painel.html` | Tabela «Precisam de atenção» do Painel |
| `registos` | `registos.html` | Registos (aba «Registos»): cabeçalho, categorias, barra de filtros e a tabela |
