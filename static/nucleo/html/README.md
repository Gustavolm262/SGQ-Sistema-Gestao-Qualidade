# Núcleo (base do site: arranque, navegação, menu lateral, ajuda) — HTML (corpo das páginas)

Aqui ficam os **modelos de página** deste módulo: ficheiros `.html` escritos à mão, com marcadores `{{nome}}` (texto protegido) e `{{{nome}}}` (HTML já pronto) onde entram os dados. O código que preenche cada modelo está em [`../js/`](../js/README.md) e o aspeto em [`../css/`](../css/README.md).

Como se usa: `modelo('nucleo/<nome do modelo>', { marcador: valor, … })` devolve o HTML pronto (função em `nucleo/js/modelos.js`). O servidor entrega todos os modelos num só pedido (`/modelos.json`) quando o site arranca, por isso **um ficheiro novo aqui é apanhado sozinho** (não é preciso mexer no `index.html`). Os comentários `<!-- … -->` não vão para o ecrã.

**Vários modelos num só ficheiro:** os modelos pequenos ficam juntos por assunto. Cada um começa numa linha `<!--# nome -->` e é chamado por esse `nome` (`modelo('nucleo/nome', …)`), por isso o ficheiro onde está não importa. O nome do modelo costuma ser o da função do `.js` que o usa (`v-set` = `vSet()`), e cada modelo traz no topo um comentário com a função e a lista de marcadores.

| Modelo (nome de uso) | Ficheiro | O que é |
|---|---|---|
| `abrir-ajuda` | `ajuda.html` | ajuda (função abrirAjuda) |
| `_guia-mostrar` | `ajuda.html` | ajuda (função _guiaMostrar) |
| `desenhar-anexo` | `anexos.html` | anexos (função desenharAnexo) |
| `ecra-login` | `autenticacao.html` | autenticacao (função ecraLogin) |
| `ecra-setup` | `autenticacao.html` | autenticacao (função ecraSetup) |
| `edit-senha` | `autenticacao.html` | autenticacao (função editSenha) |
| `bloco` | `colunas.html` | colunas (função bloco) |
| `relatorio-conformidade` | `exportar.html` | Corpo do relatório de conformidade (a moldura com logótipo, título e rodapé vem de nucleo/impressao) |
| `impressao` | `impressao.html` | Moldura comum de todas as páginas de impressão / PDF (função paginaImpressao em impressao.js): cabeçalho com logótipo e nome do sistema, título do documento, |
| `desenhar-lateral-2` | `lateral.html` | lateral (função desenharLateral) |
| `desenhar-lateral` | `lateral.html` | lateral (função desenharLateral) |
| `v-cfg` | `navegacao.html` | navegacao (função vCfg) |
| `v-adm` | `navegacao.html` | navegacao (função vAdm) |
| `render` | `navegacao.html` | navegacao (função render) |
| `desenhar-utilizador` | `navegacao.html` | navegacao (função desenharUtilizador) |
| `pg-barra` | `paginacao.html` | paginacao (função pgBarra) |
| `confirmar` | `utilitarios.html` | Janela de confirmação (confirmar) |
