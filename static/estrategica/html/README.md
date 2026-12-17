# Gestão Estratégica — HTML (corpo das páginas)

Aqui ficam os **modelos de página** deste módulo: ficheiros `.html` escritos à mão, com marcadores `{{nome}}` (texto protegido) e `{{{nome}}}` (HTML já pronto) onde entram os dados. O código que preenche cada modelo está em [`../js/`](../js/README.md) e o aspeto em [`../css/`](../css/README.md).

Como se usa: `modelo('estrategica/<nome do modelo>', { marcador: valor, … })` devolve o HTML pronto (função em `nucleo/js/modelos.js`). O servidor entrega todos os modelos num só pedido (`/modelos.json`) quando o site arranca, por isso **um ficheiro novo aqui é apanhado sozinho** (não é preciso mexer no `index.html`). Os comentários `<!-- … -->` não vão para o ecrã.

**Vários modelos num só ficheiro:** os modelos pequenos ficam juntos por assunto. Cada um começa numa linha `<!--# nome -->` e é chamado por esse `nome` (`modelo('estrategica/nome', …)`), por isso o ficheiro onde está não importa. O nome do modelo costuma ser o da função do `.js` que o usa (`v-set` = `vSet()`), e cada modelo traz no topo um comentário com a função e a lista de marcadores.

| Modelo (nome de uso) | Ficheiro | O que é |
|---|---|---|
| `pagina` | `estrategica.html` | Moldura de cada aba (cabeçalho + corpo) |
| `painel` | `estrategica.html` | Painel: indicadores, processos, objetivos, eficácia e NC por ano |
| `revisao` | `estrategica.html` | Revisão pela gestão (pontos 1 a 8) |
| `admin` | `estrategica.html` | Administração: separadores e corpo |
| `avisos` | `estrategica.html` | Administração › Avisos |
| `resumo-dia` | `estrategica.html` | Janela «Resumo de hoje» |
| `ligar` | `estrategica.html` | Administração › Responsáveis e Pessoas |
