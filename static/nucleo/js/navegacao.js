/* build:54 */
/* =====================================================================
   NAVEGAÇÃO — abas, desenho do ecrã atual (render) e ligação dos eventos (bind).
   ===================================================================== */

let tab = 'capa', // «capa» = ecrã inicial (os 3 cartões das secções)
  secao = null, // secção aberta: 'doc' | 'nc' | 'maq' | 'rmm' | null (ecrã inicial)
  fN = '',
  capaFav = false, // ecrã inicial só com os módulos favoritos (menu lateral › Favoritos)
  capaResumo = false; // página «Resumo geral» (botão «Ver Resumo» do Início)

/** True se o utilizador pode ver a aba Configurações. */
const podeCfg = () =>
  !!U &&
  (U.papel === 'admin' || Object.values(U.permissoes?.config || {}).some(v => v !== 'nada') || (secao === 'maq' && podeGerirEqu())); // em Máquinas, quem gere os equipamentos altera os avisos

/** Opção extra («criar», «exportar»…) ativa para o utilizador? Administradores têm todas. */
const podeFlag = k => !!U && (U.papel === 'admin' || !!U.permissoes?.[k]);
const EXPORTAR_SECAO = { doc: 'docExportar', maq: 'eqExportar', nc: 'ncExportar', rmm: 'rmmExportar', sol: 'solExportar', ge: 'geExportar', orc: 'orcExportar', aut: 'autExportar', dos: 'dosExportar' };
/** Pode exportar na secção aberta? (fora das secções, p. ex. nas Configurações, não se aplica). */
const podeExportar = () => !secao || !EXPORTAR_SECAO[secao] || podeFlag(EXPORTAR_SECAO[secao]);
/** Tira da página os botões de exportar a quem não pode. O servidor também recusa o que ele próprio gera (PDF, CSV). */
const BTN_EXPORTAR = '[data-colx], #rel-xls, #rel-pdf, #pp-exp, [data-eq="xlsx"], [data-eq="cmxls"], [data-nc="exportarPainel"], [data-nc="exportarCustos"], [data-ge="pdfRevisao"], [data-ge="pdfPainel"], [data-orc="imprimir"], a[href*="/exportar/"], a[href*="ficha.pdf"]';
function semExportar(raiz = document) {
  if (!podeExportar()) raiz.querySelectorAll(BTN_EXPORTAR).forEach(x => x.remove());
}

/** Nível de acesso do utilizador a um módulo: 'nada' (aba escondida), 'ver' (consulta) ou 'editar'. Administradores editam tudo (a Matriz é só de consulta). */
const nivelMod = m =>
  !U ? 'nada' : U.papel === 'admin' ? (m === 'req' ? 'ver' : 'editar') : U.permissoes?.modulos?.[m] || 'nada';
const podeVer = m => nivelMod(m) !== 'nada';
/** Nível de acesso a uma secção de Configurações: 'nada', 'ver' ou 'editar' (a Auditoria só se consulta). */
const nivelCfg = k =>
  !U ? 'nada' : U.papel === 'admin' ? (k === 'auditoria' ? 'ver' : 'editar') : U.permissoes?.config?.[k] || 'nada';
const podeVerCfg = k => nivelCfg(k) !== 'nada';
const podeEditarCfg = k => nivelCfg(k) === 'editar';
const podeEditar = m => nivelMod(m) === 'editar';
const MOD_ABA = { nc_pn: 'nc', nc_reg: 'nc', nc_ac: 'nc', nc_cu: 'nc', nc_cf: 'nccfg', docs: 'docs', req: 'req', plan: 'plan', equ: 'equ', maq_pn: 'equ', nor: 'nor', rm_pn: 'rmm', rm_eq: 'rmm', rm_cal: 'rmm', rm_cr: 'rmm', rm_rel: 'rmm', rm_ad: 'rmmadm', sol_pn: 'sol', sol_ep: 'sol', sol_ce: 'sol', sol_va: 'sol', sol_co: 'sol', sol_rel: 'solrel', sol_ad: 'soladm', ge_pn: 'ge', ge_in: 'ge', ge_da: 'ge', ge_ev: 'ge', ge_ri: 'ge', ge_rv: 'gerev', ge_rel: 'gerel', aut_rl: 'autrel', ge_ad: 'geadm', orc_pn: 'orc', orc_lt: 'orc', orc_pa: 'orccus', orc_ad: 'orcadm', aut_pn: 'aut', aut_in: 'aut', aut_ex: 'aut', aut_cf: 'aut', aut_ef: 'aut', aut_dc: 'aut', aut_lc: 'aut', aut_rt: 'aut', aut_rq: 'aut', aut_ad: 'autadm', dos_lt: 'dos', dos_ad: 'dosadm' };

/** True se o utilizador tem acesso à secção (Gestão documental, Máquinas ou RMM). */
const podeSecao = k => !!U && (U.papel === 'admin' || !!U.permissoes?.secoes?.[k]);
const secoesVisiveis = () => SECOES.filter(s => podeSecao(s[0]));

/** Abas visíveis no contexto atual: as da secção aberta (a Configurações abre-se pelo menu do utilizador). */
const tabs = () =>
  TABS0.filter(t => (secao ? SEC_TABS[secao] : []).includes(t[0]) && (t[0] !== 'cad' || (typeof eqCadAbas === 'function' && eqCadAbas().length > 0)) && (t[0] !== 'maq_mt' || (typeof eqTemMat === 'function' && eqTemMat())) && (!MOD_ABA[t[0]] || podeVer(MOD_ABA[t[0]])) && (t[0] !== 'drel' || podeVer('docrel')) && (!(t[0] in ADM_ABAS) || admSubs(ADM_ABAS[t[0]]).length > 0));

/** Abre uma secção (ou volta ao ecrã inicial com null). O endereço guarda a secção (#doc, #maq, #rmm), por isso F5 não volta ao início. */
function entrarSecao(k, semDesenhar) {
  capaResumo = false;
  if (k) capaFav = false;
  secao = k && podeSecao(k) ? k : null;
  if (!secao) tab = 'capa';
  else tab = (tabs()[0] || ['capa'])[0];
  try {
    history.replaceState(null, '', location.pathname + location.search + (secao ? '#' + secao : ''));
  } catch (x) {}
  if (!semDesenhar) render();
}

/** Ao entrar (ou recarregar a página): abre a secção do endereço, ou a única a que a pessoa tem acesso; senão mostra o ecrã inicial. */
function iniciarNavegacao() {
  secao = null;
  tab = 'capa';
  const h = (location.hash || '').replace('#', ''),
    vis = secoesVisiveis();
  const alvo = SECOES.some(s => s[0] === h) && podeSecao(h) ? h : !h && vis.length === 1 ? vis[0][0] : null;
  if (alvo) entrarSecao(alvo, true);
  restaurarNav();
}

/** Cabeçalho: o logotipo leva sempre ao ecrã inicial do programa (a capa); o nome do módulo (ou do sistema) leva ao ecrã inicial do sítio onde se está, ou seja, dentro de um módulo, à primeira aba desse módulo. */
(() => {
  const logo = document.getElementById('logo'),
    nome = document.getElementById('tit');
  if (!logo || !nome) return;
  const ligar = (el, titulo, acao) => {
    el.style.cursor = 'pointer';
    el.setAttribute('role', 'link');
    el.setAttribute('tabindex', '0');
    el.title = titulo;
    el.addEventListener('click', acao);
    el.addEventListener('keydown', ev => (ev.key === 'Enter' || ev.key === ' ') && (ev.preventDefault(), acao()));
  };
  ligar(logo, 'Ir para o ecrã inicial do programa', () => U && entrarSecao(null));
  ligar(nome, 'Ir para o ecrã inicial', () => {
    if (!U) return;
    if (secao === 'maq' && typeof EQS !== 'undefined') EQS.sub = 'hoje'; // em Máquinas a primeira aba mostra «Hoje» (e não o cadastro onde se estava)
    entrarSecao(secao || null);
  });
})();

/** Guarda onde a pessoa está (secção, aba, sub-abas) para o F5 voltar ao mesmo sítio. Fica só neste separador do navegador. */
function guardarNav() {
  try {
    sessionStorage.setItem('sgq-nav', JSON.stringify({ u: U && U.username, secao, tab, cfgSub, as: admSub, eq: EQS.sub, eqc: EQS.cms || '' }));
  } catch (x) {}
}

/** Repõe a aba e as sub-abas guardadas (só se forem da mesma pessoa e da mesma secção, e ainda permitidas). */
function restaurarNav() {
  let g = null;
  try {
    g = JSON.parse(sessionStorage.getItem('sgq-nav') || 'null');
  } catch (x) {}
  if (!g || g.u !== (U && U.username) || (g.secao || null) !== (secao || null)) return;
  if (g.tab === 'cfg' && podeCfg()) {
    abrirCfg();
    if (g.cfgSub) cfgSub = g.cfgSub; // vCfg corrige se já não for permitida
  } else if (g.tab === 'not') tab = 'not';
  else if (secao && tabs().some(t => t[0] === g.tab)) {
    tab = g.tab;
    if (g.as) Object.assign(admSub, g.as);
    if (ehAdm()) abrirAdm();
  }
  else return;
  if ((tab === 'equ' || tab === 'cad' || tab === 'maq_mt') && typeof EQ_SUBS === 'function') {
    const ok = EQ_SUBS().map(x => x[0]).concat(typeof eqCadAbas === 'function' ? eqCadAbas().map(x => x[0]) : [], ['mat']);
    if (g.eq && ok.includes(g.eq)) EQS.sub = g.eq;
    if (g.eqc) EQS.cms = g.eqc;
  }
}

/** ADMINISTRAÇÃO de cada módulo (Gestão documental e Máquinas): Listas, Alertas e Reciclagem só desse módulo.
 *  Reutiliza os mesmos ecrãs e as mesmas permissões de Configurações (listas, alertas, lixeira); o RMM tem a sua própria Administração (rmm-admin.js).
 *  [chave da sub-aba, nome, permissão de Configurações, módulos onde existe]. */
const ADM_ABAS = { doc_ad: 'doc', maq_ad: 'maq' }; // aba → módulo
const ADM_SUBS = [['lis', 'Listas', 'listas', ['doc']], ['apn', 'Aparência', 'aparencia', ['doc']], ['ale', 'Alertas', 'alertas', ['doc', 'maq']], ['lix', 'Reciclagem', 'lixeira', ['doc', 'maq']]];
const ADM_TXT = { doc: 'Listas, aparência (cores das normas e semáforo das percentagens), alertas e Reciclagem da Gestão documental. Utilizadores, perfis e permissões definem-se em Configurações.', maq: 'Alertas e Reciclagem de Máquinas. Utilizadores, perfis e permissões definem-se em Configurações.' };
/** Sub-abas da Administração do módulo «s» a que a pessoa tem acesso. Em Máquinas, quem gere os equipamentos também altera os alertas. */
const admSubs = s => ADM_SUBS.filter(([k, , sec, mods]) => mods.includes(s) && (podeVerCfg(sec) || (k === 'ale' && s === 'maq' && podeGerirEqu()))).map(([k, l]) => [k, l]);
const admSub = {}; // sub-aba escolhida em cada módulo
/** True se estamos numa aba «Administração» de um módulo. */
const ehAdm = () => tab in ADM_ABAS;
/** True na sub-aba Reciclagem da Administração do RMM (tem o seu próprio ecrã, em rmm-admin.js). */
const lixDoRmm = () => tab === 'rm_ad' && typeof rmS !== 'undefined' && rmS.adSub === 'lixeira';
/** True na sub-aba Reciclagem da Administração das Não Conformidades (nc-config.js). */
/** True na sub-aba Reciclagem da Administração da Soldadura (sol-base.js). */
const lixDoSol = () => tab === 'sol_ad' && typeof solS !== 'undefined' && solS.adSub === 'lixeira';
/** True na sub-aba Reciclagem da Administração da Gestão Estratégica (ge-admin.js). */
const lixDoGe = () => tab === 'ge_ad' && typeof geS !== 'undefined' && geS.adSub === 'lixeira';
/** True na sub-aba Reciclagem da Administração da Orçamentação (orc-param.js). */
const lixDoOrc = () => tab === 'orc_ad' && typeof orcS !== 'undefined' && orcS.adSub === 'lixeira';
/** True na Administração das Auditorias (só tem Reciclagem). */
const lixDoAut = () => tab === 'aut_ad' && typeof autS !== 'undefined' && autS.adSub === 'lixeira';
/** True na sub-aba Reciclagem da Administração dos Dossiers (dossiers.js). */
const lixDoDosX = () => tab === 'dos_ad' && typeof dosS !== 'undefined' && dosS.adSub === 'lixeira';
const lixDoNc = () => tab === 'nc_cf' && typeof ncS !== 'undefined' && ncS.cfgSub === 'lixeira';
/** Sub-aba aberta, seja em Configurações, na Administração de um módulo ou na Reciclagem da Administração do RMM. */
const subCfgAtual = () => (ehAdm() ? admSub[ADM_ABAS[tab]] : lixDoRmm() || lixDoNc() || lixDoSol() || lixDoGe() || lixDoOrc() || lixDoAut() || lixDoDosX() ? 'lix' : cfgSub);
/** Ao abrir a Administração: os dados voltam a ser pedidos ao servidor e a Reciclagem fica filtrada pelo módulo. */
function abrirAdm() {
  LX_SEC = ADM_ABAS[tab] || '';
  ALE = LIS = LIX = null;
}

/** Abre Configurações. A Auditoria abre já filtrada pela secção em que se está (no ecrã inicial mostra tudo). */
function abrirCfg() {
  tab = 'cfg';
  AU.secao = secao || '';
  AU.entidade = '';
  LX_SEC = secao === 'doc' || secao === 'maq' || secao === 'rmm' || secao === 'nc' || secao === 'sol' || secao === 'ge' || secao === 'orc' || secao === 'aut' || secao === 'dos' ? secao : ''; // a Reciclagem também abre filtrada pela secção
  AUD = UL = PF = ALE = CP = LIS = LIX = null;
}

let cfgSub = 'pes',
  tabAntes = 'capa'; // aba em que estava antes de abrir as notificações (pelo sino)

/** O que cada secção mostra em Configurações: «Listas» é só da Gestão documental e os «Alertas» do RMM ainda não existem.
 *  No ecrã inicial (sem secção) aparece tudo. */
const cfgNaSecao = k => k !== 'lis' && !(k === 'ale' && (secao === 'rmm' || secao === 'nc' || secao === 'sol' || secao === 'ge' || secao === 'orc' || secao === 'aut' || secao === 'dos')) && !(secao in { doc: 1, maq: 1 } && admSubs(secao).some(x => x[0] === k)); // (Listas já não aparece em Configurações: está só na Administração da Gestão documental; em Gestão documental e Máquinas, Alertas e Reciclagem também estão na aba Administração)

/** Sub-abas de Configurações visíveis conforme as permissões e a secção em que se está. */
const subCfg = () => {
  const L = [];
  if (['pessoas', 'utilizadores', 'perfis'].some(podeVerCfg)) L.push(['pes', 'Pessoas e acessos']);
  [['set', 'Setores', 'pessoas'], ['lis', 'Listas', 'listas'], ['ale', 'Alertas', 'alertas'], ['apa', 'Aparência', 'aparencia'], ['aud', 'Auditoria', 'auditoria'], ['eml', 'E-mail', 'email'], ['lix', 'Reciclagem', 'lixeira'], ['man', 'Manutenção', 'copias']].forEach(([k, l, sec]) => {
    if ((podeVerCfg(sec) || (k === 'ale' && secao === 'maq' && podeGerirEqu())) && cfgNaSecao(k)) L.push([k, l]);
  });
  return L;
};

/** Secção de permissões de cada sub-aba de Configurações. */
const CFG_DE_SUB = { set: 'pessoas', lis: 'listas', ale: 'alertas', apn: 'aparencia', apa: 'aparencia', aud: 'auditoria', lix: 'lixeira', man: 'copias', eml: 'email' };

/** Em modo de consulta: desativa os campos e tira os botões de alteração da sub-aba aberta. */
function soLeituraCfg() {
  const sub = subCfgAtual(),
    sec = CFG_DE_SUB[sub],
    raiz = $('#cfg-corpo') || $('#rm-ad') || $('#nc-cfg-corpo') || $('#sol-ad') || $('#ge-ad') || $('#orc-ad') || $('#aut-corpo') || $('#dos-corpo');
  if (emCfg('cop') && raiz && !(U.papel === 'admin' || U.permissoes?.restaurarCopias)) raiz.querySelectorAll('[data-rest]').forEach(x => x.remove());
  if ((tab !== 'cfg' && !ehAdm() && !lixDoRmm() && !lixDoNc() && !lixDoSol() && !lixDoGe() && !lixDoOrc() && !lixDoAut() && !lixDoDosX()) || !sec || !raiz || podeEditarCfg(sec) || sec === 'auditoria') return;
  if (sub === 'ale' && secao === 'maq') return; // os avisos dos equipamentos tratam da consulta sozinhos
  raiz.querySelectorAll('input:not([type=search]):not(#man-pw), select, textarea').forEach(x => !x.closest('.eqalerta') && (x.disabled = true));
  raiz
    .querySelectorAll('#na,#ns,#apn-sv,#apn-rp,#lis-sv,#lis-rs,[data-ladd],[data-lx],[data-lup],[data-ldn],#ale-sv,#ale-run,#lem-add,[data-lem-x],#apsv,#aplr,#cnr,#ap3r,#lx-sv,#lx-vz,#lx-rl,#lx-todos,.lx-ck,[data-lr],[data-ld],#cp-agora,#cp-sv,[data-rest],[data-capag],label:has(#aplg)')
    .forEach(x => x.remove());
  raiz.insertAdjacentHTML('afterbegin', '<p class="ro-aviso">🔒 Só tem acesso de consulta nesta secção: pode ver, mas não alterar.</p>');
}

/** True se estamos nessa sub-aba de Configurações. */
let manSub = 'cop'; // dentro de Manutenção: 'cop' (Backup) ou 'dia' (Diagnóstico)
const emCfg = k => (tab === 'cfg' && (cfgSub === k || (cfgSub === 'man' && manSub === k) || (cfgSub === 'pes' && (k === 'usr' || k === 'per')))) || (ehAdm() && admSub[ADM_ABAS[tab]] === k) || (k === 'lix' && (lixDoRmm() || lixDoNc() || lixDoSol() || lixDoGe() || lixDoOrc() || lixDoAut() || lixDoDosX()));

/** Desenha a aba Configurações (sub-abas + conteúdo da escolhida). */
function vCfg() {
  const L = subCfg();
  if (!L.some(x => x[0] === cfgSub)) cfgSub = L[0] ? L[0][0] : 'pes';
  const v = { pes: vAcessos, set: vSet, lis: vLis, apa: vApar, ale: vAle, eml: vEmail, lix: vLix, man: vMan, aud: vAud }[cfgSub]();
  return modelo('nucleo/v-cfg', { abas: L.map(([k, l]) => `<button role="tab" aria-selected="${k === cfgSub}" data-cs="${k}">${l}</button>`).join(''), conteudo: v });
}

/** Desenha a aba «Administração» da Gestão documental ou de Máquinas (sub-abas + conteúdo da escolhida). */
function vAdm() {
  const s = ADM_ABAS[tab],
    L = admSubs(s);
  if (!L.some(x => x[0] === admSub[s])) admSub[s] = L[0] ? L[0][0] : '';
  const v = { lis: vLis, apn: vAparNormas, ale: vAle, lix: vLix }[admSub[s]];
  return modelo('nucleo/v-adm', { cabecalho: `<div class="adm-cab"><h2>Administração</h2><p class="note">${ADM_TXT[s]}</p></div>`, abas: L.map(([k, l]) => `<button role="tab" aria-selected="${k === admSub[s]}" data-as="${k}">${l}</button>`).join(''), conteudo: v ? v() : '' });
}

/** Abre uma aba da secção atual (usada pelas abas do cabeçalho e pelos favoritos). */
function irParaAba(k) {
  tab = k;
  if (ehAdm()) abrirAdm();
  if (tab === 'maq_mt') EQS.sub = 'mat';
  if (tab === 'cad' && typeof eqCadAbas === 'function' && !eqCadAbas().some(x => x[0] === EQS.sub)) EQS.sub = eqCadAbas().some(x => x[0] === EQS.antCad) ? EQS.antCad : eqCadAbas()[0][0];
  if (tab === 'equ' && typeof eqCadAbas === 'function' && (eqCadAbas().some(x => x[0] === EQS.sub) || EQS.sub === 'mat')) EQS.sub = EQS.antEq && EQS.antEq !== 'mat' ? EQS.antEq : 'hoje';
  if (tab === 'plan') {
    calMes = today.slice(0, 7);
    planVista = 'lista';
  }
  render();
  if (tab === 'nor') {
    norDet = '';
    carregarAnexosNormas();
  }
  if (tab === 'not') abrirNot();
}

/** Redesenha o ecrã inteiro: abas, cabeçalho e o conteúdo da aba atual. */
function render() {
  if (!U) return;
  // Quem entrou na Manutenção com a palavra-passe do suporte perde o acesso ao sair desta aba: na próxima vez pede-se de novo.
  if (U.manutencao && !U.suporte && !(tab === 'cfg' && cfgSub === 'man')) {
    U.manutencao = false;
    CP = null;
    DIA = null;
    jpost('/api/manutencao/bloquear', 'POST', {}).catch(() => {});
  }
  aplicarTema();
  if (secao && !podeSecao(secao)) secao = null;
  const sd = SEC_DA_ABA[tab]; // uma ligação vinda de outra secção (ex.: notificação de equipamento) abre a secção certa
  if (sd && sd !== secao) {
    if (podeSecao(sd)) {
      secao = sd;
      try {
        history.replaceState(null, '', location.pathname + location.search + '#' + sd);
      } catch (x) {}
    } else tab = 'capa';
  }
  if (!secao && tab !== 'cfg' && tab !== 'not') tab = 'capa';
  const T = tabs();
  if (secao === 'maq' && (tab === 'equ' || tab === 'cad' || tab === 'maq_mt') && typeof eqCadAbas === 'function') {
    // «Materiais» e «Cadastros» são abas ao lado de «Equipamentos»: quem escolhe um material, um cadastro (ou uma execução…) por código muda de aba sozinho
    if (tab === 'maq_mt') EQS.sub = 'mat';
    const ehMat = EQS.sub === 'mat',
      ehCad = eqCadAbas().some(x => x[0] === EQS.sub);
    if (ehCad) EQS.antCad = EQS.sub;
    else if (!ehMat) EQS.antEq = EQS.sub;
    tab = ehMat ? 'maq_mt' : ehCad ? 'cad' : 'equ';
  }
  if (tab !== 'capa' && tab !== 'not' && tab !== 'cfg' && !T.some(t => t[0] === tab)) tab = T[0] ? T[0][0] : 'capa';
  document.body.classList.toggle('em-modulo', !!secao && tab !== 'capa');
  if (secao && tab !== 'capa' && typeof corModulo === 'function') document.body.style.setProperty('--mc', corModulo(secao));
  const navT = tab === 'capa' ? [] : T.filter(t => t[0] !== 'not');
  // cada aba tem a sua ★ (favorito do utilizador); aparece ao passar o rato, na aba aberta e nas favoritas
  $('#nav').innerHTML = navT
    .map(([k, l]) => {
      const f = typeof ehFavorito === 'function' && ehFavorito('t:' + k);
      return modelo('nucleo/render', { classeFav: f ? ' fav' : '', selecionada: k === tab, aba: k, rotulo: l, marcada: !!f, rotuloAria: f ? 'Tirar a aba dos favoritos' : 'Marcar a aba como favorita', dica: f ? 'Tirar dos favoritos' : 'Marcar como favorita', estrela: f ? '★' : '☆' });
    })
    .join('');
  $('#nav')
    .querySelectorAll('button[data-t]')
    .forEach(b => (b.onclick = () => irParaAba(b.dataset.t)));
  $('#nav')
    .querySelectorAll('button[data-tf]')
    .forEach(b => (b.onclick = () => (alternarFavorito('t:' + b.dataset.tf), render())));
  // no cabeçalho, dentro de um módulo, o nome do sistema dá lugar ao nome do módulo
  if (secao && typeof nomeModulo === 'function') {
    $('#tit').textContent = nomeModulo(secao);
    $('#tit').title = 'Ir para a página inicial de ' + nomeModulo(secao);
    $('#sub').hidden = true;
  } else $('#tit').title = 'Ir para o ecrã inicial';
  guardarNav();
  desenharUtilizador();
  if (typeof desenharLateral === 'function') desenharLateral();
  $('#app').innerHTML = {
    resumo: vResumo,
    docs: vDocs,
    req: vReq,
    plan: vPlan,
    equ: vEqu,
    maq_pn: vEqu,
    maq_mt: vEqu,
    rm_pn: vRmm,
    rm_eq: vRmm,
    rm_cal: vRmm,
    rm_cr: vRmm,
    rm_rel: vRmm,
    rm_ad: vRmm,
    sol_pn: vSol,
    sol_ep: vSol,
    sol_ce: vSol,
    sol_va: vSol,
    sol_co: vSol,
    sol_rel: vSol,
    sol_ad: vSol,
    ge_pn: vGe,
    ge_in: vGe,
    ge_da: vGe,
    ge_ev: vGe,
    ge_ri: vGe,
    ge_rv: vGe,
    ge_rel: vGe,
    ge_ad: vGe,
    orc_pn: vOrc,
    orc_lt: vOrc,
    orc_pa: vOrc,
    orc_ad: vOrc,
    aut_pn: vAut,
    aut_in: vAut,
    aut_ex: vAut,
    aut_cf: vAut,
    aut_ef: vAut,
    aut_dc: vAut,
    aut_lc: vAut,
    aut_rt: vAut,
    aut_rq: vAut,
    aut_rl: vAut,
    aut_ad: vAut,
    dos_lt: vDos,
    dos_ad: vDos,
    nc_pn: vNc,
    nc_reg: vNc,
    nc_ac: vNc,
    nc_cu: vNc,
    nc_cf: vNc,
    capa: vCapa,
    cfg: vCfg,
    doc_ad: vAdm,
    maq_ad: vAdm,
    cad: vEqu,
    nor: vNor,
    drel: vRelDoc,
    not: vNot
  }[tab]();
  $('#app')
    .querySelectorAll('[data-cs]')
    .forEach(
      b =>
        (b.onclick = () => {
          cfgSub = b.dataset.cs;
          if (cfgSub === 'aud') {
            AUD = null;
            audSec = 'reg';
            SES = null;
          }
          if (cfgSub === 'pes') {
            UL = null;
            PF = null;
          }
          if (cfgSub === 'ale') ALE = null;
          if (cfgSub === 'man') {
            CP = null;
            DIA = null;
          }
          if (cfgSub === 'lis') LIS = null;
          if (cfgSub === 'eml') EML = null;
          if (cfgSub === 'lix') LIX = null;
          render();
        })
    );
  $('#app')
    .querySelectorAll('[data-as]')
    .forEach(
      b =>
        (b.onclick = () => {
          admSub[ADM_ABAS[tab]] = b.dataset.as;
          ALE = LIS = LIX = null;
          render();
        })
    );
  bind();
  pintarNb();
  acessivel();
  LP.ensinaAcao();
  requestAnimationFrame(() => LP.ajustar());
  setTimeout(() => LP.ajustar(), 250); // 2.º ajuste: o texto e as fontes acabam de assentar (o estado vazio muda de altura)
}

/* Teclado: todas as linhas clicáveis (as que abrem uma ficha ao clicar) entram na ordem do Tab e abrem com Enter ou Espaço.
   As da lista padrão já saem assim de lista-padrao.js; aqui ficam as restantes (tr.c, tr.sol-lk, tr[data-p] …). */
const LINHAS_CLICAVEIS = '#app tr.c, #app tr.sol-lk, #app tr[data-p], #app tr[data-s], #app tr[data-u], #app tr[data-t], #app tr[data-ti], #app tr[data-mx], #app tr[data-ad], #app tr[data-neq]';
function acessivel() {
  document.querySelectorAll(LINHAS_CLICAVEIS).forEach(tr => {
    if (!tr.hasAttribute('tabindex')) tr.setAttribute('tabindex', '0');
  });
}
document.addEventListener('keydown', ev => {
  const t = ev.target;
  if ((ev.key === 'Enter' || ev.key === ' ') && t.matches && t.matches('tr[tabindex]:not([data-lpk])') && t.matches(LINHAS_CLICAVEIS)) {
    ev.preventDefault();
    t.click();
  }
});

/** Liga os eventos (cliques, filtros…) do ecrã que acabou de ser desenhado. Cada ecrã tem a sua função «ligar…». */
/** Nas listas vazias por causa de filtros («… com estes filtros.») acrescenta o botão «Limpar filtros» (usa o que a própria página já tem). */
function vaziosComAcao() {
  const lim = [...document.querySelectorAll('main button')].find(b => !b.disabled && /^\s*Limpar filtros\s*$/.test(b.textContent));
  if (!lim) return;
  document.querySelectorAll('main .note, main td, main p, main .vazio').forEach(el => {
    if (el.children.length || el.dataset.va || !/com (estes|este) filtros?\.?\s*$/.test(el.textContent)) return;
    el.dataset.va = 1;
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 's';
    b.textContent = 'Limpar filtros';
    b.style.marginLeft = '10px';
    b.onclick = () => lim.click();
    el.append(b);
  });
}

function bind() {
  vaziosComAcao();
  ligarDocumentos();
  ligarMatriz();
  ligarNotificacoes();
  ligarResumo();
  ligarPlaneamento();
  ligarEquipamentos();
  ligarCapa();
  ligarNc();
  ligarConfiguracoes();
  ligarNormas();
  ligarAparencia();
  ligarDefinicoes();
  ligarDiagnostico();
  ligarExtras();
  ligarMassa();
  ligarRelatorio();
  soLeituraCfg();
  semExportar();
  marcarCaixasSemRolagem();
  melhorarFicheiros($('#app'));
  // quem só consulta não vê os botões de criar
  if (!podeEditar('docs')) document.querySelectorAll('#nd').forEach(x => x.remove());
  if (!podeEditar('plan')) document.querySelectorAll('#nt').forEach(x => x.remove());
}


/** Atualiza o texto do botão do tema sem fechar o menu do utilizador. */
function rotulosMenu() {
  if ($('#tema')) $('#tema').textContent = 'Tema: ' + TEMAS.find(x => x[0] === tema())[1] + ' (alternar)';
}

/** Zona do utilizador no cabeçalho: sino de notificações, ajuda e menu do utilizador (palavra-passe, tema, sair); o ponto de ligação só aparece se houver erro. */
function desenharUtilizador() {
  const notpAberto = !!$('#notp') && !$('#notp').hidden,
    estavaAberto = !!$('#umm') && !$('#umm').hidden; // um redesenho (ex.: dados novos) não deve fechar o menu
  $('#us').innerHTML = modelo('nucleo/desenhar-utilizador', { estado: e(ST.t || 'A ligar…'), tab: tab === 'not' ? ' on' : '', notAtiva: tab === 'not', ic: ic('sino', 24), iconeAjuda: ic('ajuda', 24), nome: e(U.nome), iconeUtilizador: ic('utilizador', 24), iconeSeta: ic('baixo', 14), papel: U.papel === 'admin' ? 'Administrador' : 'Utilizador', nomeTema: TEMAS.find(x => x[0] === tema())[1] });
  $('#st').className = 'dot ' + (ST.erro ? 'bad' : 'ok');
  const menu = $('#umm');
  if (notpAberto) alternarNotp(true); // um redesenho não fecha o painel do sino
  if (estavaAberto) {
    menu.hidden = false;
    $('#umb').setAttribute('aria-expanded', 'true');
  }
  $('#umb').onclick = ev => {
    ev.stopPropagation();
    $('#notp').hidden = true;
    $('#bell').setAttribute('aria-expanded', 'false');
    menu.hidden = !menu.hidden;
    $('#umb').setAttribute('aria-expanded', String(!menu.hidden));
  };
  $('#sobre').onclick = () => {
    menu.hidden = true;
    abrirSobre();
  };
  if ($('#ps'))
    $('#ps').onclick = () => {
      menu.hidden = true;
      editSenha();
    };
  // o tema: o menu fica aberto (só fecha ao clicar no nome outra vez ou fora dele)
  $('#tema').onclick = () => {
    guardarPref({ tema: proximo(TEMAS, tema()) });
    aplicarTema();
    rotulosMenu();
  };
  $('#ajuda').onclick = () => abrirAjuda();
  $('#bell').onclick = ev => {
    ev.stopPropagation();
    if (tab === 'not') {
      tab = tabAntes && tabAntes !== 'not' ? tabAntes : 'capa'; // clicar outra vez no sino volta ao que estava a ver
      render();
      return;
    }
    alternarNotp(); // fora da aba Notificações, o sino abre um painel com as últimas (comum/notificacoes.js)
  };
  $('#so').onclick = async () => {
    try {
      await jpost('/api/logout', 'POST');
    } catch (x) {}
    U = null;
    S = { v: 2, versao: 0, docs: [], tasks: [] };
    BASE = baseVazia();
    P = [];
    NN = { lista: [], nao: 0 };
    NEW = new Set();
    EQ = null;
    secao = null;
    tab = 'capa';
    try {
      history.replaceState(null, '', location.pathname + location.search);
    } catch (x) {}
    aplicarTema();
    ecraLogin();
  };
  pintarNb();
}
document.addEventListener('click', ev => {
  const m = document.getElementById('umm');
  if (m && !m.hidden && !ev.target.closest('.um')) m.hidden = true;
  const n = document.getElementById('notp');
  if (n && !n.hidden && !ev.target.closest('.umn')) n.hidden = true;
});
document.addEventListener('keydown', ev => {
  const n = document.getElementById('notp');
  if (ev.key === 'Escape' && n && !n.hidden) (n.hidden = true), $('#bell')?.setAttribute('aria-expanded', 'false');
});

/** Preferências do utilizador (tema, colunas escondidas…): guardadas no servidor, por utilizador. */
function guardarPref(patch) {
  if (!U) return;
  U.pref = Object.assign({}, U.pref, patch);
  api('/api/preferencias', { method: 'PUT', body: JSON.stringify(patch) }).catch(x => toast('Não foi possível guardar a preferência: ' + x.message, 'erro'));
}

/* Roda do rato sobre uma caixa com rolagem (tabelas): se a caixa cabe inteira, ou só tem 1-3 px de sobra (arredondamentos), deixa de ser
   «rolável» na vertical (classe sem-rolar-y) e a página rola pelo caminho normal do navegador, com a rolagem suave habitual.
   (Antes a roda era repassada à mão com scrollBy, o que tirava a suavidade.) Se o conteúdo crescer, a classe sai no movimento seguinte da roda. */
const CAIXAS_TABELA = '.tw, [class*="-tw"]';
/** Marca (ou desmarca) uma caixa de tabela conforme tenha, ou não, por onde rolar na vertical. */
const marcarCaixa = el => el.classList.toggle('sem-rolar-y', el.scrollHeight - el.clientHeight <= 3);
/** Corre depois de cada desenho da tela e quando a janela muda de tamanho. */
function marcarCaixasSemRolagem() {
  document.querySelectorAll(CAIXAS_TABELA).forEach(marcarCaixa);
}
window.addEventListener('resize', marcarCaixasSemRolagem);
document.addEventListener(
  'wheel',
  e => {
    if (e.ctrlKey || Math.abs(e.deltaY) <= Math.abs(e.deltaX)) return;
    for (let el = e.target instanceof Element ? e.target : null; el && el !== document.body && el !== document.documentElement; el = el.parentElement) {
      if (/^(TEXTAREA|SELECT|DIALOG)$/.test(el.tagName)) return;
      if (!el.matches(CAIXAS_TABELA) && !['auto', 'scroll'].includes(getComputedStyle(el).overflowY)) continue;
      marcarCaixa(el);
      return;
    }
  },
  { passive: true, capture: true }
);
