# Equipamentos e RMM — HTML (corpo das páginas)

Aqui ficam os **modelos de página** deste módulo: ficheiros `.html` escritos à mão, com marcadores `{{nome}}` (texto protegido) e `{{{nome}}}` (HTML já pronto) onde entram os dados. O código que preenche cada modelo está em [`../js/`](../js/README.md) e o aspeto em [`../css/`](../css/README.md).

Como se usa: `modelo('rmm/<nome do modelo>', { marcador: valor, … })` devolve o HTML pronto (função em `nucleo/js/modelos.js`). O servidor entrega todos os modelos num só pedido (`/modelos.json`) quando o site arranca, por isso **um ficheiro novo aqui é apanhado sozinho** (não é preciso mexer no `index.html`). Os comentários `<!-- … -->` não vão para o ecrã.

**Vários modelos num só ficheiro:** os modelos pequenos ficam juntos por assunto. Cada um começa numa linha `<!--# nome -->` e é chamado por esse `nome` (`modelo('rmm/nome', …)`), por isso o ficheiro onde está não importa. O nome do modelo costuma ser o da função do `.js` que o usa (`v-set` = `vSet()`), e cada modelo traz no topo um comentário com a função e a lista de marcadores.

| Modelo (nome de uso) | Ficheiro | O que é |
|---|---|---|
| `pessoas` | `admin.html` | Administração › Pessoas |
| `resumo-dia` | `admin.html` | Janela «Resumo do dia» |
| `alertas` | `admin.html` | Administração › Prazos e avisos |
| `admin` | `admin.html` | Administração do RMM: cabeçalho, abas e conteúdo |
| `motivo` | `calibracoes.html` | Janela de motivo (anular / eliminar uma verificação) |
| `verificacao-simples` | `calibracoes.html` | Janela da verificação (versão simples) |
| `verificacao` | `calibracoes.html` | Janela da verificação (ficha completa com leituras) |
| `leituras` | `calibracoes.html` | Tabela de leituras de uma verificação |
| `nova-verificacao` | `calibracoes.html` | Janela «Nova verificação» (escolher o RMM) |
| `verificacoes` | `calibracoes.html` | RMM › Verificações: filtros e tabela |
| `tipo-form` | `criterios.html` | Janela «Novo / Editar tipo de RMM» |
| `criterio-form` | `criterios.html` | Janela «Novo critério / nova versão» |
| `criterios` | `criterios.html` | Cadastros › Critérios de aceitação |
| `gf-form` | `criterios.html` | Janela «Nova / Editar família ou grupo» do RMM |
| `gf-lista` | `criterios.html` | Cadastros › Famílias e grupos do RMM |
| `cadastros` | `criterios.html` | Cadastros do RMM: cabeçalho, abas e conteúdo |
| `lote` | `equipamentos.html` | Janela «Editar vários RMM(s)» |
| `duplicar` | `equipamentos.html` | Janela «Duplicar RMM» |
| `novo` | `equipamentos.html` | Janela «Novo RMM» |
| `lista` | `equipamentos.html` | RMM › RMMs: filtros e tabela |
| `ficha` | `equipamentos.html` | Janela da ficha de um RMM (moldura com 4 separadores) |
| `ficha-movimentos` | `equipamentos.html` | Ficha do RMM › separador Movimentos |
| `ficha-ficheiros` | `equipamentos.html` | Ficha do RMM › separador Ficheiros |
| `ficha-verificacoes` | `equipamentos.html` | Ficha do RMM › separador Verificações |
| `ficha-dados` | `equipamentos.html` | Ficha do RMM › separador Dados |
| `ficha-resumo` | `equipamentos.html` | Ficha do RMM › resumo no topo |
| `importar-passo3` | `excel.html` | Importar de Excel › passo 3 (conferir) |
| `importar-passo2` | `excel.html` | Importar de Excel › passo 2 (colunas) |
| `importar-passo1` | `excel.html` | Importar de Excel › passo 1 (ficheiro) |
| `painel` | `painel.html` | Painel do RMM |
