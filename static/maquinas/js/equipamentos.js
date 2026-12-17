/* build:31 */
/* =====================================================================
   EQUIPAMENTOS — manutenção preventiva e corretiva das máquinas.
   Abas do módulo Máquinas: Painel (equip-painel.js) · Equipamentos (sub-abas Execuções, Intervenções, Matriz e Relatórios) · Cadastros
   (equip-cadastros.js: equipamentos, tipos de intervenção preventiva, materiais, unidades e grupos). Os avisos configuram-se em Administração › Alertas.
   Permissões (Configurações › Utilizadores/Perfis): módulo «Equipamentos» sem acesso / só consulta / editar
   (editar = registar intervenções, avarias e materiais) + opção «Gerir equipamentos» (cadastro, planos, tipos, apagar).
   Os dados vêm de /api/equip e cada gravação é feita ao servidor registo a registo (com Auditoria e Notificações).
   ===================================================================== */

let EQ = null, // dados do servidor (null = ainda por carregar; {erro} = falhou)
  EQT = {}, // tipos de intervenção preventiva por id
  EQ_OFF = 0, // diferença entre o relógio do servidor e o deste computador (ms)
  eqProm = null; // pedido em curso (partilhado, para não pedir duas vezes)
const EQS = { sub: 'hoje', f: '', fa: '', fr: '', fi: 'ativos', h: 30, q: '', day: '', yr: '', ry: '', mq: '', mg: false, hq: '', hs: '', ho: 1, ed: null, day2: '', ord: -1, rc: null, rcy: '', cf: {}, hx: 0 };

const podeEqu = () => nivelMod('equ') === 'editar';
const EQ_MOD = { equip: 'eqeq', tipos: 'eqtp', mat: 'eqmt', un: 'equn' }; // cada cadastro de Máquinas tem o seu nível de acesso
/** Pode editar este cadastro (equip, tipos, mat, un)? «int» = apagar intervenções concluídas. Admin e gestão completa podem tudo. */
const podeEq = k =>
  !!U &&
  (U.papel === 'admin' ||
    (nivelMod('equ') === 'editar' && !!U.permissoes?.gerirEquipamentos) ||
    (k === 'int' ? nivelMod('equ') === 'editar' && !!U.permissoes?.eqApagarInterv : nivelMod(EQ_MOD[k]) === 'editar'));
const podeGerirEqu = () => !!U && (U.papel === 'admin' || (nivelMod('equ') === 'editar' && !!U.permissoes?.gerirEquipamentos));
/** Ajustar (contar/corrigir) o stock de um material: administradores, gestão completa ou a opção própria. */
const podeEditarTempo = () => podeGerirEqu() || (nivelMod('equ') === 'editar' && !!U.permissoes?.eqEditarTempo);
const podeAjustarStock = () => podeGerirEqu() || (nivelMod('equ') === 'editar' && !!U.permissoes?.eqAjustarStock);
const EQ_UN = { d: 'dias', m: 'meses', a: 'anos' };
const EQ_ST = { at: 'em atraso', hj: 'hoje', br: 'em breve', ok: 'em dia', sd: 'sem data' };
const EQ_EXTRA = ['Avaria', 'Reparação', 'Outra'];

// ------------------------------------------------------------------ DATAS E TEXTOS
const eqIso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const eqHoje = () => eqIso(new Date());
const eqMs = s => Date.parse(String(s).replace(' ', 'T') + 'Z');
const eqAgora = () => Date.now() + EQ_OFF;
const eqHora = s => new Date(eqMs(s)).toTimeString().slice(0, 5);
/** Segundos de trabalho de uma intervenção em curso (sem as pausas). */
const eqTrab = i => Math.max(0, (eqAgora() - eqMs(i.t0)) / 1e3 - (i.ps || 0) - (i.pz ? (eqAgora() - eqMs(i.pz)) / 1e3 : 0));
const eqFm = s => {
  s = Math.round(s || 0);
  const h = Math.floor(s / 3600),
    m = Math.floor((s % 3600) / 60);
  return h ? h + 'h' + String(m).padStart(2, '0') : m + ' min';
};
/** Campos «h» e «min» da duração (as horas podem passar de 24: há intervenções que demoram dias). secs = valor inicial (null = vazio). */
function eqDurCampos(p, secs, rot) {
  const h = secs == null ? '' : Math.floor(secs / 3600),
    m = secs == null ? '' : Math.floor((secs % 3600) / 60);
  return `<label>${rot}<span class="eqdur"><input type="number" id="${p}-h" min="0" step="1" value="${h}" data-v0="${h}" aria-label="Horas"> h <input type="number" id="${p}-m" min="0" max="59" step="1" value="${m}" data-v0="${m}" aria-label="Minutos"> min</span></label>`;
}
/** Lê os campos de eqDurCampos → { duracaoH, duracaoM }, ou null se estão vazios (ou, com soAlterado, se ninguém mexeu neles). */
function eqLerDur(p, soAlterado) {
  const h = $('#' + p + '-h'),
    m = $('#' + p + '-m');
  if (!h || !m || (h.value === '' && m.value === '') || (soAlterado && h.value === h.dataset.v0 && m.value === m.dataset.v0)) return null;
  return { duracaoH: h.value === '' ? 0 : +h.value, duracaoM: m.value === '' ? 0 : +m.value };
}
/** Próxima data: última + n dias/meses/anos (nos meses, se o dia não existir usa o último dia do mês). */
function eqAdd(d, n, u) {
  if (!d || !(n > 0)) return null;
  const [y, m, dd] = d.split('-').map(Number);
  if (u === 'd') return eqIso(new Date(y, m - 1, dd + n));
  const tot = y * 12 + (m - 1) + n * (u === 'a' ? 12 : 1),
    y2 = Math.floor(tot / 12),
    m2 = tot % 12,
    ult = new Date(y2, m2 + 1, 0).getDate();
  return `${y2}-${String(m2 + 1).padStart(2, '0')}-${String(Math.min(dd, ult)).padStart(2, '0')}`;
}
const eqDif = x => {
  const a = x.split('-').map(Number),
    b = eqHoje().split('-').map(Number);
  return Math.round((Date.UTC(a[0], a[1] - 1, a[2]) - Date.UTC(b[0], b[1] - 1, b[2])) / 864e5);
};
const eqDd = dd => (dd < 0 ? 'há ' + -dd + ' d' : dd === 0 ? 'hoje' : 'em ' + dd + ' d');
const eqSt = l => {
  const nx = eqAdd(l.d, l.n, l.u);
  if (!nx) return { s: 'sd', nx, dd: 9e4 };
  const dd = eqDif(nx);
  return { s: dd < 0 ? 'at' : dd === 0 ? 'hj' : dd <= EQS.h ? 'br' : 'ok', nx, dd };
};
const eqBd = (s, txt) => `<span class="eqb eq-${s}">${e(txt)}</span>`;
const eqNat = (a, b) => String(a).localeCompare(String(b), 'pt', { numeric: true });

const eqEq = id => EQ.equipamentos.find(m => m.id === id);
const eqTx = id => EQT[id]?.t || '#' + id;
const eqRef = m => (m ? m.cod + (m.desc ? ' · ' + m.desc : '') : '(equipamento apagado)');
const eqLinhas = m => m.plano.map(l => ({ l, t: eqTx(l.tipoId), ...eqSt(l) })).sort((a, b) => a.dd - b.dd || eqNat(a.t, b.t));
const eqFoto = m => (m.foto ? `/api/equip/foto/${m.id}?v=${encodeURIComponent(m.foto)}` : '');
const eqThumb = m => (m.foto ? `<img class="eqth" loading="lazy" src="${eqFoto(m)}" alt="">` : '');
const eqMat = i => (i.mt && i.mt.length ? i.mt.map(x => e(x.n) + ' ' + x.q + ' ' + e(x.u)).join('; ') : i.nm ? 'sem materiais' : '');
const eqIt = i =>
  (i.x ? `<span class="bad"><b>${e(i.tp || 'Intervenção Corretiva')}:</b></span> ${e(i.desc)}` : (i.it || []).map(v => (i.t1 ? (v.f ? '✓ ' : '✗ ') : '') + e(v.x) + (v.n ? ' — ' + e(v.n) : '')).join('<br>')) +
  (eqMat(i) ? `<div class="note">Materiais: ${eqMat(i)}</div>` : '');
const eqPode = i => podeEq('int') || (!i.t1 && i.util.toLowerCase() === U.username.toLowerCase()); // quem pode apagar/cancelar

// ------------------------------------------------------------------ CARREGAR
function carregarEqu() {
  if (eqProm) return eqProm;
  eqProm = (async () => {
    try {
      EQ = await api('/api/equip').then(r => r.json());
      EQT = Object.fromEntries(EQ.tipos.map(t => [t.id, t]));
      EQ_OFF = Date.parse(EQ.agora.replace(' ', 'T') + 'Z') - Date.now();
      if (!EQS.day) EQS.day = eqHoje();
      if (!EQS.day2) EQS.day2 = EQS.day;
      if (!EQS.hI) {
        EQS.hI = 1;
        EQS.h = APAR.semaforoEq?.amarelo || 30; // amarelo do semáforo dos equipamentos (Configurações › Aparência)
      }
    } catch (x) {
      if (U) EQ = { erro: 'Não foi possível carregar os equipamentos: ' + x.message };
    }
  })().finally(() => (eqProm = null));
  return eqProm;
}
/** Recarrega e redesenha o ecrã (depois de gravar). */
async function eqAtualizar() {
  await carregarEqu();
  if (emEqu() || tab === 'resumo' || tab === 'capa') render();
}

// ------------------------------------------------------------------ ECRÃ PRINCIPAL
/** True se estamos numa das abas de Máquinas (Equipamentos ou Cadastros). */
const emEqu = () => tab === 'equ' || tab === 'cad' || tab === 'maq_pn' || tab === 'maq_mt';
const EQ_SUBS = () => [['hoje', 'Execuções'], ['reg', 'Intervenções'], ['tmp', 'Tempo por equipamento'], ['mx', 'Matriz'], ...(podeVer('eqrel') || podeGerirEqu() ? [['rel', 'Relatórios']] : [])]; // os avisos estão em Administração › Alertas

function vEqu() {
  if (EQ === null) {
    carregarEqu().then(() => emEqu() && render());
    return '<p class="note">A carregar os equipamentos…</p>';
  }
  if (EQ.erro) return `<p class="bad">${e(EQ.erro)}</p><button class="s" data-eq="rt">Tentar de novo</button>`;
  if (tab === 'maq_pn') return `<div id="eq-corpo">${eqPainelV()}</div>`;
  if (tab === 'maq_mt') EQS.sub = 'mat';
  else if (tab === 'cad') {
    if (!eqCadAbas().some(x => x[0] === EQS.sub)) EQS.sub = eqCadAbas()[0][0]; // o 1.º cadastro a que tem acesso
  } else if (!EQ_SUBS().some(x => x[0] === EQS.sub)) EQS.sub = 'hoje';
  const corpo = eqCorpo();
  if (tab === 'cad' || tab === 'maq_mt') return `<div id="eq-corpo">${corpo}</div>`; // os cadastros têm só o segundo nível de abas (dentro do corpo)
  return `<div class="subnav" role="tablist">${EQ_SUBS().map(([k, l]) => `<button role="tab" aria-selected="${k === EQS.sub}" data-eq="sub" data-x="${k}">${l}</button>`).join('')}<span class="sp"></span>${/* Leitura de código desativada por agora — para voltar, descomente: <button class="s" data-eq="scan" title="Identificar um material ou equipamento pelo código QR ou de barras">▦ Ler código</button> */''}</div><div id="eq-corpo">${corpo}</div>`;
}

/** Redesenha só o corpo (para a pesquisa não perder o cursor). */
function eqRepintar(focoId) {
  const c = $('#eq-corpo');
  if (!c || !EQ || EQ.erro) return render();
  c.innerHTML = eqCorpo();
  if (focoId && $('#' + focoId)) {
    const i = $('#' + focoId),
      p = i.value.length;
    i.focus();
    try {
      i.setSelectionRange(p, p);
    } catch (x) {}
  }
}
function ligarEquipamentos() {
  /* os eventos são tratados no fim deste ficheiro (um só ouvinte para a aba e para as janelas) */
}

// --- filtros comuns
const eqOptsEq = (sel_, soAtivos = true) =>
  EQ.equipamentos
    .filter(m => (soAtivos ? m.ativo : true) || m.id === +sel_)
    .sort((a, b) => eqNat(a.cod, b.cod))
    .map(m => `<option value="${m.id}"${+sel_ === m.id ? ' selected' : ''}>${e(eqRef(m))}</option>`)
    .join('');
const eqFiltros = () => {
  const areas = [...new Set(EQ.equipamentos.map(m => m.area).filter(Boolean))].sort(eqNat),
    resps = [...new Map(EQ.equipamentos.filter(m => m.respId).map(m => [m.respId, m.resp])).entries()].sort((a, b) => eqNat(a[1], b[1]));
  return `<select data-eq="f" aria-label="Equipamento"><option value="">Todos os equipamentos</option>${eqOptsEq(EQS.f)}</select>
 ${areas.length ? `<select data-eq="fa" aria-label="Setor"><option value="">Todos os setores</option>${areas.map(a => `<option${EQS.fa === a ? ' selected' : ''}>${e(a)}</option>`).join('')}</select>` : ''}
 ${resps.length ? `<select data-eq="fr" aria-label="Responsável"><option value="">Todos os responsáveis</option>${resps.map(([id, n]) => `<option value="${id}"${EQS.fr === String(id) ? ' selected' : ''}>${e(n)}</option>`).join('')}</select>` : ''}`;
};
const eqVisiveis = () => EQ.equipamentos.filter(m => m.ativo && (!EQS.f || m.id === +EQS.f) && (!EQS.fa || m.area === EQS.fa) && (!EQS.fr || String(m.respId) === EQS.fr));

// --- filtros nos cabeçalhos das tabelas (texto livre ou lista de valores)
const eqCfV = (t, c) => (EQS.cf[t] || {})[c] || '';
const eqCfOk = (t, c, valor, exato) => {
  const v = eqCfV(t, c);
  return !v || (exato ? String(valor) === v : normT(String(valor)).includes(normT(v)));
};
const eqCfAtivo = t => Object.values(EQS.cf[t] || {}).some(Boolean);
/** Cabeçalho com filtro. opcoes = [[valor, texto]] → lista; sem opcoes → caixa de texto. */
const eqTh = (t, c, rotulo, opcoes, cls = '') =>
  `<th${cls ? ` class="${cls}"` : ''}>${rotulo}<div class="thf">${
    opcoes
      ? `<select data-eq="cf" data-t="${t}" data-c="${c}" aria-label="Filtrar ${e(rotulo)}"><option value="">Todos</option>${opcoes.map(([v, x]) => `<option value="${e(v)}"${eqCfV(t, c) === String(v) ? ' selected' : ''}>${e(x)}</option>`).join('')}</select>`
      : `<input type="search" id="cf-${t}-${c}" data-eq="cf" data-t="${t}" data-c="${c}" placeholder="Filtrar" aria-label="Filtrar ${e(rotulo)}" value="${e(eqCfV(t, c))}">`
  }</div></th>`;
/** Cabeçalho simples (sem filtro), com o mesmo aspeto. */
const eqThN = (rotulo, cls = '') => `<th${cls ? ` class="${cls}"` : ''}>${rotulo}<div class="thf"></div></th>`;
/** Cabeçalho que ordena ao clicar (a lista «l» guarda a coluna e o sentido); os filtros ficam na barra por cima da tabela. */
const eqThS = (l, k, rot, cls = '') => {
  const o = (EQS.so || {})[l],
    on = o && o.k === k;
  return `<th class="fo-ord${on ? ' on' : ''}${cls ? ' ' + cls : ''}" tabindex="0" role="columnheader" aria-sort="${on ? (o.d > 0 ? 'ascending' : 'descending') : 'none'}" data-eq="so" data-l="${l}" data-c="${k}" title="Ordenar por ${e(rot.toLowerCase())}">${rot}<span aria-hidden="true">${on ? (o.d > 0 ? ' ▲' : ' ▼') : ''}</span></th>`;
};
const eqThP = (rot, cls = '') => `<th${cls ? ` class="${cls}"` : ''}>${rot}</th>`; // cabeçalho sem ordenação
/** Ordena «itens» pela coluna escolhida em «l»; «get» dá o valor de cada coluna. Sem escolha, devolve como veio. */
const eqOrdena = (l, itens, get) => {
  const o = (EQS.so || {})[l];
  return o && get[o.k] ? itens.slice().sort((a, b) => o.d * eqNat(String(get[o.k](a) ?? ''), String(get[o.k](b) ?? ''))) : itens;
};
const eqDist = (lista, f) => [...new Set(lista.map(f).filter(Boolean))].sort(eqNat).map(v => [v, v]);

// ------------------------------------------------------------------ HOJE
function eqHojeV() {
  const it = eqVisiveis().map(m => ({ m, L: eqLinhas(m) }));
  const mkDue = sit =>
    it
      .map(x => ({ m: x.m, L: x.L.filter(y => (sit === 'at' ? y.s === 'at' : sit === 'hj' ? y.s === 'hj' : ['at', 'hj', 'br'].includes(y.s))) }))
      .filter(x => x.L.length)
      .filter(x => !EQS.hq || normT([x.m.cod, x.m.desc, x.m.marca, x.m.serie, x.m.local, x.m.area, x.m.resp, ...x.L.map(y => y.t)].join(' ')).includes(normT(EQS.hq)))
      .sort((a, b) => eqNat(a.m.cod, b.m.cod) * EQS.ho); // por código: do menor para o maior (ou o contrário)
  const due = mkDue(EQS.hs),
    todas = mkDue(''); // os totais não mudam com o filtro de situação
  const n = s => todas.reduce((a, x) => a + x.L.filter(y => y.s === s).length, 0);
  const sd = it.filter(x => x.L.length && x.L.every(y => y.s === 'sd'));
  const abertas = EQ.intervencoes.filter(i => !i.t1);
  const run = abertas
    .map(i => {
      const m = eqEq(i.eq);
      return `<div class="eqcd"><b>Em curso:</b> ${i.x ? eqBd(i.tp === 'Avaria' ? 'at' : 'br', i.tp) + ' ' : ''}${e(eqRef(m))} <span class="note">(${e(i.quem) || '—'}, ${eqFm(eqTrab(i))}${i.pz ? ' · <b>⏸ em pausa</b>' : ''})</span>${i.x ? `<span class="note"> — ${e(i.desc)}</span>` : ''}<span class="sp"></span>${podeEqu() ? `<button class="s" data-eq="${i.pz ? 'retoma' : 'pausa'}" data-x="${i.id}" title="${i.pz ? 'Retomar a contagem do tempo' : 'Pausar a contagem do tempo (retoma depois)'}">${i.pz ? '▶ Retomar' : '⏸ Pausar'}</button><button class="p" data-eq="fin" data-x="${i.id}">Terminar</button>` : ''}${podeEqu() && eqPode(i) ? `<button class="s" data-eq="canc" data-x="${i.id}" title="Cancelar esta intervenção (não conta)">Cancelar</button>` : ''}</div>`;
    })
    .join('');
  const mes = eqHoje().slice(0, 7),
    feitas = EQ.intervencoes.filter(i => i.t1 && i.dia.startsWith(mes));
  const hq = normT(EQS.hq || ''),
    concl = EQS.hs !== 'ok' ? [] : EQ.intervencoes
      .filter(i => {
        const m = eqEq(i.eq);
        return i.t1 && m && (!EQS.f || m.id === +EQS.f) && (!EQS.fa || m.area === EQS.fa) && (!EQS.fr || String(m.respId) === EQS.fr) &&
          (!hq || normT([m.cod, m.desc, m.marca, i.quem, i.obs, i.x ? i.desc : '', ...(i.it || []).map(v => v.x)].join(' ')).includes(hq));
      })
      .sort((a, b) => eqMs(b.t1) - eqMs(a.t1)); // as mais recentes primeiro
  const vazio = !EQ.equipamentos.length;
  return modelo('maquinas/hoje', { pesquisa: e(EQS.hq), ordem: EQS.ho === 1 ? 'crescente ↑' : 'decrescente ↓', selTodas: EQS.hs === '' ? ' selected' : '', selAtraso: EQS.hs === 'at' ? ' selected' : '', selHoje: EQS.hs === 'hj' ? ' selected' : '', selConcl: EQS.hs === 'ok' ? ' selected' : '', filtros: eqFiltros(), opcoesDias: [...new Set([7, 15, 30, 60, 90, EQS.h])].sort((a, b) => a - b).map(h => `<option${EQS.h === h ? ' selected' : ''}>${h}</option>`).join(''), botaoExtra: podeEqu() ? '<button class="s" data-eq="xm" data-x="">＋ Intervenção Corretiva</button>' : '', vazio: vazio ? eqVazio() : '', run, clsAtraso: n('at') ? 'bad' : 'ok', nAtraso: n('at'), clsHoje: n('hj') ? 'warn' : '', nHoje: n('hj'), nBreve: n('br'), dias: EQS.h, nCurso: abertas.length, nFeitas: feitas.length, tempoFeitas: eqFm(feitas.reduce((s, i) => s + i.secs, 0)), nAvarias: feitas.filter(i => i.tp === 'Avaria').length, lista: EQS.hs === 'ok' ? '' : pgFatia('eqhj', due, JSON.stringify([EQS.f, EQS.fa, EQS.fr, EQS.h, EQS.hq, EQS.ho, EQS.hs])).map(x => {
   const ab = EQS.hx === x.m.id,
     c = k => x.L.filter(y => y.s === k).length;
   return `<div class="eqcd eqac${ab ? ' aberto' : ''}" data-id="${x.m.id}"><div class="eqr eqh" data-eq="hx" data-x="${x.m.id}" role="button" tabindex="0" aria-expanded="${ab}" title="Clique para ver as intervenções preventivas">${eqThumb(x.m)}<span class="eqsq" aria-hidden="true">▸</span><b>${e(x.m.cod)} · ${e(x.m.desc)}</b><span class="note">${e(x.m.marca)}</span>${tagArea(x.m.area)}${x.m.resp ? `<span class="tag" title="Responsável">${e(x.m.resp)}</span>` : ''}<span class="tag" title="Intervenções preventivas a tratar neste equipamento">${x.L.length} verificaç${x.L.length === 1 ? 'ão' : 'ões'}</span>${c('at') ? eqBd('at', c('at') + ' em atraso') : ''}${c('hj') ? eqBd('hj', c('hj') + ' hoje') : ''}${c('br') ? eqBd('br', c('br') + ' em breve') : ''}<span class="sp"></span><button class="s" data-eq="ed" data-x="${x.m.id}">Abrir</button>${podeEqu() ? `<button class="p" data-eq="run" data-x="${x.m.id}">Registar intervenção</button>` : ''}</div>
 <div class="eqcb">${x.L.map(y => `<div class="eqr eql">${eqBd(y.s, eqDd(y.dd))}<span class="g">${e(y.t)}</span><span class="note">${fmt(y.nx)} · cada ${y.l.n} ${EQ_UN[y.l.u]}</span></div>`).join('')}</div></div>`;
 }).join('') || (vazio ? '' : `<div class="eqcd note">${EQS.hs === 'at' ? 'Nenhuma intervenção preventiva em atraso.' : EQS.hs === 'hj' ? 'Nenhuma intervenção preventiva para hoje.' : 'Nada a vencer neste período.'}</div>`), barra: EQS.hs === 'ok' ? '' : pgBarra('eqhj', due.length), concluidas: EQS.hs === 'ok' ? `${pgFatia('eqhc', concl, JSON.stringify([EQS.f, EQS.fa, EQS.fr, EQS.hq, EQS.hs])).map(i => `<div class="eqcd"><div class="eqr"><b>${e(eqRef(eqEq(i.eq)))}</b><span class="note">${fmt(i.dia)} ${eqHora(i.t0)} · ${e(i.quem) || '—'} · ${eqFm(i.secs)}</span><span class="sp"></span>${podeEq('int') ? `<button class="s" data-eq="dix" data-x="${i.id}" title="Apagar este registo">✕</button>` : ''}</div><div class="g">${eqIt(i)}${i.obs ? `<div class="note">${e(i.obs)}</div>` : ''}</div></div>`).join('') || '<div class="eqcd note">Ainda não há intervenções concluídas com estes filtros.</div>'}${pgBarra('eqhc', concl.length)}` : '', semData: sd.length ? `<div class="eqcd"><b>Sem data de início (${sd.length})</b><div class="note">Abra o equipamento e indique a data da última intervenção: ${sd.map(x => `<a href="#" data-eq="ed" data-x="${x.m.id}">${e(x.m.cod)}</a>`).join(', ')}</div></div>` : '' });
}

/** Módulo vazio: a carga inicial traz os equipamentos e planos do ficheiro «Gestão de Equipamentos». */
const eqVazio = () =>
  `<div class="vazio"><span class="vz-i">○</span><p>Ainda não há equipamentos registados.</p>${podeEq('equip') && podeEq('tipos') ? '<button class="p" data-eq="semear">Carregar os equipamentos iniciais (103 máquinas e planos)</button> <button class="s" data-eq="novo">Novo equipamento</button>' : '<p class="note">Peça a quem gere os equipamentos para os registar.</p>'}</div>`;

// ------------------------------------------------------------------ EQUIPAMENTOS (lista)
/* A lista de equipamentos usa a lista padrão (LP): abas Ativos · Em atraso · Inativos · Todos com contagem, pesquisa + seletores, ⚙ Colunas,
   Exportar lista, caixas de seleção (para imprimir relatórios ou etiquetas só do que estiver selecionado), ordenação por coluna e linha clicável. */
const eqTxt = v => e(v) || '—';
const eqSit = m => (eqLinhas(m)[0] || { s: '' }).s; // situação da próxima intervenção preventiva
LP.criar({
  id: 'equip',
  ensina: { titulo: 'Ainda não há equipamentos', texto: 'Os equipamentos têm um plano de intervenções preventivas que gera avisos quando se aproximam ou vencem. Crie o primeiro ou use os dados de exemplo para experimentar.', novo: '[data-eq="novo"]' },
  pg: 'eq',
  nome: 'Equipamentos',
  un: 'equipamentos',
  un1: 'equipamento',
  busca: 'Pesquisar (código, descrição, marca, série, local, responsável)…',
  base: () => EQ.equipamentos,
  chave: m => m.id,
  pesq: m => [m.cod, m.desc, m.marca, m.serie, m.local, m.resp].join(' '),
  abrir: m => eqAbrir(m.id),
  acoes: () => `${podeEq('equip') ? '<button class="p" data-eq="novo">Novo equipamento</button>' : ''}${typeof qrLeitorBotao === 'function' ? qrLeitorBotao() : ''}<button class="s" data-eq="xlsx" title="Excel completo, com todos os campos">Exportar Excel</button>`,
  selExtra: () => '<button class="p" data-lpx="eqimp">🖨 Imprimir selecionados</button>',
  vazio: f => (EQ.equipamentos.length ? 'Nenhum equipamento com estes filtros.' : 'Ainda não há equipamentos registados.'),
  pilulas: [
    ['ativos', 'Ativos', m => m.ativo],
    ['atraso', 'Em atraso', m => m.ativo && eqSit(m) === 'at'],
    ['inativos', 'Inativos', m => !m.ativo],
    ['todos', 'Todos', () => true]
  ],
  filtros: [
    { k: 'marca', todos: 'Todas as marcas', opcoes: b => eqDist(b, m => m.marca), teste: (m, v) => m.marca === v },
    { k: 'area', todos: 'Todos os setores', opcoes: b => eqDist(b, m => m.area), teste: (m, v) => m.area === v },
    { k: 'resp', todos: 'Todos os responsáveis', opcoes: b => eqDist(b, m => m.resp), teste: (m, v) => m.resp === v },
    { k: 'prox', todos: 'Todas as situações', opcoes: () => Object.entries(EQ_ST), teste: (m, v) => eqSit(m) === v }
  ],
  ordem: L => L.sort((a, b) => eqNat(a.cod, b.cod)),
  colunas: {
    foto: { rot: 'Foto', cel: m => (m.foto ? `<img class="eqth2" loading="lazy" src="${eqFoto(m)}" alt="Foto de ${e(m.cod)}">` : '<span class="eqth2 sem" aria-hidden="true">🛠️</span>') },
    cod: { rot: 'Código', v: m => m.cod, cel: m => `<b>${e(m.cod)}</b>` },
    desc: { rot: 'Descrição', v: m => m.desc, cel: m => e(m.desc) },
    marca: { rot: 'Marca', v: m => m.marca, cel: m => e(m.marca) },
    area: { rot: 'Setor', v: m => m.area, cel: m => tagArea(m.area) },
    resp: { rot: 'Responsável', v: m => m.resp, cel: m => eqTxt(m.resp) },
    nver: { rot: 'Intervenções preventivas (n.º)', v: m => eqLinhas(m).length, cel: m => eqLinhas(m).length },
    prox: { rot: 'Próxima intervenção preventiva', v: m => (eqLinhas(m)[0] || {}).nx || '9999', cel: m => { const L = eqLinhas(m); return L[0] ? eqBd(L[0].s, L[0].nx ? fmt(L[0].nx) : EQ_ST.sd) : '—'; } },
    ativo: { rot: 'Estado', v: m => (m.ativo ? 'Ativo' : 'Inativo'), cel: m => `<span class="${m.ativo ? 'ok' : 'note'}">${m.ativo ? 'Ativo' : 'Inativo'}</span>` },
    serie: { rot: 'N.º de série', v: m => m.serie, cel: m => eqTxt(m.serie) },
    local: { rot: 'Localização', v: m => m.local, cel: m => eqTxt(m.local) },
    obs: { rot: 'Observações', v: m => m.obs, cel: m => eqTxt(m.obs) },
    ficheiros: { rot: 'Ficheiros anexos', cel: m => m.files.length || '—' },
    criado: { rot: 'Criado por / em', cel: m => `${e(m.criadoPor) || '—'}${m.criadoEm ? ` <span class="note">${dt(m.criadoEm)}</span>` : ''}` }
  },
  defeito: ['foto', 'cod', 'desc', 'marca', 'area', 'resp', 'nver', 'prox', 'ativo'],
  fixa: 'cod'
});
document.addEventListener('click', ev => {
  if (ev.target.closest('[data-lpx=eqimp]')) rptImprimirSel('maq', 'equipamentos', [...LP.est.equip.sel].map(Number));
});

function eqListaV() {
  return EQ.equipamentos.length ? LP.corpo('equip') : eqVazio();
}

// ------------------------------------------------------------------ REGISTO DE TEMPOS
/* Intervenções e Tempo por equipamento: duas listas padrão (LP) sobre as intervenções já concluídas. */
const eqRegItens = () => (EQ ? EQ.intervencoes.filter(i => i.t1) : []);
const eqRegTxt = i => (i.x ? (i.tp || 'Intervenção Corretiva') + ' ' + i.desc : (i.it || []).map(v => v.x).join(' '));
LP.criar({
  id: 'eq_reg',
  ensina: { titulo: 'Ainda não há registos', texto: 'Cada intervenção concluída (intervenções preventivas ou corretivas) fica aqui, com quem a fez, o equipamento e o tempo gasto.' },
  pg: 'eqreg',
  nome: 'Intervencoes',
  un: 'registos',
  un1: 'registo',
  busca: 'Pesquisar pessoa, equipamento, intervenção…',
  base: eqRegItens,
  chave: i => i.id,
  pesq: i => [i.quem, eqRef(eqEq(i.eq)), eqRegTxt(i), i.obs].join(' '),
  abrir: i => eqDet(i.id),
  vazio: f => (f ? 'Nenhum registo com estes filtros. Use «Limpar» para ver outras datas.' : 'Ainda não há intervenções registadas.'),
  pilulas: [['', 'Todos', () => true], ['extra', 'Intervenção Corretiva', i => !!i.x], ['verif', 'Intervenção Preventiva', i => !i.x]],
  pilulasFiltradas: true,
  periodo: { rot: 'Data', valor: i => i.dia },
  filtros: [
    { k: 'quem', todos: 'Todas as pessoas', opcoes: b => [...new Set(b.map(i => i.quem || '—'))].sort((x, y) => eqNat(x, y)).map(x => [x, x]), teste: (i, v) => (i.quem || '—') === v },
    { k: 'eq', todos: 'Todos os equipamentos', opcoes: b => [...new Map(b.map(i => [String(i.eq), eqRef(eqEq(i.eq))]))].sort((x, y) => eqNat(x[1], y[1])), teste: (i, v) => String(i.eq) === v }
  ],
  ordem: L => L.sort((a, b) => eqMs(b.t0) - eqMs(a.t0)),
  colunas: {
    data: { rot: 'Data', v: i => i.dia, cel: i => fmt(i.dia) },
    hora: { rot: 'Hora', v: i => eqMs(i.t0), cel: i => eqHora(i.t0) },
    quem: { rot: 'Quem', v: i => i.quem || '', cel: i => e(i.quem || '—') },
    eq: { rot: 'Equipamento', v: i => eqRef(eqEq(i.eq)), cel: i => e(eqRef(eqEq(i.eq))) },
    int: { rot: 'Intervenção', v: i => eqRegTxt(i), cel: i => `${eqIt(i)}${i.obs ? `<small>${e(i.obs)}</small>` : ''}${i.eds && i.eds.length ? `<small>✎ editada em ${dt(i.eds[i.eds.length - 1].em)} por ${e(i.eds[i.eds.length - 1].por)}</small>` : ''}` },
    dur: { rot: 'Duração', v: i => i.secs, cel: i => eqFm(i.secs) },
    acoes: { rot: 'Ações', acao: true, cel: i => (podeEq('int') ? `<button class="s" data-eq="dix" data-x="${i.id}" title="Apagar este registo">✕ Apagar</button>` : '') }
  },
  defeito: ['data', 'hora', 'quem', 'eq', 'int', 'dur', 'acoes'],
  fixa: 'data',
  semExp: ['acoes']
});
function eqRegV() {
  if (!EQS.regIni) {
    EQS.regIni = 1; // abre no dia de hoje, como antes («Limpar» mostra todas as datas)
    Object.assign(LP.est.eq_reg, { de: eqHoje(), ate: eqHoje() });
  }
  return LP.corpo('eq_reg');
}
/** Uma linha por equipamento e ano: o tempo total gasto nas intervenções concluídas. */
const eqTmpItens = () => {
  const m = {};
  eqRegItens().forEach(i => {
    const k = i.eq + '|' + i.dia.slice(0, 4),
      a = (m[k] = m[k] || { id: k, eq: i.eq, ano: i.dia.slice(0, 4), secs: 0, n: 0, ult: '' });
    a.secs += i.secs;
    a.n++;
    if (i.dia > a.ult) a.ult = i.dia;
  });
  return Object.values(m);
};
LP.criar({
  id: 'eq_tmp',
  ensina: { titulo: 'Ainda sem tempos registados', texto: 'Quando as intervenções forem concluídas, o tempo total de cada equipamento aparece aqui.' },
  pg: 'eqtmp',
  nome: 'Tempo_por_equipamento',
  un: 'linhas',
  un1: 'linha',
  busca: 'Pesquisar equipamento…',
  base: eqTmpItens,
  chave: a => a.id,
  pesq: a => eqRef(eqEq(a.eq)) + ' ' + a.ano,
  vazio: f => (f ? 'Nenhuma linha com estes filtros.' : 'Ainda sem tempos registados.'),
  pilulas: [['', 'Todos', () => true]],
  filtros: [{ k: 'ano', todos: 'Todos os anos', opcoes: b => [...new Set(b.map(a => a.ano))].sort().reverse().map(y => [y, y]), teste: (a, v) => a.ano === v }],
  ordem: L => L.sort((a, b) => b.ano.localeCompare(a.ano) || b.secs - a.secs),
  colunas: {
    eq: { rot: 'Equipamento', v: a => eqRef(eqEq(a.eq)), cel: a => `<b>${e(eqRef(eqEq(a.eq)))}</b>` },
    ano: { rot: 'Ano', v: a => a.ano, cel: a => a.ano },
    n: { rot: 'Intervenções', v: a => a.n, cel: a => a.n },
    secs: { rot: 'Tempo total', v: a => a.secs, cel: a => eqFm(a.secs) },
    ult: { rot: 'Última intervenção', v: a => a.ult, cel: a => fmt(a.ult) }
  },
  defeito: ['eq', 'ano', 'n', 'secs', 'ult'],
  fixa: 'eq'
});
const eqTmpV = () => LP.corpo('eq_tmp');

// ------------------------------------------------------------------ MATRIZ
function eqMxV() {
  const eqs = EQ.equipamentos.filter(m => m.ativo).sort((a, b) => eqNat(a.cod, b.cod)),
    mp = {};
  eqs.forEach(m => m.plano.forEach(l => (mp[l.tipoId] = mp[l.tipoId] || []).push({ m, p: l.n + l.u })));
  const q = normT(EQS.mq),
    Rw = EQ.tipos
      .filter(t => !q || normT(t.t).includes(q))
      .map(t => [t, mp[t.id] || []])
      .sort((a, b) => b[1].length - a[1].length || eqNat(a[0].t, b[0].t));
  const fam = a => {
    const g = {};
    a.forEach(x => {
      const b = x.m.cod.includes('-') ? x.m.cod.split('-')[0] + '-x' : x.m.cod;
      (g[b] = g[b] || []).push(x);
    });
    return Object.entries(g).map(([b, l]) => (l.length > 1 ? e(b) + ' (' + l.length + ')' : e(b))).join(' · ');
  };
  const hd = modelo('maquinas/matriz-topo', { pesquisa: e(EQS.mq), rotuloVista: EQS.mg ? 'Ver lista' : 'Ver grelha', total: Rw.length });
  if (EQS.mg)
    return hd + modelo('maquinas/matriz-grelha', { colunas: eqs.map(m => `<th class="c" title="${e(m.desc)} — clique para abrir o cadastro" data-eq="ed" data-x="${m.id}"><span>${e(m.cod)}</span></th>`).join(''), linhas: Rw.map(([t, a]) => {
      const o = {};
      a.forEach(x => (o[x.m.id] = x.p));
      return `<tr><td>${e(t.t)}</td>${eqs.map(m => `<td>${o[m.id] ? '✓' : ''}</td>`).join('')}</tr>`;
    }).join('') });
  return hd + Rw.map(([t, a]) => `<div class="eqcd"><div class="eqr"><b class="g">${e(t.t)}</b>${t.ativo ? '' : '<span class="tag">Inativa</span>'}<span class="note">${a.length} equipamento${a.length === 1 ? '' : 's'}</span></div>${a.length ? `<div class="note">${fam(a)}</div><details><summary class="note">Ver equipamentos e periodicidade (clique num equipamento para abrir o cadastro)</summary>${a.map(x => `<button type="button" class="tag eqlk" style="margin:2px" data-eq="ed" data-x="${x.m.id}" title="Abrir o cadastro de ${e(x.m.cod)}">${e(x.m.cod)} · ${x.p}</button>`).join('')}</details>` : '<div class="note">Não está atribuída a nenhum equipamento.</div>'}</div>`).join('');
}

// ------------------------------------------------------------------ TIPOS DE VERIFICAÇÃO
/* Tipos de intervenção preventiva: lista padrão (LP). A caixa «Nova intervenção preventiva» fica ao lado do botão de colunas. */
LP.criar({
  id: 'tp',
  pg: 'eqtp',
  nome: 'Tipos_de_verificacao',
  un: 'intervenções preventivas',
  un1: 'intervenção preventiva',
  busca: 'Pesquisar intervenções preventivas…',
  base: () => EQ.tipos,
  chave: t => t.id,
  pesq: t => t.t,
  abrir: t => eqTipoForm(t.id),
  acoes: () => (podeEq('tipos') ? '<input id="eq-nt" placeholder="Nova intervenção preventiva (ex.: Mudança de óleo hidráulico)" style="min-width:300px" aria-label="Nova intervenção preventiva"><button class="p" data-eq="tnovo">Acrescentar</button>' : ''),
  vazio: f => (f ? 'Nenhuma intervenção preventiva com estes filtros.' : 'Ainda não há intervenções preventivas.'),
  pilulas: [
    ['todas', 'Todas', () => true],
    ['ativas', 'Ativas', t => t.ativo],
    ['inativas', 'Inativas', t => !t.ativo],
    ['livres', 'Sem equipamentos', t => !t.uso]
  ],
  ordem: L => L.sort((a, b) => eqNat(a.t, b.t)),
  colunas: {
    t: { rot: 'Intervenção preventiva', v: t => t.t, cel: t => e(t.t) },
    uso: { rot: 'Equipamentos', v: t => t.uso, cel: t => t.uso },
    ativo: { rot: 'Estado', v: t => (t.ativo ? 'Ativa' : 'Inativa'), cel: t => `<span class="${t.ativo ? 'ok' : 'note'}">${t.ativo ? 'Ativa' : 'Inativa'}</span>` }
  },
  defeito: ['t', 'uso', 'ativo'],
  fixa: 't'
});
function eqTpV() {
  return modelo('maquinas/tipos', { lista: LP.corpo('tp') });
}
function eqTipoForm(id) {
  const t = EQT[id];
  eqDlg(`<h2 style="margin-top:0">Intervenção preventiva</h2><div class="f">${fld('Texto *', 'tp1', t.t, 'text', 'w')}${sel('Estado', 'tp2', t.ativo ? '1' : '0', [['1', 'Ativa'], ['0', 'Inativa']])}</div>
 <p class="note">No plano de ${t.uso} equipamento(s).</p>${eqHabHtml('tp', id, podeEq('tipos'))}<p id="em" class="bad"></p>
 <div class="bar" style="margin:16px 0 0"><button class="p" data-eq="tsv" data-x="${id}">Guardar</button><button class="s" data-eq="fechar">Cancelar</button><span class="sp"></span>${t.uso ? '' : `<button class="s" data-eq="tdel" data-x="${id}">Apagar</button>`}</div>`);
}

// ------------------------------------------------------------------ AVISOS (configuração)
/** Pode alterar os avisos dos equipamentos: quem gere os equipamentos ou quem edita Administração › Alertas. */
const eqPodeCfg = () => podeGerirEqu() || podeEditarCfg('alertas');

/** Avisos automáticos dos equipamentos (mostrados em Administração › Alertas). */
function eqCfgV(ro) {
  const c = EQ.cfg,
    d = ro ? ' disabled' : '';
  return modelo('maquinas/avisos', { ativo: c.ativo ? 'checked' : '', desativar: d, dias: e(c.dias.join(', ')), atraso: c.atraso ? 'checked' : '', repetir: c.repetirDias, maxDias: c.maxDias, selPermitir: c.stockNeg === 'permitir' ? ' selected' : '', selAvisar: c.stockNeg === 'avisar' ? ' selected' : '', selBloquear: c.stockNeg === 'bloquear' ? ' selected' : '', rodape: ro ? '<p class="ro-aviso">🔒 Só tem acesso de consulta: pode ver, mas não alterar.</p>' : '<div class="bar"><button class="p" data-eq="cfgsv">Guardar</button></div>' });
}
