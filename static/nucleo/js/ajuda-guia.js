/* build:5 */
'use strict';
/* AJUDA › guia de primeiro acesso (GUIA_PASSOS, iniciarGuia, guiaAutomatico): percorre o programa com destaque nos elementos.
   Parte de ajuda.js; carrega DEPOIS dele. */

/* ---------------------------------------------------------------- GUIA (tour) */

const _tabVis = k => !MOD_ABA[k] || podeVer(MOD_ABA[k]); // a aba existe para esta pessoa (as secções vêm de podeSecao)

/** Passos do guia. sel = elemento a destacar (sem sel o passo aparece ao centro); ir = para onde navegar antes do passo. */
const GUIA_PASSOS = [
  { t: 'Bem-vindo ao SGQ', x: 'Este guia mostra, em poucos passos, como o programa está organizado e como se faz o essencial. Pode <b>saltá-lo</b> quando quiser e voltar a vê-lo a qualquer altura no botão <b>?</b> do cabeçalho.' },
  { ir: [null, 'capa'], sel: '.hm-g', t: 'Ecrã inicial: os módulos', x: 'Depois de entrar escolhe o <b>módulo</b>. Estão ativos os módulos a que a sua conta tem acesso (por exemplo, <b>Gestão Documental</b>, <b>Máquinas</b>, <b>RMM</b>, <b>Soldadura</b>, <b>Gestão Estratégica</b>, <b>Orçamentação</b>, <b>Auditorias</b> e <b>Dossiers</b>); os outros são o espaço dos módulos que vêm a seguir. A <b>★</b> marca os seus favoritos (menu lateral › Favoritos) e o menu à esquerda leva ao Início, às Configurações e ao MIRA.', ver: () => true },
  { sel: '#bell', t: 'Notificações', x: 'O <b>sino</b> avisa-o de prazos a chegar, tarefas em atraso, alterações e, nas Máquinas, intervenções preventivas a vencer e avarias. Clique num aviso para ir direto ao assunto.' },
  { sel: '#umb', t: 'O seu menu', x: 'Aqui altera a <b>palavra-passe</b>, escolhe o <b>tema</b> (claro/escuro) e termina a sessão. As <b>Configurações</b> (se tiver acesso) abrem-se no menu da esquerda. Cada pessoa tem as suas preferências guardadas.' },
  { sel: '#ajuda', t: 'Ajuda em todo o lado', x: 'O botão <b>?</b> abre a ajuda <b>do ecrã em que está</b>, com o que pode fazer e o passo a passo. Também tem aí o índice de todos os temas, uma pesquisa e o botão para repetir este guia.' },

  { ir: ['doc', null], sel: '#nav', t: 'Gestão documental', x: 'Dentro de um módulo, o cabeçalho mostra o nome do módulo e as abas dele; a <b>★</b> ao lado de cada aba marca-a como favorita. Vamos ver cada uma.', ver: () => podeSecao('doc') },
  { ir: ['doc', 'resumo'], sel: '#nav button[data-t=resumo]', t: 'Painel', x: 'O painel da gestão documental: documentos por estado, <b>cobertura das normas</b> com semáforo, tarefas em atraso e próximos 7 dias. Clique num número para abrir a lista já filtrada.', ver: () => podeSecao('doc') && _tabVis('resumo') },
  { ir: ['doc', 'docs'], sel: '#nav button[data-t=docs]', t: 'Documentos', x: 'Todos os documentos do sistema. <b>Novo documento</b> cria um; clique numa linha para editar, anexar ficheiros e guardar <b>novas versões</b>. Pesquise e filtre no topo e escolha as colunas em «Colunas».', ver: () => podeSecao('doc') && podeVer('docs') && _tabVis('docs') },
  { ir: ['doc', 'req'], sel: '#nav button[data-t=req]', t: 'Matriz de conformidade', x: 'Para cada norma, mostra que documentos cobrem cada requisito e onde há <b>lacunas</b>. Daqui tira o <b>relatório</b> (Excel ou PDF) para auditorias.', ver: () => podeSecao('doc') && podeVer('req') && _tabVis('req') },
  { ir: ['doc', 'plan'], sel: '#nav button[data-t=plan]', t: 'Planeamento', x: 'As tarefas: <b>Nova tarefa</b>, com prazo, responsável e setor (podem repetir-se todos os meses ou anos). Veja em <b>Lista</b>, <b>Calendário</b>, <b>Geral</b> ou <b>Por setor</b>, e comente dentro de cada tarefa.', ver: () => podeSecao('doc') && podeVer('plan') && _tabVis('plan') },
  { ir: ['doc', 'nor'], sel: '#nav button[data-t=nor]', t: 'Normas e prazos', x: 'O catálogo das normas e dos seus requisitos, com prazos e PDFs de referência. Os requisitos criados aqui são os que marca nos documentos.', ver: () => podeSecao('doc') && podeVer('nor') && _tabVis('nor') },

  { ir: ['maq', 'equ', 'hoje'], sel: '#eq-corpo', t: 'Máquinas: Execuções', x: 'Em <b>Execuções</b> vê as intervenções preventivas <b>em atraso</b>, para hoje e a vencer. Abra um equipamento e use <b>Registar intervenção</b> (cronómetro, o que foi feito, materiais) ou <b>＋ Intervenção Corretiva</b> para avarias.', ver: () => podeSecao('maq') && podeVer('equ') },
  { ir: ['maq', 'equ', 'hoje'], sel: '.subnav', t: 'Máquinas: abas', x: '<b>Execuções</b> é o que há para fazer; <b>Intervenções</b> mostra o que foi feito por dia; <b>Matriz</b> cruza verificações e máquinas. A aba <b>Cadastros</b> (ao lado de Equipamentos, no topo) reúne Equipamentos (com foto, plano e histórico), Tipos de verificação, <b>Materiais</b> (com stock e conversões), <b>Famílias e grupos de equipamentos</b>, <b>Famílias e grupos de materiais</b> e <b>Unidades</b>. Nas tabelas, filtre pelos <b>cabeçalhos</b>.', ver: () => podeSecao('maq') && podeVer('equ') },

  { ir: ['rmm', 'rm_pn'], sel: '#nav button[data-t=rm_pn]', t: 'RMM', x: 'O controlo das verificações. O <b>Painel</b> mostra o que está em dia, a vencer, vencido ou sem verificação; em <b>RMMs</b> pesquisa e abre a ficha de cada um; em <b>Verificações</b> regista e conclui; em <b>Relatórios</b> desenha o plano anual e as etiquetas.', ver: () => podeSecao('rmm') && podeVer('rmm') },

  { ir: ['nc', 'nc_pn'], sel: '#nav', t: 'Não conformidades', x: 'Registo e tratamento das não conformidades, com ações corretivas e o custo da não qualidade. As abas: Painel, Registos, Ações, Custos e Configurações.', ver: () => podeSecao('nc') && _tabVis('nc_pn') },
  { ir: ['sol', 'sol_pn'], sel: '#nav', t: 'Soldadura', x: 'Controla os <b>certificados dos soldadores</b>: validades, revalidações, EPS e habilitações. Cada aba tem uma ajuda própria no botão <b>?</b>.', ver: () => podeSecao('sol') && _tabVis('sol_pn') },
  { ir: ['sol', 'sol_ce'], sel: '#nav button[data-t=sol_ce]', t: 'Soldadura: Certificados', x: 'Os certificados em três vistas: <b>Prazos</b> (o que vence), <b>Por soldador</b> e <b>Lista completa</b>. Os avisos de validade vêm daqui.', ver: () => podeSecao('sol') && _tabVis('sol_ce') },
  { ir: ['sol', 'sol_va'], sel: '#nav button[data-t=sol_va]', t: 'Soldadura: Validações', x: 'As validações <b>internas e externas</b> dos soldadores, com os documentos anexados.', ver: () => podeSecao('sol') && _tabVis('sol_va') },
  { ir: ['sol', 'sol_ep'], sel: '#nav button[data-t=sol_ep]', t: 'Soldadura: EPS e habilitados', x: 'Que soldadores estão habilitados para cada <b>EPS</b>, e o inverso.', ver: () => podeSecao('sol') && _tabVis('sol_ep') },
  { ir: ['sol', 'sol_co'], sel: '#nav button[data-t=sol_co]', t: 'Soldadura: Dados a corrigir', x: 'Lista o que está incompleto ou incoerente nos registos, para os arrumar.', ver: () => podeSecao('sol') && _tabVis('sol_co') },
  { ir: ['ge', 'ge_pn'], sel: '#nav', t: 'Gestão Estratégica', x: 'Os <b>indicadores e metas</b> da qualidade, com os dados de base preenchidos pelos responsáveis. Veja a evolução, os riscos e oportunidades e a revisão pela gestão.', ver: () => podeSecao('ge') && _tabVis('ge_pn') },
  { ir: ['ge', 'ge_in'], sel: '#nav button[data-t=ge_in]', t: 'Gestão Estratégica: Indicadores', x: 'Cada indicador com a meta, o valor do ano e o semáforo. Clique para ver o detalhe.', ver: () => podeSecao('ge') && _tabVis('ge_in') },
  { ir: ['ge', 'ge_da'], sel: '#nav button[data-t=ge_da]', t: 'Gestão Estratégica: Dados de base', x: 'Onde cada responsável preenche os números de que os indicadores precisam.', ver: () => podeSecao('ge') && _tabVis('ge_da') },
  { ir: ['ge', 'ge_ev'], sel: '#nav button[data-t=ge_ev]', t: 'Gestão Estratégica: Evolução e análise', x: 'A evolução ao longo dos anos e a análise de cada indicador.', ver: () => podeSecao('ge') && _tabVis('ge_ev') },
  { ir: ['ge', 'ge_ri'], sel: '#nav button[data-t=ge_ri]', t: 'Gestão Estratégica: Riscos e oportunidades', x: 'O registo dos riscos e oportunidades e do tratamento de cada um.', ver: () => podeSecao('ge') && _tabVis('ge_ri') },
  { ir: ['ge', 'ge_rv'], sel: '#nav button[data-t=ge_rv]', t: 'Gestão Estratégica: Revisão pela gestão', x: 'A ata e as conclusões da revisão pela gestão de cada ano.', ver: () => podeSecao('ge') && _tabVis('ge_rv') },
  { ir: ['orc', 'orc_pn'], sel: '#nav', t: 'Orçamentação', x: 'Orçamentos de fabrico e montagem com <b>cálculo automático</b> de custos e preços. Os cartões e tabelas do Painel são clicáveis.', ver: () => podeSecao('orc') && _tabVis('orc_pn') },
  { ir: ['orc', 'orc_lt'], sel: '#nav button[data-t=orc_lt]', t: 'Orçamentação: Orçamentos', x: 'A lista dos orçamentos. Abra um para ver as linhas, a <b>especificação do cliente</b>, o <b>resumo de custos</b> (com calculadoras), o <b>documento do cliente</b> e o histórico. Aqui também se faz a <b>nova revisão</b> e se duplica.', ver: () => podeSecao('orc') && _tabVis('orc_lt') },
  { ir: ['orc', 'orc_pa'], sel: '#nav button[data-t=orc_pa]', t: 'Orçamentação: Parâmetros', x: 'Os números que alimentam todos os cálculos: preços do aço, custos por hora, margens, rendimentos, produtividades e tratamentos. Alterá-los muda os orçamentos, por isso só quem tem acesso aos custos os vê.', ver: () => podeSecao('orc') && podeVer('orccus') && _tabVis('orc_pa') },
  { ir: ['aut', 'aut_pn'], sel: '#nav', t: 'Auditorias', x: 'O programa de auditorias <b>internas, externas e de clientes e fornecedores</b>, com constatações e verificação de eficácia. No Painel, os cartões levam diretamente ao que precisa de atenção.', ver: () => podeSecao('aut') && _tabVis('aut_pn') },
  { ir: ['aut', 'aut_in'], sel: '#nav button[data-t=aut_in]', t: 'Auditorias: Internas, Externas, Clientes', x: 'Cada classe tem <b>Programa</b>, <b>Constatações</b> e <b>Documentos e calendário</b>. Abra uma linha para anexar ficheiros, ver o histórico e fechar a constatação.', ver: () => podeSecao('aut') && _tabVis('aut_in') },
  { ir: ['aut', 'aut_ef'], sel: '#nav button[data-t=aut_ef]', t: 'Auditorias: Eficácia pendente', x: 'As verificações de eficácia por concluir, com o estado calculado pelo prazo.', ver: () => podeSecao('aut') && _tabVis('aut_ef') },
  { ir: ['aut', 'aut_rt'], sel: '#nav button[data-t=aut_rt]', t: 'Auditorias: Roteiro', x: 'As tarefas e datas para ISO 14001, 45001 e 19443, com a barra do progresso.', ver: () => podeSecao('aut') && _tabVis('aut_rt') },
  { ir: ['dos', 'dos_lt'], sel: '#nav', t: 'Dossiers', x: 'O <b>dossier de qualidade de cada obra</b>. Abra um dossier para montar o índice (português, inglês e francês), carregar os documentos de cada item e gerar um único PDF.', ver: () => podeSecao('dos') && _tabVis('dos_lt') },

  { ir: [null, 'cfg'], sel: '.subnav', t: 'Configurações', x: 'Abre-se pelo <b>seu nome</b> (canto superior direito). Aqui gere <b>Pessoas e acessos</b> (utilizadores, perfis e permissões), <b>Setores</b>, <b>Listas</b>, <b>Alertas</b>, <b>Aparência</b>, <b>E-mail</b> (contas de e-mail e a conta de cada módulo), <b>Auditoria</b> (tudo o que foi feito), <b>Reciclagem</b> (restaurar o que apagou) e <b>Cópias de segurança</b>. Só vê o que lhe foi autorizado.', ver: () => _cfgAlgum() },
  { ir: [null, 'capa'], t: 'Pronto!', x: 'Já sabe o essencial. Sempre que tiver dúvidas, clique em <b>?</b> no cabeçalho: abre a ajuda do ecrã em que estiver e, lá, pode repetir este guia.' }
];

let GUIA = null; // {passos, i, volta:{secao,tab,cfgSub,eqSub}}

/** Navega (sem mexer no que a pessoa tem gravado) para o ecrã de um passo do guia. */
function _guiaIr(ir) {
  if (!ir) return;
  const [sec, aba, sub] = ir;
  secao = sec && podeSecao(sec) ? sec : null;
  if (sec && !secao) return;
  if (aba) tab = aba;
  else tab = (tabs()[0] || ['capa'])[0];
  if (tab === 'cfg') abrirCfg();
  if ((tab === 'equ' || tab === 'cad' || tab === 'maq_mt') && sub) EQS.sub = sub;
  if (tab === 'plan') {
    calMes = today.slice(0, 7);
    planVista = 'lista';
  }
  try {
    history.replaceState(null, '', location.pathname + location.search + (secao ? '#' + secao : ''));
  } catch (x) {}
  render();
}

const _esperar = ms => new Promise(r => setTimeout(r, ms));
async function _guiaAlvo(sel) {
  for (let n = 0; n < 12; n++) {
    const el = sel && document.querySelector(sel);
    if (el && el.getBoundingClientRect().width > 0) return el;
    await _esperar(120);
  }
  return null;
}

function _guiaPosicionar() {
  if (!GUIA || !GUIA.el) return;
  if (GUIA.sel && GUIA.alvo && !GUIA.alvo.isConnected) GUIA.alvo = document.querySelector(GUIA.sel); // o ecrã foi redesenhado
  const foco = GUIA.root.querySelector('.guia-foco'),
    car = GUIA.root.querySelector('.guia-cartao'),
    vw = innerWidth,
    vh = innerHeight,
    m = 12;
  const r = GUIA.alvo ? GUIA.alvo.getBoundingClientRect() : null;
  const grande = r && r.height > vh * 0.45; // blocos enormes (um ecrã inteiro): o destaque fica só no topo
  if (r) {
    const top = Math.max(r.top, 0),
      h = Math.min(grande ? Math.min(r.height, 120) : r.height, vh - top);
    foco.hidden = false;
    // o destaque nunca sai do ecrã (barras coladas ao topo/lados, ecrãs pequenos ou com zoom)
    const L = Math.max(r.left - 4, 0),
      T = Math.max(top - 4, 0),
      W = Math.min(r.left + r.width + 4, vw) - L,
      H = Math.min(top + h + 4, vh) - T;
    foco.style.cssText = `top:${T}px;left:${L}px;width:${W}px;height:${H}px`;
    // fundo escuro com um «buraco» à volta do elemento (recorte, em vez de uma sombra gigante que desenhava mal nos cantos)
    GUIA.root.querySelector('.guia-dim').style.clipPath = `polygon(evenodd, 0 0, 100% 0, 100% 100%, 0 100%, 0 0, ${L}px ${T}px, ${L}px ${T + H}px, ${L + W}px ${T + H}px, ${L + W}px ${T}px, ${L}px ${T}px)`;
  } else {
    foco.hidden = true;
    GUIA.root.querySelector('.guia-dim').style.clipPath = '';
  }
  GUIA.root.classList.toggle('sem-alvo', !r);
  car.style.maxHeight = vh - 2 * m + 'px'; // cartão nunca maior que o ecrã (rola por dentro)
  let cw = car.offsetWidth,
    ch = car.offsetHeight;
  let x, y;
  if (!r || vw < 640) {
    x = (vw - cw) / 2;
    y = r && vw < 640 ? vh - ch - m : (vh - ch) / 2;
    if (r && vw < 640 && y < r.bottom + 10 && y + ch > r.top - 10) y = r.top > vh - r.bottom ? Math.max(m, r.top - ch - 14) : Math.min(vh - ch - m, r.bottom + 14); // ecrã estreito: não tapar o destaque
  } else {
    // tenta por baixo, por cima, à direita e à esquerda do destaque; usa a primeira posição onde o cartão cabe sem o tapar
    const cand = [
      [Math.min(Math.max(r.left, m), vw - cw - m), grande ? Math.min(r.top + 130, vh - ch - m) : r.bottom + 14],
      [Math.min(Math.max(r.left, m), vw - cw - m), r.top - 14 - ch],
      [r.right + 14, Math.min(Math.max(r.top, m), vh - ch - m)],
      [r.left - 14 - cw, Math.min(Math.max(r.top, m), vh - ch - m)]
    ];
    const cabe = ([cx, cy]) => cx >= m && cy >= m && cx + cw <= vw - m && cy + ch <= vh - m && (grande || cx + cw <= r.left - 4 || cx >= r.right + 4 || cy + ch <= r.top - 4 || cy >= r.bottom + 4);
    const ok = cand.find(cabe);
    if (ok) [x, y] = ok;
    else {
      // não cabe em lado nenhum: usa a faixa livre maior (acima ou abaixo) e encolhe o cartão a essa altura
      const livreBaixo = vh - r.bottom - 14 - m,
        livreCima = r.top - 14 - m;
      if (livreBaixo >= livreCima) {
        car.style.maxHeight = Math.max(160, livreBaixo) + 'px';
        y = Math.min(r.bottom + 14, vh - 160 - m);
      } else {
        car.style.maxHeight = Math.max(160, livreCima) + 'px';
        y = m;
      }
      ch = car.offsetHeight;
      if (livreBaixo < livreCima) y = Math.max(m, r.top - 14 - ch);
      x = Math.min(Math.max(r.left, m), vw - cw - m);
    }
  }
  car.style.left = Math.max(m, x) + 'px';
  car.style.top = Math.max(m, y) + 'px';
}

async function _guiaMostrar() {
  if (!GUIA) return;
  const p = GUIA.passos[GUIA.i],
    seq = ++GUIA.seq;
  GUIA.root.querySelector('.guia-cartao').style.visibility = 'hidden';
  _guiaIr(p.ir);
  const alvo = p.sel ? await _guiaAlvo(p.sel) : null;
  if (!GUIA || seq !== GUIA.seq) return;
  GUIA.alvo = alvo;
  GUIA.sel = p.sel || '';
  if (alvo) {
    const q = alvo.getBoundingClientRect();
    if (q.top > innerHeight - 80) alvo.scrollIntoView({ block: 'center', inline: 'nearest' });
    else if (q.left < 0 || q.right > innerWidth) alvo.scrollIntoView({ block: 'nearest', inline: 'center' }); // abas/barras que rolam na horizontal (ecrãs estreitos)
  }
  const n = GUIA.passos.length;
  GUIA.root.querySelector('.guia-cartao').innerHTML = modelo('nucleo/_guia-mostrar', { passo: GUIA.i + 1, total: n, titulo: p.t, texto: p.x, rotuloSaltar: GUIA.i === n - 1 ? 'Fechar' : 'Saltar guia', botaoAnterior: GUIA.i ? '<button type="button" class="s" data-g="ant">← Anterior</button>' : '', rotuloSeguinte: GUIA.i === n - 1 ? 'Concluir' : 'Seguinte →' });
  GUIA.root.querySelector('.guia-cartao').style.visibility = 'visible';
  GUIA.el = true;
  _guiaPosicionar();
  GUIA.root.querySelector('[data-g=seg]').focus();
}

function _guiaTeclas(ev) {
  if (!GUIA) return;
  if (ev.key === 'Escape') fecharGuia();
  else if (ev.key === 'ArrowRight' || ev.key === 'Enter') {
    if (ev.target.closest && ev.target.closest('[data-g=saltar],[data-g=ant]') && ev.key === 'Enter') return;
    ev.preventDefault();
    _guiaPasso(1);
  } else if (ev.key === 'ArrowLeft') {
    ev.preventDefault();
    _guiaPasso(-1);
  } else return;
  ev.stopPropagation();
}

function _guiaPasso(d) {
  if (!GUIA) return;
  const i = GUIA.i + d;
  if (i >= GUIA.passos.length) return fecharGuia();
  if (i < 0) return;
  GUIA.i = i;
  _guiaMostrar();
}

/** Fecha o guia (concluído ou saltado), marca-o como visto e volta ao ecrã em que a pessoa estava. */
function fecharGuia() {
  if (!GUIA) return;
  const v = GUIA.volta;
  GUIA.root.remove();
  GUIA = null;
  document.removeEventListener('keydown', _guiaTeclas, true);
  removeEventListener('resize', _guiaPosicionar);
  removeEventListener('scroll', _guiaPosicionar, true);
  if (U && !(U.pref && U.pref.guiaVisto)) guardarPref({ guiaVisto: true });
  secao = v.secao;
  tab = v.tab;
  cfgSub = v.cfgSub;
  EQS.sub = v.eqSub;
  try {
    history.replaceState(null, '', location.pathname + location.search + (secao ? '#' + secao : ''));
  } catch (x) {}
  render();
}

/** Inicia o guia. manual = pedido pelo botão (ignora «já visto»). */
function iniciarGuia(manual) {
  if (!U || GUIA) return;
  if (document.querySelector('dialog[open]')) return;
  const passos = GUIA_PASSOS.filter(p => !p.ver || p.ver());
  const root = document.createElement('div');
  root.id = 'guia';
  root.innerHTML = '<div class="guia-bloq"></div><div class="guia-dim"></div><div class="guia-foco" hidden></div><div class="guia-cartao" role="dialog" aria-modal="true" aria-label="Guia do programa" tabindex="-1"></div>';
  if ('popover' in root) root.popover = 'manual';
  document.body.appendChild(root);
  try {
    if ('popover' in root) root.showPopover();
  } catch (x) {}
  GUIA = { passos, i: 0, seq: 0, root, alvo: null, el: false, volta: { secao, tab, cfgSub, eqSub: EQS.sub } };
  root.addEventListener('click', ev => {
    const b = ev.target.closest('[data-g]');
    if (!b) return;
    if (b.dataset.g === 'seg') _guiaPasso(1);
    else if (b.dataset.g === 'ant') _guiaPasso(-1);
    else fecharGuia();
  });
  document.addEventListener('keydown', _guiaTeclas, true);
  addEventListener('resize', _guiaPosicionar);
  addEventListener('scroll', _guiaPosicionar, true);
  _guiaMostrar();
}

/** Na primeira entrada de cada pessoa (e só aí) abre o guia. Chamada no fim de load(). */
let _guiaAvaliadoPara = '';
function guiaAutomatico() {
  if (!U || _guiaAvaliadoPara === U.username) return;
  _guiaAvaliadoPara = U.username;
  if (U.pref && U.pref.guiaVisto) return;
  if (navigator.webdriver && !window.GUIA_FORCAR) return; // navegadores automatizados (testes) não recebem o guia sozinho
  setTimeout(() => !document.querySelector('dialog[open]') && iniciarGuia(false), 700);
}
