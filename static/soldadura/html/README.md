# Soldadura — HTML (corpo das páginas)

Aqui ficam os **modelos de página** deste módulo: ficheiros `.html` escritos à mão, com marcadores `{{nome}}` (texto protegido) e `{{{nome}}}` (HTML já pronto) onde entram os dados. O código que preenche cada modelo está em [`../js/`](../js/README.md) e o aspeto em [`../css/`](../css/README.md).

Como se usa: `modelo('soldadura/<nome do modelo>', { marcador: valor, … })` devolve o HTML pronto (função em `nucleo/js/modelos.js`). O servidor entrega todos os modelos num só pedido (`/modelos.json`) quando o site arranca, por isso **um ficheiro novo aqui é apanhado sozinho** (não é preciso mexer no `index.html`). Os comentários `<!-- … -->` não vão para o ecrã.

**Vários modelos num só ficheiro:** cada um começa numa linha `<!--# nome -->` e é chamado por esse `nome`.

| Modelo | O que é |
|---|---|
| `pagina` | moldura de cada aba (cabeçalho + corpo) |
| `prazos` | aba Prazos: cartões, filtros e tabela |
| `soldadores` | aba Por soldador: lista e detalhe |
| `eps` | aba EPS e habilitados |
| `certificados` | aba Certificados (criar, editar, nova versão, apagar, PDF) |
| `corrigir` | aba Dados a corrigir |
| `ficha` | janela de um certificado |
| `historico` | versões de um certificado |
| `apagar` | confirmação de apagar |
| `alertas`, `resumo-dia` | Administração › Alertas |
| `ligar` | Administração › Soldadores e pessoas (ligar os certificados antigos às pessoas) |
| `admin` | Administração (sub-abas) |
