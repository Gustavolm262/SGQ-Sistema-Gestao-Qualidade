/* build:14 */
'use strict';
/* AJUDA › textos: grupos do índice e todos os tópicos (AJUDA_GRUPOS, AJUDA_TOPICOS). Para acrescentar ou corrigir um texto da ajuda, é só mexer aqui.
   Parte de ajuda.js; carrega ANTES dele. */

/** Ajuda escrita em HTML simples (<b>, <kbd>). ver = quem vê o tópico no índice. */
const AJUDA_GRUPOS = [
  ['geral', 'Primeiros passos'],
  ['doc', 'Gestão documental'],
  ['nc', 'Não conformidades e ações'],
  ['maq', 'Máquinas'],
  ['rmm', 'RMM'],
  ['sol', 'Soldadura'],
  ['ge', 'Gestão Estratégica'],
  ['orc', 'Orçamentação'],
  ['aut', 'Auditorias'],
  ['dos', 'Dossiers'],
  ['cfg', 'Configurações']
];

const _admin = () => !!U && U.papel === 'admin';
const _cfgAlgum = () => _admin() || Object.values(U?.permissoes?.config || {}).some(v => v !== 'nada');

const AJUDA_TOPICOS = [
  /* ---------------------------------------------------------------- GERAL */
  {
    id: 'inicio',
    g: 'geral',
    t: 'Ecrã inicial e secções',
    r: 'O programa está dividido em módulos: <b>Gestão Documental</b>, <b>Máquinas</b> e <b>Equipamentos e RMM</b> já funcionam; os outros cartões são o espaço dos módulos que vêm a seguir. O ecrã inicial mostra um cartão por módulo.',
    u: [
      'Abrir um módulo clicando no cartão (os cartões esbatidos são módulos a que ainda não tem acesso).',
      'Voltar aqui, de qualquer módulo, com <b>Início</b> no menu da esquerda (ou clicando no logótipo).',
      'Abrir as <b>Configurações</b> pelo menu da esquerda e marcar com <b>★</b> os módulos e as abas que mais usa: aparecem em <b>Favoritos</b> (menu da esquerda), por utilizador.'
    ],
    c: [
      ['Entrar numa secção', ['Clique no cartão da secção.', 'O cabeçalho passa a mostrar o nome do módulo e, por baixo, as abas dele (cada uma com a sua ★ de favorito).', 'Para trocar de módulo, volte com <b>Início</b> (menu da esquerda) e escolha outro.']],
      ['Pedir acesso a uma secção', ['Se um cartão aparece esbatido («Sem acesso»), peça a um administrador para lhe dar acesso em Configurações › Pessoas e acessos.']]
    ],
    d: ['Se só tiver acesso a uma secção, o programa abre-a diretamente.', 'Ao recarregar a página (F5) continua na mesma secção.']
  },
  {
    id: 'cabecalho',
    g: 'geral',
    t: 'Cabeçalho, sino e menu do utilizador',
    r: 'A barra de cima tem as abas da secção, o ponto de ligação, o botão <b>?</b> (esta ajuda), o sino de notificações e o menu do seu nome.',
    u: [
      '<b>Ponto verde:</b> está ligado ao servidor (vermelho = sem ligação).',
      '<b>🔔 Sino:</b> avisos sobre prazos, alterações e equipamentos. Clicar outra vez volta ao ecrã anterior.',
      '<b>Menu do seu nome:</b> alterar a palavra-passe, o tema (claro/escuro) e terminar sessão. As <b>Configurações</b> abrem-se no menu da esquerda.'
    ],
    c: [
      ['Alterar a sua palavra-passe', ['Clique no seu nome (canto superior direito).', 'Escolha <b>Alterar palavra-passe</b>.', 'Indique a atual e a nova e confirme. As outras sessões da sua conta terminam.']],
      ['Mudar o tema (claro/escuro)', ['Abra o menu do seu nome.', 'Clique em <b>Tema</b> para alternar.', 'A escolha fica guardada para si, em qualquer computador.']]
    ],
    d: ['Depois de 5 erros seguidos na palavra-passe tem de esperar 1 minuto.']
  },
  {
    id: 'notificacoes',
    g: 'geral',
    t: 'Notificações',
    r: 'O sino mostra os avisos que lhe dizem respeito: prazos a chegar, tarefas em atraso, alterações às suas tarefas e, nas Máquinas, verificações a vencer e avarias.',
    u: ['Ver os avisos por ler (número vermelho no sino).', 'Abrir o item a que o aviso se refere clicando nele.', 'O sino abre um painel com as últimas (as novas primeiro): clique num aviso para o abrir, em «Marcar como vistas» para limpar o número vermelho ou em «Ver todas» para a lista completa. Ao abrir a lista completa, os avisos ficam marcados como lidos (os novos aparecem realçados nessa visita).'],
    c: [['Ler e abrir um aviso', ['Clique no <b>🔔</b> para ver as últimas.', 'Clique no aviso para ir diretamente ao equipamento (ou à lista completa, nos outros avisos).', 'Em «Ver todas», clique no sino outra vez para voltar ao ecrã em que estava.']]],
    d: ['Quando alguém o substitui durante uma ausência, esse substituto também vê os avisos (marcados «em substituição»).', 'Que avisos recebe e com que antecedência define-se em Configurações › Alertas.']
  },
  {
    id: 'versoes',
    g: 'geral',
    t: 'Histórico de versões',
    hist: true,
    r: 'Lista de tudo o que mudou em cada atualização do programa, da mais recente para a mais antiga. Fica guardada aqui para consulta, e todos os utilizadores a podem ver.'
  },

  /* ---------------------------------------------------------------- GESTÃO DOCUMENTAL */
  {
    id: 'resumo',
    g: 'doc',
    t: 'Painel',
    sec: 'doc',
    r: 'Painel com os números principais da gestão documental: documentos por estado, cobertura de cada norma, tarefas atrasadas e os próximos 7 dias.',
    u: ['Ver de relance o que está em atraso e o que vence em breve.', 'Clicar num número, numa norma ou num gráfico para abrir a lista já filtrada.', 'Ver «As minhas tarefas».', 'Administradores: gerar o <b>Relatório da revisão pela gestão</b>.'],
    c: [
      ['Ver as tarefas em atraso', ['Abra a secção <b>Gestão documental</b> › <b>Painel</b>.', 'Clique no número de tarefas em atraso: abre o Planeamento já filtrado.']],
      ['Gerar o relatório da revisão pela gestão (administradores)', ['No Painel, clique em <b>Relatório da revisão pela gestão</b>.', 'Escolha o período.', 'Preencha as caixas de texto da reunião (decisões, ações…).', 'Use <b>Imprimir / guardar PDF</b> ou descarregue em <b>Word</b>.']]
    ],
    d: ['Se clicar num indicador de um ecrã a que não tem acesso, o programa explica a falta de permissão.']
  },
  {
    id: 'docs',
    g: 'doc',
    t: 'Documentos',
    sec: 'doc',
    ver: () => podeVer('docs'),
    r: 'Lista de todos os documentos do sistema de gestão (manuais, procedimentos, instruções, registos…), com estado, versão, responsável e as normas que cobrem.',
    u: ['Pesquisar por palavras, filtrar por estado e usar a lupa 🔍 dos cabeçalhos para filtrar cada coluna.', 'Criar, editar e apagar documentos.', 'Anexar ficheiros e guardar <b>versões</b> sucessivas (com histórico).', 'Escolher as <b>colunas</b> visíveis (botão «Colunas»).', 'Alterar vários de uma vez (☑ Selecionar), importar de Excel e exportar.'],
    c: [
      ['Criar um documento', ['Clique em <b>Novo documento</b>.', 'Preencha o <b>código</b>, o <b>título</b>, o tipo, a versão, o estado, a data de aprovação e o responsável.', 'Marque os <b>requisitos</b> das normas que este documento cobre.', 'Arraste os ficheiros para a área tracejada (ou clique para escolher).', 'Clique em <b>Guardar</b>.']],
      ['Guardar uma nova versão de um ficheiro', ['Abra o documento e vá a <b>Ficheiros</b>.', 'Clique em <b>Nova versão</b> do ficheiro, escreva o que mudou (opcional) e escolha o novo ficheiro.', 'A anterior fica no <b>Histórico</b>, de onde pode <b>Restaurar</b> uma versão.', 'Se enviou a versão errada, clique em <b>Remover</b> na versão em vigor: a anterior volta a ser a em vigor.']],
      ['Ver o que mudou entre versões', ['Abra o documento e, em <b>Versões e leitura</b>, clique em <b>Ver histórico de versões</b>.', 'Cada gravação com alterações fica registada. Escolha dois registos em <b>Comparar</b> para ver, campo a campo, o que mudou.']],
      ['Pedir confirmação de leitura', ['Abra o documento e marque <b>Exige confirmação de leitura</b>; guarde.', 'Cada pessoa vê o documento em <b>Documentos para ler</b> (no Resumo) e confirma com <b>Li e compreendi</b>.', 'Quem edita vê quem já leu e quem falta. Ao mudar a <b>Versão</b>, a confirmação volta a ser pedida.']],
      ['Acompanhar revisões', ['Preencha a <b>Próxima revisão</b> no documento.', 'No <b>Painel</b>, o cartão <b>Revisões a fazer</b> mostra as vencidas e as que vencem nos próximos 30 dias.']],
      ['Apagar um documento', ['Abra o documento e clique em <b>Apagar</b>.', 'Confirme. Fica na <b>Reciclagem</b> (Administração › Reciclagem) e pode ser restaurado.']],
      ['Alterar vários de uma vez', ['Clique em <b>☑ Selecionar</b> e marque as linhas.', 'Na barra de baixo, preencha só os campos a mudar (responsável, estado, tipo ou data de revisão).', 'Clique em <b>Aplicar alterações</b> e confirme.']]
    ],
    d: ['«Obsoleto» e «A criar» não contam para a cobertura das normas.', 'Clicar num PDF ou imagem abre-o dentro do sistema, com setas para passar ao seguinte.', 'Só quem tem a permissão «Apagar anexos» remove ficheiros e versões.']
  },
  {
    id: 'req',
    g: 'doc',
    t: 'Matriz de conformidade',
    sec: 'doc',
    ver: () => podeVer('req'),
    r: 'Mostra, para cada norma, que documentos cobrem cada requisito e onde ainda há <b>lacunas</b>. É só de consulta: a ligação faz-se ao marcar requisitos nos documentos.',
    u: ['Ver a cobertura (percentagem e semáforo) de cada norma.', 'Mostrar só os requisitos sem documento («lacunas»).', 'Pesquisar por palavra ou número (norma, ponto, requisito, nota; para procurar um documento use a vista «Por documento») e usar as setas ↑↓ e o filtro de cada coluna para ordenar (crescente/decrescente) e filtrar.', 'Clicar numa linha para <b>expandir</b> e ver os documentos (só uma aberta de cada vez); a lista tem páginas de 10, 25 ou 50.', 'Abrir um documento a partir de um requisito.', 'Gerar o <b>Relatório Excel</b> (3 folhas) ou <b>Relatório PDF</b> para auditorias.'],
    c: [
      ['Descobrir o que falta documentar', ['Abra <b>Matriz de conformidade</b>.', 'Escolha a norma.', 'Marque <b>Só lacunas</b>: ficam só os requisitos sem documento em vigor.']],
      ['Preparar um relatório para auditoria', ['Clique em <b>Relatório Excel</b> (resumo, matriz e lista) ou em <b>Relatório PDF</b>.', 'No PDF, escolha «Guardar como PDF» na janela de impressão.']]
    ],
    d: ['Para cobrir um requisito, abra o documento (aba Documentos) e marque-o na lista de requisitos da norma.']
  },
  {
    id: 'plan',
    g: 'doc',
    t: 'Planeamento (tarefas)',
    sec: 'doc',
    ver: () => podeVer('plan'),
    r: 'Gere as tarefas do sistema de gestão (revisões de documentos, auditorias, formações, calibrações…) com prazo, responsável e setor, incluindo tarefas que se repetem.',
    u: ['Ver as tarefas em <b>Lista</b>, <b>Calendário</b>, <b>Geral</b> (com filtros) ou <b>Por setor</b>.', 'Criar, editar e apagar tarefas; anexar ficheiros e escrever <b>comentários</b>.', 'Repetir tarefas todos os meses, trimestres, semestres ou anos.', 'Alterar várias de uma vez, importar de Excel e exportar.'],
    c: [
      ['Criar uma tarefa', ['Clique em <b>Nova tarefa</b>.', 'Indique o título, o tipo, o setor, o responsável, o prazo e o estado.', 'Se for periódica, escolha a periodicidade (precisa de prazo).', 'Ligue os documentos relacionados e junte anexos, se necessário.', 'Clique em <b>Guardar</b>.']],
      ['Acompanhar no calendário', ['Clique em <b>Calendário</b>.', 'Use as setas para mudar de mês (<b>Mês atual</b> volta ao atual) e os filtros de estado, setor e responsável.', 'Clique num dia para ver as tarefas ou criar uma nova nesse dia.']],
      ['Comentar uma tarefa', ['Abra a tarefa e vá a <b>Comentários</b>.', 'Escreva a nota e clique em <b>Comentar</b> (fica logo gravada).']],
      ['Concluir ou adiar vários prazos', ['Em Lista ou Geral, clique em <b>☑ Selecionar</b>.', 'Marque as tarefas e, na barra de baixo, escolha o novo estado ou «adiar prazo N dias».', '<b>Aplicar alterações</b>.']]
    ],
    d: ['As cópias das tarefas periódicas são criadas no dia 1 de cada mês, mantendo o dia do prazo.', 'Apagar uma tarefa de uma série apaga também as seguintes — o ecrã avisa quantas.', 'Quem não é administrador só vê e altera as tarefas de que é responsável.']
  },
  {
    id: 'doc-rel',
    g: 'doc',
    t: 'Relatórios',
    sec: 'doc',
    ver: () => podeVer('docrel'),
    r: 'Crie os seus <b>relatórios</b> (folha A4 ou outro tamanho) com os dados da gestão documental: documentos, planeamento, requisitos, matriz, normas e anexos. Escolha onde fica cada campo, imagem e linha.',
    u: [
      'Criar, editar, duplicar e apagar modelos (quem tem «Pode editar» em Relatórios).',
      'Dados disponíveis: <b>Documentos</b> (código, título, tipo, responsável, versão, aprovação, revisão, estado, obrigação, localização, normas e requisitos cobertos, anexos, dias até à revisão, situação da revisão…), <b>Planeamento</b>, <b>Requisitos</b>, <b>Matriz documento × requisito</b>, <b>Normas</b> (com % de cobertura) e <b>Anexos</b>.',
      'Gerar com filtro e ordem na hora, imprimir ou guardar em PDF e exportar para Excel.'
    ],
    c: [
      ['Lista de documentos com revisões vencidas', ['Em <b>Relatórios</b>, clique em <b>＋ Novo relatório (folha)</b>.', 'Adicione colunas com <b>＋ Coluna</b> (ex.: Código, Título, Próxima revisão, Situação da revisão).', 'Na geração, filtre «Situação da revisão = Vencida» e clique em <b>Imprimir / PDF</b>.']],
    ],
    d: ['Só aparecem os dados dos módulos a que tem acesso; no Planeamento, quem não é administrador vê apenas as suas tarefas.', 'As datas devem estar no formato AAAA-MM-DD para os dias até à revisão e ao prazo serem calculados.']
  },
  {
    id: 'nor',
    g: 'doc',
    t: 'Normas e prazos',
    sec: 'doc',
    ver: () => podeVer('nor'),
    r: 'Catálogo das normas aplicáveis (ISO 9001, 14001, 45001…) com os seus requisitos, edições, prazos e PDFs de referência.',
    u: ['Ver as normas e quantos requisitos têm.', 'Criar e editar normas e requisitos (com permissão de edição).', 'Anexar os PDFs de cada norma e abri-los dentro do sistema.'],
    c: [
      ['Adicionar uma norma', ['Clique em <b>Nova norma</b>.', 'Preencha o nome, a edição, os prazos e a ação.', 'Clique em <b>Guardar</b>.']],
      ['Adicionar requisitos', ['Na linha da norma, clique no botão dos requisitos (<b>Gerir</b>).', 'Clique em <b>Novo requisito</b> e preencha o código e o texto.', 'Volte com <b>← Voltar às normas</b>.']],
      ['Anexar o PDF de uma norma', ['Na linha da norma, em <b>Adicionar PDF</b>, escolha o ficheiro.']]
    ],
    d: ['Os requisitos criados aparecem para marcar nos documentos e na Matriz de conformidade.']
  },

  /* ---------------------------------------------------------------- MÁQUINAS */
  {
    id: 'equ-hoje',
    g: 'maq',
    t: 'Equipamentos › Execuções',
    sec: 'maq',
    ver: () => podeVer('equ'),
    r: 'O que precisa de atenção agora: intervenções preventivas <b>em atraso</b>, <b>para hoje</b> e a vencer nos próximos dias, intervenções em curso e equipamentos sem data de início.',
    u: ['Filtrar por <b>situação</b>: <b>Pendentes</b> (atraso, hoje e a vencer), <b>Só em atraso</b> ou <b>Concluídos</b> (as intervenções já feitas, das mais recentes para as mais antigas; a pesquisa e os filtros de equipamento, setor e responsável também valem aí).', 'Ver cada equipamento num cartão <b>expansível</b>: o cabeçalho mostra o total de intervenções preventivas a tratar (e quantas em atraso); clique para ver a lista — abrir um cartão recolhe o anterior.', '<b>Pesquisar</b> por máquina, marca, intervenção preventiva…; as máquinas aparecem por código, do menor para o maior — o botão <b>Ordem</b> inverte.', 'Filtrar por equipamento, setor ou responsável.', 'Escolher com quantos dias de antecedência avisar («Avisar com N dias»).', 'Abrir a ficha de um equipamento a partir da lista.', 'Registar uma intervenção.'],
    c: [
      ['Registar uma intervenção do plano', ['Abra o equipamento (clique nele) e escolha <b>Registar intervenção</b>.', 'Escolha <b>quem executa</b> (só pessoas cadastradas) e marque as intervenções preventivas que vai fazer (vêm todas desmarcadas) e clique em <b>Iniciar</b>: abre-se logo a folha de manutenção e o cronómetro arranca. Se clicar em <b>Voltar</b>, a intervenção fica <b>em aberto</b> (aba Hoje › Em curso) para continuar depois; só quem a iniciou e os administradores a veem.', 'Quando acabar, clique em <b>Terminar</b>, marque o que foi feito, junte notas e <b>materiais</b> (ou «não foi utilizado material»).', 'Confirme a duração e grave: a data da última intervenção preventiva passa a ser a de hoje.']],
      ['Registar uma avaria ou reparação (Intervenção Corretiva)', ['Na ficha do equipamento, clique em <b>＋ Intervenção Corretiva</b>.', 'Escolha o tipo (Avaria, Reparação, Outra) e descreva.', 'O cronómetro arranca sozinho e fica «em curso» até a terminar. Quem tem a permissão «editar o tempo» também pode indicar a duração em <b>horas e minutos</b> (as horas podem passar de 24) e a intervenção fica logo concluída.']],
      ['Corrigir o tempo de uma intervenção', ['O tempo conta-se sozinho (sem as pausas). Quem tem a permissão <b>«Indicar ou corrigir o tempo das intervenções»</b> vê os campos <b>h</b> e <b>min</b> ao terminar ou ao editar a intervenção e pode acertá-los.', 'Sem essa permissão o tempo aparece só para leitura. O administrador dá a permissão em Configurações › Pessoas e acessos › Máquinas.']]
    ],
    d: ['As cores seguem o semáforo: vermelho = em atraso, amarelo = vence em breve, verde = em dia (a janela define-se em Configurações › Aparência).', 'Equipamentos inativos não geram avisos nem aceitam intervenções.']
  },
  {
    id: 'equ-eq',
    g: 'maq',
    t: 'Cadastros › Equipamentos (lista e ficha)',
    sec: 'maq',
    ver: () => podeVer('equ'),
    r: 'Cadastro de todas as máquinas, com <b>foto</b>, plano de intervenções preventivas, histórico, ficheiros (manuais, certificados) e folha de manutenção.',
    u: ['Pesquisar e <b>filtrar nos cabeçalhos</b> das colunas.', 'Criar e editar equipamentos, com foto.', 'Na ficha: editar o plano, ver o histórico das datas, anexar ficheiros e ver a folha de manutenção.', 'Imprimir o <b>relatório</b> do equipamento ou exportar tudo para Excel.'],
    c: [
      ['Criar um equipamento', ['Em <b>Equipamentos</b>, clique em <b>Novo equipamento</b>.', 'Preencha o código (único) e o <b>nome</b> (obrigatórios), a marca, a série, o local, o setor e o responsável.', 'Opcionalmente escolha uma <b>foto</b>.', 'Clique em <b>Guardar</b>. Depois abra a ficha para montar o plano.']],
      ['Montar o plano de intervenções preventivas', ['Abra a ficha do equipamento.', 'Em «Acrescentar intervenção preventiva…», escolha a intervenção preventiva e clique em <b>Acrescentar</b> (ou use <b>Copiar plano de…</b> outro equipamento).', 'Indique a periodicidade e a <b>data da última</b> de cada uma.', 'Clique em <b>Guardar plano</b>.']],
      ['Consultar o histórico das intervenções preventivas', ['Na ficha, veja <b>Histórico de intervenções preventivas</b>: sempre que a data da última muda, a anterior fica guardada ali (com quem alterou e quando).']],
      ['Ver a foto maior', ['Clique na miniatura da foto, ao lado dos botões da ficha.', 'No visualizador pode ampliar, <b>Descarregar</b> ou abrir noutra janela.']]
    ],
    d: ['Um equipamento com intervenções registadas não se apaga: ponha-o <b>Inativo</b>.', 'Equipamentos apagados vão para a Reciclagem e podem ser restaurados (com plano, foto, ficheiros e histórico).', 'Depois da carga inicial, corrija as datas «última» de cada ficha — senão quase tudo aparece em atraso.']
  },
  {
    id: 'equ-reg',
    g: 'maq',
    t: 'Equipamentos › Intervenções',
    sec: 'maq',
    ver: () => podeVer('equ'),
    r: 'Lista o que foi feito num dia, por quem e durante quanto tempo, e o tempo total gasto em cada equipamento.',
    u: ['Escolher o dia.', 'Ver o total por pessoa e o tempo total por equipamento (por ano).', 'Filtrar nos cabeçalhos das colunas.'],
    c: [['Ver o que foi feito num dia', ['Abra <b>Intervenções</b>.', 'Escolha o dia no campo <b>Dia</b>.', 'Use os filtros por baixo dos títulos (Quem, Equipamento, Intervenção).']]],
    d: ['Quem tem a permissão «Apagar intervenções já concluídas» (ou a gestão completa) pode apagar um registo concluído (✕). O registo vai para a Reciclagem.']
  },
  {
    id: 'equ-mx',
    g: 'maq',
    t: 'Equipamentos › Matriz',
    sec: 'maq',
    ver: () => podeVer('equ'),
    r: 'Cruza as <b>intervenções preventivas</b> com os <b>equipamentos</b> que as têm no plano e a periodicidade de cada uma.',
    u: ['Pesquisar uma intervenção preventiva.', 'Alternar entre <b>lista</b> e <b>grelha</b>.', 'Clicar num equipamento (ou no seu código na grelha) para abrir o cadastro.'],
    c: [['Ver que máquinas têm uma intervenção preventiva', ['Abra <b>Matriz</b>.', 'Escreva parte do nome em «Procurar intervenção preventiva».', 'Abra «Ver equipamentos e periodicidade» e clique no equipamento para ir à ficha.']]],
    d: ['Útil para confirmar que uma intervenção preventiva nova foi acrescentada a todas as máquinas certas.']
  },
  {
    id: 'equ-tp',
    g: 'maq',
    t: 'Cadastros › Tipos de intervenção preventiva',
    sec: 'maq',
    ver: () => podeVer('equ'),
    r: 'Catálogo das intervenções preventivas que se podem pôr nos planos (ex.: «Mudança de óleo hidráulico»).',
    u: ['Acrescentar, renomear e ativar/desativar intervenções preventivas (quem tem a permissão de tipos de intervenção preventiva).', 'Ver em quantos equipamentos cada uma está.', 'Filtrar nos cabeçalhos.'],
    c: [
      ['Criar uma intervenção preventiva', ['Em <b>Cadastros › Tipos de intervenção preventiva</b>, escreva o texto em «Nova intervenção preventiva» e clique em <b>Acrescentar</b>.', 'Depois acrescente-a ao plano dos equipamentos (na ficha de cada um).']],
      ['Desativar uma intervenção preventiva', ['Clique em <b>Editar</b>, ponha o estado em <b>Inativa</b> e grave.']]
    ],
    d: ['Mudar o texto não altera o histórico (cada intervenção guarda o texto da altura).', 'Uma intervenção preventiva que está no plano de algum equipamento não se apaga: ponha-a Inativa.']
  },

  {
    id: 'equ-mat',
    g: 'maq',
    t: 'Materiais',
    sec: 'maq',
    ver: () => podeVer('equ'),
    r: 'Cadastro dos materiais usados nas intervenções (óleo, parafusos, correias…), com <b>stock</b>, unidade de medida e <b>unidades de conversão</b> (ex.: 1 caixa = 100 un).',
    u: ['Criar materiais com unidade e quantidade em stock.', 'Escolher o fornecedor de cada material (Cadastros › Fornecedores). No material, o botão <b>＋</b> ao lado do fornecedor cadastra um novo sem sair da ficha.', 'Definir conversões: quantas unidades tem uma caixa, uma palete…', 'Ver o stock, também convertido (ex.: 290 un = 2,9 cx).', 'Inativar ou apagar materiais (quem tem a permissão de materiais).', 'Classificar por <b>família</b> e <b>grupo</b> (o grupo pertence à família), com código, fornecedor, localização, custo unitário e stock mínimo.', 'Registar <b>entradas</b> e <b>ajustes</b> de stock e consultar o histórico em <b>Movimentos</b>.', 'Ver o <b>Consumo</b> por período, material, equipamento, família ou grupo, com custo e exportação para Excel.', '<b>Importar Excel</b> com modelo padrão (botão «Importar Excel»).', 'Definir <b>materiais habituais</b> por intervenção preventiva ou equipamento: aparecem como sugestões ao concluir a intervenção.'],
    c: [
      ['Cadastrar um material com caixa', ['Na aba <b>Materiais</b>, clique em <b>Novo material</b>.', 'Escreva o nome, escolha a <b>unidade</b> (ex.: Unidade) e a quantidade em stock.', 'Em <b>Unidades de conversão</b>, clique em «＋ Unidade de conversão», escolha <b>Caixa</b> e indique quantas unidades contém (ex.: 100).', 'Grave.']],
      ['Dar baixa de material numa intervenção', ['Ao registar uma intervenção, em <b>Materiais utilizados</b> escolha o material do cadastro.', 'Escolha a unidade — a base (ex.: un) ou a de conversão (ex.: cx) — e a quantidade.', 'Ao concluir, o stock desce: 2 caixas de 100 un baixam 200 un.']]
    ],
    d: ['Quando o stock fica negativo, quem trata dos materiais recebe um aviso «Stock negativo» nas notificações.', 'Stock negativo: em Máquinas › Avisos escolha entre permitir, avisar (pede confirmação) ou bloquear.', 'Para o material aparecer na intervenção tem de estar <b>Ativo</b>. «Outro (não cadastrado)» regista o nome em texto livre, sem mexer no stock.', 'O stock pode ficar negativo se faltar registar entradas: corrija a quantidade no material.', 'Apagar uma intervenção concluída devolve os materiais ao stock; restaurá-la da Reciclagem volta a dar baixa.']
  },
  {
    id: 'equ-un',
    g: 'maq',
    t: 'Cadastros › Unidades',
    sec: 'maq',
    ver: () => podeVer('equ'),
    r: 'Unidades de medida usadas nos materiais: unidade, litro, metro, caixa, palete…',
    u: ['Criar, renomear, inativar e apagar unidades.', 'Ver em quantos materiais cada unidade é usada.'],
    c: [['Criar uma unidade', ['Em <b>Cadastros › Unidades</b>, clique em <b>Nova unidade</b>.', 'Escreva o nome (ex.: Caixa) e a abreviatura (ex.: cx) e grave.']]],
    d: ['Uma unidade em uso (como unidade ou conversão de um material) não se apaga: ponha-a Inativa.', 'Já vêm criadas unidade, litro, mililitro, quilograma, grama, metro, caixa e embalagem.']
  },
  {
    id: 'equ-rel',
    g: 'maq',
    t: 'Relatórios',
    sec: 'maq',
    ver: () => podeVer('equ'),
    r: 'Crie os seus próprios <b>relatórios em folha</b> (A4, A5, A3 ou qualquer tamanho), escolhendo onde fica cada campo, imagem e linha.',
    u: [
      'Criar, editar, duplicar e apagar modelos de relatório (quem tem «Pode editar» em Relatórios).',
      'Gerar o relatório com os dados atuais, filtrar na hora, imprimir ou guardar em PDF, e exportar para Excel.'
    ],
    c: [
      ['Montar um relatório em folha com colunas', ['Clique em <b>＋ Novo relatório (folha)</b>.', 'Em «Colunas», escolha o campo e clique em <b>＋ Coluna</b>: cria o título e o valor. <b>↔ Ajustar à largura</b> reparte as colunas pela folha.', 'Para agrupar (ex.: por família de material) escolha «Agrupar»; os totais vão no <b>Rodapé do grupo</b> e no <b>Resumo</b>.', 'Imagens (logótipo), linhas e retângulos ficam nos botões «Elementos».']],
    ],
    d: ['O QR de um material leva «SGQ:M:código» e o de um equipamento «SGQ:E:código»; o código de barras leva só o código. Materiais sem código usam «M» + número.', 'Um material precisa de <b>código</b> para o código de barras ser legível por outros sistemas: preencha-o no cadastro.', 'Folha A4 tem margem de 10 mm; etiquetas usam a área toda. Use <b>Ctrl+Z</b> / <b>Ctrl+Y</b> para desfazer e refazer, <b>Ctrl+D</b> para duplicar e <b>Delete</b> para remover.', 'Só vê os dados (Materiais, Equipamentos…) quem tem acesso ao respetivo cadastro.']
  },

  /* ---------------------------------------------------------------- NÃO CONFORMIDADES E AÇÕES */
  {
    id: 'nc',
    g: 'nc',
    t: 'Não conformidades e ações: visão geral e registos',
    sec: 'nc',
    ver: () => podeSecao('nc'),
    r: 'Este módulo guarda as <b>não conformidades</b>, as <b>reclamações</b> (de clientes e a fornecedores), as <b>ações de melhoria</b> e as <b>alterações de obra</b>. Cada registo tem uma ficha com fases: identificação, ocorrência, correção, causas, ações, eficácia, resposta (nas reclamações) e fecho. O <b>Painel</b> mostra o que está em aberto ou em atraso; <b>Registos</b> e <b>Ações</b> são as listas; <b>Custos</b> soma o que cada registo custou. O histórico de alterações está na <b>Auditoria</b>; os registos arquivados veem-se em Registos, marcando «só arquivados».',
    u: ['Abrir um registo novo, preencher as fases e gravar (a referência seguinte, como 26_08, já vem sugerida).', 'Filtrar os registos por tipo, ano, estado, departamento ou texto, escolher as <b>colunas</b> e guardá-las como <b>cenário</b>.', 'Marcar uma ação como concluída hoje, direto na lista de Ações.', 'Fechar e arquivar registos (quem tem acesso a «Eficácia e fecho»).', 'Importar o histórico de um Excel ou do programa anterior.'],
    c: [
      ['Criar um registo', ['Em <b>Registos</b>, clique em <b>＋ Novo registo</b>.', 'Escolha o <b>tipo</b>: os campos mudam conforme o tipo.', 'Preencha Identificação e Ocorrência (campos com <b>*</b> são obrigatórios para criar o registo) e clique em <b>Guardar</b>.', 'Depois volte à ficha para juntar causas, ações e as restantes fases. O número junto a cada fase mostra o que falta.']],
      ['Concluir uma ação', ['Em <b>Ações</b>, clique em <b>✔ Concluir hoje</b> na linha da ação (ou, na ficha, preencha a data de conclusão).', 'O estado passa a «Concluída no prazo» ou «Concluída fora do prazo».']],
      ['Fechar um registo', ['Abra o registo (precisa de «Eficácia e fecho») e preencha a fase <b>Eficácia</b> com a decisão.', 'Com todas as ações concluídas, o registo fica «Pronta a fechar». Clique em <b>✔ Fechar registo</b>.']]
    ],
    d: ['Um registo está <b>Atrasado</b> se tiver uma ação com o prazo vencido ou a verificação de eficácia por fazer fora do prazo. «Fechada fora do prazo» indica que houve ação ou verificação concluída depois do prazo.', 'Os registos importados de um Excel antigo só com identificação ficam como «Histórico» e podem ser completados mais tarde.']
  },
  {
    id: 'nc-cfg',
    g: 'nc',
    t: 'Não conformidades e ações: configuração e importação',
    sec: 'nc',
    ver: () => podeSecao('nc') && podeVer('nccfg'),
    r: 'Em <b>Configuração</b> define-se o que as fichas oferecem: os <b>tipos de registo</b>, as <b>listas de opções</b> (departamentos, causas 6M, tipos de ação…) e os <b>campos</b> (ordem, obrigatório e em que tipos aparecem). Também se cria campos novos e, com a opção «importar registos», importa-se dados antigos.',
    u: ['Criar, renomear, desativar tipos de registo.', 'Editar as opções das listas (uma por linha).', 'Mudar a ordem dos campos, marcar quais são obrigatórios e escolher em que tipos aparecem.', 'Criar campos novos (texto, texto longo, data ou número).', 'Importar registos de um Excel do controlo de registos, de uma cópia do programa anterior (.sqlite) ou de um .json, com pré-visualização.'],
    c: [
      ['Esconder um campo num tipo', ['Em <b>Campos e fases</b>, desmarque o tipo na coluna «Aparece em».', 'Clique em <b>Guardar configuração</b>.']],
      ['Importar registos antigos', ['Em <b>Importar registos</b>, escolha o ficheiro.', 'Confira a pré-visualização (novos e já existentes).', 'Clique em <b>Importar só os novos</b>. Nada é duplicado: a referência é a chave.']]
    ],
    d: ['Um tipo que já tem registos não se apaga; desative-o. Os campos do programa também não se apagam, só se escondem.']
  },
  /* ---------------------------------------------------------------- RMM */
  {
    id: 'rmm',
    g: 'rmm',
    t: 'RMM: visão geral e lista',
    sec: 'rmm',
    ver: () => podeSecao('rmm'),
    r: 'O <b>RMM</b> (recursos de monitorização e medição) controla os RMMs que precisam de verificação: quando foram calibrados, até quando valem e quais <b>não podem ser usados</b>. As abas são <b>Painel</b>, <b>RMM</b> (a lista de RMMs), <b>Verificações</b>, <b>Cadastros</b>, <b>Relatórios</b> (inclui plano anual e etiquetas) e <b>Administração</b> (cada pessoa só vê as que tem permissão).',
    u: ['Ver no <b>Painel</b> o que está em dia, a vencer, vencido ou sem verificação, e clicar num cartão para ver só esses RMMs.', 'Pesquisar e filtrar os <b>RMMs</b> (estado, tipo, detentor) e abrir a ficha: dados, verificações, ficheiros e movimentos.', 'O <b>detentor</b> de cada RMM é uma pessoa do cadastro (Configurações › Pessoas).', 'Marcar as caixas à esquerda para <b>🖨 imprimir só os selecionados</b> (relatório ou etiqueta) ou <b>✎ editar vários de uma vez</b>. Clicar no cabeçalho de uma coluna para <b>ordenar</b> (clicar de novo inverte) e usar <b>⚙ Colunas</b> para escolher e ordenar as colunas (família, grupo, padrão de referência, certificado…). Em <b>Relatórios</b> desenhar o plano anual e as <b>etiquetas</b> «CALIBRADO» como quiser.'],
    c: [
      ['Criar um RMM', ['Em <b>RMMs</b>, clique em <b>＋ Novo RMM</b>.', 'Preencha o código e a designação (o código seguinte já vem sugerido) e, se souber, o tipo, o detentor, se é verificação interna ou externa e a periodicidade.', 'Abra a ficha para completar o padrão usado e o critério de aceitação.']],
      ['Ver o que não pode ser usado', ['No <b>Painel</b>, o aviso a vermelho mostra quantos RMMs estão vencidos, não conformes ou sem verificação. Clique em <b>Ver lista</b>.', 'Estes RMMs não devem ser usados até serem calibrados.']],
      ['Passar um RMM a outra pessoa', ['Abra a ficha e vá a <b>Movimentos</b>.', 'Escolha <b>Troca</b> ou <b>Atribuição</b>, a pessoa de destino e <b>Registar movimento</b>: o detentor muda e fica o histórico.']]
    ],
    d: ['Os estados «Em dia», «A vencer» (faltam até X dias) e «Urgente» dependem dos prazos definidos em Administração › Alertas e prazos.', 'Um RMM com verificação <b>não aprovada</b> passa sozinho a «Fora de serviço».']
  },
  {
    id: 'rmm-cal',
    g: 'rmm',
    t: 'RMM: registar verificações',
    sec: 'rmm',
    ver: () => podeSecao('rmm'),
    r: 'Em <b>Verificações</b> registam-se as verificações <b>internas</b> (com um padrão e leituras), <b>externas</b> (certificado de um laboratório) e <b>verificações</b>. O sistema calcula o erro e diz «Aprovado» ou «Não aprovado» à medida que escreve as leituras.',
    u: ['Criar uma verificação a partir de um RMM, guardar como <b>rascunho</b> e <b>concluir e assinar</b>.', 'Anexar certificados e relatórios, e imprimir o registo.', 'Anular (com motivo) uma verificação concluída, se tiver essa permissão.'],
    c: [
      ['Registar uma verificação interna', ['Em <b>Verificações</b>, clique em <b>＋ Nova verificação</b> e escolha o RMM (ou use <b>Nova verificação</b> na ficha).', 'Confirme o padrão e o critério, escolha o executante (uma pessoa do cadastro) e escreva as leituras: o erro e o resultado aparecem na hora.', 'Clique em <b>Concluir e assinar</b>. A próxima data vem calculada pela periodicidade; se a mudar, justifique.']],
      ['Quando o resultado é não aprovado', ['É obrigatório registar a <b>ação tomada</b> e a <b>análise de impacto</b> nas medições anteriores.', 'O RMM passa a «Fora de serviço» automaticamente.']]
    ],
    d: ['Um registo concluído é definitivo: só se anula, com motivo, e fica na auditoria.', 'O padrão tem de ter verificação válida na data; senão não se pode concluir (só quem tem a permissão «anular e forçar» pode forçar, com justificação).']
  },
  {
    id: 'rmm-adm',
    g: 'rmm',
    t: 'RMM: critérios, plano e administração',
    sec: 'rmm',
    ver: () => podeSecao('rmm'),
    r: 'Em <b>Cadastros</b> ficam as <b>famílias e grupos</b> do RMM (separados dos de Máquinas), os tipos de RMM e os <b>critérios</b> que dizem quando uma verificação é aprovada (limite, regra e fonte), com versões. Em <b>Administração</b> definem-se os prazos e avisos, liga-se a <b>Pessoas</b>; a auditoria está em <b>Configurações › Auditoria</b>.',
    u: ['Criar uma nova <b>versão</b> de um critério (a antiga fica guardada) e <b>confirmar a revisão</b> periódica.', 'Definir os <b>Tipos</b> de RMM e a periodicidade sugerida.', 'Ligar os nomes antigos de detentores às <b>Pessoas</b> do cadastro.', '<b>Importar de Excel</b> RMMs, verificações, critérios e tipos, com a planilha modelo.', 'Ver a auditoria do RMM.'],
    c: [
      ['Importar dados de uma planilha Excel', ['Em cada aba (<b>Critérios e tipos</b>, <b>RMMs</b>, <b>Verificações</b>) clique em <b>Modelo Excel</b> e preencha a planilha: uma linha por registo, colunas com * obrigatórias.', 'Importe por esta ordem: tipos e critérios, RMMs, verificações.', 'Clique em <b>Importar Excel</b>, escolha o ficheiro e confira a lista: Nova, Atualizada, Já existe ou Erro. Linhas com erro ficam de fora.', 'Clique em <b>Importar N linhas</b> para gravar.']],
      ['Dar acesso a alguém', ['As permissões do RMM definem-se em <b>Configurações › Pessoas e acessos › Utilizadores</b> (ou Perfis): escolha a secção RMM e o nível de cada módulo.', 'Os alertas diários vão para quem edita o RMM e para cada detentor, nas Notificações (o sino).']]
    ],
    d: ['A conta tem de estar ligada a uma pessoa para receber os avisos.', 'A auditoria completa está em Configurações › Auditoria (secção RMM).']
  },

  /* ---------------------------------------------------------------- SOLDADURA */
  {
    id: 'sol',
    g: 'sol',
    t: 'Soldadura: visão geral',
    sec: 'sol',
    ver: () => podeSecao('sol'),
    r: 'A <b>Soldadura</b> controla os <b>certificados dos soldadores</b>: quando vence o certificado externo, quando é preciso <b>revalidar internamente</b> (de 6 em 6 meses, até ao vencimento) e <b>em que EPS</b> cada soldador está habilitado. As abas, da esquerda para a direita, seguem o trabalho de todos os dias: <b>Painel</b> (o que exige atenção), <b>Certificados</b>, <b>Validações</b>, <b>EPS e habilitados</b>, <b>Dados a corrigir</b>, <b>Relatórios</b> e <b>Administração</b>.',
    u: [
      '<b>Dois prazos por certificado.</b> O <b>externo</b> (data de vencimento do certificado, dado por entidade ou examinador) e o <b>interno</b> (revalidação feita na empresa: última validação + 6 meses). Cada um tem o seu estado: <span class="mn-c r">vencido</span> · <span class="mn-c a">a vencer</span> · <span class="mn-c v">em dia</span>.',
      '<b>Versões.</b> Quando um certificado é renovado cria-se uma <b>nova versão</b>: a anterior fica no histórico, só de consulta (estado «substituído»).',
      '<b>Habilitação.</b> Um certificado em vigor habilita o soldador nas EPS que ele cobre (processo, junta, posição, espessura). Se o certificado vence, a habilitação deixa de contar.',
      '<b>Alertas.</b> Os avisos de vencimento chegam às Notificações (e a quem estiver escolhido em Administração › Alertas e prazos).'
    ],
    c: [
      ['Dar acesso a alguém', ['Em <b>Configurações › Pessoas e acessos</b> escolha a secção Soldadura e os níveis de <b>Soldadura</b> (certificados), <b>relatórios</b> e <b>administração</b>.', 'As opções extra «criar certificados» e «apagar certificados e ficheiros» são separadas: sem elas a pessoa edita, mas não cria nem apaga.']]
    ],
    d: ['Clique em qualquer cartão ou número para abrir a lista já com o filtro certo.', 'Tudo o que se apaga vai para a <b>Reciclagem</b> (Administração › Reciclagem) e pode ser restaurado.', 'O botão <b>?</b> de cada aba (ou a tecla <kbd>F1</kbd>) abre a ajuda dessa aba.']
  },
  {
    id: 'sol-pn',
    g: 'sol',
    t: 'Soldadura › Painel',
    sec: 'sol',
    ver: () => podeSecao('sol'),
    r: 'O <b>Painel</b> mostra, de relance, o que precisa de atenção: certificados vencidos ou a vencer, EPS sem ninguém habilitado e dados por corrigir. <b>Tudo é clicável</b>: ao clicar abre a lista já filtrada.',
    u: [
      '<b>Cartões:</b> soldadores, certificados em prazos, <b>externos vencidos</b>, <b>revalidações internas em atraso</b>, externos a vencer, revalidações a vencer, <b>EPS sem soldador habilitado</b> e <b>dados a corrigir</b>. Vermelho = em atraso, âmbar = a vencer.',
      '<b>Vencimentos dos próximos 12 meses:</b> gráfico com «em atraso» e um grupo de barras por mês (externos e revalidações internas).',
      '<b>Validades:</b> vencidas / a vencer / em dia, com os dias de aviso definidos em Administração › Alertas e prazos.',
      '<b>Lista dos mais urgentes</b> (os 8 primeiros) com ligação para a lista completa; clique numa linha para abrir o certificado.',
      '<b>EPS sem soldador habilitado:</b> botões com o nº de cada EPS; clique numa para a abrir.'
    ],
    c: [
      ['Ver só o que está vencido', ['No Painel clique no cartão <b>Externos vencidos</b> (ou em <b>Revalidações internas em atraso</b>).', 'Abre-se <b>Certificados › Prazos</b> já filtrado: abra cada certificado e registe a validação ou crie a nova versão.']]
    ],
    d: ['Os estados calculam-se à <b>data de referência</b> (por omissão, hoje). Em Certificados › Prazos pode escolher outra data para simular («e se daqui a 3 meses?»).']
  },
  {
    id: 'sol-ce',
    g: 'sol',
    t: 'Soldadura › Certificados',
    sec: 'sol',
    ver: () => podeSecao('sol'),
    r: 'Aqui estão todos os <b>certificados</b>. Há três vistas: <b>Prazos</b> (o que vence e quando), <b>Por soldador</b> (um soldador, vários certificados) e <b>Lista completa</b> (todos, com todas as colunas). Cada lista tem filtros por estado, pesquisa, escolha de colunas (⚙), exportação e paginação.',
    u: [
      '<b>＋ Novo certificado:</b> cria o certificado (soldador, nº do certificado, processo, junta, posições, execução do ensaio e vencimento).',
      '<b>Clicar numa linha</b> abre a ficha: dados, ficheiros, validações, histórico de versões e <b>histórico de alterações</b> (quem mudou o quê, com o valor de antes e de depois).',
      '<b>Nova versão</b> (renovação), <b>Editar</b> (corrigir um engano), <b>Apagar</b> (vai para a Reciclagem).',
      '<b>Anexos:</b> o PDF do certificado e as imagens da qualificação (PDF ou imagem); em «Outros anexos» também Word, Excel e PowerPoint. O tipo é conferido pelo conteúdo; máximo 25 MB por ficheiro e 60 por certificado.',
      '<b>⬇ Exportar CSV</b> e <b>Exportar lista</b> (só o que está filtrado).'
    ],
    c: [
      ['Novo certificado', ['Clique em <b>＋ Novo certificado</b>. Escolha a <b>pessoa</b> do cadastro (o nome e o nº do soldador seguem o cadastro) ou escreva-os.', 'Preencha o nº do certificado, processo(s), junta(s), posições, a <b>data de execução do ensaio</b> e o <b>vencimento</b>. Os campos com * são obrigatórios.', 'Opcionalmente anexe o PDF. Clique em <b>Criar certificado</b>: as validações internas de 6 em 6 meses até ao vencimento ficam registadas.']],
      ['Renovar ou revalidar um certificado', ['Abra o certificado e clique em <b>Nova versão</b>.', 'Altere as datas e o que mudou e escreva o <b>motivo</b> (obrigatório).', 'A versão anterior fica no histórico, só de consulta; o PDF novo liga-se à versão nova.']],
      ['Corrigir um engano de escrita', ['Abra o certificado e clique em <b>Editar</b> (só a versão em vigor).', 'Corrija o dado e guarde: a alteração fica no <b>histórico de alterações</b> com o valor de antes e de depois.', 'Se aparecer «foi alterado por outra pessoa», a ficha recarrega: confirme o que escreveu e repita.']],
      ['Anexar o PDF de um certificado', ['Abra o certificado e, em <b>PDF e ficheiros</b>, clique em <b>Anexar</b>.', 'Escolha o PDF ou a imagem; o ficheiro fica ligado ao certificado, mesmo quando há novas versões.']]
    ],
    d: ['As datas de <b>última validação</b> e <b>próxima validação</b> não se escrevem na ficha: atualizam-se sozinhas quando se regista uma validação.', 'Desmarque «Controlar a revalidação interna» num certificado em arquivo para ele deixar de gerar avisos.', 'Apagar um certificado com versões ou ficheiros pede o número do certificado para confirmar; as validações e o histórico vão com ele para a Reciclagem e voltam ao restaurar.', 'A data de execução e a última validação não podem estar no futuro, nem a validação ser anterior ao ensaio.']
  },
  {
    id: 'sol-va',
    g: 'sol',
    t: 'Soldadura › Validações',
    sec: 'sol',
    ver: () => podeSecao('sol'),
    r: 'O registo de todas as <b>validações</b>, em duas vistas: <b>Internas</b> (revalidação feita na empresa, de 6 em 6 meses) e <b>Externas</b> (nova validade dada por entidade ou examinador).',
    u: [
      '<b>＋ Registar validação interna / externa:</b> escolha o certificado, a data e (se for externa) a nova validade.',
      'Cada registo atualiza as datas do certificado: a <b>última validação</b> e a <b>próxima</b> (interna) ou o <b>vencimento</b> (externa).',
      '<b>Anular</b> uma validação registada por engano: se era a única do seu tipo, o certificado volta às datas que tinha antes.'
    ],
    c: [
      ['Registar uma revalidação interna', ['Na vista <b>Internas</b> clique em <b>＋ Registar validação interna</b>.', 'Escolha o certificado e a data em que foi feita (não pode ser anterior à execução do ensaio nem estar no futuro).', 'Guarde: a «próxima validação» passa a ser 6 meses depois.']],
      ['Registar uma validação externa', ['Na vista <b>Externas</b> clique em <b>＋ Registar validação externa</b>.', 'Indique a data e a <b>nova validade</b>: passa a ser o <b>vencimento</b> do certificado em vigor.', 'Para um certificado <b>novo</b> (outro nº) use <b>Nova versão</b> nos Certificados.']]
    ],
    d: ['Pode anexar um ficheiro (PDF ou imagem) a uma validação, na ficha do certificado.', 'Anular uma validação fica no histórico de alterações do certificado.']
  },
  {
    id: 'sol-ep',
    g: 'sol',
    t: 'Soldadura › EPS e habilitados',
    sec: 'sol',
    ver: () => podeSecao('sol'),
    r: 'Lista de todas as <b>EPS</b> (especificações de procedimento de soldadura) e de <b>quem está habilitado</b> em cada uma. Um soldador está habilitado se tiver um certificado em vigor que cubra o processo, a junta, a posição, os passes e a espessura da EPS.',
    u: [
      '<b>Lista padrão:</b> nº, nome, processos, junta, posição, espessuras, RQPS, versão, anexo e nº de habilitados. Filtros: <b>Com / Sem soldador habilitado</b>, <b>Sem anexo</b>, por junta.',
      '<b>Clicar numa EPS</b> abre-a: dados, imagem/anexo e a lista dos soldadores que a cobrem, com o estado de cada certificado (em dia, a expirar, vencido).',
      '<b>← Todas as EPS</b> volta à lista.',
      '<b>＋ Nova EPS</b>, <b>Editar</b> e <b>Apagar</b> (quem tem permissão).'
    ],
    c: [
      ['Saber quem pode soldar uma EPS', ['Abra <b>EPS e habilitados</b> e clique na EPS (ou na coluna Habilitados).', 'Veja a lista: só contam os certificados em dia ou a expirar; os vencidos aparecem mas não habilitam.']],
      ['Criar uma EPS', ['Clique em <b>＋ Nova EPS</b> e preencha o nº, o nome, os processos, a junta, a posição, as espessuras, o RQPS e a versão.', 'Anexe o PDF (ou imagem) da EPS e guarde.']]
    ],
    d: ['O cartão «EPS sem soldador habilitado» do Painel leva a esta lista já filtrada.', 'Nas EPS o anexo só aceita PDF ou imagem.']
  },
  {
    id: 'sol-co',
    g: 'sol',
    t: 'Soldadura › Dados a corrigir',
    sec: 'sol',
    ver: () => podeSecao('sol'),
    r: 'Lista das <b>diferenças</b> encontradas ao cruzar o registo de validações com os certificados e as notas da importação inicial. Serve para limpar enganos de escrita.',
    u: [
      'Lista padrão com <b>Origem</b> (cálculo das revalidações ou nota da importação), soldador, certificado e a diferença.',
      'Clique numa linha (ou em <b>Abrir</b>) para abrir o certificado.',
      'Filtros: <b>Cálculo das revalidações</b> e <b>Notas da importação</b>.'
    ],
    c: [
      ['Corrigir uma diferença', ['Abra a linha: abre-se o certificado.', 'Se foi um engano de escrita, use <b>Editar</b>; se foi uma renovação, crie uma <b>Nova versão</b>.', 'Quando a diferença desaparece, a linha sai da lista.']]
    ],
    d: ['O cartão «Dados a corrigir» do Painel mostra quantas diferenças existem.']
  },
  {
    id: 'sol-rel',
    g: 'sol',
    t: 'Soldadura › Relatórios',
    sec: 'sol',
    ver: () => podeSecao('sol'),
    r: 'Dois tipos de relatório: o <b>Relatório por período</b> e os <b>relatórios personalizados</b> dos certificados.',
    u: [
      '<b>Relatório por período:</b> escolha as datas (de / até) e, se quiser, um soldador. Mostra os certificados e validações do período e pode gerar um <b>ZIP com os PDFs</b>.',
      '<b>Relatórios personalizados:</b> desenhe as folhas, escolha os dados e gere o PDF. Há <b>3 modelos prontos</b> para começar.',
      '<b>Gerar</b> abre a pré-visualização para imprimir ou guardar em PDF.'
    ],
    c: [
      ['Relatório de um período', ['Escolha a data inicial e a final (a final não pode ser anterior à inicial) e, se quiser, o soldador.', 'Clique em <b>Gerar relatório</b>.', 'Imprima ou guarde em PDF; para os PDFs dos certificados use o ZIP.']],
      ['Criar o seu relatório', ['Na lista de relatórios clique em <b>Novo relatório</b> (ou copie um modelo pronto).', 'Escolha os dados e a ordem das colunas e guarde.', 'Clique em <b>Gerar</b>.']]
    ],
    d: ['O relatório por período recusa datas inválidas e períodos em que a data final é anterior à inicial.']
  },
  {
    id: 'sol-ad',
    g: 'sol',
    t: 'Soldadura › Administração',
    sec: 'sol',
    ver: () => podeVer('soladm'),
    r: 'Definições do módulo: <b>Alertas e prazos</b>, <b>Soldadores e pessoas</b>, <b>Cadastro de imagens</b> e <b>Reciclagem</b>.',
    u: [
      '<b>Alertas e prazos:</b> quantos dias antes avisar (externos e internos), se os avisos estão ligados e <b>quem os recebe</b>. A escolha das pessoas faz-se com <b>etiquetas e pesquisa</b>: escreva o nome, clique para juntar, ✕ para tirar. Sem ninguém escolhido, recebem as contas que editam a Soldadura ou a administram.',
      '<b>Criar os avisos agora:</b> cria já os avisos de hoje. Se já foram criados hoje, o programa pergunta se quer criar de novo.',
      '<b>Soldadores e pessoas:</b> liga cada soldador a uma pessoa do cadastro (o nome e o nº seguem o cadastro).',
      '<b>Cadastro de imagens:</b> liga em bloco as imagens da qualificação aos certificados, a partir de um .zip e de um .csv. Mostra o resultado <b>antes</b> de gravar e salta as imagens que já existem.',
      '<b>Reciclagem:</b> certificados, ficheiros, EPS e imagens apagados, para restaurar.'
    ],
    c: [
      ['Escolher quem recebe os avisos', ['Abra <b>Alertas e prazos</b>.', 'No quadro <b>Quem recebe</b> escreva o nome e clique na pessoa para a juntar (✕ para tirar).', 'Guarde.']],
      ['Restaurar um certificado apagado', ['Abra <b>Reciclagem</b>.', 'Marque o certificado e clique em <b>Restaurar</b>: voltam também as validações e o histórico.']]
    ],
    d: ['Os avisos são criados 1 vez por dia, de segunda a sexta, a partir das 07:00.']
  },
  /* ---------------------------------------------------------------- GESTÃO ESTRATÉGICA */
  {
    id: 'ge',
    g: 'ge',
    t: 'Gestão Estratégica: visão geral',
    sec: 'ge',
    ver: () => podeSecao('ge'),
    r: 'A <b>Gestão Estratégica</b> acompanha se a empresa está a cumprir os objetivos da qualidade. Liga quatro coisas: os <b>indicadores</b> (têm meta e resultado mensal), os <b>dados de base</b> (os números de que muitos indicadores se calculam), os <b>riscos e oportunidades</b> (SWOT) e a <b>revisão pela gestão</b> (o relatório anual). Trabalha sempre por <b>ano</b>.',
    u: [
      '<b>Fluxo normal:</b> cada responsável preenche os seus <b>dados de base</b> todos os meses → os indicadores calculam-se sozinhos → o <b>Painel</b> mostra quem cumpre a meta → no fim do ano faz-se a <b>revisão pela gestão</b> e <b>fecha-se o ano</b>.',
      '<b>Responsável:</b> cada indicador e cada dado de base tem um responsável, ligado a uma <b>Pessoa</b> do cadastro. É a essa pessoa que chegam os avisos do que falta preencher.',
      '<b>Meta:</b> cada indicador tem um sentido (maior ou menor é melhor) e uma meta; o estado é <span class="mn-c v">cumpre</span>, <span class="mn-c r">não cumpre</span> ou <span class="mn-c a">sem dados</span>.'
    ],
    c: [
      ['Dar acesso a alguém', ['Em <b>Configurações › Pessoas e acessos</b> escolha a secção Gestão Estratégica e os níveis de acesso (módulo, revisão pela gestão, relatórios, administração).', 'Para um responsável preencher os seus dados, ligue-o a uma Pessoa em <b>Administração › Responsáveis e Pessoas</b>.']]
    ],
    d: ['Apagar um risco ou um objetivo envia-o para a <b>Reciclagem</b>; indicadores, dados de base e processos só se desativam (o histórico mantém-se).', 'O botão <b>?</b> de cada aba (ou <kbd>F1</kbd>) abre a ajuda dessa aba.']
  },
  {
    id: 'ge-pn',
    g: 'ge',
    t: 'Gestão Estratégica › Painel',
    sec: 'ge',
    ver: () => podeSecao('ge'),
    r: 'O <b>Painel</b> resume o ano escolhido: a <b>eficácia do SGQ</b> (percentagem de indicadores que cumprem a meta), os indicadores por <b>processo</b>, os <b>objetivos gerais</b> e as <b>não conformidades</b> (vêm do módulo Não conformidades).',
    u: [
      '<b>Cartões:</b> eficácia do SGQ (verde a partir de 70%, âmbar a partir de 50%), indicadores que <b>cumprem</b>, que <b>não cumprem</b>, <b>sem dados</b> e os registos abertos/em atraso de NC. Clique num cartão para abrir a lista de indicadores já filtrada.',
      '<b>Por processo:</b> quantos indicadores cumprem e quantos não; clique num processo para ver os seus indicadores.',
      '<b>Semáforo de tendência:</b> verde (cumprem e não pioram), amarelo (a vigiar ou a recuperar) e vermelho.',
      '<b>Eficácia por ano</b> e <b>não conformidades por ano</b>, para ver a evolução.',
      'O <b>seletor de ano</b> muda o Painel inteiro.'
    ],
    c: [['Ver o que não cumpre', ['Clique no cartão <b>Não cumprem</b>.', 'Abre-se <b>Indicadores</b> já filtrado: abra cada indicador e veja os resultados e a meta.']]],
    d: ['Sem acesso ao módulo Não conformidades, essa parte do Painel mostra apenas um aviso.']
  },
  {
    id: 'ge-in',
    g: 'ge',
    t: 'Gestão Estratégica › Indicadores',
    sec: 'ge',
    ver: () => podeSecao('ge'),
    r: 'Lista de todos os <b>indicadores</b> do ano. Clique num para abrir a ficha: os <b>12 meses</b>, a meta, o resultado médio anual, o estado, um <b>gráfico</b> e os anexos.',
    u: [
      'Lista padrão: nº, nome, processo, responsável, meta, resultado, estado e tendência; filtros por estado, pesquisa, colunas (⚙) e exportação.',
      '<b>Ficha do indicador:</b> os meses marcados «calculado» vêm dos <b>Dados de base</b> e não se editam aqui; os restantes escrevem-se à mão por quem é responsável.',
      '<b>Alterações da meta e do cálculo:</b> histórico de tudo o que mudou na meta e nas fórmulas.',
      '<b>Anexos</b> do indicador (evidências).'
    ],
    c: [
      ['Lançar um resultado à mão', ['Abra o indicador e vá ao mês pretendido.', 'Escreva o valor e guarde: o resultado anual, o estado e a tendência atualizam-se.', 'Se o ano estiver fechado, só a administração do módulo pode alterar.']],
      ['Ver a evolução de um indicador', ['Abra o indicador: o gráfico mostra os resultados mensais e a meta.', 'Para comparar anos use a aba <b>Evolução e análise</b>.']]
    ],
    d: ['Indicador sem sentido de meta fica «a definir».', 'Só o responsável lança os resultados do seu indicador (ou quem tiver a opção de preencher os de qualquer responsável).']
  },
  {
    id: 'ge-da',
    g: 'ge',
    t: 'Gestão Estratégica › Dados de base',
    sec: 'ge',
    ver: () => podeSecao('ge'),
    r: 'Os <b>dados de base</b> são os números mensais de que os indicadores se calculam (por exemplo, nº de entregas, horas, reclamações). Cada responsável preenche os seus; os indicadores atualizam-se sozinhos.',
    u: [
      '<b>Preencher um mês:</b> escolha o mês e preencha de uma vez todos os seus dados. Só aparecem os dados que pode preencher.',
      '<b>Lista:</b> cada dado com o responsável, a unidade e os valores do ano; clique numa linha para abrir a ficha.',
      '<b>Volume de negócios de referência:</b> serve de base aos indicadores de crescimento e de carteira. Por omissão é a soma dos meses do ano anterior; pode ser definido à mão (deixe vazio ou 0 para voltar ao automático).'
    ],
    c: [
      ['Preencher os dados do mês', ['Clique em <b>Preencher um mês</b> e escolha o mês.', 'Escreva o valor de cada dado.', 'Guarde: os indicadores que dependem destes dados atualizam-se logo.']]
    ],
    d: ['Um dado usado no cálculo de um indicador não pode ser desativado.', 'Se faltar preencher, o responsável recebe um aviso (configurável em Administração › Avisos).']
  },
  {
    id: 'ge-ev',
    g: 'ge',
    t: 'Gestão Estratégica › Evolução e análise',
    sec: 'ge',
    ver: () => podeSecao('ge'),
    r: 'Compara os resultados de <b>todos os anos</b>: gráfico, quadro por ano, <b>tendência</b> (compara os dois últimos anos com dados) e <b>lacunas de dados</b>.',
    u: [
      'Escolha um indicador para ver o <b>gráfico</b> de todos os anos e o quadro por ano.',
      '<b>Tendência:</b> <span class="ge-ok">▲ melhora</span>, <span class="ge-ko">▼ piora</span> ou estável, conforme o sentido da meta.',
      '<b>Lacunas:</b> meses sem resultado, para saber o que falta preencher.'
    ],
    c: [['Perceber se um indicador está a melhorar', ['Abra <b>Evolução e análise</b> e escolha o indicador.', 'Veja a tendência e compare o último ano com o anterior no quadro por ano.']]],
    d: ['A tendência só se calcula com dois anos com dados.']
  },
  {
    id: 'ge-ri',
    g: 'ge',
    t: 'Gestão Estratégica › Riscos e oportunidades',
    sec: 'ge',
    ver: () => podeSecao('ge'),
    r: 'Análise <b>SWOT</b>: pontos fortes e fracos, oportunidades e ameaças. Nos riscos o <b>nível = probabilidade × severidade</b> (0 a 5 cada); o programa mostra <b>mapas de calor</b>.',
    u: [
      '<b>Mapas de calor</b> com a distribuição dos itens por probabilidade e severidade.',
      '<b>Lista:</b> referência, tipo, descrição, nível e medida; filtros e pesquisa.',
      '<b>Novo item / Editar / Apagar</b> (apagar vai para a Reciclagem).'
    ],
    c: [
      ['Registar um risco', ['Clique em <b>Novo item</b> e escolha o tipo (ponto fraco, ameaça, oportunidade, ponto forte).', 'Avalie a <b>probabilidade</b> e a <b>severidade</b>; o nível calcula-se.', 'Se o nível for 15 ou mais («não aceite») escreva a <b>medida</b>: é obrigatória.']]
    ],
    d: ['Pontos fortes não têm probabilidade nem severidade.', 'A medida dos riscos não aceites aparece na revisão pela gestão.']
  },
  {
    id: 'ge-rv',
    g: 'ge',
    t: 'Gestão Estratégica › Revisão pela gestão',
    sec: 'ge',
    ver: () => podeSecao('ge'),
    r: 'O relatório anual da <b>revisão pela gestão</b>. Os pontos 1 a 5 são gerados a partir dos dados do programa; os restantes escrevem-se aqui e guardam-se por ano. Sequência: contexto → riscos e oportunidades → objetivos → indicadores → registos → decisões.',
    u: ['Escolha o <b>ano</b>.', 'Edite os textos dos pontos manuais e as conclusões e clique em <b>Guardar</b>.', '<b>Descarregar PDF</b> com o relatório completo.'],
    c: [['Preparar a revisão do ano', ['Abra <b>Revisão pela gestão</b> e escolha o ano.', 'Confira os pontos automáticos e escreva os restantes e as decisões.', 'Guarde e descarregue o PDF.']]],
    d: ['Depois de o ano ser fechado, só a administração do módulo altera esta revisão.']
  },
  {
    id: 'ge-rel',
    g: 'ge',
    t: 'Gestão Estratégica › Relatórios',
    sec: 'ge',
    ver: () => podeSecao('ge'),
    r: 'Relatórios prontos e <b>os seus próprios</b>: indicadores por processo, indicadores fora da meta e riscos e oportunidades.',
    u: ['<b>Gerar</b> abre a pré-visualização para imprimir ou guardar em PDF.', '<b>Novo relatório:</b> escolha os dados, as colunas e a ordem.'],
    c: [['Gerar um relatório', ['Escolha o relatório e clique em <b>Gerar</b>.', 'Imprima ou guarde em PDF.']]],
    d: ['Sem a opção de exportar não se imprime nem se guarda em PDF.']
  },
  {
    id: 'ge-ad',
    g: 'ge',
    t: 'Gestão Estratégica › Administração',
    sec: 'ge',
    ver: () => podeVer('geadm'),
    r: 'Tudo o que define o módulo, em separadores: <b>Avisos</b>, <b>Indicadores e metas</b>, <b>Dados de base</b>, <b>Processos</b>, <b>Objetivos</b>, <b>Responsáveis e Pessoas</b>, <b>Histórico de metas e cálculos</b>, <b>Fecho do ano</b> e <b>Reciclagem</b>.',
    u: [
      '<b>Avisos:</b> o que avisar (dados por preencher, indicadores fora da meta, riscos sem medida, revisão a aproximar-se) e quem recebe. Os avisos criam-se às segundas-feiras e no dia do mês escolhido, a partir das 07:00.',
      '<b>Indicadores e metas / Dados de base / Processos / Objetivos:</b> cadastros. Indicadores apagados não existem: desative-os.',
      '<b>Responsáveis e Pessoas:</b> liga cada responsável a uma Pessoa para receber avisos e preencher os dados.',
      '<b>Histórico de metas e cálculos:</b> quem mudou o quê, quando, antes e depois. Não se edita nem se apaga: serve de prova nas auditorias.',
      '<b>Fecho do ano:</b> «congela» os resultados, os dados de base e a revisão pela gestão do ano. Reabrir pede um motivo e fica registado.'
    ],
    c: [
      ['Mudar uma meta ou criar um indicador', ['Em <b>Indicadores e metas</b> abra o indicador ou clique em <b>Novo indicador</b>.', 'Escolha o sentido (maior ou menor é melhor) e a meta; os indicadores sem fórmula escrevem-se à mão.', 'A alteração fica no histórico de metas e cálculos.']],
      ['Fechar o ano', ['Abra <b>Fecho do ano</b> e clique em <b>Fechar o ano</b> no ano pretendido.', 'Depois só a administração altera os dados desse ano; pode reabrir a qualquer momento, com motivo.']]
    ],
    d: ['O ano só deve ser fechado depois da revisão pela gestão.']
  },
  /* ---------------------------------------------------------------- ORÇAMENTAÇÃO */
  {
    id: 'orc',
    g: 'orc',
    t: 'Orçamentação: visão geral',
    sec: 'orc',
    ver: () => podeSecao('orc'),
    r: 'A <b>Orçamentação</b> faz os orçamentos de <b>fabrico e montagem de estruturas metálicas</b>. Cada orçamento tem linhas (estrutura em kg, revestimentos em m², caleiras, projeto, linhas livres) e o programa <b>calcula sozinho</b> os custos, a margem e o preço, com base nos <b>Parâmetros</b>. As abas: <b>Painel</b>, <b>Orçamentos</b>, <b>Parâmetros</b> (só com acesso a custos) e <b>Administração</b>.',
    u: [
      '<b>Estados:</b> <span class="mn-c z">Em elaboração</span> → <span class="mn-c b">Enviado</span> → <span class="mn-c v">Adjudicado</span> ou <span class="mn-c r">Não adjudicado</span>. «Substituído» é o estado de uma revisão antiga.',
      '<b>Orçamento fechado:</b> com qualquer estado que não seja «Em elaboração» o conteúdo fica bloqueado (só se muda o estado). Para alterar: <b>reabrir</b> (voltar a «Em elaboração», só quem pode criar orçamentos) ou criar uma <b>nova revisão</b>.',
      '<b>Revisões:</b> o mesmo Nº com revisão 0, 1, 2…; o Painel conta só a <b>última</b> de cada Nº.',
      '<b>Custos e margens</b> só os vê quem tem o acesso «Orçamentação: custos». Quem não tem vê apenas preços unitários e totais.'
    ],
    c: [
      ['Dar acesso a alguém', ['Em <b>Configurações › Pessoas e acessos</b> escolha a secção Orçamentação.', 'Níveis: <b>orçamentos</b> (ver/editar), <b>custos e parâmetros</b>, <b>administração</b>. Opções extra: <b>criar</b> orçamentos e revisões, <b>apagar</b> e <b>imprimir/exportar</b> o documento do cliente.']]
    ],
    d: ['Os custos nunca se guardam: calculam-se sempre a partir das linhas e dos Parâmetros. Por isso, se mudar um Parâmetro, os totais mudam; nos orçamentos já fechados aparece um aviso (⚠) com o total da altura.', 'O botão <b>?</b> de cada aba (ou <kbd>F1</kbd>) abre a ajuda dessa aba.']
  },
  {
    id: 'orc-pn',
    g: 'orc',
    t: 'Orçamentação › Painel',
    sec: 'orc',
    ver: () => podeSecao('orc'),
    r: 'O <b>Painel</b> mostra o estado dos orçamentos, os valores por estado e por ano e as validades a acabar. <b>Tudo é clicável</b>: abre a lista de orçamentos já filtrada (só a última revisão de cada Nº, que é o que o Painel conta).',
    u: [
      '<b>Cartões:</b> em elaboração, enviados (à espera de resposta), adjudicados, não adjudicados, a acabar a validade e validade acabada.',
      '<b>Valores (sem IVA):</b> nº e valor por estado; clique numa linha para ver esses orçamentos.',
      '<b>Por ano:</b> orçamentos, enviados, adjudicados, <b>% de adjudicação</b> e valor adjudicado; clique numa linha para ver esse ano, ou no nº de adjudicados.',
      '<b>Validade a acabar ou acabada:</b> orçamentos «Em elaboração» ou «Enviado» cuja validade acaba ou já acabou; clique para abrir.',
      '<b>Avisos no topo:</b> validades acabadas e orçamentos fechados com Parâmetros alterados.',
      '<b>Novo orçamento</b> (quem pode criar).'
    ],
    c: [['Ver os orçamentos de um ano', ['Na tabela <b>Por ano</b> clique na linha do ano.', 'Abre-se <b>Orçamentos</b> com o filtro desse ano.']]],
    d: ['A % de adjudicação = adjudicados ÷ (adjudicados + não adjudicados).']
  },
  {
    id: 'orc-lt',
    g: 'orc',
    t: 'Orçamentação › Orçamentos (lista)',
    sec: 'orc',
    ver: () => podeSecao('orc'),
    r: 'A lista de todos os <b>orçamentos</b>, com a validade e o total de cada um. Clique numa linha para abrir a ficha.',
    u: [
      '<b>Abas de filtro</b> com contagem: Todos, Em elaboração, Enviados, Adjudicados, Não adjudicados, A acabar a validade, Parâmetros alterados, Substituídos e Validade acabada.',
      '<b>Filtros:</b> «Só a última de cada Nº» (esconde as revisões antigas), ano, cliente e orçamentista; pesquisa por nº, cliente, obra ou local.',
      '<b>Colunas (⚙)</b> à escolha (incluindo peso, m² e, para quem vê custos, a margem) e <b>Exportar lista</b>.',
      '<b>Ações:</b> Abrir (ou Ver), <b>Nova revisão</b>, <b>Duplicar</b> e <b>Apagar</b> (conforme as suas permissões).',
      '<b>⚠</b> ao lado do estado: os Parâmetros mudaram desde que o orçamento foi fechado.'
    ],
    c: [
      ['Novo orçamento', ['Clique em <b>Novo orçamento</b>.', 'Preencha o Nº, o cliente, a obra e a data (campos com *); o resto pode ficar para depois.', 'Clique em <b>Criar orçamento</b>: abre-se a ficha para acrescentar as linhas.']],
      ['Nova revisão', ['Na linha do orçamento clique em <b>Nova revisão</b> (ou use o botão na ficha).', 'Copia as linhas e a especificação para a revisão seguinte, com a data de hoje e o estado «Em elaboração».', 'A revisão anterior passa a «Substituído».']],
      ['Duplicar orçamento', ['Clique em <b>Duplicar</b>.', 'Escreva o <b>Nº do novo orçamento</b>: copia tudo para uma obra nova (revisão 0).']],
      ['Apagar um orçamento', ['Clique em <b>Apagar</b> e confirme.', 'Vai para a <b>Reciclagem</b> com as linhas e o histórico; pode ser restaurado.']]
    ],
    d: ['Sem a opção «criar», não vê os botões Novo, Nova revisão e Duplicar.']
  },
  {
    id: 'orc-ficha',
    g: 'orc',
    t: 'Orçamentação › Ficha do orçamento',
    sec: 'orc',
    ver: () => podeSecao('orc'),
    r: 'A ficha de um orçamento tem cinco separadores: <b>Orçamento</b> (dados e linhas), <b>Especificação do cliente</b>, <b>Resumo de custos</b> (só com acesso a custos), <b>Documento do cliente</b> e <b>Histórico</b>. <b>Cada alteração grava logo</b> e os valores recalculam-se sozinhos.',
    u: [
      '<b>No topo:</b> total da proposta (sem IVA), custo total e margem global (só com acesso a custos), peso da estrutura e m² de revestimentos. O seletor <b>Estado</b> muda o estado do orçamento.',
      '<b>Orçamento:</b> dados (Nº, revisão, cliente, obra, local, data, orçamentista, distância, escalão de montagem, tratamento, classe de execução, identificação do cliente, e-mail, prazo, pagamento, descrição, validade) e as <b>linhas</b>, agrupadas por capítulo.',
      '<b>Linhas:</b> <b>+ Estrutura / serralharia (kg)</b>, <b>+ Revestimento (m²)</b>, <b>+ Caleira (ml)</b>, projeto e linhas livres. Em cada linha: capítulo, item do mapa de trabalhos, unidade, quantidade, margem (só com custos) e os botões <b>↑ ↓</b> (reordenar dentro do capítulo) e <b>×</b> (apagar, com confirmação).',
      '<b>Estrutura:</b> escolha o material, o tipo de fabrico, a montagem, o tratamento e, se quiser, o perfil + nº de peças + comprimento (o peso calcula-se).',
      '<b>Especificação do cliente:</b> formulário (Imp. 721.01) com os dados recolhidos junto do cliente.',
      '<b>Resumo de custos:</b> todas as colunas de custo por linha. <b>Clique numa casa</b> para abrir a <b>calculadora</b> dessa coluna (preparação, aquisição, fabrico, soldadura, ligações, desperdícios, tratamento, transporte, montagem, acessórios, margem, imprevistos, negociação…): preencha, veja a conta e o preço estimado e carregue em <b>Confirmar</b>. A casa fica a laranja. <b>Repor calculado</b> volta ao automático. No fim, o <b>Ajuste final</b> soma ou desconta um valor ao Total só nesta tela (não muda o cálculo nem entra no documento do cliente). Em baixo vê a <b>decomposição do preço</b> e a <b>Folha de apoio</b>.',
      '<b>Documento do cliente:</b> escolha as partes (capa, carta, mapa de trabalhos, notas e condições), a imagem da capa, e clique em <b>Pré-visualizar</b> (e imprimir). Nunca mostra custos nem margens.',
      '<b>Histórico:</b> quem mudou o quê e quando, com o valor de antes e de depois (margens e custos só para quem os vê).'
    ],
    c: [
      ['Acrescentar linhas', ['No separador <b>Orçamento</b> clique em <b>+ Estrutura</b>, <b>+ Revestimento</b> ou <b>+ Caleira</b>.', 'Escreva a descrição e a quantidade (ou o perfil, o nº e o comprimento): o preço atualiza-se.', 'Use o seletor «Item do mapa de trabalhos» para a linha ficar no sítio certo do documento.']],
      ['Reordenar ou apagar uma linha', ['Use <b>↑</b> e <b>↓</b> para a mudar de posição dentro do capítulo.', '<b>×</b> apaga a linha (pede confirmação).']],
      ['Usar a calculadora de uma coluna', ['Abra o <b>Resumo de custos</b> e clique na casa de custo da linha.', 'Altere os valores (ou escreva o valor diretamente) e veja o resultado.', 'Clique em <b>Confirmar</b>. Para voltar ao cálculo automático clique em <b>Repor calculado</b>.']],
      ['Acrescentar ou descontar um valor ao Total', ['Abra o <b>Resumo de custos</b> e desça até ao fim da tabela.', 'Em <b>Ajuste final</b>, escreva um número positivo para acrescentar ou negativo (com «−») para descontar.', 'O <b>Total ajustado</b> aparece logo a seguir. Só é visto aqui: o documento do cliente e os relatórios continuam a mostrar o Total calculado.']],
      ['Imprimir o documento do cliente', ['Abra o separador <b>Documento do cliente</b>.', 'Escolha as partes; «Mostrar itens por preencher» vem desligado (só aparecem as linhas com valor).', 'Clique em <b>Pré-visualizar</b> e depois em <b>Imprimir / guardar PDF</b>.']],
      ['Enviar e fechar o orçamento', ['Mude o <b>Estado</b> para <b>Enviado</b> quando o entregar.', 'A partir daí o conteúdo fica bloqueado. Para alterar, volte o estado a «Em elaboração» (reabrir) ou crie uma <b>Nova revisão</b>.']]
    ],
    d: ['Se aparecer «foi alterado por outra pessoa», a ficha recarrega: confirme o que escreveu e repita.', 'A <b>validade</b> é a data do orçamento + os dias de validade; os avisos definem-se em Administração › Avisos.', 'Quem não tem o acesso aos custos nunca recebe custos, margens, valores manuais nem a calculadora.']
  },
  {
    id: 'orc-pa',
    g: 'orc',
    t: 'Orçamentação › Parâmetros de cálculo',
    sec: 'orc',
    ver: () => podeVer('orccus'),
    r: 'Os <b>Parâmetros</b> são os números que o programa usa para calcular <b>todos</b> os orçamentos: preços do aço, custos por hora, percentagens, rendimentos, produtividades e tratamentos. Cada valor grava logo ao sair do campo. <b>Atenção:</b> alterar um parâmetro muda o cálculo de todos os orçamentos (nos fechados aparece um aviso com o total da altura).',
    u: [
      '<b>Custos horários e transporte:</b> €/h de fabrico, de montagem (até 50 km, 50–200 km, mais de 200 km), de preparação e de projeto; €/km do camião (ida e volta) e a carga por camião (kg).',
      '<b>Percentagens (sobre aquisição) e margens:</b> soldadura, ligações, desperdícios (sobre o preço de aquisição), margem, negociação e imprevistos (sobre o custo).',
      '<b>Preparação e montagem:</b> semanas de preparação (estrutura e revestimentos), nº de preparadores, homens em montagem, empilhadores e plataformas (€/dia), montagem de caleira (€/ml) e outros custos de revestimentos.',
      '<b>Tabela de preços do aço:</b> revestidos/especiais (galvanizado, Magnelis, inox), S275 (chapa, perfis, tubos) e S355 (chapa, perfis), em €/ton; e outros materiais (madres, €/kg).',
      '<b>Rendimentos de fabrico (horas/tonelada):</b> por tipo (ligeira, pesada, perfil a frio, treliçada, vigas caixão, PRS, serralharias). €/kg = h/ton × €/h ÷ 1000.',
      '<b>Produtividade de montagem:</b> kg por semana (estrutura pesada e ligeira) e m² por semana (cobertura, fachada, laje, em painel, chapa ou dupla pele).',
      '<b>Tratamento anticorrosivo:</b> €/kg de cada esquema (C2 a C5, galvanização, primário para intumescente).',
      '<b>Caleiras:</b> preço por kg (inox, galvanizado, Magnelis), quinagem, desperdício, ladrão, inertol, forra e lã (€/ml).',
      '<b>Categorias e parâmetros adicionais:</b> crie as suas (por exemplo, «Subempreitadas»). Servem de apontamento: ainda <b>não entram em contas</b>.',
      '<b>Repor valores do Excel:</b> volta aos valores originais (mantém os adicionais e a folha de apoio).'
    ],
    c: [
      ['Atualizar o preço do aço', ['Abra <b>Parâmetros</b> e vá a «Tabela de preços do aço».', 'Escreva o novo preço em €/ton e saia do campo: grava logo.', 'Os orçamentos em elaboração recalculam; os fechados mostram o aviso «Parâmetros alterados».']],
      ['Criar uma categoria de parâmetros', ['Em «Nova categoria de parâmetros» escreva o nome e clique em <b>+ Criar categoria</b>.', 'Dentro da categoria clique em <b>+ Adicionar parâmetro</b> (nome, valor e unidade).']],
      ['Repor os valores originais', ['Clique em <b>Repor valores do Excel</b> e confirme.']]
    ],
    d: ['Só consulta se não tiver o acesso «custos e parâmetros» em modo de edição.', 'A explicação de como cada coluna é calculada está na <b>Folha de apoio</b> (Resumo de custos, no fim da página), editável por quem altera custos.', 'Cada alteração fica na auditoria (Configurações › Auditoria).']
  },
  {
    id: 'orc-ad',
    g: 'orc',
    t: 'Orçamentação › Administração',
    sec: 'orc',
    ver: () => podeVer('orcadm'),
    r: 'Definições do módulo: <b>Avisos</b> de validade e <b>Reciclagem</b>.',
    u: [
      '<b>Avisos:</b> se estão ligados, quantos dias antes da validade acabar avisar, se avisa o orçamentista de cada orçamento e <b>quem recebe</b> o resumo completo (escolha com etiquetas e pesquisa; sem ninguém escolhido recebem as contas que editam a Orçamentação ou a administram).',
      '<b>Resumo de hoje:</b> mostra o texto que seria enviado e a quem.',
      '<b>Criar os avisos agora:</b> cria já os avisos de hoje.',
      '<b>Reciclagem:</b> orçamentos apagados (com linhas e histórico) para restaurar.'
    ],
    c: [['Restaurar um orçamento apagado', ['Abra <b>Reciclagem</b>, marque o orçamento e clique em <b>Restaurar</b>.', 'Se já existir outro com o mesmo Nº e revisão, o programa avisa.']]],
    d: ['Só são avisados os orçamentos «Em elaboração» ou «Enviado» (a última revisão); os avisos criam-se 1 vez por dia, de segunda a sexta, a partir das 07:00.']
  },
  /* ---------------------------------------------------------------- AUDITORIAS */
  {
    id: 'aut',
    g: 'aut',
    t: 'Auditorias: visão geral',
    sec: 'aut',
    ver: () => podeSecao('aut'),
    r: 'As <b>Auditorias</b> reúnem o programa de auditorias (<b>internas</b>, <b>externas</b> e de <b>clientes e fornecedores</b>), as <b>constatações</b> (NC, OM, PAC, OBS), a <b>verificação de eficácia</b> das ações, o arquivo de <b>documentos</b>, as <b>lacunas</b> por fechar e o <b>roteiro</b> para ISO 14001, 45001 e 19443. As abas seguem esta ordem: Painel, Internas, Externas, Clientes e fornecedores, Eficácia pendente, Documentos, Lacunas, Roteiro, Requisitos, Relatórios e Administração.',
    u: [
      '<b>Classe:</b> cada auditoria é Interna, Externa (certificação, SGS) ou de Cliente/Fornecedor (2.ª parte). Cada uma tem o seu <b>programa</b> e as suas <b>constatações</b>.',
      '<b>Estados calculados:</b> o estado (Realizada, Planeada, A definir, Sem evidência / em atraso) vem das <b>datas</b>; não se escreve à mão.',
      '<b>Ligações:</b> uma constatação liga-se à sua auditoria, e as verificações de eficácia à constatação.',
      '<b>Anexos e histórico:</b> programa, constatações e eficácia aceitam ficheiros e guardam o histórico de alterações.',
      '<b>Fecho:</b> uma constatação fecha-se com a <b>decisão de eficácia</b> (Eficaz ou Não eficaz) e pode ser reaberta com motivo.'
    ],
    c: [['Dar acesso a alguém', ['Em <b>Configurações › Pessoas e acessos</b> escolha a secção Auditorias e os níveis de <b>auditorias</b> e <b>administração</b>.', 'Opções extra: <b>criar</b>, <b>apagar</b> e <b>exportar</b>.']]],
    d: ['Todas as listas seguem o mesmo padrão: abas de filtro com contagem, pesquisa, ⚙ Colunas, Exportar lista, ordenação, linha clicável e paginação sempre visível.', 'Apagar envia o registo (com os anexos) para a <b>Reciclagem</b>.', 'O botão <b>?</b> de cada aba (ou <kbd>F1</kbd>) abre a ajuda dessa aba.']
  },
  {
    id: 'aut-pn',
    g: 'aut',
    t: 'Auditorias › Painel',
    sec: 'aut',
    ver: () => podeSecao('aut'),
    r: 'O <b>Painel</b> mostra os números principais do programa de auditorias e o que precisa de atenção. <b>Os cartões são clicáveis</b>: abrem a aba certa já com o filtro certo.',
    u: [
      '<b>Cartões do topo:</b> ações em atraso, itens sem prazo, lacunas por fechar e ficheiros arquivados.',
      '<b>Por classe:</b> Internas (realizadas, sem evidência/atraso, NC, OM), Externas (realizadas, atraso, PAC, OBS) e Clientes e fornecedores (auditorias, realizadas, atraso, constatações).',
      '<b>Temas em comum</b> entre auditorias internas e externas: onde as duas tocaram o mesmo assunto (prioridade para o ano seguinte).',
      '<b>Alertas:</b> lista de «Urgente», «A tratar» e «Informação», cada um com o botão <b>Ver</b>.',
      '<b>Descarregar PDF</b> do resumo.'
    ],
    c: [['Ver as auditorias em atraso', ['Clique no cartão <b>Sem evidência / atraso</b> da classe pretendida.', 'Abre-se o <b>Programa</b> dessa classe já filtrado.']]],
    d: ['O aviso «auditoria(s) planeada(s) para uma data passada, sem data de realização» leva às internas em atraso.']
  },
  {
    id: 'aut-cls',
    g: 'aut',
    t: 'Auditorias › Internas, Externas e Clientes e fornecedores',
    sec: 'aut',
    ver: () => podeSecao('aut'),
    r: 'As três abas funcionam da mesma maneira, cada uma para a sua classe. Têm três botões no topo: <b>Programa</b>, <b>Constatações</b> e <b>Documentos e calendário</b>.',
    u: [
      '<b>Programa:</b> as auditorias planeadas e realizadas (código, ano, tipo, referência, data planeada e de realização, estado calculado). <b>Nova auditoria</b> cria uma.',
      '<b>Constatações:</b> o que as auditorias encontraram. Nas internas: <b>NC</b> (não conformidade) e <b>OM</b> (oportunidade de melhoria). Nas externas: <b>PAC</b> e <b>OBS</b> (observação). Em clientes e fornecedores: constatações.',
      '<b>Documentos e calendário:</b> os documentos obrigatórios de cada auditoria (plano, relatório, lista de comprovação, registos…) com o estado de cada um por ano, e o calendário. Nas externas vê as regras da certificação SGS; em clientes e fornecedores, os documentos de base do dossiê.',
      '<b>Clicar numa linha</b> abre o registo: campos, <b>anexos</b>, <b>histórico</b> e, nas constatações, o <b>fecho</b>.'
    ],
    c: [
      ['Registar uma auditoria', ['Abra a aba da classe e clique em <b>Nova auditoria</b>.', 'Preencha o código, o ano, a classe/tipo, a referência e a data planeada (campos com *).', 'Quando for feita, abra a linha e escreva a <b>data de realização</b>: o estado passa a «Realizada».']],
      ['Registar uma constatação', ['No botão <b>Constatações</b> clique em <b>Nova constatação</b>.', 'Escolha a auditoria a que pertence, o tipo (NC, OM, PAC ou OBS) e descreva-a.', 'Anexe as evidências, se houver.']],
      ['Fechar a constatação', ['Abra a constatação e clique em <b>Fechar a constatação…</b>.', 'Escolha a decisão de eficácia (Eficaz ou Não eficaz); fica registada com a data no histórico.', 'Se ainda houver verificações de eficácia por concluir, o programa avisa antes.']],
      ['Reabrir uma constatação', ['Abra a constatação e clique em <b>Reabrir</b>.', 'Escreva o <b>motivo</b>: fica registado.']],
      ['Anexar um ficheiro', ['Abra o registo e, em <b>Anexos</b>, escolha o ficheiro (o botão é compacto).', 'O ficheiro fica no registo; pode descarregá-lo ou apagá-lo.']]
    ],
    d: ['Nas internas a coluna «NC/PAC» e «OM/OBS» mostra os totais de cada auditoria.', 'Os botões Editar e Apagar estão lado a lado em todas as listas.']
  },
  {
    id: 'aut-ef',
    g: 'aut',
    t: 'Auditorias › Eficácia pendente',
    sec: 'aut',
    ver: () => podeSecao('aut'),
    r: 'As <b>ações com verificação de eficácia</b>: o estado calcula-se pelo prazo e pela execução. Serve para não esquecer nenhuma verificação.',
    u: [
      'Lista com a ação, a constatação a que pertence, o prazo, a data de execução/verificação, a decisão e o estado (<b>Concluída</b>, <b>Em atraso</b>, <b>No prazo</b>, <b>Sem prazo definido</b>).',
      'Filtros por estado; os cartões do Painel «Ações em atraso» e «Itens sem prazo» abrem esta lista já filtrada.',
      'Clique numa linha para ver ou registar a verificação.'
    ],
    c: [['Concluir uma verificação de eficácia', ['Abra a linha da ação.', 'Escreva a data de execução/verificação e a decisão (Eficaz ou Não eficaz).', 'O item passa a «Concluída».']]],
    d: ['Algumas ações foram transcritas da cópia do dossiê: confirme no original.']
  },
  {
    id: 'aut-dc',
    g: 'aut',
    t: 'Auditorias › Documentos',
    sec: 'aut',
    ver: () => podeSecao('aut'),
    r: 'O <b>arquivo</b> dos documentos do dossiê das auditorias: ficheiros com pasta, título, nº de páginas e referência. As restantes páginas do dossiê são cópias repetidas.',
    u: ['Lista padrão com pesquisa e filtros por pasta.', 'Clique numa linha para ver o registo e os anexos.', '<b>Novo documento</b> (quem pode criar).'],
    c: [['Acrescentar um documento ao arquivo', ['Clique em <b>Novo documento</b> e preencha a pasta, o ficheiro e o título.', 'Guarde.']]],
    d: ['O cartão «Ficheiros arquivados» do Painel abre esta aba.']
  },
  {
    id: 'aut-lc',
    g: 'aut',
    t: 'Auditorias › Lacunas',
    sec: 'aut',
    ver: () => podeSecao('aut'),
    r: 'As <b>lacunas e inconsistências</b> por fechar antes da próxima auditoria.',
    u: ['Lista com a lacuna, a origem, o estado (por fechar, em curso, fechada…) e o responsável.', 'O cartão «Lacunas por fechar» do Painel abre esta aba já filtrada.'],
    c: [['Registar uma lacuna', ['Clique em <b>Nova lacuna</b> e descreva-a.', 'Escolha o estado e guarde.']], ['Fechar uma lacuna', ['Abra a lacuna e mude o estado para fechada.']]],
    d: ['O estado é uma lista fixa (não se escreve à mão).']
  },
  {
    id: 'aut-rt',
    g: 'aut',
    t: 'Auditorias › Roteiro 14001 / 45001 / 19443',
    sec: 'aut',
    ver: () => podeSecao('aut'),
    r: 'As <b>tarefas e datas</b> para as novas certificações ISO 14001, 45001 e 19443, com uma barra do progresso.',
    u: ['<b>Progresso do roteiro:</b> tarefas concluídas / total, em percentagem.', 'Lista das tarefas com o prazo, o responsável e o estado (<b>Concluída</b>…).', '<b>Nova tarefa</b> e edição de cada uma.'],
    c: [['Atualizar uma tarefa do roteiro', ['Abra a linha da tarefa.', 'Mude o estado ou a data e guarde: a barra do progresso atualiza-se.']]],
    d: ['A nota de apoio do roteiro (texto descritivo) edita-se em Administração › Textos.']
  },
  {
    id: 'aut-rq',
    g: 'aut',
    t: 'Auditorias › Requisitos',
    sec: 'aut',
    ver: () => podeSecao('aut'),
    r: 'O que cada norma acrescenta à <b>ISO 9001</b>, cláusula a cláusula. Tem dois botões: <b>Requisitos</b> e <b>Fontes de aspetos e perigos</b>.',
    u: ['<b>Requisitos:</b> a cláusula, o que pede e o que já existe na empresa.', '<b>Fontes de aspetos e perigos:</b> origem da informação para a ISO 14001 e 45001.'],
    c: [['Procurar uma cláusula', ['Escreva o nº ou uma palavra na pesquisa da lista.', 'Clique na linha para ver o detalhe.']]],
    d: ['É uma aba de consulta e de preparação das certificações.']
  },
  {
    id: 'aut-rl',
    g: 'aut',
    t: 'Auditorias › Relatórios',
    sec: 'aut',
    ver: () => podeSecao('aut'),
    r: 'Relatórios prontos e <b>os seus próprios</b>: programa, constatações por fechar e eficácia pendente.',
    u: ['<b>Gerar</b> abre a pré-visualização para imprimir ou guardar em PDF.', '<b>Novo relatório:</b> escolha os dados, as colunas e a ordem.'],
    c: [['Gerar um relatório', ['Escolha o relatório e clique em <b>Gerar</b>.', 'Imprima ou guarde em PDF.']]],
    d: ['Sem a opção «exportar» não se imprime nem se guarda em PDF.']
  },
  {
    id: 'aut-ad',
    g: 'aut',
    t: 'Auditorias › Administração',
    sec: 'aut',
    ver: () => podeVer('autadm'),
    r: 'Definições do módulo, em três separadores: <b>Avisos</b>, <b>Textos</b> e <b>Reciclagem</b>.',
    u: [
      '<b>Avisos:</b> o que avisar (auditorias a aproximar-se ou em atraso, eficácia pendente, lacunas) e <b>quem recebe</b> o resumo completo (etiquetas e pesquisa; sem ninguém escolhido recebem as contas que editam as Auditorias ou as administram). <b>Criar os avisos agora</b> cria já os de hoje.',
      '<b>Textos:</b> os textos que explicam cada aba. Edite-os aqui (não estão escritos no programa); <b>Repor</b> volta ao texto de origem.',
      '<b>Reciclagem:</b> registos apagados (com os anexos), para restaurar.'
    ],
    c: [['Mudar um texto descritivo', ['Abra <b>Textos</b>, escolha o texto e altere-o.', 'Clique em <b>Guardar</b> desse texto; <b>Repor</b> volta ao original.']]],
    d: ['Os avisos criam-se 1 vez por dia, a partir das 07:00.']
  },
  /* ---------------------------------------------------------------- DOSSIERS */
  {
    id: 'dos',
    g: 'dos',
    t: 'Dossiers: visão geral',
    sec: 'dos',
    ver: () => podeSecao('dos'),
    r: 'Os <b>Dossiers</b> montam o <b>dossier de controlo de qualidade de cada obra</b>: a identificação da obra, um <b>índice</b> em português, inglês e francês e os <b>documentos</b> (PDF, JPG, PNG) de cada item. No fim geram <b>um único PDF</b> com capa, índice paginado, separadores e documentos. Tem duas abas: <b>Dossiers</b> e <b>Administração</b>.',
    u: [
      '<b>Um dossier</b> = uma obra (Nº da obra + revisão). A revisão seguinte copia a identificação e o índice, sem os documentos.',
      '<b>Índice:</b> capítulos e itens que se ligam e desligam; só os ligados entram no PDF.',
      '<b>Limites:</b> até 40 capítulos, 60 itens e 40 ficheiros por item.'
    ],
    c: [['Dar acesso a alguém', ['Em <b>Configurações › Pessoas e acessos</b> escolha a secção Dossiers e os níveis de <b>dossiers</b> e <b>administração</b>.', 'Opções extra: criar, apagar e exportar.']]],
    d: ['O PDF é feito no servidor e precisa dos pacotes <b>pypdf</b> e <b>Pillow</b>; se faltarem, o programa diz o que instalar.', 'O botão <b>?</b> (ou <kbd>F1</kbd>) abre a ajuda do ecrã em que está.']
  },
  {
    id: 'dos-lt',
    g: 'dos',
    t: 'Dossiers › Lista de dossiers',
    sec: 'dos',
    ver: () => podeSecao('dos'),
    r: 'A lista de todos os <b>dossiers</b>. Clique numa linha para abrir o dossier; no fim gere o PDF único.',
    u: [
      'Lista padrão: Nº da obra, revisão, cliente, obra, estado, PDF gerado em…; filtros, pesquisa, ⚙ Colunas e Exportar lista.',
      '<b>Novo dossier</b> e, em cada linha, <b>Nova revisão</b> e <b>Apagar</b> (vai para a Reciclagem).'
    ],
    c: [
      ['Novo dossier', ['Clique em <b>Novo dossier</b> e preencha o Nº da obra, a revisão e a designação (o nome da obra); campos com *.', 'Clique em criar: abre-se o dossier com o índice do <b>Modelo de índice</b>.']],
      ['Nova revisão', ['Na lista clique em <b>Nova revisão</b>.', 'Copia a identificação e o índice (sem os documentos) para a revisão seguinte.']]
    ],
    d: ['Se já existir o mesmo Nº de obra e revisão, o programa recusa.']
  },
  {
    id: 'dos-ficha',
    g: 'dos',
    t: 'Dossiers › Dossier aberto (índice e documentos)',
    sec: 'dos',
    ver: () => podeSecao('dos'),
    r: 'Dentro de um dossier faz-se tudo: identificação da obra, <b>índice</b>, <b>documentos</b> de cada item e <b>gerar o PDF</b>. Cada alteração grava logo.',
    u: [
      '<b>Identificação:</b> Nº da obra, revisão, cliente, obra, estado e datas.',
      '<b>Índice trilingue:</b> para cada capítulo e item escreve-se o nome em português, inglês e francês. Pode <b>ligar/desligar</b>, <b>mudar a ordem</b>, mudar o <b>nível</b> e apagar.',
      '<b>+ Capítulo</b> e <b>+ Item:</b> acrescentam um registo novo; a página desloca-se até ele, com o cursor no nome.',
      '<b>Documentos:</b> em cada item arraste os ficheiros (PDF, JPG ou PNG) ou clique para os carregar. A ordem aqui é a ordem no PDF; pode reordenar e remover.',
      '<b>Gerar dossier completo (PDF):</b> faz um único PDF com capa, índice paginado, separadores e documentos.'
    ],
    c: [
      ['Montar o índice', ['Ligue os capítulos e itens que a obra tem e desligue os outros.', 'Ajuste os nomes nas três línguas e a ordem.', 'Para um capítulo ou item novo use <b>+ Capítulo</b> / <b>+ Item</b>.']],
      ['Carregar documentos', ['No item pretendido arraste os ficheiros ou clique para os escolher.', 'Reordene: a ordem é a do PDF. Remova o que não serve.']],
      ['Gerar o PDF', ['Confirme o índice e os documentos.', 'Clique em <b>Gerar dossier completo (PDF)</b>: o ficheiro descarrega-se e fica registado o dia e quem o gerou.']]
    ],
    d: ['Documentos Word ou Excel têm de ser exportados para PDF antes de carregar.', 'Se aparecer «foi alterado por outra pessoa», o dossier recarrega: confirme o que escreveu e repita.', 'Só se aceitam PDF, JPG e PNG (o tipo é conferido pelo conteúdo).', 'Apagar um documento envia-o para a Reciclagem.']
  },
  {
    id: 'dos-ad',
    g: 'dos',
    t: 'Dossiers › Administração',
    sec: 'dos',
    ver: () => podeVer('dosadm'),
    r: 'Duas coisas: o <b>Modelo de índice</b> (o índice com que começam os dossiers novos) e a <b>Reciclagem</b>.',
    u: [
      '<b>Modelo de índice:</b> o mesmo editor de capítulos e itens do dossier, mas para o modelo. <b>+ Capítulo</b> e <b>+ Item</b> levam até ao registo novo.',
      '<b>Reciclagem:</b> dossiers e documentos apagados, para restaurar.'
    ],
    c: [
      ['Mudar o modelo de índice', ['Abra <b>Modelo de índice</b>.', 'Altere os nomes, a ordem e o que vem ligado por omissão; use <b>+ Capítulo</b> / <b>+ Item</b> para acrescentar.', 'Só os dossiers <b>novos</b> usam o modelo; os que já existem não mudam.']],
      ['Restaurar um dossier apagado', ['Abra <b>Reciclagem</b>, marque o dossier e clique em <b>Restaurar</b>.']]
    ],
    d: ['Se o modelo ficar vazio, os dossiers novos começam com os 5 capítulos padrão.']
  },

  /* ---------------------------------------------------------------- CONFIGURAÇÕES */
  {
    id: 'cfg-pes',
    g: 'cfg',
    t: 'Pessoas e acessos',
    ver: () => ['pessoas', 'utilizadores', 'perfis'].some(podeVerCfg),
    r: 'Gere as <b>pessoas</b> (responsáveis), as <b>contas de utilizador</b> (com permissões por secção e por módulo) e os <b>perfis</b> (modelos de permissões).',
    u: ['Cadastrar pessoas (código, nome, cargo, setor, e-mail, observações e campos adicionais).', 'Criar utilizadores, definir palavra-passe e permissões.', 'Criar perfis para aplicar rapidamente as mesmas permissões.', 'Importar pessoas de Excel.'],
    c: [
      ['Criar uma pessoa', ['Em Configurações › <b>Pessoas e acessos</b>, clique em <b>Nova pessoa</b>.', 'Preencha o <b>código</b> (já vem sugerido o seguinte ao último), o <b>nome</b> e o <b>cargo</b> (obrigatórios), e se quiser o <b>setor</b> (da lista de Setores), o e-mail e as observações; grave.', 'O código não pode repetir-se. Para outros dados (telefone…) use <b>Adicionar campo</b>.']],
      ['Criar um utilizador com acesso', ['Clique em <b>Novo utilizador</b> e defina o nome de utilizador e a palavra-passe.', 'Ligue a conta a uma pessoa.', 'Opcionalmente use <b>Aplicar um perfil</b>.', 'Marque as <b>secções</b> a que tem acesso (Gestão documental, Máquinas, RMM): aparecem as permissões de cada uma.', 'Para cada módulo escolha <b>Sem acesso</b>, <b>Só consulta</b> ou <b>Pode editar</b> e, em baixo, o que pode fazer nas Configurações.', 'Clique em <b>Guardar</b>.']],
      ['Registar uma ausência com substituto', ['Abra a pessoa, indique as datas «de/até» e quem a substitui.', 'Durante esse período o substituto vê também os avisos dela.']]
    ],
    d: ['Quem edita «Utilizadores» (sem ser administrador) não pode dar mais acesso do que o próprio tem.', 'Alterar um perfil depois não muda os utilizadores que já o usaram.', 'Todas as alterações de permissões ficam na Auditoria.']
  },
  {
    id: 'cfg-set',
    g: 'cfg',
    t: 'Setores',
    ver: () => podeVerCfg('pessoas'),
    r: 'Cadastro único dos <b>setores</b> da organização (Manutenção, Qualidade…), com cor própria. Usam-se nas pessoas, nas tarefas do Planeamento, nos equipamentos e em «Quem executa» das intervenções. (Antes havia também «Áreas»: foram juntadas aos setores.)',
    u: ['Criar, renomear, inativar e apagar setores.', 'Escolher a cor de cada setor e ver quantas pessoas, tarefas e equipamentos tem.', 'Importar setores de Excel.', 'Os setores definem-se aqui e atribuem-se às pessoas em <b>Pessoas e acessos</b>.', 'Marcar em que secções o setor é <b>visível</b> (Gestão documental, Máquinas, RMM).'],
    c: [
      ['Criar um setor', ['Em Configurações › <b>Setores</b>, clique em <b>Novo setor</b>.', 'Escreva o nome, escolha a cor (opcional) e grave.']],
      ['Pôr uma pessoa num setor', ['Em <b>Pessoas e acessos</b>, abra a pessoa.', 'No campo <b>Setor</b> escolha da lista e grave.']],
      ['Escolher onde o setor aparece', ['Abra o setor e, em <b>Setor visível em</b>, marque <b>Gestão documental</b>, <b>Máquinas</b> e/ou <b>RMM</b>.', 'Em Máquinas, só as pessoas ativas dos setores marcados aparecem em <b>Quem executa</b> e no responsável do equipamento; na Gestão documental, no responsável dos documentos e tarefas.']]
    ],
    d: ['Renomear atualiza as pessoas, as tarefas e os equipamentos do setor.', 'Um setor em uso em tarefas ou equipamentos não se apaga: ponha-o <b>Inativo</b>. Apagar um setor sem tarefas nem equipamentos deixa as suas pessoas sem setor; se só quer deixar de o usar, ponha-o <b>Inativo</b>.', 'Os setores que já existiam escritos nas pessoas foram convertidos automaticamente em setores do cadastro.']
  },
  {
    id: 'cfg-lis',
    g: 'cfg',
    t: 'Listas',
    ver: () => podeVerCfg('listas'),
    r: 'Listas editáveis da Gestão documental: tipos e estados de documentos e de tarefas. Estão na aba Administração da Gestão documental.',
    u: ['Acrescentar, renomear, reordenar e retirar valores.'],
    c: [['Acrescentar um tipo de documento', ['Na aba <b>Administração</b> da Gestão documental, abra <b>Listas</b> e escolha a lista.', 'Escreva o novo valor e clique no botão de acrescentar.', 'Grave.']]],
    d: ['Renomear atualiza os registos que usam o valor.', 'Os valores que o programa usa (A criar, Em vigor, Obsoleto; Por iniciar, Em curso, Concluída) estão bloqueados.', 'As Listas não existem em Máquinas nem no RMM.']
  },
  {
    id: 'cfg-ale',
    g: 'cfg',
    t: 'Alertas',
    ver: () => podeVerCfg('alertas') || podeGerirEqu(),
    r: 'Define quando e a quem o sistema envia avisos. Na Gestão documental são os das tarefas; em Máquinas são os dos equipamentos. Encontram-se na aba Administração de cada um desses módulos.',
    u: ['Definir os lembretes antes do prazo (em dias).', 'Ligar o aviso de tarefas em atraso, com repetição.', 'Nas Máquinas: avisar X dias antes de uma verificação vencer e repetir os atrasos.', '<b>Verificar agora</b> aplica as regras já.'],
    c: [
      ['Mudar os lembretes das tarefas', ['Em Configurações › <b>Alertas</b> (dentro da Gestão documental), altere os dias dos lembretes.', 'Clique em <b>Guardar</b>.']],
      ['Mudar os avisos dos equipamentos', ['Dentro de <b>Máquinas</b> › Configurações › <b>Alertas</b>, indique os dias de antecedência e a repetição dos atrasos.', 'Guarde.']]
    ],
    d: ['O servidor verifica as regras de 10 em 10 minutos.', 'No ecrã inicial vê os alertas das duas áreas.']
  },
  {
    id: 'cfg-apa',
    g: 'cfg',
    t: 'Aparência',
    ver: () => podeVerCfg('aparencia'),
    r: 'Personaliza o nome do sistema, o logótipo e as cores. Vale para todos os utilizadores.',
    u: ['Mudar o nome e o subtítulo, enviar o logótipo e escolher a cor principal.', 'Na Gestão documental: cor de cada norma e limites do semáforo das percentagens.', 'Em Máquinas: o semáforo dos equipamentos (quantos dias antes fica amarelo).', '<b>Repor</b> volta às cores originais.'],
    c: [['Mudar o logótipo', ['Em Configurações › <b>Aparência</b>, escolha o ficheiro do logótipo.', 'Clique em <b>Guardar</b>: aparece no cabeçalho, no ecrã de entrada e no separador do navegador.']]],
    d: ['Dentro de cada secção só aparecem as opções dessa secção.']
  },
  {
    id: 'cfg-eml',
    g: 'cfg',
    t: 'E-mail (contas e envio)',
    ver: () => podeVerCfg('email'),
    r: 'Aqui cadastra as <b>contas de e-mail</b> que o programa usa para <b>enviar</b> avisos e escolhe <b>que conta cada módulo usa</b> (por exemplo, a Soldadura envia pelo e-mail da Soldadura e a Orçamentação pelo da Orçamentação). O programa só envia; não lê a caixa de entrada.',
    u: [
      '<b>Contas de e-mail:</b> lista com o nome, o e-mail do remetente, o servidor SMTP, a segurança, os módulos que usam a conta e o estado (ativa ou desligada).',
      '<b>Nova conta:</b> nome da conta, provedor (preenche o servidor e a porta de Gmail, Microsoft 365, UOL, Hostinger, KingHost), servidor SMTP, porta, segurança, utilizador, senha, e-mail e nome do remetente.',
      '<b>Enviar e-mail de teste:</b> manda uma mensagem de teste com os dados do formulário, antes de guardar.',
      '<b>E-mail por módulo:</b> para cada módulo escolhe a conta, ou marca «Usar a mesma conta para todos os módulos». Módulo sem conta não envia e-mail (continua a avisar dentro do programa).',
      '<b>Segurança das senhas:</b> as senhas das contas ficam cifradas na base; a chave está no arquivo <code>dados/chave_email.key</code> (guarde-o junto com as cópias de segurança: sem ele, as senhas têm de ser escritas de novo).',
      '<b>Endereço do sistema:</b> o link que vai nos e-mails (por exemplo, http://servidor:porta).',
      '<b>Enviar uma ficha por e-mail:</b> em cada módulo, as fichas (certificado, orçamento, auditoria, dossier, indicador, NC, documento, RMM, equipamento…) têm o botão «✉ Enviar por e-mail». No campo <b>Para</b> escreve um nome (aparecem as pessoas com <b>E-mail</b> em Configurações › Pessoas) ou um endereço qualquer e prima Enter: sobe como etiqueta, e o × tira-o. Ajusta o assunto, escreve uma nota e, onde a ficha tem PDF (ficha do soldador, RMM, dossier), pode anexá-lo (até 10 MB). Segue uma só mensagem para todos. Sai pela conta que o módulo tem aqui; sem conta, o botão avisa.',
      '<b>Envios:</b> quantos e-mails estão pendentes, foram enviados nas últimas 24 h ou falharam, e os últimos erros.'
    ],
    c: [
      ['Nova conta de e-mail', ['Em Configurações › <b>E-mail</b>, clique em <b>Nova conta</b>.', 'Escolha o provedor ou preencha o servidor SMTP, a porta e a segurança (587 com STARTTLS é o mais comum).', 'Escreva o utilizador e a senha. No Gmail e no Microsoft 365 use uma <b>senha de aplicação</b>.', 'Escreva o e-mail do remetente, o seu e-mail para o teste e clique em <b>Enviar e-mail de teste</b>.', 'Se o teste chegar, clique em <b>Guardar</b>.']],
      ['Escolher a conta de cada módulo', ['Na área <b>E-mail por módulo</b>, escolha a conta de cada módulo (ou marque «Usar a mesma conta para todos os módulos»).', 'Clique em <b>Guardar</b>.']],
      ['Apagar uma conta', ['Na lista clique em <b>Apagar</b> e confirme: os módulos que a usavam ficam sem conta.']]
    ],
    d: ['Os e-mails só seguem para pessoas que tenham e-mail na ficha (Configurações › Pessoas e acessos).', 'Quem edita esta aba precisa da permissão «E-mail (contas e envio)» no perfil ou na conta; administradores já a têm.', 'Se o teste falhar, confira a porta e a segurança com quem gere o e-mail; a mensagem de erro do servidor aparece na janela.']
  },
  {
    id: 'cfg-aud',
    g: 'cfg',
    t: 'Auditoria',
    ver: () => podeVerCfg('auditoria'),
    r: 'Registo de tudo o que se cria, altera ou apaga: quando, quem, o quê e o detalhe (antes e depois).',
    u: ['Pesquisar e filtrar por utilizador, tipo, ação, <b>secção</b> e datas.', 'Abrir uma linha para ver todos os pormenores e o histórico desse registo.', 'Administradores: ver e encerrar <b>sessões ativas</b>.'],
    c: [
      ['Ver o histórico de um registo', ['Em Configurações › <b>Auditoria</b>, clique na linha.', 'Na janela, clique em <b>Ver histórico deste registo</b>.']],
      ['Ver só uma secção', ['Aberta por dentro de uma secção, a Auditoria já vem filtrada por ela; mude no filtro <b>Secção</b> para ver tudo.']]
    ],
    d: ['Por defeito mostra só a semana atual: mude as datas «de/até» para ver mais antigo.', 'A auditoria é só de consulta.']
  },
  {
    id: 'cfg-lix',
    g: 'cfg',
    t: 'Reciclagem',
    ver: () => podeVerCfg('lixeira'),
    r: 'Guarda o que foi apagado (documentos, tarefas, equipamentos, verificações e intervenções) para o poder restaurar.',
    u: ['Ver o que está guardado antes de restaurar (botão <b>Ver</b>).', 'Restaurar um ou vários itens de uma vez.', 'Filtrar por secção.', 'Esvaziar o que está no filtro.'],
    c: [['Restaurar algo apagado', ['Na aba <b>Administração</b> do módulo (Gestão documental ou Máquinas), abra <b>Reciclagem</b> (já mostra só esse módulo). Em Configurações, no ecrã inicial, a Reciclagem mostra todos e deixa escolher a secção.', 'Clique em <b>Ver</b> para confirmar o conteúdo.', 'Marque os itens e clique em <b>Restaurar selecionados</b>.']]],
    d: ['Se já existir um registo com o mesmo código, o item fica na Reciclagem e é explicado porquê.', 'Os itens apagam-se de vez ao fim de N dias (30 por defeito).']
  },
  {
    id: 'cfg-man',
    g: 'cfg',
    t: 'Backup (Manutenção)',
    ver: () => podeVerCfg('copias'),
    r: 'Cópias de toda a base de dados, automáticas e manuais, com possibilidade de restaurar.',
    u: ['<b>Ferramentas:</b> verificação de integridade dos dados, histórico de um registo (com restauro do que foi apagado) e «ver como» outro utilizador, só leitura.', '<b>Geral:</b> os cartões da saúde do sistema têm cores (verde = em ordem, âmbar = atenção, vermelho = agir já).', '<b>Base de dados:</b> guia das tabelas para o suporte (o que cada uma guarda e quanto pesa: dados, ficheiros, índices e total), com filtros por tipo e, em cada tabela, a lista de colunas.', 'Ver a versão do programa e <b>reiniciar o servidor</b> (só administradores), útil depois de atualizar ficheiros.', 'Ligar a cópia diária automática, escolher a hora e quantas guardar.', 'Indicar uma pasta externa (disco de rede ou externo).', '<b>Fazer cópia agora</b>, descarregar e apagar cópias.', 'Restaurar uma cópia (quem tem essa permissão).'],
    c: [
      ['Fazer uma cópia agora', ['Em Configurações › <b>Manutenção</b> › <b>Backup</b> (peça a palavra-passe ao suporte), clique em <b>Fazer cópia agora</b>.', 'Use <b>Descarregar</b> para guardar o ficheiro noutro lugar.']],
      ['Mudar quanto tempo se guardam os dados antigos', ['Em Configurações › <b>Manutenção</b> › <b>Geral</b>, escreva os prazos da auditoria (meses), da Reciclagem e da fila de e-mail (dias) e clique em <b>Guardar</b>.', '<b>0</b> na auditoria ou na Reciclagem = nunca apagar. <b>Repor os padrões</b> volta a 36 meses, 30 dias e 30 dias.']],
      ['Ver o que ocupa espaço na base de dados', ['Em Configurações › <b>Manutenção</b> › <b>Base de dados</b>, a lista vem ordenada da tabela mais pesada para a mais leve.', 'Use as abas (<b>Principais</b>, <b>Ficheiros e fotos</b>, <b>Histórico</b>…) ou a pesquisa para filtrar; clique numa tabela (ou em <b>Ver</b>) para ler o que ela guarda, as notas para o suporte e as colunas.', '<b>Ficheiros e fotos</b> costuma ser o que mais pesa (PDF de certificados, dossiers e fotos): é o que faz crescer a cópia de segurança.']],
      ['Ver o programa como outro utilizador (só leitura)', ['Em Configurações › <b>Manutenção</b> › <b>Ferramentas</b>, escolha o utilizador em «Ver como outro utilizador» e clique em <b>Ver como este utilizador</b>.', 'O programa abre com as permissões dele e uma faixa no fundo; nada se grava. Clique em <b>Voltar ao meu utilizador</b> para sair.']],
      ['Saber quem mexeu num registo, ou recuperar um apagado', ['Em <b>Ferramentas</b> › «Histórico de um registo», escreva o número ou parte do texto (ex.: RMM-0012) e clique em <b>Pesquisar</b>.', 'A Auditoria mostra quem criou, alterou e apagou; se ainda estiver na Reciclagem, use <b>Restaurar</b>.']],
      ['Verificar se os dados estão consistentes', ['Em <b>Ferramentas</b> › «Verificação de integridade», clique em <b>Verificar agora</b> (só lê).', 'Use <b>Corrigir</b> apenas nas linhas que o oferecem: apaga só o que já não aponta para nada e fica na Auditoria.']],
      ['Restaurar uma cópia', ['Clique em <b>Restaurar</b> na cópia pretendida.', 'Leia o aviso e escreva <b>RESTAURAR</b> para confirmar.', 'O sistema guarda antes uma cópia do estado atual («antes-restauro»), por isso dá para desfazer.']]
    ],
    d: ['Restaurar substitui todos os dados: faça-o só quando for mesmo necessário.']
  }
];
