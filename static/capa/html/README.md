# Capa (ecrã inicial com os cartões dos módulos) — HTML (corpo das páginas)

Aqui ficam os **modelos de página** deste módulo: ficheiros `.html` escritos à mão, com marcadores `{{nome}}` (texto protegido) e `{{{nome}}}` (HTML já pronto) onde entram os dados. O código que preenche cada modelo está em [`../js/`](../js/README.md) e o aspeto em [`../css/`](../css/README.md).

Como se usa: `modelo('capa/<nome do modelo>', { marcador: valor, … })` devolve o HTML pronto (função em `nucleo/js/modelos.js`). O servidor entrega todos os modelos num só pedido (`/modelos.json`) quando o site arranca, por isso **um ficheiro novo aqui é apanhado sozinho** (não é preciso mexer no `index.html`). Os comentários `<!-- … -->` não vão para o ecrã.

**Vários modelos num só ficheiro:** os modelos pequenos ficam juntos por assunto. Cada um começa numa linha `<!--# nome -->` e é chamado por esse `nome` (`modelo('capa/nome', …)`), por isso o ficheiro onde está não importa. O nome do modelo costuma ser o da função do `.js` que o usa (`v-set` = `vSet()`), e cada modelo traz no topo um comentário com a função e a lista de marcadores.

| Modelo (nome de uso) | Ficheiro | O que é |
|---|---|---|
| `cartao-ativo` | `cartoes.html` | Cartão de um módulo a que a pessoa tem acesso: o cartão (abre o módulo) + a estrela de favorito |
| `cartao-futuro` | `cartoes.html` | Cartão de um módulo ainda por desenvolver («Em breve»): só aparência |
| `cartao-bloqueado` | `cartoes.html` | Cartão de um módulo a que a pessoa não tem acesso (esbatido) |
| `cartao-aba` | `cartoes.html` | Cartão de uma aba favorita (nos Favoritos): leva direto a essa aba |
| `sem-favoritos` | `cartoes.html` | Aviso que aparece nos Favoritos quando ainda não há nenhum |
| `inicio` | `inicio.html` | Ecrã inicial (Capa): saudação, grelha de módulos (ou de favoritos) e faixa de resumo |
| `resumo-geral` | `resumo-geral.html` | Página «Resumo geral» (botão «Ver Resumo» do Início): o que a faixa do Início mostra, em detalhe |
| `resumo-indicador` | `resumo-geral.html` | Cartão grande de um indicador, no topo do Resumo geral |
| `resumo-secao` | `resumo-geral.html` | Cartão de detalhe de um indicador |
| `resumo-a-carregar` | `resumo-geral.html` | Aviso enquanto os dados do Resumo geral são pedidos ao servidor |
| `resumo-tudo-ok` | `resumo-geral.html` | Aviso quando não há nenhum item para mostrar em nenhum indicador |
