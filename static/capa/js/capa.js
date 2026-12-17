/* build:26 */
/* =====================================================================
   ECRÃ INICIAL («capa») — a grelha de módulos. Estão ativos Gestão documental, Não Conformidades e Ações, Máquinas e Equipamentos e RMM; os outros só têm o desenho. O botão «Ver Resumo» abre a página de resumo-geral.js; os nomes dos módulos vêm de nucleo/js/textos.js.
   Cada pessoa vê abertos só os módulos a que tem acesso (Configurações › Pessoas e acessos).
   ===================================================================== */

/** Módulos do ecrã inicial: [chave, nome, ícone, cor, secção que abre (null = ainda por desenvolver)]. Para ligar um módulo novo: pôr a chave da secção no fim da linha. */
/** Módulos que têm atalho na barra lateral e por isso não têm cartão no ecrã inicial (mas mantêm nome e cor). */
const NA_LATERAL = ['orc', 'dos'];
const CARTOES = [
  ['doc', t('doc.cartao'), 'doc', '#3b82f6', 'doc'],
  ['nc', t('nc.nome'), 'escudo', '#e11d48', 'nc'],
  ['maq', t('maq.nome'), 'maquina', '#f59e0b', 'maq'],
  ['rmm', t('rmm.cartao'), 'medicao', '#84cc16', 'rmm'],
  ['sol', 'Soldadura', 'chama', '#a855f7', 'sol'],
  ['estr', 'Gestão Estratégica', 'alvo', '#14b8a6', 'ge'],
  ['orc', 'Orçamentação', 'calculadora', '#ea580c', 'orc'],
  ['aud', 'Auditorias', 'auditoria', '#2563eb', 'aut'],
  ['dos', 'Dossiers', 'dossier', '#b1835f', 'dos'],
  ['rh', 'Recursos Humanos', 'pessoas', '#7c3aed', null],
  ['amb', 'Ambiente (ISO 14001)', 'folha', '#16a34a', null],
  ['obras', 'Obras / Projetos', 'grua', '#64748b', null]
];

/** Um cartão de módulo. Ativo: abre a secção (e tem ★ de favorito). Sem acesso: esbatido. Por desenvolver: só aparência, não faz nada. */
function cartaoModulo([k, nome, ico, cor, sec]) {
  // os cartões estão em capa/html/ (cartao-futuro, cartao-bloqueado, cartao-ativo)
  const corpo = extra => `<span class="hm-i" aria-hidden="true">${ic(ico, 26)}</span><b>${e(nome)}</b>${extra}<span class="hm-s" aria-hidden="true">${ic('seta', 16)}</span>`;
  if (!sec) return modelo('capa/cartao-futuro', { cor, corpo: corpo('<span class="hm-brv">Em breve</span>') });
  const desc = (SECOES.find(s => s[0] === sec) || [])[3] || '';
  if (!podeSecao(sec)) return modelo('capa/cartao-bloqueado', { cor, corpo: corpo('<span class="hm-e">Sem acesso</span>') });
  const fav = favoritos().includes(k);
  return modelo('capa/cartao-ativo', { cor, sec, descricao: desc, corpo: corpo(''), k, fav: String(fav), estrela: fav ? '★' : '☆', dica: fav ? 'Tirar dos favoritos' : 'Marcar como favorito' });
}

/** Nome do módulo (o do cartão do ecrã inicial) a partir da chave da secção. Aparece no cabeçalho dentro do módulo. */
const nomeModulo = sec => (CARTOES.find(c => c[4] === sec) || [0, nomeSecao(sec)])[1];

/** Cor do módulo (a do cartão do ecrã inicial). Dá o tom do cabeçalho dentro do módulo. */
const corModulo = sec => (CARTOES.find(c => c[4] === sec) || [0, 0, 0, '#2f5d73'])[3];

/** Cartão de uma aba favorita (nos Favoritos): leva direto a essa aba. */
function cartaoAba(k) {
  const tk = k.slice(2),
    sec = SEC_DA_ABA[tk],
    c = CARTOES.find(x => x[4] === sec),
    nome = (TABS0.find(t => t[0] === tk) || [0, tk])[1];
  if (!sec || !c) return '';
  return modelo('capa/cartao-aba', { cor: c[3], aba: tk, nome, modulo: nomeModulo(sec), icone: ic(c[2], 26), seta: ic('seta', 16), k }); // capa/html/cartao-aba.html
}

/* ---------- faixa de resumo, por baixo dos cartões do Início ----------
   Mostra números reais do programa (só dos módulos a que a pessoa tem acesso). Os dados de Máquinas e de RMM
   são pedidos ao servidor quando o Início é aberto (no máximo 1 vez por minuto) e a faixa atualiza-se sozinha. */
const INI = { rm: null, nc: null, t: 0, busy: false };

/** Conta as intervenções preventivas em atraso nas máquinas ativas (usa o cálculo da própria aba Equipamentos). */
function iniMaqAtraso() {
  if (typeof EQ === 'undefined' || !EQ || EQ.erro || !EQ.equipamentos || typeof eqSt !== 'function') return null;
  try {
    return EQ.equipamentos.filter(m => m.ativo).reduce((n, m) => n + (m.plano || []).filter(l => eqSt(l).s === 'at').length, 0);
  } catch (x) {
    return null;
  }
}

/** Lista de blocos da faixa: [ícone, cor, número, título, subtítulo, aba de destino, texto do atalho]. */
function iniBlocos() {
  const L = [];
  if (podeSecao('doc') && podeVer('docs')) {
    const n = S.docs.filter(d => d.est !== 'Obsoleto' && d.rev && d.rev <= add(30)).length; // mesmo critério do cartão «Revisões a fazer» do Resumo
    L.push(['calendario', '#3b5bdb', n, 'Documentos', 'a rever (vencidos ou em 30 dias)', 'docs']);
  }
  if (podeSecao('doc') && podeVer('plan')) L.push(['alerta', '#f59f00', S.tasks.filter(emAtraso).length, 'Tarefas em atraso', 'no planeamento', 'plan']);
  if (podeSecao('maq') && podeVer('equ')) {
    const n = iniMaqAtraso();
    if (n !== null) L.push(['maquina', '#e8890c', n, 'Intervenções preventivas', 'de máquinas em atraso', 'equ']);
  }
  if (podeSecao('nc') && podeVer('nc') && INI.nc) {
    L.push(['escudo', '#e11d48', INI.nc.abertos, 'NC em aberto', 'registos por fechar', 'nc_reg']);
    L.push(['alerta', '#d6336c', INI.nc.acoesAtrasadas, 'Ações em atraso', 'nas não conformidades', 'nc_ac']);
  }
  if (podeSecao('rmm') && podeVer('rmm') && INI.rm) L.push(['medicao', '#37b24d', (INI.rm.naoUtilizaveis || []).length, 'RMMs', 'vencidos ou sem verificação', 'rm_pn']);
  if (podeSecao('sol') && podeVer('sol') && INI.sol) L.push(['chama', '#a855f7', INI.sol.ee + INI.sol.ie, 'Soldadura', 'certificados vencidos ou revalidações em atraso', 'sol_ce']);
  if (podeSecao('ge') && podeVer('ge') && INI.ge) L.push(['alvo', '#14b8a6', INI.ge.naoCumprem, 'Gestão Estratégica', 'indicadores que não cumprem a meta', 'ge_in']);
  if (podeSecao('orc') && podeVer('orc') && INI.orc) L.push(['calculadora', '#ea580c', INI.orc.aExpirar, 'Orçamentação', 'orçamentos a acabar a validade', 'orc_lt']);
  if (podeSecao('aut') && podeVer('aut') && INI.aut) L.push(['auditoria', '#2563eb', INI.aut.atraso + INI.aut.eficaciaAtraso, 'Auditorias', 'auditorias e ações de eficácia em atraso', 'aut_pn']);
  if (podeSecao('dos') && podeVer('dos') && INI.dos) L.push(['dossier', '#b1835f', INI.dos.emPreparacao, 'Dossiers', 'dossiers em preparação', 'dos_lt']);
  return L;
}

/** HTML da faixa (vazio se não houver nada para mostrar). */
function iniFaixa() {
  const B = iniBlocos(),
    alvo = podeSecao('doc') && podeVer('docs') ? 'resumo' : null;
  if (!B.length) return '';
  return `<div class="hm-st" id="hm-st">${B.map(b => `<button type="button" class="hm-k${b[2] ? ' tem' : ''}" data-ft="${b[5]}" title="${b[2] ? 'Ver só ' + e(b[4]) : 'Abrir ' + e(b[3])}"><span class="hm-ki" style="background:${b[1]}">${ic(b[0], 20)}</span><span class="hm-kt"><b class="${b[2] ? 'tem' : 'zero'}">${b[2]}</b><span>${e(b[3])}</span><small>${e(b[4])}</small></span></button>`).join('')}${
    alvo ? `<button type="button" class="hm-kb" data-ft="resumo">${ic('grafico', 18)}<span>Ver Resumo</span><span class="hm-ks">${ic('seta', 16)}</span></button>` : ''
  }</div>`;
}

/** Pede os dados de Máquinas e RMM (só dos módulos permitidos) e redesenha a faixa. */
async function carregarInicio() {
  if (!U || INI.busy || Date.now() - INI.t < 60000) return;
  INI.busy = true;
  try {
    const pedidos = [];
    if (podeSecao('maq') && podeVer('equ') && typeof carregarEqu === 'function') pedidos.push(carregarEqu());
    if (podeSecao('nc') && podeVer('nc')) pedidos.push(api('/api/nc/resumo').then(r => r.json()).then(d => (INI.nc = d)));
    if (podeSecao('rmm') && podeVer('rmm')) pedidos.push(api('/api/rmm/dados').then(r => r.json()).then(d => (INI.rm = d.resumo || null)));
    if (podeSecao('sol') && podeVer('sol')) pedidos.push(api('/api/sol/dados').then(r => r.json()).then(d => (INI.sol = d.kpis)));
    if (podeSecao('ge') && podeVer('ge')) pedidos.push(api('/api/ge/dados').then(r => r.json()).then(d => (INI.ge = d.kpis)));
    if (podeSecao('orc') && podeVer('orc')) pedidos.push(api('/api/orc/dados').then(r => r.json()).then(d => (INI.orc = d.kpis)));
    if (podeSecao('aut') && podeVer('aut')) pedidos.push(api('/api/aut/dados').then(r => r.json()).then(d => (INI.aut = { atraso: d.ind.internas.atraso + d.ind.externas.atraso, eficaciaAtraso: d.ind.eficaciaAtraso })));
    if (podeSecao('dos') && podeVer('dos')) pedidos.push(api('/api/dos/dados').then(r => r.json()).then(d => (INI.dos = { emPreparacao: d.dossiers.filter(x => x.estado === 'Em preparação').length })));
    await Promise.allSettled(pedidos);
    INI.t = Date.now();
    const el = document.getElementById('hm-st');
    if (!capaFav && document.querySelector('.hm')) {
      const novo = iniFaixa();
      if (el) el.outerHTML = novo;
      else if (novo) document.querySelector('.hm').insertAdjacentHTML('beforeend', novo);
      ligarFaixa();
    }
  } catch (x) {
    /* sem dados extra: a faixa fica só com o que já existe */
  }
  INI.busy = false;
}

/** Prepara o filtro de cada bloco da faixa antes de abrir a aba (só quando há itens para ver). */
function iniFiltrar(tk) {
  if (tk === 'plan') {
    planFiltrar({ est: '__atr' }); // só as tarefas em atraso
    return true;
  } else if (tk === 'nc_reg') {
    ncFiltrarReg({ est: 'abertas' });
    return true;
  } else if (tk === 'nc_ac') {
    ncFiltrarAc('Atrasada');
    return true;
  } else if (tk === 'equ' && typeof EQS !== 'undefined') {
    EQS.sub = 'hoje';
    EQS.hs = 'at'; // só as intervenções preventivas em atraso
    return true;
  }
  return false;
}

/** Abre a aba de um bloco (com o filtro já aplicado se «tem» itens). Usada pela faixa do Início e pelo Resumo geral. */
function iniAbrir(ft, tem) {
  const tk = tem && ft === 'docs' ? 'resumo' : ft; // documentos a rever: o cartão «Revisões a fazer» do Resumo
  capaResumo = false;
  entrarSecao(SEC_DA_ABA[tk], true);
  irParaAba(tk);
  if (tem && iniFiltrar(tk)) render(); // o filtro entra depois de abrir a aba (abrir a aba pode repor a vista)
  if (tem && tk === 'resumo') setTimeout(() => document.querySelector('[data-rev-card]')?.scrollIntoView({ behavior: 'smooth', block: 'center' }), 80);
}

/** Liga os blocos da faixa: abrem a aba correspondente (com o filtro já aplicado se houver itens). */
function ligarFaixa() {
  document.querySelectorAll('#hm-st [data-ft]').forEach(b => {
    b.onclick = () => (b.dataset.ft === 'resumo' && b.classList.contains('hm-kb') ? ((capaResumo = true), render()) : iniAbrir(b.dataset.ft, b.classList.contains('tem')));
  });
}

/** Ecrã inicial: saudação e a grelha de módulos (ou só os favoritos). */
function vCapa() {
  if (capaResumo) return vResumoGeral();
  const fav = favoritos(),
    mods = CARTOES.filter(c => !NA_LATERAL.includes(c[4])).filter(c => !capaFav || (c[4] && podeSecao(c[4]) && fav.includes(c[0]))).map(cartaoModulo),
    abas = !capaFav
      ? []
      : fav
          .filter(k => k.startsWith('t:') && podeSecao(SEC_DA_ABA[k.slice(2)]) && (!MOD_ABA[k.slice(2)] || podeVer(MOD_ABA[k.slice(2)])))
          .map(cartaoAba),
    lista = mods.concat(abas).filter(Boolean),
    nome = ((U && U.nome) || '').trim().split(/\s+/)[0];
  // o corpo da página está em capa/html/inicio.html
  return modelo('capa/inicio', {
    titulo: capaFav ? 'Favoritos' : `Bem-vindo(a), ${nome}!`,
    frase: capaFav ? 'Os módulos e as abas que marcou com ★.' : 'Escolha o módulo em que pretende trabalhar.',
    cartoes: lista.length ? `<div class="hm-g">${lista.join('')}</div>` : modelo('capa/sem-favoritos'),
    faixa: capaFav ? '' : iniFaixa()
  });
}

/** Liga os cartões do ecrã inicial. Chamada por bind() depois de cada render(). */
function ligarCapa() {
  if (capaResumo) return ligarResumoGeral();
  ligarFaixa();
  if (!capaFav && document.querySelector('.hm')) carregarInicio();
  document.querySelectorAll('.hm-c[data-sec]').forEach(b => (b.onclick = () => entrarSecao(b.dataset.sec)));
  document.querySelectorAll('.hm-c[data-ft]').forEach(b => (b.onclick = () => { entrarSecao(SEC_DA_ABA[b.dataset.ft], true); irParaAba(b.dataset.ft); }));
  document.querySelectorAll('[data-fav]').forEach(b => (b.onclick = () => (alternarFavorito(b.dataset.fav), render())));
}
