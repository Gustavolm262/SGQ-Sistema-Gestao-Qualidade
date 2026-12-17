# Ambiente (ISO 14001) — HTML (corpo das páginas)

Aqui ficam os **modelos de página** deste módulo: ficheiros `.html` escritos à mão, com marcadores `{{nome}}` (texto protegido) e `{{{nome}}}` (HTML já pronto) onde entram os dados. O código que preenche cada modelo está em [`../js/`](../js/README.md) e o aspeto em [`../css/`](../css/README.md).

Como se usa: `modelo('ambiente/<nome do modelo>', { marcador: valor, … })` devolve o HTML pronto (função em `nucleo/js/modelos.js`). O servidor entrega todos os modelos num só pedido (`/modelos.json`) quando o site arranca, por isso **um ficheiro novo aqui é apanhado sozinho** (não é preciso mexer no `index.html`). Os comentários `<!-- … -->` não vão para o ecrã.

**Vários modelos num só ficheiro:** os modelos pequenos ficam juntos por assunto. Cada um começa numa linha `<!--# nome -->` e é chamado por esse `nome` (`modelo('ambiente/nome', …)`), por isso o ficheiro onde está não importa. O nome do modelo costuma ser o da função do `.js` que o usa (`v-set` = `vSet()`), e cada modelo traz no topo um comentário com a função e a lista de marcadores.

| Modelo (nome de uso) | Ficheiro | O que é |
|---|---|---|
| `painel` | `painel.html` | Painel de Ambiente (ISO 14001): modelo de arranque (módulo ainda por desenvolver) |
