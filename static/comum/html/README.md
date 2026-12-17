# Comum (utilizadores, setores, pessoas, importar, auditoria, aparência…) — HTML (corpo das páginas)

Aqui ficam os **modelos de página** deste módulo: ficheiros `.html` escritos à mão, com marcadores `{{nome}}` (texto protegido) e `{{{nome}}}` (HTML já pronto) onde entram os dados. O código que preenche cada modelo está em [`../js/`](../js/README.md) e o aspeto em [`../css/`](../css/README.md).

Como se usa: `modelo('comum/<nome do modelo>', { marcador: valor, … })` devolve o HTML pronto (função em `nucleo/js/modelos.js`). O servidor entrega todos os modelos num só pedido (`/modelos.json`) quando o site arranca, por isso **um ficheiro novo aqui é apanhado sozinho** (não é preciso mexer no `index.html`). Os comentários `<!-- … -->` não vão para o ecrã.

**Vários modelos num só ficheiro:** os modelos pequenos ficam juntos por assunto. Cada um começa numa linha `<!--# nome -->` e é chamado por esse `nome` (`modelo('comum/nome', …)`), por isso o ficheiro onde está não importa. O nome do modelo costuma ser o da função do `.js` que o usa (`v-set` = `vSet()`), e cada modelo traz no topo um comentário com a função e a lista de marcadores.

| Modelo (nome de uso) | Ficheiro | O que é |
|---|---|---|
| `v-apar` | `aparencia.html` | aparencia (função vApar) |
| `aud-detalhe-2` | `auditoria.html` | auditoria (função audDetalhe) |
| `aud-detalhe` | `auditoria.html` | auditoria (função audDetalhe) |
| `perm-campos-2` | `definicoes.html` | definicoes (função permCampos) |
| `perm-campos` | `definicoes.html` | definicoes (função permCampos) |
| `barra-ac` | `definicoes.html` | definicoes (função barraAc) |
| `pagina-ac` | `definicoes.html` | definicoes (função paginaAc) |
| `v-perf` | `definicoes.html` | definicoes (função vPerf) |
| `edit-perfil` | `definicoes.html` | definicoes (função editPerfil) |
| `v-ale-doc` | `definicoes.html` | definicoes (função vAleDoc) |
| `lembrete-html` | `definicoes.html` | definicoes (função lembreteHtml) |
| `servidor-card-3` | `definicoes.html` | definicoes (função servidorCard) |
| `servidor-card-2` | `definicoes.html` | definicoes (função servidorCard) |
| `servidor-card` | `definicoes.html` | definicoes (função servidorCard) |
| `atualizar-bloco` | `definicoes.html` | definicoes (função atualizarBloco) |
| `sv-pacote-2` | `definicoes.html` | definicoes (função svPacote) |
| `sv-pacote` | `definicoes.html` | definicoes (função svPacote) |
| `sv-reverter` | `definicoes.html` | definicoes (função svReverter) |
| `restaurar-copia` | `definicoes.html` | definicoes (função restaurarCopia) |
| `v-ger` | `diagnostico.html` | diagnostico (função vGer) |
| `v-dia` | `diagnostico.html` | diagnostico (função vDia) |
| `abrir-sobre` | `diagnostico.html` | diagnostico (função abrirSobre) |
| `aviso-novidades` | `diagnostico.html` | diagnostico (função avisoNovidades) |
| `v-man` | `diagnostico.html` | diagnostico (função vMan) |
| `ligar-manutencao` | `diagnostico.html` | diagnostico (função ligarManutencao) |
| `aviso-card` | `diagnostico.html` | diagnostico (função avisoCard) |
| `desenhar-faixa-manutencao` | `diagnostico.html` | diagnostico (função desenharFaixaManutencao) |
| `v-lis-2` | `extras.html` | extras (função vLis) |
| `v-lis` | `extras.html` | extras (função vLis) |
| `linha-lista` | `extras.html` | extras (função linhaLista) |
| `v-lix` | `extras.html` | extras (função vLix) |
| `v-ses` | `extras.html` | extras (função vSes) |
| `v-aud` | `extras.html` | extras (função vAud) |
| `buscar-aud` | `extras.html` | extras (função buscarAud) |
| `lixeira-ver` | `extras.html` | extras (função lixeiraVer) |
| `importar-p1` | `importar.html` | importar (função importarP1) |
| `importar-p2` | `importar.html` | importar (função importarP2) |
| `importar-rever` | `importar.html` | importar (função importarRever) |
| `importar-p4` | `importar.html` | importar (função importarP4) |
| `importar-ultima` | `importar.html` | importar (função impMostrarUltima) |
| `not-filtros` | `notificacoes.html` | notificacoes (função notFiltros) |
| `conteudo-notp-2` | `notificacoes.html` | notificacoes (função conteudoNotp) |
| `conteudo-notp` | `notificacoes.html` | notificacoes (função conteudoNotp) |
| `v-not` | `notificacoes.html` | notificacoes (função vNot) |
| `editar-lote-pessoas` | `pessoas.html` | pessoas (função editarLotePessoas) |
| `v-pes` | `pessoas.html` | pessoas (função vPes) |
| `edit-pessoa-2` | `pessoas.html` | pessoas (função editPessoa) |
| `edit-pessoa` | `pessoas.html` | pessoas (função editPessoa) |
| `rel-desenhar` | `relatorio.html` | relatorio (função relDesenhar) |
| `rel-html` | `relatorio.html` | relatorio (função relHtml) |
| `rel-word` | `relatorio.html` | relatorio (função relWord) |
| `v-set` | `setores.html` | setores (função vSet) |
| `edit-setor` | `setores.html` | setores (função editSetor) |
| `v-usr` | `utilizadores.html` | utilizadores (função vUsr) |
| `edit-user` | `utilizadores.html` | utilizadores (função editUser) |
