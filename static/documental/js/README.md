# Gestão documental (JavaScript)

Resumo, documentos (e versões), matriz, planeamento de tarefas, normas, ações em massa e dados de exemplo.

Os ficheiros são carregados pelo `static/index.html` por esta ordem (a ordem importa: cada ficheiro usa funções dos anteriores):

| Ordem | Ficheiro | O que contém |
|---|---|---|
| 10 | `resumo.js` | ECRÃ «RESUMO» — visão geral: cartões por norma, revisões e tarefas em atraso. |
| 11 | `documentos.js` | ECRÃ «DOCUMENTOS» — lista com ordenação/filtros/pesquisa e formulário de documento. |
| 12 | `documentos-versoes.js` | GESTÃO DOCUMENTAL › VERSÕES e CONFIRMAÇÃO DE LEITURA (dentro da ficha do documento) - Histórico: cada gravação do documento guarda uma fotografia dos dados; escolhem-se duas e vê-se o que mudou. |
| 13 | `matriz.js` | ECRÃ «MATRIZ DE CONFORMIDADE» — que documento responde a cada requisito. |
| 14 | `planeamento.js` | ECRÃ «PLANEAMENTO» — vistas Lista, Calendário e Geral; formulário de tarefa e tarefas periódicas. |
| 38 | `normas.js` | ECRÃ «NORMAS E PRAZOS» — normas, requisitos e PDFs das normas. |
| 39 | `dados-exemplo.js` | DADOS DE EXEMPLO — documentos e tarefas iniciais carregados só na primeira utilização (base de dados vazia). |
| 45 | `painel.js` | PLANEAMENTO › POR ÁREA / POR RESPONSÁVEL — quadro de contagens das tarefas. Clicar num número abre a vista «Geral» já filtrada por esse setor (ou responsável) e estado. |
| 53 | `massa.js` | Ações em massa: selecionar várias tarefas (Planeamento › Lista/Geral) ou documentos e alterar um campo de uma vez. Não mexe na construção das tabelas: depois de cada desenho, junta uma caixa de seleção à primeira célula de cada linha. |

## Detalhe

### `dados-exemplo.js`

DADOS DE EXEMPLO — documentos e tarefas iniciais carregados só na primeira utilização (base de dados vazia).

- Funções: `seed2()`

### `documentos-versoes.js`

GESTÃO DOCUMENTAL › VERSÕES e CONFIRMAÇÃO DE LEITURA (dentro da ficha do documento) - Histórico: cada gravação do documento guarda uma fotografia dos dados; escolhem-se duas e vê-se o que mudou. - Leitura: se o documento «exige confirmação de leitura», cada pessoa confirma a versão em vigor; quem edita vê quem já leu.

- Constantes/variáveis: `DV`, `DV_ROT`, `dvReq`
- Funções: `docVerSecao()`, `docVerLigar()`, `dvDif()`, `dvPintar()`

### `documentos.js`

ECRÃ «DOCUMENTOS» — lista com ordenação/filtros/pesquisa e formulário de documento.

- Constantes/variáveis: `docSort`, `COLS_DOC`, `colsOcultas`, `colunasMenu`, `fV`
- Funções: `vDocs()`, `editDoc()`, `ligarDocumentos()`

### `massa.js`

Ações em massa: selecionar várias tarefas (Planeamento › Lista/Geral) ou documentos e alterar um campo de uma vez. Não mexe na construção das tabelas: depois de cada desenho, junta uma caixa de seleção à primeira célula de cada linha.

- Constantes/variáveis: `MASSA`, `botaoSelecionar`, `idsVisiveis`
- Funções: `camposMassa()`, `massaSair()`, `ligarMassa()`, `massaBarra()`, `massaEstado()`, `massaAplicar()`

### `matriz.js`

ECRÃ «MATRIZ DE CONFORMIDADE» — que documento responde a cada requisito.

- Constantes/variáveis: `onlyCov`, `mxQ`, `mxS`, `mxColl`, `mxOpts`, `mxOrdena`, `mxBusca`, `mxVista`, `mxNormas`, `mxAb`
- Funções: `mxTh()`, `vReq()`, `vPorDoc()`, `ligarMatriz()`

### `normas.js`

ECRÃ «NORMAS E PRAZOS» — normas, requisitos e PDFs das normas.

- Constantes/variáveis: `NORMAS_FILES`, `norDet`, `podeNormas`, `depoisNormas`
- Funções: `vNor()`, `vNorDet()`, `carregarAnexosNormas()`, `editNorma()`, `apagarNorma()`, `editReq()`, `apagarReq()`, `ligarNormas()`

### `painel.js`

PLANEAMENTO › POR ÁREA / POR RESPONSÁVEL — quadro de contagens das tarefas. Clicar num número abre a vista «Geral» já filtrada por esse setor (ou responsável) e estado.

- Constantes/variáveis: `ppAgr`, `PP_COLS`
- Funções: `linhasPainel()`, `vPainelPlan()`, `linhasPainelExcel()`, `ligarPainelPlan()`

### `planeamento.js`

ECRÃ «PLANEAMENTO» — vistas Lista, Calendário e Geral; formulário de tarefa e tarefas periódicas.

- Constantes/variáveis: `planVista`, `tarefasCal`, `semanaISO`, `repTxt`, `taskQ`, `TCOLS`, `docsDe`, `emAtraso`, `COLGRUPO`, `gF`, `origemT`, `GCOLS`
- Funções: `filtrosCal()`, `vCal()`, `semanaCal()`, `navMes()`, `diaCal()`, `tarefasLista()`, `ordenarLista()`, `cabLista()`, `filtrosLista()`, `listaPaineis()`, `tarefasGeral()`, `vGeral()`, `vPlan()`, `editTask()`, `ligarPlaneamento()`

### `resumo.js`

ECRÃ «RESUMO» — visão geral: cartões por norma, revisões e tarefas em atraso.

- Constantes/variáveis: `vazioUI`, `NOME_ACESSO`
- Funções: `barrasH()`, `indicadoresResumo()`, `listaTarefasResumo()`, `cartaoRevisoes()`, `cartaoLeituras()`, `leiturasResumo()`, `vResumo()`, `semAcesso()`, `ligarResumo()`
