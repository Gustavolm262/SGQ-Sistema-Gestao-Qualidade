# Mapa do programa

Onde está cada coisa. Cada ficheiro tem no topo uma linha a dizer o que faz.

## Estrutura

- `server.py` — arranque do servidor.
- `sgq/` — o servidor (Python), por assunto: `nucleo` (base do programa), `comum` (partilhado por todos os módulos), `documental`, `nc` (não conformidades e ações), `maquinas` e `rmm`. Em cada área, `rotas.py` é a porta de entrada da API e `esquema.py` define as tabelas. Em cada área, `rotas.py` é a porta de entrada da API e `esquema.py` define as tabelas. Em cada área, `rotas.py` é a porta de entrada da API e `esquema.py` define as tabelas. Em cada área, `rotas.py` é a porta de entrada da API e `esquema.py` define as tabelas. Em cada área, `rotas.py` é a porta de entrada da API e `esquema.py` define as tabelas. Em cada área, `rotas.py` é a porta de entrada da API e `esquema.py` define as tabelas. Em cada área, `rotas.py` é a porta de entrada da API e `esquema.py` define as tabelas. Em cada área, `rotas.py` é a porta de entrada da API e `esquema.py` define as tabelas. Em cada área, `rotas.py` é a porta de entrada da API e `esquema.py` define as tabelas. Em cada área, `rotas.py` é a porta de entrada da API e `esquema.py` define as tabelas. Em cada área, `rotas.py` é a porta de entrada da API e `esquema.py` define as tabelas. Em cada área, `rotas.py` é a porta de entrada da API e `esquema.py` define as tabelas. Em cada área, `rotas.py` é a porta de entrada da API e `esquema.py` define as tabelas.
- `static/` — o site, uma pasta por módulo com `html/` (corpo das páginas), `css/` e `js/` (ver `static/README.md`).
- `docs/` — guias de instalação e manutenção.
- `tests/` — testes automáticos (`python tests/testar.py`).
- `dados/` — dados e cópias do servidor (não faz parte do programa; nunca entra numa atualização).

> Para achar onde mexer: procure o assunto na tabela da área e abra o ficheiro indicado. Os `rotas.py` são as portas de entrada da API de cada área.

## Servidor › núcleo (base: base de dados, HTTP, cópias, atualização, verificação da instalação, versão)

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `arranque.py` | 339 | main(): lê a configuração, liga à BD, arranca as threads de fundo (cópias, e-mail, tarefas periódicas) e o servidor HTTP/HTTPS. Também --repor-senha e --criar-admin. |
| `atualizar.py` | 571 | Atualização guiada: o administrador envia o .zip da atualização, o programa verifica-o, mostra o que muda, guarda cópia dos |
| `auditoria.py` | 28 | auditar(): grava uma linha no registo de auditoria (quem, quando, o quê). |
| `autoverificacao.py` | 110 | Verificação da instalação: depois de uma atualização (e quando o suporte pedir em Diagnóstico) o servidor testa-se a si próprio. |
| `bd.py` | 356 | CAMADA DE BASE DE DADOS do SGQ. |
| `bd_acesso.py` | 28 | Abrir a ligação à base de dados (ligar), nome do motor, e os metadados/versão dos dados (_meta, _versao) usados para a atualização automática dos ecrãs. |
| `config.py` | 99 | Configuração do SGQ (rede, base de dados, HTTPS). |
| `constantes.py` | 34 | Caminhos (BASE, STATIC, DADOS), limites (tamanho máximo de ficheiro/JSON, duração da sessão, horizonte das tarefas periódicas), nome do cookie e a configuração em uso … |
| `copias.py` | 466 | Cópias de segurança: configuração, agendamento diário/por hora, criar/listar/apagar/restaurar (pg_dump/pg_restore no PostgreSQL), cópia externa e informação para o … |
| `diagnostico.py` | 187 | Diagnóstico para o administrador: leitura do registo do servidor (dados/servidor.log e os 3 anteriores) com filtros, e lista de novidades por versão. |
| `erros.py` | 10 | ErroHTTP (erro com código HTTP, apanhado pelo servidor) e NAO_TRATADO (marca devolvida por uma área quando a rota pedida não é dela). |
| `esquema.py` | 69 | Schemas do PostgreSQL: um por área (comum, documental, maquinas, rmm, nc). |
| `http.py` | 406 | Classe Pedido (servidor HTTP): autenticação, resposta JSON/ficheiros, ficheiros estáticos, login/logout/senha. Junta as rotas das áreas (comum, documental, maquinas) e … |
| `log.py` | 33 | Ficheiro de registo (log) rotativo do servidor. |
| `migracoes.py` | 53 | Arranque da base de dados: iniciar_bd() (cria schemas e tabelas, migra, semeia dados iniciais) e migrar() (acrescenta colunas novas a tabelas existentes). |
| `pdf.py` | 199 | Escritor de PDF «à mão» das fichas em PDF (Soldadura, Máquinas e RMM). |
| `novidades.py` | 542 | O que mudou em cada versão (Configurações › Diagnóstico › Novidades). Acrescente uma entrada no TOPO a cada release, com a mesma VERSAO de versao.py (formato … |
| `pg_minimo.py` | 248 | Driver mínimo de PostgreSQL (sobre a biblioteca «libpq» que vem com o PostgreSQL). |
| `util.py` | 16 | Funções pequenas partilhadas: data/hora atual (agora), somar horas e limpar texto (_txt). |
| `versao.py` | 146 | Versão do programa (VERSAO), deteção de ficheiros desatualizados (MANIFESTO dos ficheiros estáticos com o seu «build»), informação do servidor e pedido de reinício. |

## Servidor › comum (pessoas, acessos, setores, relatórios, importação)

Ficheiros soltos na raiz de `sgq/comum/` e uma subpasta por assunto.

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `esquema.py` | 114 | Esquema «comum» da base de dados. |
| `rotas.py` | 376 | Rotas HTTP da área comum (/api/pessoas, /api/utilizadores, /api/perfis, /api/lixeira, /api/backup, /api/rel, …) e métodos auxiliares do Pedido. |
| `rotas_escrita.py` | 474 | Rotas de escrita (PUT, POST e DELETE) da área comum; `ComumRotas` herda desta classe. |

### `comum/acesso/` — Utilizadores, perfis, permissões, sessões de login, palavras-passe e a área de Manutenção.

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `manutencao.py` | 177 | Área «Manutenção» (Backup e Diagnóstico): só o utilizador «suporte» entra direto; os restantes (mesmo administradores) têm de indicar a |
| `perfis.py` | 111 | Perfis de permissões predefinidos (Consulta, Colaborador, …) e respetiva gestão. |
| `permissoes.py` | 186 | Sistema de permissões: módulos e níveis (nada/ver/editar), extras (ex.: ajustar stock), normalização e cálculo das permissões efetivas de cada utilizador. |
| `retencao.py` | 51 | Manutenção › Geral: por quanto tempo se guardam os dados antigos (auditoria, Reciclagem, fila de e-mail). Guardado na tabela «meta». |
| `saude.py` | 41 | Manutenção › Geral › Saúde do sistema: versão, tempo ligado, disco, base de dados, último backup e erros recentes, numa só vista. |
| `seguranca.py` | 59 | Palavras-passe (hash PBKDF2, validação) e bloqueio por tentativas falhadas de login. |
| `sessoes.py` | 114 | Sessões de login: criar, validar, listar e encerrar; cookies. |
| `utilizadores.py` | 148 | Contas de utilizador: criar, editar, permissões individuais. |

### `comum/avisos/` — Notificações dentro da aplicação e e-mail (SMTP, fila de envio).

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `correio.py` | 241 | E-mail: configuração SMTP, fila de envio, envio de pendentes e e-mail de teste. |
| `notificacoes.py` | 63 | Notificações dentro da aplicação: criar, listar as visíveis e marcar como lidas. |

### `comum/cadastros/` — Cadastros base: pessoas, setores, áreas, listas configuráveis e famílias/grupos.

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `areas.py` | 9 | Lista de «áreas» para as telas das tarefas e dos equipamentos: as áreas passaram a ser os próprios setores (um só cadastro, em Configurações › Setores). |
| `grupos_cat.py` | 205 | Cadastro de famílias e grupos reutilizável (RMM e equipamentos de Máquinas): criar, renomear, ativar/inativar e apagar. |
| `listas.py` | 97 | Listas configuráveis (tipos de documento, estados, …): validar, ler, gravar e ver onde estão em uso. |
| `pessoas.py` | 286 | Pessoas: criar, editar, apagar, ausências e substitutos, e ligação ao setor. |
| `setores.py` | 149 | Setores (antes também «áreas»): nome, cor, estado, visibilidade por módulo; criar, editar, apagar e migração dos dados antigos. |

### `comum/entrada_dados/` — Importação de Excel/CSV (leitura, sugestão de colunas, validação e gravação).

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `importacao.py` | 544 | Importação de Excel: ler ficheiro, sugerir colunas, validar e gravar (pessoas, documentos, materiais, …). |
| `importar.py` | 434 | Importação a partir de Excel (.xlsx): leitura do ficheiro, modelo para descarregar, campos de cada tabela e |

### `comum/personalizacao/` — Aparência, preferências de cada utilizador (colunas, tema…) e cenários de colunas.

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `aparencia.py` | 115 | Aparência da aplicação: nome, cores, logótipo. |
| `cenarios.py` | 61 | Cenários de colunas das listas: cada pessoa guarda o seu (no servidor, segue-a em qualquer computador) e qualquer pessoa pode |
| `preferencias.py` | 67 | Preferências de cada utilizador (colunas visíveis, filtros, …). |

### `comum/registos/` — Auditoria, Reciclagem (lixeira) e relatório de Revisão pela gestão.

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `auditoria.py` | 88 | Consulta do registo de auditoria por secção, com filtros e paginação. |
| `lixeira.py` | 506 | Reciclagem: guardar o que se apaga (documentos, tarefas, equipamentos, …), listar, ver detalhe, restaurar e apagar de vez. |
| `revisao.py` | 105 | Relatório da Revisão pela gestão (resumo por período). |

### `comum/saidas/` — Relatórios e etiquetas personalizados (designer) e biblioteca de imagens.

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `imagens.py` | 70 | Biblioteca de imagens (logótipos, ícones…) partilhada pelos designers de etiquetas e relatórios. |
| `relatorios.py` | 396 | Relatórios personalizados (desenhador): modelos, permissões, dados de cada pipeline (documental e materiais) e resolução de códigos. |

## Servidor › gestão documental

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `alertas.py` | 112 | Alertas de prazos: configuração e geração dos avisos de documentos/tarefas. |
| `dados_iniciais.py` | 178 | Normas e requisitos iniciais do SGQ. |
| `documentos.py` | 89 | Gravação de documentos (campos, responsável, próxima revisão, versão). |
| `esquema.py` | 95 | Esquema «documental» da base de dados. |
| `estado.py` | 86 | Estado do módulo documental enviado ao ecrã (documentos, tarefas, etc.) numa só leitura. |
| `normas.py` | 188 | Normas e requisitos: criar, editar, apagar e carga inicial. |
| `recorrencia.py` | 84 | Cálculo de datas das tarefas periódicas (periodicidade, próximas datas, séries). |
| `rotas.py` | 567 | Rotas HTTP da gestão documental (/api/estado, /api/registos, /api/normas, /api/ficheiros, anexos, comentários, …) e métodos auxiliares do Pedido. |
| `tarefas.py` | 438 | Tarefas: gravação, registos em massa, conflitos, séries periódicas e geração das tarefas recorrentes. |
| `versoes.py` | 93 | Histórico de versões dos documentos, comparação e confirmações de leitura. |

## Servidor › Máquinas

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `avisos.py` | 57 | Avisos de equipamentos (verificações em atraso, stock mínimo). |
| `configuracao.py` | 73 | Configuração do módulo de equipamentos (validar, ler, gravar). |
| `constantes.py` | 16 | Constantes dos equipamentos/materiais (unidades, tipos extra, configuração padrão). |
| `compras.py` | 121 | Relatório de compras (por fornecedor, material ou compra), histórico de preços de um material e contagem de inventário em lote. |
| `consumo.py` | 91 | Relatório de consumo e materiais habituais por tipo/equipamento. |
| `dados_equipamentos.py` | 229 | Carga inicial do módulo Equipamentos (vinda do ficheiro «Gestão de Equipamentos»). |
| `equipamentos.py` | 270 | Equipamentos: listar, criar, editar, apagar e planos de verificação. |
| `esquema.py` | 124 | Esquema «maquinas» da base de dados. |
| `grupos.py` | 214 | Famílias e grupos de materiais (cadastro): criar, renomear, ativar/inativar e apagar. Cada grupo pertence a uma família. |
| `historico.py` | 43 | Linha do tempo (histórico) de materiais e equipamentos. |
| `intervencoes.py` | 511 | Intervenções de manutenção: iniciar, concluir, apagar, baixa de stock, fotos. |
| `fornecedores.py` | 102 | Cadastro de fornecedores: criar, renomear (propaga aos materiais e movimentos), ativar/inativar e apagar (Reciclagem). |
| `movimentos.py` | 175 | Novo movimento (compra, entrada, saída), estorno de movimentos e anexos (fatura, guia) dos movimentos. |
| `uso.py` | 21 | Proteção contra apagar cadastros já usados (a não ser com a opção do suporte). |
| `materiais.py` | 320 | Materiais: cadastro, conversões de unidade, movimentos de stock e listagens. |
| `migracoes.py` | 61 | Migrações e cargas iniciais de equipamentos (movimentos, unidades, «semear» dados). |
| `permissoes.py` | 25 | Permissões de equipamentos/materiais (gerir, ajustar stock). |
| `rotas.py` | 329 | Rotas HTTP de equipamentos e materiais (/api/equip/…) e métodos auxiliares do Pedido. |
| `tipos_unidades.py` | 135 | Tipos de verificação e unidades de medida: criar, editar, apagar. |
| `util.py` | 54 | Funções auxiliares de equipamentos (datas, próxima verificação, versão dos dados). |

## Servidor › Não conformidades e ações

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `calculo.py` | 55 | Cálculo do estado de um registo (aberta, atrasada, fechada…), das suas ações e dos custos. Funções puras: recebem o registo já em forma de dicionário. |
| `configuracao.py` | 209 | Configuração do módulo: tipos de registo, listas de opções e campos do formulário (que campos existem, em que tipos aparecem, se são obrigatórios). |
| `constantes.py` | 65 | Valores de origem do módulo Não Conformidades e Ações: fases, tipos de registo, listas de opções e campos do formulário. |
| `esquema.py` | 63 | Esquema «nc» da base de dados: Não Conformidades e Ações. |
| `importar.py` | 419 | Importação de registos para Não Conformidades e Ações, a partir de: |
| `permissoes.py` | 18 | Permissões do módulo Não Conformidades e Ações. Níveis por módulo (ver comum/acesso/permissoes.py): |
| `registos.py` | 365 | Registos (não conformidades, reclamações, ações de melhoria, alterações de obra): ler, criar, editar, concluir ações, fechar e arquivar. |
| `rotas.py` | 119 | Rotas HTTP de Não Conformidades e Ações (/api/nc/…). Misturadas na classe Pedido (nucleo/http.py). |

## Servidor › RMM

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `calculo.py` | 89 | RMM: regras de cálculo das verificações (sem base de dados). O navegador faz o mesmo cálculo para mostrar o resultado enquanto se escreve, |
| `dados.py` | 696 | RMM: RMMs, tipos, critérios de aceitação (com versões), verificações e movimentos. Toda a leitura/gravação da base de dados. |
| `esquema.py` | 75 | Esquema «rmm» da base de dados. |
| `excel.py` | 408 | RMM: importação a partir de Excel (.xlsx) em cada aba (equipamentos, verificações, critérios, tipos) e modelos para descarregar. |
| `legado.py` | 62 | RMM: ligação dos nomes de detentores/executantes (texto) às Pessoas do cadastro e limpeza total dos dados do RMM. |
| `permissoes.py` | 10 | Permissões do RMM. Níveis por módulo (ver comum/acesso/permissoes.py): «rmm» (equipamentos e verificações), «rmmcr» (critérios) e «rmmadm» (administração); |
| `reciclagem.py` | 139 | Reciclagem do RMM: o que se apaga no RMM fica guardado e pode ser restaurado (Administração do RMM › Reciclagem). |
| `relatorio.py` | 128 | RMM › Relatórios: dados dos dois pipelines (RMMs e verificações) para o desenhador de relatórios e etiquetas, e os modelos iniciais |
| `rotas.py` | 350 | Rotas HTTP do RMM (/api/rmm/…). Misturadas na classe Pedido (nucleo/http.py). |
| `ficha_pdf.py` | 45 | Ficha do RMM em PDF. |
| `saidas.py` | 173 | RMM: tudo o que sai do sistema — resumo de alertas (notificações), calendário (.ics) e exportações em CSV. |

## Site › núcleo (textos, arranque, navegação, impressão, ajuda, colunas, paginação…)

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `ajuda.js` | 175 | AJUDA — botão «?» do cabeçalho (ajuda do ecrã em que se está + índice de tudo) e GUIA de primeiro acesso. |
| `ajuda-topicos.js` | 468 | AJUDA › textos: grupos do índice e todos os tópicos (carrega antes de `ajuda.js`). |
| `ajuda-guia.js` | 233 | AJUDA › guia de primeiro acesso (carrega depois de `ajuda.js`). |
| `anexos.js` | 63 | ANEXOS — pré-visualização de PDF e imagens dentro do sistema (sem sair da página). |
| `arranque.js` | 54 | ARRANQUE — ponto de entrada: verifica a sessão, carrega os dados e atualiza as notificações (carrega sempre em último lugar). |
| `autenticacao.js` | 111 | AUTENTICAÇÃO — ecrã de entrada, criação do primeiro administrador e alteração de palavra-passe. |
| `colunas.js` | 206 | COLUNAS À ESCOLHA — botão «⚙ Colunas» das listas (Pessoas, Equipamentos, Setores, Documentos…). |
| `config.js` | 105 | CONFIGURAÇÃO — listas e textos que se alteram com frequência. |
| `dados.js` | 286 | DADOS — estado da aplicação, ligação ao servidor (api, guardar, carregar) e normas/requisitos. |
| `erros.js` | 30 | Mensagens de erro com «Como resolver». |
| `exportar.js` | 262 | EXPORTAR — ficheiros Excel (.xlsx) e relatório para PDF (imprimir), feitos no próprio navegador. |
| `impressao.js` | 45 | NÚCLEO › IMPRESSÃO — moldura comum das páginas de impressão / PDF (relatórios, registos, fichas). |
| `lateral.js` | 120 | MENU LATERAL E ÍCONES — barra à esquerda (Início, Favoritos, Configurações e a ligação ao MIRA), |
| `melhorias.js` | 231 | MELHORIAS DE USO (valem para o programa todo, sem mexer em cada ecrã): |
| `modelos.js` | 42 | MODELOS HTML — o «corpo» das páginas vive em ficheiros .html (static/<módulo>/html/<nome>.html). |
| `navegacao.js` | 478 | NAVEGAÇÃO — abas, desenho do ecrã atual (render) e ligação dos eventos (bind). |
| `paginacao.js` | 73 | PAGINAÇÃO — listas extensas em páginas de 10, 25 ou 50 itens (escolha guardada por utilizador). |
| `textos.js` | 63 | TEXTOS CENTRAIS — os nomes que o programa mostra em vários sítios ficam aqui, num só lugar. |
| `utilitarios.js` | 195 | UTILITÁRIOS — pequenas funções usadas em todo o lado (datas, texto seguro, janelas, campos de formulário). |

## Site › capa (ecrã inicial e «Ver Resumo»)

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `capa.js` | 183 | ECRÃ INICIAL («capa») — a grelha de módulos. Estão ativos Gestão documental, Não Conformidades e Ações, Máquinas e Equipamentos e RMM; os outros só têm o desenho. O … |
| `resumo-geral.js` | 143 | RESUMO GERAL — página aberta pelo botão «Ver Resumo» do Início. Mostra, em detalhe, o que a faixa do Início resume |

## Site › comum (pessoas, setores, configurações, auditoria, importação…)

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `aparencia.js` | 207 | APARÊNCIA — nome do sistema, subtítulo, logótipo, cor principal, cores por norma e limites do semáforo. |
| `auditoria.js` | 192 | CONFIGURAÇÕES › AUDITORIA — registo de tudo o que foi criado, alterado ou apagado. |
| `definicoes.js` | 500 | CONFIGURAÇÕES › PERFIS, ALERTAS e CÓPIAS |
| `definicoes-copias.js` | 358 | CONFIGURAÇÕES › CÓPIAS e ATUALIZAÇÃO (carrega logo a seguir a `definicoes.js`). |
| `diagnostico.js` | 390 | CONFIGURAÇÕES › DIAGNÓSTICO (só administradores): o que mudou em cada versão e o registo do servidor, legível no ecrã. |
| `extras.js` | 497 | EXTRAS — cor dos setores, tema e tamanho da letra, listas editáveis, |
| `importar.js` | 362 | Importação a partir de Excel: escolher o ficheiro → associar as colunas → rever e resolver valores novos → importar. |
| `notificacoes.js` | 202 | ECRÃ «NOTIFICAÇÕES» — avisos de tarefas, banner de novas e marcação como vistas. |
| `pessoas.js` | 274 | CONFIGURAÇÕES › PESSOAS — cadastro de pessoas e escolha de responsáveis nos formulários. |
| `relatorio.js` | 98 | Relatório da revisão pela gestão (ISO 9001, 9.3): o servidor calcula os números do período; aqui desenha-se o relatório, |
| `setores.js` | 60 | CONFIGURAÇÕES › SETORES — cadastro único dos setores (antes havia também «Áreas»). Cada setor tem nome, cor e estado, e diz em que secções aparece. |
| `utilizadores.js` | 104 | CONFIGURAÇÕES › UTILIZADORES — contas de acesso e permissões (só administradores). |

## Site › gestão documental

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `dados-exemplo.js` | 200 | DADOS DE EXEMPLO — documentos e tarefas iniciais carregados só na primeira utilização (base de dados vazia). |
| `documentos-versoes.js` | 130 | GESTÃO DOCUMENTAL › VERSÕES e CONFIRMAÇÃO DE LEITURA (dentro da ficha do documento) |
| `documentos.js` | 440 | ECRÃ «DOCUMENTOS» — lista com ordenação/filtros/pesquisa e formulário de documento. |
| `massa.js` | 190 | Ações em massa: selecionar várias tarefas (Planeamento › Lista/Geral) ou documentos e alterar um campo de uma vez. |
| `matriz.js` | 185 | ECRÃ «MATRIZ DE CONFORMIDADE» — que documento responde a cada requisito. |
| `normas.js` | 264 | ECRÃ «NORMAS E PRAZOS» — normas, requisitos e PDFs das normas. |
| `painel.js` | 98 | PLANEAMENTO › POR ÁREA / POR RESPONSÁVEL — quadro de contagens das tarefas. |
| `planeamento.js` | 796 | ECRÃ «PLANEAMENTO» — vistas Lista, Calendário e Geral; formulário de tarefa e tarefas periódicas. |
| `resumo.js` | 239 | ECRÃ «RESUMO» — visão geral: cartões por norma, revisões e tarefas em atraso. |

## Site › Máquinas (Painel, equipamentos, cadastros, relatórios)

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `codigos.js` | 259 |  |
| `qr-ligacao.js` | 120 | QR por equipamento/RMM (experimental, isolado): botão, janela com o código e abertura da ficha pela ligação. |
| `equip-cadastros.js` | 187 | MÁQUINAS › CADASTROS — navegação, Materiais, Famílias e grupos e as janelas de material. |
| `equip-stock.js` | 106 | MÁQUINAS › MATERIAIS — Movimentos de stock (lista padrão, detalhe, estorno, anexos), Novo movimento e Consumo (relatório). |
| `equip-compras.js` | 218 | MÁQUINAS › MATERIAIS — histórico de preços e contagem de inventário em lote. |
| `equip-cad-acoes.js` | 242 | MÁQUINAS › CADASTROS — Materiais habituais, Unidades e as ações (cliques), incluindo a edição em lote. |
| `equip-designer.js` | 276 | Desenhador dos modelos de relatório e etiqueta: estado, desfazer, janela do editor, propriedades. |
| `equip-designer-imagens.js` | 103 | Designer: imagens dos modelos (biblioteca, escolher, trocar). |
| `equip-designer-eventos.js` | 286 | Designer: operações, eventos do editor, teclado, gravar e fechar. |
| `equip-eventos.js` | 326 | Máquinas › Equipamentos: eventos e atualização automática. |
| `equip-gerar.js` | 237 | Imprimir a seleção, gerar, pré-visualizar, exportar e leitor de códigos. |
| `equip-historico.js` | 62 | MÁQUINAS › HISTÓRICO de um material ou de um equipamento |
| `equip-janelas.js` | 434 | Máquinas › Equipamentos: janelas (ficha, formulários, intervenções, relatório). |
| `equip-painel.js` | 100 | PAINEL DE MÁQUINAS — a primeira aba do módulo: o que está em atraso, o que vence, o que está em curso, |
| `equip-relatorios.js` | 363 |  |
| `equipamentos.js` | 365 | EQUIPAMENTOS — manutenção preventiva e corretiva das máquinas. |

## Site › Não conformidades e ações

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `nc-base.js` | 199 | NÃO CONFORMIDADES E AÇÕES (NC) — estado, permissões, ajudas, comunicação com o servidor, janela e eventos. |
| `nc-config.js` | 239 | NC — Configuração: tipos de registo, listas de opções, campos (ordem, obrigatório, em que tipos aparecem, campos novos) e importação. |
| `nc-ficha.js` | 252 | NC — a ficha do registo: abrir, fases com progresso, desenho e escrita nos campos. |
| `nc-gravar.js` | 134 | NC — gravar, fechar, arquivar e apagar com confirmação. |
| `nc-imprimir.js` | 25 | NC — impressão da ficha (PDF pelo navegador). |
| `nc-painel.js` | 145 | NC — Painel (números, anos, tipos, departamentos, o que pede atenção) e aba Custos. |
| `nc-registos.js` | 222 | NC — listas: Registos, Ações e Arquivo/histórico. |

## Site › RMM

| Ficheiro | Linhas | O que faz |
|---|---|---|
| `rmm-admin.js` | 90 | RMM › ADMINISTRAÇÃO — alertas e prazos e ligação aos cadastros de Pessoas. A auditoria do RMM está em Configurações › Auditoria (secção RMM). As permissões ficam em … |
| `rmm-base.js` | 323 | RMM — recursos de monitorização e medição (RMMs sujeitos a verificação). |
| `rmm-calib.js` | 392 | RMM › CALIBRAÇÕES — lista, escolha do RMM, editor (leituras e resultado calculado enquanto se escreve), conclusão e impressão. |
| `rmm-criterios.js` | 127 | RMM › CADASTROS: grupos e famílias, tipos de RMM e critérios de aceitação |
| `rmm-equip.js` | 334 | RMM › EQUIPAMENTOS — lista com filtros e a ficha de cada equipamento (dados, verificações, ficheiros e movimentos). |
| `rmm-excel.js` | 167 | RMM › IMPORTAR DE EXCEL (equipamentos, verificações, critérios e tipos) |
