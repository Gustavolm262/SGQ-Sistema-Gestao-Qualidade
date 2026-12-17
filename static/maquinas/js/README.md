# Equipamentos e materiais (JavaScript)

Painel de Máquinas, equipamentos e execuções, cadastros (tipos, unidades, materiais, grupos), janelas (ficha, intervenção, stock, impressão), códigos QR/barras, desenhador de relatórios/etiquetas e histórico.

Os ficheiros são carregados pelo `static/index.html` por esta ordem (a ordem importa: cada ficheiro usa funções dos anteriores):

| Ordem | Ficheiro | O que contém |
|---|---|---|
| 16 | `equipamentos.js` | EQUIPAMENTOS — manutenção preventiva e corretiva das máquinas. |
| 17 | `equip-janelas.js` | Máquinas › Equipamentos: janelas (ficha, formulários, intervenções, relatório). Continuação de equipamentos.js. |
| 17b | `equip-eventos.js` | Máquinas › Equipamentos: eventos (um só ouvinte para a página) e atualização automática. Carrega logo a seguir a equip-janelas.js. |
| 18 | `equip-painel.js` | PAINEL DE MÁQUINAS — a primeira aba do módulo: o que está em atraso, o que vence, o que está em curso, stock baixo e avarias. Usa os dados que a aba Equipamentos já carrega (EQ), sem pedidos novos ao servidor. |
| 19 | `equip-cadastros.js` | MÁQUINAS › CADASTROS — navegação, Materiais, Famílias e grupos e as janelas de material. |
| 19b | `equip-stock.js` | MÁQUINAS › MATERIAIS — Movimentos de stock (lista padrão, detalhe, estorno, anexos), Novo movimento e Consumo (relatório). Carrega logo a seguir. |
| 19b2 | `equip-compras.js` | MÁQUINAS › MATERIAIS — histórico de preços e contagem de inventário em lote. Carrega logo a seguir. |
| 19c | `equip-cad-acoes.js` | MÁQUINAS › CADASTROS — Materiais habituais, Unidades e as ações (cliques), incluindo a edição em lote. |
| 20 | `codigos.js` | (sem descrição) |
| 20b | `qr-ligacao.js` | QR por equipamento/RMM (experimental, isolado): botão «▦ QR» nas fichas, janela com o código/etiqueta e abertura da ficha pela ligação `#qr=…`. Para retirar: apagar o ficheiro e a sua linha em index.html. |
| 21 | `equip-relatorios.js` | (sem descrição) |
| 22 | `equip-designer.js` | Desenhador dos modelos de relatório e etiqueta: estado, desfazer, janela do editor, propriedades. |
| 22a | `equip-designer-imagens.js` | Designer: imagens dos modelos (biblioteca, escolher, trocar). |
| 22a | `equip-designer-eventos.js` | Designer: operações, eventos do editor, teclado, gravar e fechar. |
| 22b | `equip-gerar.js` | Imprimir a seleção, gerar, pré-visualizar, exportar e leitor de códigos (câmara). Carrega logo a seguir ao desenhador. |
| 23 | `equip-historico.js` | MÁQUINAS › HISTÓRICO de um material ou de um equipamento Linha do tempo única: alterações do cadastro (quem mudou o quê, de quê para quê), movimentos de stock (materiais) e intervenções (equipamentos). |

## Detalhe

### `codigos.js`

(sem descrição)

- Constantes/variáveis: `QR_ECC`, `QR_ECC_BLOCO`, `QR_NBLOCOS`, `qrModulosDados`, `qrGfMul`, `cssPx`, `C128`
- Funções: `qrRsResto()`, `qrMatriz()`, `qrSvg()`, `c128Larguras()`, `barrasSvg()`

### `equip-cadastros.js`

MÁQUINAS › CADASTROS — Equipamentos, Tipos de verificação, Materiais e Unidades de medida. Os materiais têm stock e uma unidade; podem ter unidades de conversão (ex.: 1 caixa = 100 un) para dar baixa em unidades ou em caixas completas ao registar uma intervenção.

- Constantes/variáveis: `EQ_CAD`, `EQSEL`, `eqSelTh`, `eqSelTd`, `eqSelBarraHtml`, `eqSelBarra`, `EQ_CAD_MOD`, `eqCadAbas`, `eqCadNav`, `eqUn`, `eqUnRot`, `eqNum`, `eqAbaixo`, `eqMoeda`, `eqGrupos`, `eqFamilias`, `eqOptsGrupo`, `eqOptsFamilia`, `EQ_GF`, `eqConvRow`, `EQ_MOV_TIPO`, `eqMvEst`, `eqCoEst`, `eqHabDe`, `eqHabTxt`
- Funções: `eqSelAtualizar()`, `eqCorpo()`, `eqMatV()`, `eqGfV()`, `eqGfForm()`, `eqMatLista()`, `eqMatExportar()`, `eqProxCodigo()`, `eqMatForm()`, `eqMatMovMini()`, `eqMovForm()`, `eqMovCarregar()`, `eqMovV()`, `eqConsCarregar()`, `eqConsV()`, `eqConsExportar()`, `eqHabHtml()`, `eqHabGravar()`, `eqSugestoes()`, `eqUnV()`, `eqUnForm()`, `eqLoteMateriais()`, `eqLoteAplicar()`

### `equip-designer.js`

(sem descrição)

- Constantes/variáveis: `RM`, `rlSnap`, `rlEd`, `rlIt`, `rlBarraEstado`, `rlOpts`, `RIMG`, `RG`, `RCAM`
- Funções: `rlCarregarLinhas()`, `rlSnapshot()`, `rlCommit()`, `rlRestaurar()`, `rlDesfazer()`, `rptEditar()`, `rlTopo()`, `rlDesenhar()`, `rlProps()`, `rlNovoIt()`, `rlAdicionar()`, `rlColuna()`, `rlAjustarColunas()`, `rlUsarImagem()`, `rlEscolherImagem()`, `rlImgDlg()`, `rlLerImagem()`, `rlOp()`, `rlLigar()`, `rlTecla()`, `rlGuardar()`, `rlFechar()`, `rlPrever()`, `rptImprimirSel()`, `rptGerar()`, `rlGeracao()`, `rlImprimir()`, `rlExcel()`, `rptLer()`, `rptPararCam()`, `rptCamara()`, `rptProcurar()`, `rptAbrir()`

### `equip-historico.js`

MÁQUINAS › HISTÓRICO de um material ou de um equipamento Linha do tempo única: alterações do cadastro (quem mudou o quê, de quê para quê), movimentos de stock (materiais) e intervenções (equipamentos). Aparece no fim da ficha, ao clicar em «Ver histórico».

- Constantes/variáveis: `HIST`, `eqHistSecao`, `HIST_TIPOS`
- Funções: `eqHistPintar()`, `eqHistAbrir()`

### `equip-janelas.js`

Máquinas › Equipamentos: janelas, eventos e atualização automática. (continuação de equipamentos.js, separada para os ficheiros não ficarem enormes; carrega logo a seguir a ele).

- Constantes/variáveis: `eqMsg`, `eqErro`, `eqMatsAtivos`, `eqUnsMat`, `eqMrow`, `eqSugHtml`, `eqMatUI`, `eqOptGrupo`, `eqOptFam`, `eqPodeEditar`, `EQ_CSS`, `eqTic`
- Funções: `eqDlg()`, `eqRedim()`, `eqAbrir()`, `eqFicha()`, `eqForm()`, `eqSugAdd()`, `eqLerMat()`, `eqQuemSel()`, `eqRun()`, `eqGo()`, `eqEnviarStock()`, `eqFin()`, `eqDone()`, `eqPeriodo()`, `eqDet()`, `eqIEd()`, `eqIEdSv()`, `eqMnxAbrir()`, `eqMnxGravar()`, `eqExtra()`, `eqExtraGo()`, `eqRelHtml()`, `eqRelatorio()`, `eqImprimir()`, `eqDescarregar()`, `eqExportar()`, `eqFazer()`

### `equip-painel.js`

PAINEL DE MÁQUINAS — a primeira aba do módulo: o que está em atraso, o que vence, o que está em curso, stock baixo e avarias. Usa os dados que a aba Equipamentos já carrega (EQ), sem pedidos novos ao servidor. Cada cartão e cada linha leva ao sítio certo (eqFazer, ação «pn»).

- Constantes/variáveis: `eqPnCartao`
- Funções: `eqPnLista()`, `eqPnBarras()`, `eqPainelV()`, `eqPnIr()`

### `equip-relatorios.js`

(sem descrição)

- Constantes/variáveis: `RPTS`, `RPT`, `rptUsar`, `rptU`, `RL_BANDAS`, `RL_H0`, `RL_FN`, `RL_FORMATOS`, `rlPx`, `rlMargem`, `rlUW`, `rlBandasDe`, `rlPipe`, `rlCampo`, `eqRelV`, `vRelDoc`, `RL_MODELOS`, `rlDoServidor`, `rlParaServidor`, `rlCor`
- Funções: `rptCarregar()`, `rptListaV()`, `rlEscolherModelo()`, `rlAplicarModelo()`, `rlModeloNovo()`, `rlFmt()`, `rlAgg()`, `rlValor()`, `rlCaixa()`, `rlLegenda()`, `rlInterior()`, `rlDados()`, `rlBanda()`, `rlGerarHtml()`, `rlEstilo()`

### `equipamentos.js`

EQUIPAMENTOS — manutenção preventiva e corretiva das máquinas. Abas do módulo Máquinas: Painel (equip-painel.js) · Equipamentos (sub-abas Execuções, Intervenções, Matriz e Relatórios) · Cadastros (equip-cadastros.js: equipamentos, tipos de verificação, materiais, unidades e grupos). Os avisos configuram-se em Administração › Alertas. Permissões (Configurações › Utilizadores/Perfis): módulo «Equipamentos» sem acesso / só consulta / editar (editar = registar intervenções, avarias e materiais) + opção «Gerir equipamentos» (cadastro, planos, tipos, apagar). Os dados vêm de /api/equip e cada gravação é feita ao servidor registo a registo (com Auditoria e Notificações).

- Constantes/variáveis: `EQ`, `EQS`, `podeEqu`, `EQ_MOD`, `podeEq`, `podeGerirEqu`, `podeAjustarStock`, `EQ_UN`, `EQ_ST`, `EQ_EXTRA`, `eqIso`, `eqHoje`, `eqMs`, `eqAgora`, `eqHora`, `eqTrab`, `eqFm`, `eqDif`, `eqDd`, `eqSt`, `eqBd`, `eqNat`, `eqEq`, `eqTx`, `eqRef`, `eqLinhas`, `eqFoto`, `eqThumb`, `eqMat`, `eqIt` …
- Funções: `eqAdd()`, `carregarEqu()`, `eqAtualizar()`, `vEqu()`, `eqRepintar()`, `ligarEquipamentos()`, `eqHojeV()`, `eqListaV()`, `eqRegV()`, `eqMxV()`, `eqTpV()`, `eqTipoForm()`, `eqCfgV()`
