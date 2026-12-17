/* build:14 */
/* =====================================================================
   ORÇAMENTAÇÃO › Lista de orçamentos e ficha do orçamento (dados e linhas).
   A ficha abre dentro da aba «Orçamentos». Cada alteração grava logo no servidor (em fila, uma de cada vez) e o servidor devolve o orçamento já
   calculado: os valores que mudam atualizam-se no sítio (data-orcv), sem redesenhar a página (para não perder o cursor). Mudanças que alteram
   a estrutura (capítulo, perfil, material, linhas novas ou apagadas) redesenham a ficha.
   ===================================================================== */

const orcPessoasOpc = atual => [['', '— sem pessoa do cadastro —'], ...pessoasSecao('orc', atual).map(p => [p.id, p.nome + (p.cargo ? ' · ' + p.cargo : '')])];
/** E-mail do cliente pelo histórico: o e-mail do orçamento mais recente (outro que não este) com o mesmo Cliente (sem distinguir maiúsculas/espaços), que tenha e-mail. Null se não há nenhum. */
function orcEmailHist(cliente, idAtual) {
  const alvo = (cliente || '').trim().toLowerCase();
  if (!alvo) return null;
  const m = (orcS.d ? orcS.d.orcamentos : [])
    .filter(x => x.id !== idAtual && (x.email || '').trim() && (x.cliente || '').trim().toLowerCase() === alvo)
    .sort((a, b) => (b.data || '').localeCompare(a.data || '') || b.id - a.id);
  return m.length ? m[0].email : null;
}

// ---------------------------------------------------------------- lista (lista padrão)
LP.criar({
  id: 'orc_lt', pg: 'orclt', nome: 'Orcamentacao_orcamentos', un: 'orçamentos', un1: 'orçamento', fixa: 'num', busca: 'Pesquisar (nº, cliente, obra, local…)',
  chave: x => x.id,
  base: () => (orcS.d ? orcS.d.orcamentos : []),
  pesq: x => [x.num, x.cliente, x.obra, x.local, x.por, x.estado].join(' '),
  linha: x => `data-orc="abrir" data-id="${x.id}"`,
  ordem: L => L.sort((a, b) => (b.data || '').localeCompare(a.data || '') || String(b.num).localeCompare(String(a.num), 'pt', { numeric: true }) || b.rev - a.rev),
  pilulas: [
    ['t', 'Todos', () => true],
    ['e', 'Em elaboração', x => x.estado === 'Em elaboração'],
    ['v', 'Enviados', x => x.estado === 'Enviado'],
    ['a', 'Adjudicados', x => x.estado === 'Adjudicado'],
    ['n', 'Não adjudicados', x => x.estado === 'Não adjudicado'],
    ['x', 'A acabar a validade', x => ['Em elaboração', 'Enviado'].includes(x.estado) && x.diasValidade != null && x.diasValidade >= 0 && x.diasValidade <= (orcS.d ? orcS.d.diasAviso : 7)],
    ['p', 'Parâmetros alterados', x => !!x.parMudou],
    ['s', 'Substituídos', x => x.estado === 'Substituído'],
    ['z', 'Validade acabada', x => ['Em elaboração', 'Enviado'].includes(x.estado) && x.diasValidade != null && x.diasValidade < 0]
  ],
  filtros: [
    { k: 'rev', todos: 'Todas as revisões', opcoes: () => [['u', 'Só a última de cada Nº']], teste: x => x.ultima },
    { k: 'ano', todos: 'Todos os anos', opcoes: b => [...new Set(b.map(x => (x.data || '').slice(0, 4)).filter(Boolean))].sort().reverse().map(a => [a, a]), teste: (x, v) => (x.data || '').slice(0, 4) === v },
    { k: 'cl', todos: 'Todos os clientes', opcoes: b => [...new Set(b.map(x => x.cliente).filter(Boolean))].sort((a, c) => a.localeCompare(c, 'pt')).map(a => [a, a]), teste: (x, v) => x.cliente === v },
    { k: 'por', todos: 'Todos os orçamentistas', opcoes: b => [...new Set(b.map(x => x.por).filter(Boolean))].sort((a, c) => a.localeCompare(c, 'pt')).map(a => [a, a]), teste: (x, v) => x.por === v }
  ],
  colunas: {
    num: { rot: 'Nº', v: x => x.num, cel: x => `<b>${e(x.num)}</b>` },
    rev: { rot: 'Rev.', v: x => x.rev, cel: x => x.rev },
    cliente: { rot: 'Cliente', v: x => x.cliente, cel: x => e(x.cliente) },
    obra: { rot: 'Obra', v: x => x.obra, cel: x => e(x.obra) },
    local: { rot: 'Local', v: x => x.local, cel: x => e(x.local) },
    data: { rot: 'Data', v: x => x.data, cel: x => mnData(x.data) },
    por: { rot: 'Orçamentista', v: x => x.por, cel: x => e(x.por) },
    estado: { rot: 'Estado', v: x => x.estado, cel: x => orcChipEstado(x.estado) + (x.parMudou ? ' <span class="mn-wa" title="Os Parâmetros de cálculo mudaram desde que este orçamento foi fechado: o total de hoje já não é o da altura.">⚠</span>' : '') },
    validade: { rot: 'Válido até', v: x => x.validade, cel: x => `${mnData(x.validade)}${['Em elaboração', 'Enviado'].includes(x.estado) && x.diasValidade != null && x.diasValidade < 0 ? ' <span class="mn-ko">acabou</span>' : ''}` },
    kg: { rot: 'Peso (kg)', v: x => x.kg, cel: x => mnN(x.kg) },
    m2: { rot: 'Revest. (m²)', v: x => x.m2, cel: x => mnN(x.m2) },
    total: { rot: 'Total (s/ IVA)', v: x => x.total, cel: x => `<b>${mnEur(x.total)}</b>` },
    margem: { rot: 'Margem', v: x => x.margemPerc, cel: x => (x.margemPerc == null ? '' : mnN(x.margemPerc) + ' %') },
    acoes: { rot: 'Ações', acao: true, cel: x => `<button class="s" data-orc="abrir" data-id="${x.id}">${orcEd() ? 'Abrir' : 'Ver'}</button>${orcCriar() ? ` <button class="s" data-orc="revisao" data-id="${x.id}">Nova revisão</button> <button class="s" data-orc="duplicar" data-id="${x.id}" title="Copiar para um Nº novo">Duplicar</button>` : ''}${orcApagar() ? ` <button class="s perigo" data-orc="apagar" data-id="${x.id}">Apagar</button>` : ''}` }
  },
  defeito: ['num', 'rev', 'cliente', 'obra', 'data', 'por', 'estado', 'validade', 'total', 'acoes'],
  acoes: () => (orcCriar() ? '<button class="p" data-orc="novo">Novo orçamento</button>' : '')
});
// a coluna «Margem» só existe para quem vê os custos
const _orcCols = LP.def.orc_lt.colunas;
LP.def.orc_lt.colunas = () => {
  const c = { ..._orcCols };
  if (!orcVerCus()) delete c.margem;
  return c;
};

function orcListaV() {
  if (orcS.aberto) return orcEditorV();
  return orcPagina('Orçamentos', 'Orçamentos de fabrico e montagem. Clique numa linha para abrir; cada alteração grava logo e os valores calculam-se sozinhos.', LP.corpo('orc_lt'));
}

// ---------------------------------------------------------------- abrir, novo, revisão, apagar
async function orcAbrir(id) {
  const o = await mnGet('/api/orc/orcamentos/' + id);
  if (orcVerCus() && !orcS.par) orcS.par = await mnGet('/api/orc/parametros');
  orcS.o = o;
  orcS.aberto = id;
  orcS.imgMudou = false;
  orcS.fila = Promise.resolve();
  if (!['orc', 'esp', 'cus', 'doc', 'his'].includes(orcS.sub) || (orcS.sub === 'cus' && !orcVerCus())) orcS.sub = 'orc';
  tab = 'orc_lt';
  render();
}
orcA.abrir = d => orcAbrir(+d.id);
orcA.voltar = async () => {
  await orcS.fila;
  orcS.aberto = null;
  orcS.o = null;
  await orcCarregar();
  render();
};
orcA.atualizar = () => orcAbrir(orcS.aberto);

function orcCamposNovo() {
  const hoje = new Date().toISOString().slice(0, 10);
  return (
    mnF('Nº do orçamento', 'num', '', { ob: 1 }) +
    mnF('Cliente', 'cliente', '', { ob: 1 }) +
    mnF('Obra', 'obra', '', { ob: 1 }) +
    mnF('Local', 'local', '') +
    mnF('Data', 'data', hoje, { type: 'date', ob: 1 }) +
    mnF('Distância à obra (km)', 'km', '100', { type: 'number', extra: ' min="0" step="any"' }) +
    mnSel('Orçamentista', 'pessoaId', orcPessoasOpc(orcS.d.pessoaId), orcS.d.pessoaId || '') +
    mnSel('Tratamento por defeito', 'esq', Object.entries(orcS.est.trn), 'C3-M') +
    mnSel('Classe de execução', 'exc', ['EXC1', 'EXC2', 'EXC3', 'EXC4'].map(x => [x, x]), 'EXC2')
  );
}
orcA.novo = () => mnDlg(modelo('orcamentacao/novo', { campos: orcCamposNovo() }), 'orc');
orcA.novoOk = async () => {
  const f = mnLer('#orc-fnovo');
  if (!f.num.trim() || !f.cliente.trim() || !f.obra.trim() || !f.data) return toast('Preencha o nº do orçamento, o cliente, a obra e a data.', 'erro');
  const km = mnNum(f.km);
  if (km !== null && isNaN(km)) return toast('A distância tem de ser um número.', 'erro');
  const pes = orcS.d.pessoas.find(p => p.id === +f.pessoaId);
  const o = await mnEnviar('POST', '/api/orc/orcamentos', { num: f.num, rev: 0, cliente: f.cliente, obra: f.obra, local: f.local, data: f.data, km: km == null ? 100 : km, pessoaId: pes ? pes.id : null, por: pes ? pes.nome : '', esq: f.esq, exc: f.exc, valid: 30, montSel: 'auto', estado: 'Em elaboração', lines: [], email: orcEmailHist(f.cliente, null) || '' });
  mnFechar();
  toast('Orçamento criado.');
  orcS.sub = 'orc';
  await orcAbrir(o.id);
  orcCarregar(true);
};
orcA.revisao = async d => {
  const id = +d.id || orcS.aberto;
  const x = orcS.d.orcamentos.find(z => z.id === id) || orcS.o;
  if (!(await confirmar(`Criar uma revisão nova de ${x.num} (rev. ${x.rev})? Copia todas as linhas e fica «Em elaboração», com a data de hoje.`, { ok: 'Criar revisão' }))) return;
  const o = await mnEnviar('POST', '/api/orc/orcamentos', { copiarDe: id });
  toast(`Criada a revisão ${o.rev}.`);
  await orcAbrir(o.id);
  orcCarregar(true);
};
orcA.apagar = async d => {
  const id = +d.id || orcS.aberto;
  const x = orcS.d.orcamentos.find(z => z.id === id) || orcS.o;
  if (!(await confirmar(`Apagar o orçamento ${x.num} (rev. ${x.rev}) — ${x.obra}? Vai para a Reciclagem com as suas linhas e pode ser restaurado.`, { perigo: true, ok: 'Apagar' }))) return;
  await mnEnviar('DELETE', '/api/orc/orcamentos/' + id);
  toast('Enviado para a Reciclagem.');
  if (orcS.aberto === id) {
    orcS.aberto = null;
    orcS.o = null;
  }
  await orcCarregar();
  render();
};

// ---------------------------------------------------------------- gravar (em fila) e atualizar valores
/** O que se envia ao servidor: o orçamento sem o cálculo e (se não mudou) sem a imagem da capa. */
function orcCorpo(o) {
  const c = { ...o };
  delete c.calc;
  if (!orcS.imgMudou) delete c.img;
  c.lines = o.lines.map(l => ({ ...l }));
  return c;
}
/** Aplica uma alteração ao orçamento aberto e grava. As alterações vão em fila: cada uma parte do estado já gravado da anterior.
    «estrutural» = redesenha a ficha (em vez de só atualizar os valores). */
function orcMudar(fn, estrutural) {
  const id = orcS.aberto;
  orcS.fila = orcS.fila
    .then(async () => {
      if (orcS.aberto !== id || !orcS.o) return;
      fn(orcS.o);
      const img = orcS.o.img;
      const r = await mnEnviar('PUT', '/api/orc/orcamentos/' + id, orcCorpo(orcS.o));
      if (!('img' in r)) r.img = img;
      orcS.o = r;
      orcS.imgMudou = false;
      if (estrutural) render();
      else orcPatch();
    })
    .catch(async x => {
      toast(x.message || String(x), 'erro');
      try {
        if (orcS.aberto === id) await orcAbrir(id);
      } catch (_) {}
    });
  return orcS.fila;
}
/** Valor calculado de uma chave data-orcv: T, cost, margem, kg, m2, val, l:<id>:<campo>, l:<id>:c:<coluna>, cap:<nome>, tt:<coluna>, ttp:<coluna>. */
function orcValor(k) {
  const c = orcS.o.calc,
    p = k.split(':');
  if (p[0] === 'l') {
    const x = c.linhas[p[1]];
    if (!x) return null;
    if (p[2] === 'g') {
      const g = ORC_GRUPOS.find(z => z[0] === p[3]);
      return g && x.c ? g[2].reduce((a, q) => a + (+(q in x.c ? x.c[q] : x[q]) || 0), 0) : null;
    }
    if (p[2] === 'c') return x.c ? ((p[3] in x.c) ? x.c[p[3]] : x[p[3]]) : null;
    return x[p[2]];
  }
  if (p[0] === 'cap') return c.capitulos[p.slice(1).join(':')];
  if (p[0] === 'tt') return c.tt ? c.tt[p[1]] : null;
  if (p[0] === 'tta') return (c.tt ? c.tt[p[1]] || 0 : 0) + (+(orcS.o.ajustes || {})[p[1]] || 0);
  if (p[0] === 'ttp') return c.tt && c.somaTt ? (c.tt[p[1]] / c.somaTt) * 100 : 0;
  if (k === 'somaAj') return Object.values(orcS.o.ajustes || {}).reduce((a, v) => a + (+v || 0), 0);
  if (k === 'somaTtAj') return (c.somaTt || 0) + orcValor('somaAj');
  if (k === 'Taj') return c.T + orcValor('somaAj');
  return { T: c.T, cost: c.cost, margem: c.margemPerc, kg: c.C.kg, m2: c.C.m2, val: c.validade, somaTt: c.somaTt }[k];
}
/** Atualiza no ecrã os valores calculados (sem redesenhar). */
function orcPatch() {
  if (!orcS.o) return;
  document.querySelectorAll('[data-orcv]').forEach(el => {
    const v = orcValor(el.dataset.orcv);
    if (v == null) return;
    const f = el.dataset.orcf || 'n';
    if (el.tagName === 'INPUT') {
      // «readOnly»: casas da calculadora (orc-custos.js). Nunca se edita por digitação, por isso não há
      // nada do utilizador para proteger aqui — e o diálogo nativo <dialog> devolve o foco a esta casa
      // mal fecha a calculadora, o que a deixava focada precisamente quando esta gravação chegava: a
      // condição de foco impedia a atualização até à próxima casa roubar o foco. Só os campos mesmo
      // editáveis (ex.: «Quantidade») precisam da proteção de não sobrescrever enquanto se escreve.
      if (el.readOnly || document.activeElement !== el) el.value = el.dataset.orcf === 'c4' ? orcF4(v) : Math.round(v * 10000) / 10000;
      const [, id, , k] = el.dataset.orcv.split(':');
      const l = orcS.o.lines.find(z => z.id === +id);
      el.classList.toggle('ed', !!(l && l.ov && l.ov[k] != null && l.ov[k] !== ''));
    } else if (f === 'w') el.style.width = Math.max(0, Math.min(100, v)) + '%';
    else el.textContent = f === 'eur' ? mnEur(v) : f === 'pct' ? mnN(v) + ' %' : f === 'data' ? mnData(v) : f === 'n4' ? orcF4(v) : f === 'kg' ? mnN(v) + ' kg' : f === 'm2' ? mnN(v) + ' m²' : mnN(v);
  });
}
/** Os campos de texto/número da Orçamentação gravam ao sair do campo (evento «change»). Mas se a pessoa escrever e ficar
    parada nesse campo — sem sair dele nem tocar noutro — essa gravação nunca acontecia: ficava à espera de um «change»
    que não vinha. Por isso, ao fim de uma pausa a escrever, grava-se na mesma (sem esperar que se edite outro campo).
    Se o «change» normal chegar entretanto (saiu do campo), cancela-se este temporizador: não se grava duas vezes. */
const ORC_DEB = new WeakMap();
document.addEventListener('input', ev => {
  const t = ev.target,
    k = t.dataset && t.dataset.orcc;
  if (!k || !orcC[k] || t.tagName === 'SELECT' || t.type === 'checkbox') return;
  clearTimeout(ORC_DEB.get(t));
  ORC_DEB.set(
    t,
    setTimeout(() => {
      if (document.body.contains(t)) orcC[k](t);
    }, 800)
  );
});
document.addEventListener(
  'change',
  ev => {
    const t = ev.target;
    if (ORC_DEB.has(t)) {
      clearTimeout(ORC_DEB.get(t));
      ORC_DEB.delete(t);
    }
  },
  true
);

// ---------------------------------------------------------------- ficha
const ORC_SUBS = () => [['orc', 'Orçamento'], ['esp', 'Especificação do cliente'], ...(orcVerCus() ? [['cus', 'Resumo de custos']] : []), ['doc', 'Documento do cliente'], ['his', 'Histórico']];
orcA.sub = d => {
  orcS.sub = d.k;
  render();
};
function orcEditorV() {
  const o = orcS.o;
  if (!o) return '<div class="mn-vazio">A abrir o orçamento…</div>';
  const kp = (cls, rot, chave, fmt) => `<div class="mn-k ${cls}"><b data-orcv="${chave}" data-orcf="${fmt}"></b><span>${rot}</span></div>`;
  const kpis =
    kp('v', 'Total da proposta (sem IVA)', 'T', 'eur') +
    (orcVerCus() ? kp('', 'Custo total', 'cost', 'eur') + kp('', 'Margem global', 'margem', 'pct') : '') +
    kp('', 'Peso da estrutura', 'kg', 'kg') +
    kp('', 'Revestimentos', 'm2', 'm2');
  const estadoSel = `<label>Estado <select data-orcc="hdr" data-k="estado"${orcEd() ? '' : ' disabled'}>${orcS.d.estados.map(s => `<option${s === o.estado ? ' selected' : ''}>${e(s)}</option>`).join('')}</select></label>`;
  const botoes = `${estadoSel}<button class="s" data-orc="voltar">← Orçamentos</button>${orcCriar() ? '<button class="s" data-orc="revisao">Nova revisão</button><button class="s" data-orc="duplicar" title="Copiar para um Nº novo">Duplicar</button>' : ''}${orcApagar() ? '<button class="s perigo" data-orc="apagar">Apagar</button>' : ''}${emfBt('orc', '#app', null, null, o.email)}`;
  const abas = ORC_SUBS().map(([k, t]) => `<button role="tab" aria-selected="${orcS.sub === k}" data-orc="sub" data-k="${k}">${t}</button>`).join('');
  const aviso = orcFechado()
    ? `<div class="mn-alerta"><span>Este orçamento está <b>${e(o.estado)}</b> e fechado para alterações. Para o mudar, escolha «Em elaboração» em Estado (reabrir)${orcCriar() ? '' : ' — só quem pode criar orçamentos o consegue —'} ou crie uma nova revisão.</span>${orcCriar() ? '<button class="s" data-orc="revisao">Nova revisão</button>' : ''}</div>`
    : '';
  const fp = o.fotoPar;
  const avisoPar =
    fp && fp.mudou
      ? `<div class="mn-alerta"><span>Os <b>Parâmetros de cálculo mudaram</b> desde que este orçamento foi fechado${fp.em ? ' (' + e(mnData(fp.em.slice(0, 10))) + ')' : ''}. O total de hoje é <b>${mnEur(o.calc.T)}</b>; na altura era <b>${mnEur(fp.total)}</b>. Para refazer com os valores novos, crie uma nova revisão.</span>${orcCriar() ? '<button class="s" data-orc="revisao">Nova revisão</button>' : ''}</div>`
      : '';
  const corpo = aviso + avisoPar + { orc: orcOrcV, esp: orcEspV, cus: orcCusV, doc: orcDocV, his: orcHisV }[orcS.sub]();
  const html = modelo('orcamentacao/editor', { cabecalho: mnCab(`Orçamento ${e(o.num)} · rev. ${o.rev}`, `${e(o.cliente)} — ${e(o.obra)}${o.local ? ' (' + e(o.local) + ')' : ''}. Gravado ${o.alteradoEm ? 'em ' + e(o.alteradoEm) + ' por ' + e(o.alteradoPor) : 'ao criar'}.`, botoes), kpis, abas, corpo });
  setTimeout(orcPatch, 0);
  return html;
}

// ---- campos do cabeçalho
const orcH = (rot, k, v, o = {}) => `<label class="${o.cls || ''}">${rot}${o.ob ? ' *' : ''}<input data-orcc="hdr" data-k="${k}" type="${o.type || 'text'}" value="${e(v == null ? '' : v)}"${orcEdF() ? '' : ' disabled'}${o.extra || ''}></label>`;
const orcHS = (rot, k, opcoes, sel, o = {}) =>
  `<label class="${o.cls || ''}">${rot}${o.ob ? ' *' : ''}<select data-orcc="hdr" data-k="${k}"${orcEdF() ? '' : ' disabled'}>${opcoes.map(([v, t]) => `<option value="${e(v)}"${String(v) === String(sel) ? ' selected' : ''}>${e(t)}</option>`).join('')}</select></label>`;
orcC.hdr = t => {
  const k = t.dataset.k;
  let v = t.type === 'number' ? (t.value === '' ? '' : +t.value) : t.value;
  const p = orcMudar(o => {
    if (k === 'pessoaId') {
      const p = orcS.d.pessoas.find(z => z.id === +v);
      o.pessoaId = p ? p.id : null;
      if (p) o.por = p.nome;
    } else if (k === 'prazoSem') o.prazoSem = v === '' ? null : +v;
    else {
      o[k] = v;
      // Cliente pelo histórico: se o e-mail ainda estiver por preencher, vai buscá-lo ao orçamento mais recente com o mesmo Cliente. Nunca substitui um e-mail já escrito à mão.
      if (k === 'cliente' && !o.email) {
        const h = orcEmailHist(v, o.id);
        if (h) o.email = h;
      }
    }
  }, k === 'estado'); // mudar o estado redesenha a ficha (fecha ou reabre os campos)
  // O campo «E-mail do cliente» não tem data-orcv (só os campos calculados se atualizam sozinhos): se o histórico o preencheu, escreve-o aqui — exceto se a pessoa já estiver a escrever nele.
  // O botão «Enviar por e-mail» traz o e-mail gravado no atributo data-emf-destino (visto ao abrir a ficha): sem isto, ficava com o valor de quando a ficha abriu, por mais que o Cliente ou o e-mail mudassem depois sem haver um redesenho completo.
  if (k === 'cliente' || k === 'email') p.then(() => {
    if (!orcS.o) return;
    const bt = document.querySelector('#app [data-emf="orc"]');
    if (bt) {
      if (orcS.o.email) bt.dataset.emfDestino = orcS.o.email;
      else delete bt.dataset.emfDestino;
    }
    if (k === 'cliente') {
      const el = document.querySelector('#app input[data-orcc="hdr"][data-k="email"]');
      if (el && document.activeElement !== el) el.value = orcS.o.email || '';
    }
  });
  return p;
};
function orcOrcV() {
  const o = orcS.o,
    ed = orcEdF(),
    prazos = [['', '—'], ...Array.from({ length: 52 }, (_, i) => [i + 1, `${i + 1} ${i ? 'semanas' : 'semana'}`])];
  const campos =
    orcH('Nº do orçamento', 'num', o.num, { ob: 1 }) +
    orcH('Revisão', 'rev', o.rev, { type: 'number', extra: ' min="0" max="99"' }) +
    orcH('Cliente', 'cliente', o.cliente, { ob: 1 }) +
    orcH('Obra', 'obra', o.obra, { ob: 1 }) +
    orcH('Local', 'local', o.local) +
    orcH('Data', 'data', o.data, { type: 'date', ob: 1 }) +
    orcHS('Orçamentista', 'pessoaId', orcPessoasOpc(o.pessoaId), o.pessoaId || '') +
    orcH('Distância à obra (km)', 'km', o.km, { type: 'number', extra: ' min="0" step="any"' }) +
    orcHS('Escalão de montagem', 'montSel', [['auto', 'Automático (pela distância)'], ['t1', 'Até 50 km'], ['t2', '50–200 km'], ['t3', 'Mais de 200 km']], o.montSel || 'auto') +
    orcHS('Tratamento por defeito', 'esq', Object.entries(orcS.est.trn), o.esq) +
    orcHS('Classe de execução', 'exc', ['EXC1', 'EXC2', 'EXC3', 'EXC4'].map(x => [x, x]), o.exc) +
    orcH('Identificação do cliente (A/C)', 'contacto', o.contacto) +
    orcH('E-mail do cliente', 'email', o.email, { type: 'email' }) +
    orcHS('Prazo de execução', 'prazoSem', prazos, o.prazoSem || '') +
    orcH('Condições de pagamento', 'pag', o.pag, { cls: 'w2', extra: ' placeholder="ex.: 30% adjudicação, 40% fabrico, 30% montagem"' }) +
    `<label class="w">Descrição do projeto (aparece na carta)<textarea data-orcc="hdr" data-k="desc" rows="2"${ed ? '' : ' disabled'}>${e(o.desc)}</textarea></label>`;
  const validade = `<label>Validade do orçamento (dias)<input data-orcc="hdr" data-k="valid" type="number" min="0" value="${o.valid}"${ed ? '' : ' disabled'}></label><div>Válido até <b data-orcv="val" data-orcf="data"></b></div>`;
  const dados = modelo('orcamentacao/dados', { validade, campos });
  return dados + orcLinhasV();
}

// ---- linhas
const ORC_UN = { kg: 'kg', rev: 'm²', cal: 'ml', gen: 'vg', proj: 'h' };
function orcNovaLinha(t) {
  const l = { tipo: t, cap: t === 'rev' ? 'Cobertura' : t === 'cal' ? 'Águas Pluviais' : t === 'proj' ? 'Outros' : 'Estrutura Principal', map: '', desc: orcS.est.desc[t], un: ORC_UN[t], qtd: t === 'gen' ? 1 : 0, marg: '' };
  if (t === 'kg') Object.assign(l, { mat: 'perfil', cat: 'pesada', mont: 'pesada', trat: '', perf: '', n: '', comp: '' });
  if (t === 'rev') Object.assign(l, { pm: 0, prod: 'cob_painel' });
  if (t === 'cal') Object.assign(l, { cmat: 'magn', ctipo: 'dupla' });
  if (t === 'gen') l.custo = 0;
  return l;
}
orcA.add = d => orcMudar(o => o.lines.push(orcNovaLinha(d.t)), true);
orcC.addItem = t => t.value && orcMudar(o => o.lines.push({ ...orcNovaLinha('gen'), cap: orcS.est.caps[parseInt(t.value) - 1], map: t.value, desc: '' }), true);
orcA.addLivre = d => orcMudar(o => o.lines.push({ ...orcNovaLinha('gen'), desc: '', cap: d.c || 'Estrutura Principal' }), true);
orcA.delLinha = async d => {
  const l = orcS.o.lines.find(x => x.id === +d.id);
  if (!l) return;
  if (!(await confirmar(`Apagar a linha «${(l.desc || l.tipo).slice(0, 60)}» do orçamento?`, { perigo: true, ok: 'Apagar' }))) return;
  return orcMudar(o => (o.lines = o.lines.filter(x => x.id !== +d.id)), true);
};
/** Sobe (-1) ou desce (+1) uma linha dentro do seu capítulo. */
const orcMover = (id, dir) =>
  orcMudar(o => {
    const i = o.lines.findIndex(x => x.id === id);
    if (i < 0) return;
    let j = i + dir;
    while (j >= 0 && j < o.lines.length && o.lines[j].cap !== o.lines[i].cap) j += dir;
    if (j >= 0 && j < o.lines.length) [o.lines[i], o.lines[j]] = [o.lines[j], o.lines[i]];
  }, true);
orcA.sobe = d => orcMover(+d.id, -1);
orcA.desce = d => orcMover(+d.id, 1);
orcC.lin = t => {
  const id = +t.dataset.id,
    k = t.dataset.k,
    v = t.type === 'number' ? (t.value === '' ? '' : +t.value) : t.value,
    estr = ['cap', 'map', 'mat', 'perf', 'n', 'comp', 'tipo'].includes(k);
  return orcMudar(o => {
    const l = o.lines.find(x => x.id === id);
    if (!l) return;
    l[k] = v;
    if (k === 'map' && v) {
      const c = orcS.est.caps[parseInt(v) - 1];
      if (c) l.cap = c;
    }
    if (k === 'cap' && l.map && parseInt(l.map) !== orcS.est.caps.indexOf(v) + 1) l.map = '';
  }, estr);
};
const orcLi = (l, k, v, o = {}) =>
  `<input data-orcc="lin" data-id="${l.id}" data-k="${k}" type="${o.type || 'text'}"${o.type === 'number' ? ' step="any" min="0"' : ''} value="${e(v == null ? '' : v)}"${o.ph ? ` placeholder="${e(o.ph)}"` : ''}${o.lista ? ` list="${o.lista}"` : ''}${orcEdF() ? '' : ' disabled'}>`;
const orcLs = (l, k, opcoes, cur) =>
  `<select data-orcc="lin" data-id="${l.id}" data-k="${k}"${orcEdF() ? '' : ' disabled'}>${(Array.isArray(opcoes) ? opcoes : Object.entries(opcoes)).map(([v, t]) => `<option value="${e(v)}"${String(v) === String(cur) ? ' selected' : ''}>${e(t)}</option>`).join('')}</select>`;
const orcMapaSel = (l, caps) =>
  `<select data-orcc="lin" data-id="${l.id}" data-k="map"${orcEdF() ? '' : ' disabled'}><option value="">Item do mapa de trabalhos…</option>${caps
    .map(([c, ci]) => `<optgroup label="${e(c)}">${(orcS.est.mapa[c] || []).map((it, ii) => `<option value="${ci + 1}.${ii + 1}"${`${ci + 1}.${ii + 1}` === l.map ? ' selected' : ''}>${ci + 1}.${ii + 1} ${e(it.slice(0, 60))}</option>`).join('')}</optgroup>`)
    .join('')}</select>`;
const orcUnSel = l => orcLs(l, 'un', [...new Set([...orcS.est.unidades, l.un].filter(Boolean))].map(u => [u, u]), l.un);
function orcCalcCel(l) {
  const E = orcS.est;
  if (l.tipo === 'kg')
    return `<div class="orc-mn">${orcLs(l, 'mat', E.matn, l.mat)}${orcLs(l, 'cat', E.fabn, l.cat)}${orcLs(l, 'trat', { '': 'Trat. do orçamento', ...E.trn }, l.trat)}${orcLs(l, 'mont', { pesada: 'Mont. pesada', ligeira: 'Mont. ligeira', none: 'Sem montagem' }, l.mont)}</div>
      <div class="orc-mn">${orcLi(l, 'perf', l.perf, { ph: 'Perfil (opcional)', lista: 'orc-perfis' })}${orcLi(l, 'n', l.n, { type: 'number', ph: 'Nº' })}${orcLi(l, 'comp', l.comp, { type: 'number', ph: 'Comp. (m)' })}${l.mat === 'outro' ? orcLi(l, 'aqm', l.aqm, { type: 'number', ph: '€/kg aquis.' }) : ''}</div>`;
  if (l.tipo === 'rev') return `<div class="orc-mn">${orcLs(l, 'prod', E.prodn, l.prod)}${orcLi(l, 'pm', l.pm, { type: 'number', ph: 'Preço material €/m²' })}</div>`;
  if (l.tipo === 'cal') return `<div class="orc-mn">${orcLs(l, 'cmat', E.caln, l.cmat)}${orcLs(l, 'ctipo', { simples: 'Simples', dupla: 'Dupla' }, l.ctipo)}</div>`;
  if (l.tipo === 'gen') return `<div class="orc-mn">${orcLi(l, 'custo', l.custo, { type: 'number', ph: 'Custo unit. €' })}</div>`;
  return '<span class="note">€/h dos Parâmetros</span>';
}
function orcLinhaHtml(l, cus, caps) {
  const k = orcS.o.calc.linhas[l.id] || {},
    dm = orcEdCus() && orcEdF() ? '' : ' disabled';
  return `<tr><td class="orc-desc"><textarea data-orcc="lin" data-id="${l.id}" data-k="desc" rows="2"${orcEdF() ? '' : ' disabled'}>${e(l.desc)}</textarea>
      <div class="orc-mn">${orcLs(l, 'cap', Object.fromEntries(orcS.est.caps.map(c => [c, c])), l.cap)}${orcMapaSel(l, caps)}</div></td>
    <td class="orc-calc">${orcCalcCel(l)}</td><td>${orcUnSel(l)}</td>
    <td class="orc-q">${k.ro ? `<div class="n" data-orcv="l:${l.id}:q"></div>` : orcLi(l, 'qtd', l.qtd, { type: 'number' })}</td>
    ${cus ? `<td class="n" data-orcv="l:${l.id}:custo"></td><td style="width:70px"><input data-orcc="lin" data-id="${l.id}" data-k="marg" type="number" step="any" value="${e(l.marg == null ? '' : l.marg)}" placeholder="${e(orcS.par ? orcS.par.marg : '')}"${dm}></td>` : ''}
    <td class="n"><b data-orcv="l:${l.id}:pu"></b></td><td class="n"><b data-orcv="l:${l.id}:tot"></b></td>
    <td class="orc-mv">${orcEdF() ? `<button class="x" data-orc="sobe" data-id="${l.id}" title="Subir a linha" aria-label="Subir a linha">↑</button><button class="x" data-orc="desce" data-id="${l.id}" title="Descer a linha" aria-label="Descer a linha">↓</button><button class="x" data-orc="delLinha" data-id="${l.id}" title="Apagar a linha" aria-label="Apagar a linha">×</button>` : ''}</td></tr>`;
}
function orcLinhasV() {
  const o = orcS.o,
    cus = orcVerCus(),
    caps = orcS.est.caps.map((c, i) => [c, i]);
  const colunas = `<th>Designação</th><th>Cálculo</th><th>Un.</th><th class="n">Qtd.</th>${cus ? '<th class="n">Custo/un</th><th>Marg. %</th>' : ''}<th class="n">Preço/un</th><th class="n">Total</th><th></th>`;
  const nc = cus ? 9 : 7;
  let corpo = '';
  orcS.est.caps.forEach(c => {
    const ls = o.lines.filter(l => l.cap === c);
    if (!ls.length) return;
    corpo += `<tr class="mn-cap"><td colspan="${nc - 2}">${e(c)}</td><td class="n" data-orcv="cap:${e(c)}" data-orcf="eur"></td><td></td></tr>` + ls.map(l => orcLinhaHtml(l, cus, caps)).join('');
  });
  if (!o.lines.length) corpo = `<tr><td colspan="${nc}" class="mn-vazio">Sem linhas. Use os botões acima para acrescentar estrutura, revestimentos, caleiras ou linhas livres.</td></tr>`;
  const botoes = orcEdF()
    ? '<button class="p" data-orc="add" data-t="kg">+ Estrutura / serralharia (kg)</button><button class="p" data-orc="add" data-t="rev">+ Revestimento (m²)</button><button class="p" data-orc="add" data-t="cal">+ Caleira (ml)</button><button class="s" data-orc="add" data-t="proj">+ Dimensionamento / projeto (h)</button><button class="s" data-orc="add" data-t="gen">+ Linha livre</button>'
    : '';
  return modelo('orcamentacao/linhas', { botoes, colunas, corpo }) + `<datalist id="orc-perfis">${orcS.est.perfis.map(p => `<option value="${e(p[0])}">`).join('')}</datalist>`;
}

// ---------------------------------------------------------------- duplicar para outro Nº
orcA.duplicar = d => {
  const id = +d.id || orcS.aberto;
  const x = orcS.d.orcamentos.find(z => z.id === id) || orcS.o;
  mnDlg(modelo('orcamentacao/duplicar', { de: `${e(x.num)} rev. ${x.rev} — ${e(x.obra)}`, campos: mnF('Nº do novo orçamento', 'num', '', { ob: 1 }), id }), 'orc');
};
orcA.duplicarOk = async d => {
  const f = mnLer('#orc-fdup');
  if (!f.num.trim()) return toast('Escreva o Nº do novo orçamento.', 'erro');
  const o = await mnEnviar('POST', '/api/orc/orcamentos', { duplicarDe: +d.id, num: f.num.trim() });
  mnFechar();
  toast('Orçamento duplicado: ' + o.num + '.');
  orcS.sub = 'orc';
  await orcAbrir(o.id);
  orcCarregar(true);
};

// ---------------------------------------------------------------- histórico de alterações
function orcHisV() {
  const H = orcS.o.historico || [];
  const linhas = H.map(h => `<tr><td>${e((h.em || '').slice(0, 16).replace('T', ' '))}</td><td>${e(h.por)}</td><td>${e(h.acao)}</td><td>${e(h.campo)}</td><td>${e(h.antes)}</td><td>${e(h.depois)}</td></tr>`).join('') || '<tr><td colspan="6" class="note">Ainda sem alterações registadas.</td></tr>';
  return modelo('orcamentacao/historico', { linhas });
}
