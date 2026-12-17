# Comum (JavaScript)

Pessoas, setores, utilizadores e sessões, aparência, definições (Configurações: perfis, alertas, cópias, atualização, diagnóstico e verificação da instalação), auditoria, importação de Excel (com pré-visualização e «Desfazer esta importação»), relatório da revisão pela gestão e notificações.

Os ficheiros são carregados pelo `static/index.html` por esta ordem (a ordem importa: cada ficheiro usa funções dos anteriores):

| Ordem | Ficheiro | O que contém |
|---|---|---|
| 15 | `notificacoes.js` | ECRÃ «NOTIFICAÇÕES» — avisos de tarefas, banner de novas e marcação como vistas. |
| 41 | `pessoas.js` | CONFIGURAÇÕES › PESSOAS — cadastro de pessoas e escolha de responsáveis nos formulários. |
| 42 | `setores.js` | CONFIGURAÇÕES › SETORES — cadastro único dos setores (antes havia também «Áreas»). Cada setor tem nome, cor e estado, e diz em que secções aparece. |
| 43 | `aparencia.js` | APARÊNCIA — nome do sistema, subtítulo, logótipo, cor principal, cores por norma e limites do semáforo. O servidor guarda tudo (Configurações › Aparência) e este ficheiro aplica ao site. |
| 46 | `utilizadores.js` | CONFIGURAÇÕES › UTILIZADORES — contas de acesso e permissões (só administradores). |
| 47 | `definicoes.js` | CONFIGURAÇÕES › PERFIS, ALERTAS e CÓPIAS - Perfis: predefinições de permissões que se aplicam a um utilizador com um clique. - Alertas: quando e a quem o sistema avisa (lembretes de prazo, atrasos, limpeza). |
| 47 | `definicoes-copias.js` | CONFIGURAÇÕES › CÓPIAS e ATUALIZAÇÃO (carrega logo a seguir a `definicoes.js`). |
| 48 | `auditoria.js` | CONFIGURAÇÕES › AUDITORIA — registo de tudo o que foi criado, alterado ou apagado. |
| 49 | `diagnostico.js` | CONFIGURAÇÕES › DIAGNÓSTICO (só administradores): o que mudou em cada versão e o registo do servidor, legível no ecrã. Também mostra, depois de uma atualização, um aviso «O que mudou» uma vez por versão (e se foi revertida automaticamente). |
| 51 | `extras.js` | EXTRAS — cor dos setores, tema e tamanho da letra, listas editáveis, lixeira, e-mail e auditoria com filtros e páginas. |
| 52 | `importar.js` | Importação a partir de Excel: escolher o ficheiro → associar as colunas → rever e resolver valores novos → importar. Serve para Tarefas, Documentos, Pessoas e Setores (o servidor define os campos de cada uma). |
| 54 | `relatorio.js` | Relatório da revisão pela gestão (ISO 9001, 9.3): o servidor calcula os números do período; aqui desenha-se o relatório, com campos de texto editáveis para a reunião, e permite imprimir / guardar em PDF ou descarregar em Word. |

## Detalhe

### `aparencia.js`

APARÊNCIA — nome do sistema, subtítulo, logótipo, cor principal, cores por norma e limites do semáforo. O servidor guarda tudo (Configurações › Aparência) e este ficheiro aplica ao site.

- Constantes/variáveis: `APAR`, `COR_PADRAO`, `PALETA_NORMAS`, `misturar`, `sobreCor`, `corNorma`, `tagNorma`, `semaforo`
- Funções: `carregarAparencia()`, `mostrarVersao()`, `aplicarAparencia()`, `vApar()`, `ligarAparencia()`

### `auditoria.js`

CONFIGURAÇÕES › AUDITORIA — registo de tudo o que foi criado, alterado ou apagado.

- Constantes/variáveis: `AUD`, `AC`, `acaoAud`, `EN`, `LB`, `rotAud`, `valAud`
- Funções: `tabelaAud()`, `lerDetAud()`, `detAud()`, `audDetalhe()`

### `definicoes.js`

CONFIGURAÇÕES › PERFIS, ALERTAS e CÓPIAS - Perfis: predefinições de permissões que se aplicam a um utilizador com um clique. - Alertas: quando e a quem o sistema avisa (lembretes de prazo, atrasos, limpeza). - Cópias: cópia de segurança agendada, cópia manual, descarregar, restaurar.

- Constantes/variáveis: `NIVEL_TXT`, `MODS`, `CFG_SEC`, `CFG_SO_VER`, `EXTRAS_PERM`, `RANK_N`, `secaoLigada`, `resumoPerm`, `acSec`, `acQ`, `barraAc`, `paginaAc`, `PF`, `ALE`, `lembreteHtml`, `CP`, `tamanho`, `svFech`
- Funções: `permCampos()`, `lerPerm()`, `pintarPerm()`, `listaAc()`, `vAcessos()`, `ligarAcessos()`, `vPerf()`, `editPerfil()`, `vAle()`, `vAleEq()`, `vAleDoc()`, `lerAlertas()`, `ligarAlertas()`, `cpCarregar()`, `vCop()`, `vAtu()`, `servidorCard()`, `atualizarBloco()`, `svJanela()`, `svReiniciarPara()`, `svPacote()`, `svReverter()`, `svAguardarAtualizacao()`, `reiniciarServidor()`, `lerBackupForm()`, `ligarAtualizacao()`, `ligarCopias()`, `restaurarCopia()`, `ligarDefinicoes()`

### `diagnostico.js`

CONFIGURAÇÕES › DIAGNÓSTICO (só administradores): o que mudou em cada versão e o registo do servidor, legível no ecrã. Também mostra, depois de uma atualização, um aviso «O que mudou» uma vez por versão (e se foi revertida automaticamente).

- Constantes/variáveis: `DIA`, `SAU`, `GER`, `diaRolo`, `diaF`, `MAN`, `fmtResto`, `manTick`
- Funções: `vGer()`, `ligarGeral()`, `diaRepor()`, `vDia()`, `ligarDiagnostico()`, `abrirSobre()`, `avisoNovidades()`, `svJanelaAviso()`, `vMan()`, `ligarManutencao()`, `avisoCard()`, `ligarAvisoManutencao()`, `avisoManutencao()`, `desenharFaixaManutencao()`

### `extras.js`

EXTRAS — cor dos setores, tema e tamanho da letra, listas editáveis, lixeira, e-mail e auditoria com filtros e páginas.

- Constantes/variáveis: `corArea`, `tagArea`, `TEMAS`, `tema`, `proximo`, `LISTAS_ROT`, `LISTAS_DEST`, `LISTAS_ATUAIS`, `LIS`, `linhaLista`, `LIX`, `LX_SEC`, `LX_ENT`, `LX_MSG`, `AUD_SECOES`, `AU`, `audSec`, `nomeSecaoAud`
- Funções: `aplicarTema()`, `aplicarListas()`, `vLis()`, `ligarListas()`, `vLix()`, `ligarReciclagem()`, `semanaAtual()`, `dispositivo()`, `vSes()`, `ligarSessoes()`, `vAud()`, `buscarAud()`, `ligarAuditoria()`, `ligarExtras()`, `lixeiraVer()`, `loteSync()`

### `importar.js`

Importação a partir de Excel: escolher o ficheiro → associar as colunas → rever e resolver valores novos → importar. Serve para Tarefas, Documentos, Pessoas e Setores (o servidor define os campos de cada uma).

- Constantes/variáveis: `IMP_NOMES`, `IMP_GRUPOS`, `IMP`, `botaoImportar`, `impCab`, `impDados`, `impPedido`
- Funções: `importarPode()`, `importarAbrir()`, `importarDesenhar()`, `importarP1()`, `impDesfazer()`, `impMostrarUltima()`, `importarL1()`, `importarFolha()`, `importarP2()`, `importarL2()`, `importarValidar()`, `importarP3()`, `importarL3()`, `impOpcoesGrupo()`, `importarRever()`, `importarP4()`, `importarBaixarRejeitadas()`, `importarL4()`

### `notificacoes.js`

ECRÃ «NOTIFICAÇÕES» — avisos de tarefas, banner de novas e marcação como vistas.

- Constantes/variáveis: `NN`, `NOT_TIPOS`, `notTipo`, `notCat`, `notAtivo`, `NOTP_MAX`
- Funções: `notFiltra()`, `notFiltros()`, `carregarNot()`, `abrirNot()`, `pintarNb()`, `conteudoNotp()`, `alternarNotp()`, `ligarNotp()`, `vNot()`, `ligarNotificacoes()`

### `pessoas.js`

CONFIGURAÇÕES › PESSOAS — cadastro de pessoas e escolha de responsáveis nos formulários.

- Constantes/variáveis: `chaves`, `PSEL`, `barraPSel`, `falta`
- Funções: `pessoasSecao()`, `selResp()`, `lerResp()`, `atualizarPSel()`, `ligarBarraPSel()`, `editarLotePessoas()`, `pColDefs()`, `vPes()`, `proximoCodigoPessoa()`, `ultimoAcessoDe()`, `editPessoa()`, `ligarConfiguracoes()`

### `relatorio.js`

Relatório da revisão pela gestão (ISO 9001, 9.3): o servidor calcula os números do período; aqui desenha-se o relatório, com campos de texto editáveis para a reunião, e permite imprimir / guardar em PDF ou descarregar em Word. Só administradores.

- Constantes/variáveis: `REL`, `relBotao`, `relN`, `relPct`, `relTab`, `relCaixa`
- Funções: `ligarRelatorio()`, `relAbrir()`, `relDesenhar()`, `relCarregar()`, `relHtml()`, `relImprimir()`, `relWord()`

### `setores.js`

CONFIGURAÇÕES › SETORES — cadastro único dos setores (antes havia também «Áreas»). Cada setor tem nome, cor e estado, e diz em que secções aparece. Usa-se nas pessoas, nas tarefas do Planeamento, nos equipamentos e em «Quem executa» das intervenções.

- Constantes/variáveis: `areasParaEscolha`
- Funções: `vSet()`, `editSetor()`

### `utilizadores.js`

CONFIGURAÇÕES › UTILIZADORES — contas de acesso e permissões (só administradores).

- Constantes/variáveis: `UL`
- Funções: `vUsr()`, `editUser()`
