# Núcleo (comum a toda a aplicação) (JavaScript)

Textos centrais (`textos.js`: nomes dos módulos, abas e o termo «RMM»), configuração, ligação ao servidor, navegação por abas, menu lateral, autenticação, exportação para Excel e **impressão padronizada** (`impressao.js`: cabeçalho com logótipo, rodapé e numeração de páginas iguais em todos os módulos), colunas personalizáveis, avisos de alterações por guardar (`melhorias.js`), ajuda e arranque. O ecrã inicial está em `capa/`.

Os ficheiros são carregados pelo `static/index.html` por esta ordem (a ordem importa: cada ficheiro usa funções dos anteriores):

| Ordem | Ficheiro | O que contém |
|---|---|---|
| 1 | `textos.js` | TEXTOS CENTRAIS — os nomes que o programa mostra em vários sítios ficam aqui, num só lugar. |
| 2 | `config.js` | CONFIGURAÇÃO — listas e textos que se alteram com frequência. Para acrescentar um tipo de documento, um estado ou uma periodicidade, é só mexer AQUI. |
| 3 | `utilitarios.js` | UTILITÁRIOS — pequenas funções usadas em todo o lado (datas, texto seguro, janelas, campos de formulário). |
| 4 | `modelos.js` | MODELOS HTML — o «corpo» das páginas vive em ficheiros .html (static/<módulo>/html/<nome>.html). O servidor entrega-os todos num só pedido (/modelos.json); aqui preenchem-se com os dados. |
| 5 | `impressao.js` | NÚCLEO › IMPRESSÃO — moldura comum das páginas de impressão / PDF (relatórios, registos, fichas). Todas têm o mesmo cabeçalho (logótipo + nome do sistema + título), o mesmo rodapé (data, utilizador, versão, página) e o mesmo tipo de letra. |
| 6 | `paginacao.js` | PAGINAÇÃO — listas extensas em páginas de 10, 25 ou 50 itens (escolha guardada por utilizador). pgFatia(chave, lista, assinatura) devolve a página atual; pgBarra(chave, total) desenha os controlos. |
| 7 | `colunas.js` | COLUNAS À ESCOLHA — botão «⚙ Colunas» das listas (Pessoas, Equipamentos, Setores, Documentos…). |
| 8 | `dados.js` | DADOS — estado da aplicação, ligação ao servidor (api, guardar, carregar) e normas/requisitos. |
| 8a | `erros.js` | Mensagens de erro com «Como resolver» (`mensagemComSolucao`, `erroDeRede`); carrega antes de dados.js. |
| 9 | `navegacao.js` | NAVEGAÇÃO — abas, desenho do ecrã atual (render) e ligação dos eventos (bind). |
| 26 | `lateral.js` | MENU LATERAL E ÍCONES — barra à esquerda (Início, Favoritos, Configurações e a ligação ao MIRA), botão ☰ do cabeçalho (fecha/abre; em ecrãs pequenos o menu aparece por cima) e os ícones dos módulos. |
| 40 | `autenticacao.js` | AUTENTICAÇÃO — ecrã de entrada, criação do primeiro administrador e alteração de palavra-passe. |
| 44 | `exportar.js` | EXPORTAR — ficheiros Excel (.xlsx) e relatório para PDF (imprimir), feitos no próprio navegador. Não precisa de instalar nada: o .xlsx é montado aqui (um .xlsx é um .zip com ficheiros XML). |
| 50 | `anexos.js` | ANEXOS — pré-visualização de PDF e imagens dentro do sistema (sem sair da página). Qualquer ligação <a data-prev data-nome="ficheiro.pdf" href="..."> abre aqui; outros tipos descarregam como sempre. |
| 55 | `ajuda.js` | AJUDA — botão «?» do cabeçalho (ajuda do ecrã em que se está + índice de tudo) e GUIA de primeiro acesso. - Cada tópico: resumo, o que se pode fazer, «como fazer» passo a passo e dicas. |
| 55 | `ajuda-topicos.js` | AJUDA › textos dos tópicos (carrega antes de `ajuda.js`). |
| 55 | `ajuda-guia.js` | AJUDA › guia de primeiro acesso (carrega depois de `ajuda.js`). |
| 56 | `melhorias.js` | MELHORIAS DE USO (valem para o programa todo, sem mexer em cada ecrã): · a página fica onde estava quando um ecrã é redesenhado (filtrar, mudar de página, guardar…) · ao abrir uma janela, o cursor vai para o primeiro campo; Enter num campo … |
| 57 | `arranque.js` | ARRANQUE — ponto de entrada: verifica a sessão, carrega os dados e atualiza as notificações (carrega sempre em último lugar). |

## Detalhe

### `ajuda.js`

AJUDA — botão «?» do cabeçalho (ajuda do ecrã em que se está + índice de tudo) e GUIA de primeiro acesso. - Cada tópico: resumo, o que se pode fazer, «como fazer» passo a passo e dicas. Para acrescentar ou corrigir um texto, é só mexer em AJUDA_TOPICOS (mais abaixo). O tópico mostrado ao abrir depende do ecrã (topicoAtual). - O guia (GUIA_PASSOS) percorre o programa com destaque nos elementos. Abre sozinho na primeira entrada de cada pessoa (fica guardado no servidor, em U.pref.guiaVisto) e pode ser repetido pelo «?» › «Guia do programa».

- Constantes/variáveis: `AJUDA_GRUPOS`, `_admin`, `_cfgAlgum`, `AJUDA_TOPICOS`, `AJ`, `AJ_HIST`, `_ajVisivel`, `_ajTopico`, `_tabVis`, `GUIA_PASSOS`, `GUIA`, `_esperar`, `_guiaAvaliadoPara`
- Funções: `topicoAtual()`, `_ajHistorico()`, `_ajConteudo()`, `_ajIndice()`, `_ajFoco()`, `_ajPintar()`, `abrirAjuda()`, `_guiaIr()`, `_guiaAlvo()`, `_guiaPosicionar()`, `_guiaMostrar()`, `_guiaTeclas()`, `_guiaPasso()`, `fecharGuia()`, `iniciarGuia()`, `guiaAutomatico()`

### `anexos.js`

ANEXOS — pré-visualização de PDF e imagens dentro do sistema (sem sair da página). Qualquer ligação <a data-prev data-nome="ficheiro.pdf" href="..."> abre aqui; outros tipos descarregam como sempre.

- Constantes/variáveis: `IMG_EXT`, `previsivel`, `PV`
- Funções: `verAnexo()`, `irAnexo()`, `desenharAnexo()`

### `arranque.js`

ARRANQUE — ponto de entrada: verifica a sessão, carrega os dados e atualiza as notificações (carrega sempre em último lugar).

- Funções: `iniciar()`

### `autenticacao.js`

AUTENTICAÇÃO — ecrã de entrada, criação do primeiro administrador e alteração de palavra-passe.

- Constantes/variáveis: `marcaLogin`
- Funções: `telaAuth()`, `ecraLogin()`, `ecraSetup()`, `editSenha()`, `verSenhas()`

### `colunas.js`

COLUNAS À ESCOLHA — botão «⚙ Colunas» das listas (Pessoas, Equipamentos, Setores, Documentos…). Cada lista regista as suas colunas possíveis; cada pessoa escolhe quais ver e em que ordem (guardado no servidor, no seu utilizador) e pode guardar a escolha como «cenário» com nome, que qualquer outra pessoa pode escolher. COLS.reg(lista, () => [{ k, rot, def, fixa }], { repintar, semOrdem }) — chamar uma vez por lista COLS.chaves(lista) → chaves das colunas a mostrar, na ordem COLS.botao(lista) → HTML do botão

- Constantes/variáveis: `COLS`

### `config.js`

CONFIGURAÇÃO — listas e textos que se alteram com frequência. Para acrescentar um tipo de documento, um estado ou uma periodicidade, é só mexer AQUI.

- Constantes/variáveis: `SGQ_VERSAO`, `TABS0`, `SECOES`, `nomeSecao`, `SEC_TABS`, `SEC_DA_ABA`, `PER`, `PER_TXT`, `MESES`, `TIPOS_DOC`, `ESTADOS_DOC`, `TIPOS_TAREFA`, `ESTADOS_TAREFA`

### `dados.js`

DADOS — estado da aplicação, ligação ao servidor (api, guardar, carregar) e normas/requisitos.

- Constantes/variáveis: `N`, `NK`, `chaveC`, `cmC`, `S`, `apiPendentes`, `esperar`, `jpost`, `MASSA_PEND`, `fila`, `CAMPOS_GRAV`, `chaveReg`, `baseVazia`, `BASE`, `save`, `buscar`, `cov`, `pla`, `linksAnexos`, `rv`
- Funções: `aplicarNormas()`, `apiAviso()`, `api()`, `definirEstado()`, `calcularOps()`, `load()`

### `exportar.js`

EXPORTAR — ficheiros Excel (.xlsx) e relatório para PDF (imprimir), feitos no próprio navegador. Não precisa de instalar nada: o .xlsx é montado aqui (um .xlsx é um .zip com ficheiros XML). Funções principais: baixarXlsx(nomeFicheiro, [{ nome, linhas: [[cabeçalho…], [linha…]…], larguras: [..] }]) exportarTarefas(lista) → Planeamento (Lista, Geral e Por setor) exportarRelatorioExcel() → Matriz de conformidade (relatório para auditoria) imprimirRelatorio() → Matriz de conformidade em PDF (janela de impressão)

- Constantes/variáveis: `CRC_TAB`, `crc32`, `xmlEsc`, `colXlsx`, `nomeFolha`, `dataPT`, `hojeNome`
- Funções: `criarZip()`, `baixarXlsx()`, `linhasTarefas()`, `exportarTarefas()`, `dadosRelatorio()`, `exportarRelatorioExcel()`, `htmlRelatorio()`, `imprimirRelatorio()`

### `impressao.js`

NÚCLEO › IMPRESSÃO — moldura comum das páginas de impressão / PDF (relatórios, registos, fichas). Todas têm o mesmo cabeçalho (logótipo + nome do sistema + título), o mesmo rodapé (data, utilizador, versão, página) e o mesmo tipo de letra. Uso: imprimirPagina({ titulo: 'Registo NC 26_04', subtitulo: 'Estado: Aberta', corpo: '<h2>…</h2><table>…</table>', css: 'th{…}' }); A moldura (HTML) está em nucleo/html/impressao.html; aqui só se monta e se manda imprimir.

- Funções: `paginaImpressao()`, `imprimirPagina()`

### `lateral.js`

MENU LATERAL E ÍCONES — barra à esquerda (Início, Favoritos, Configurações e a ligação ao MIRA), botão ☰ do cabeçalho (fecha/abre; em ecrãs pequenos o menu aparece por cima) e os ícones dos módulos. O desenho do ecrã inicial está em capa.js.

- Constantes/variáveis: `MIRA_URL`, `ICONES`, `ic`, `favoritos`, `ehFavorito`, `ecraPequeno`, `fecharLateral`
- Funções: `alternarFavorito()`, `desenharLateral()`

### `melhorias.js`

MELHORIAS DE USO (valem para o programa todo, sem mexer em cada ecrã): · a página fica onde estava quando um ecrã é redesenhado (filtrar, mudar de página, guardar…) · ao abrir uma janela, o cursor vai para o primeiro campo; Enter num campo clica no único botão principal · aviso ao sair de uma janela com alterações por guardar · um clique duplo num botão principal não repete a ação · datas absurdas e ficheiros grandes/perigosos são recusados com uma frase clara

- Constantes/variáveis: `FICHEIRO_MAX_MB`

### `modelos.js`

MODELOS HTML — o «corpo» das páginas vive em ficheiros .html (static/<módulo>/html/<nome>.html). O servidor entrega-os todos num só pedido (/modelos.json); aqui preenchem-se com os dados. modelo('nc/registos', { q: 'texto', chips: '<button…>' }) → texto HTML pronto a pôr no ecrã Marcadores dentro do .html: {{nome}} valor com os caracteres especiais protegidos (<, >, &, aspas) — use para texto vindo de pessoas/dados {{{nome}}} valor tal como vem (HTML já pronto: linhas de tabela, <option>, botões…) <!-- … --> comentários: servem só para quem lê o ficheiro, não vão para o ecrã Marcador sem valor dá texto vazio (e um aviso na consola, para se notar o engano).

- Constantes/variáveis: `MODELOS`
- Funções: `carregarModelos()`, `modelo()`

### `navegacao.js`

NAVEGAÇÃO — abas, desenho do ecrã atual (render) e ligação dos eventos (bind).

- Constantes/variáveis: `tab`, `podeCfg`, `nivelMod`, `podeVer`, `nivelCfg`, `podeVerCfg`, `podeEditarCfg`, `podeEditar`, `MOD_ABA`, `podeSecao`, `secoesVisiveis`, `tabs`, `ADM_ABAS`, `ADM_SUBS`, `ADM_TXT`, `admSubs`, `admSub`, `ehAdm`, `subCfgAtual`, `cfgSub`, `cfgNaSecao`, `subCfg`, `CFG_DE_SUB`, `manSub`, `emCfg`
- Funções: `entrarSecao()`, `iniciarNavegacao()`, `guardarNav()`, `restaurarNav()`, `abrirAdm()`, `abrirCfg()`, `soLeituraCfg()`, `vCfg()`, `vAdm()`, `irParaAba()`, `render()`, `vaziosComAcao()`, `bind()`, `rotulosMenu()`, `desenharUtilizador()`, `guardarPref()`

### `paginacao.js`

PAGINAÇÃO — listas extensas em páginas de 10, 25 ou 50 itens (escolha guardada por utilizador). pgFatia(chave, lista, assinatura) devolve a página atual; pgBarra(chave, total) desenha os controlos. A «assinatura» descreve os filtros ativos: quando muda, volta-se à 1.ª página.

- Constantes/variáveis: `PG_OPCOES`, `PG_GQ`, `pgOpc`, `PG`, `pgTam`
- Funções: `pgFatia()`, `pgBarra()`, `pgRepintar()`

### `textos.js`

TEXTOS CENTRAIS — os nomes que o programa mostra em vários sítios ficam aqui, num só lugar. Para mudar um termo (por exemplo «RMM» para «Instrumento»), troca-se UMA linha em TERMO e o nome muda nos cartões, no menu, nas abas, na Auditoria e nos títulos que já usam t('…'). Carrega ANTES de config.js. Regras: · t('chave') → o texto (ex.: t('rmm.nome') → «RMM») · t('chave', {x: 'a'}) → substitui {x} no texto · O que ainda não migrou continua escrito nos ficheiros; ao tocar num, passe-o para aqui.

- Constantes/variáveis: `TERMO`, `TEXTO`
- Funções: `t()`

### `utilitarios.js`

UTILITÁRIOS — pequenas funções usadas em todo o lado (datas, texto seguro, janelas, campos de formulário).

- Constantes/variáveis: `$`, `dlgMod`, `e`, `add`, `today`, `ST`, `setSt`, `fmt`, `normT`, `fld`, `sel`, `so`, `dt`, `aud`, `icoFicheiro`
- Funções: `abrirDialogo()`, `toast()`, `confirmar()`, `melhorarFicheiros()`
