/* build:7 */
'use strict';
/* Máquinas › Equipamentos › Relatórios: lista de modelos, designer (folha A4 ou etiqueta), geração/impressão e leitura de códigos QR / de barras. */

/** Estado por módulo: «maq» (Máquinas › Equipamentos › Relatórios), «doc» (Gestão documental › Relatórios) e «rmm» (RMM › Relatórios). RPT aponta para o módulo em uso. */
const RPTS = { maq: { lista: null, ger: false, pipes: null, erro: '' }, doc: { lista: null, ger: false, pipes: null, erro: '' }, rmm: { lista: null, ger: false, pipes: null, erro: '' }, sol: { lista: null, ger: false, pipes: null, erro: '' }, ge: { lista: null, ger: false, pipes: null, erro: '' }, aut: { lista: null, ger: false, pipes: null, erro: '' } };
let RPT = RPTS.maq,
  RPTMOD = 'maq';
const rptUsar = m => {
  RPTMOD = m;
  RPT = RPTS[m];
};
/** Endereço da API do módulo em uso (Máquinas: /api/equip/…; gestão documental: /api/rel/…?modulo=doc). */
const rptU = p => (RPTMOD !== 'maq' ? '/api/rel/' + p + (p.includes('?') ? '&' : '?') + 'modulo=' + RPTMOD : '/api/equip/' + p);
const RL_BANDAS = [['tit', 'Título do relatório'], ['cab', 'Cabeçalho das colunas'], ['gh', 'Cabeçalho do grupo'], ['det', 'Detalhe (repete por registo)'], ['gf', 'Rodapé do grupo'], ['res', 'Resumo final']];
const RL_H0 = { tit: 50, cab: 26, gh: 30, det: 24, gf: 30, res: 50 };
const RL_FN = { sum: 'Soma', cnt: 'Contagem', avg: 'Média', min: 'Mínimo', max: 'Máximo' };
const RL_FORMATOS = {
  a4: [['210x297', 'A4 retrato'], ['297x210', 'A4 paisagem'], ['148x210', 'A5 retrato'], ['210x148', 'A5 paisagem'], ['297x420', 'A3 retrato'], ['420x297', 'A3 paisagem']],
  etiqueta: [['100x150', '100 × 150 mm'], ['100x100', '100 × 100 mm'], ['100x70', '100 × 70 mm'], ['100x50', '100 × 50 mm'], ['80x50', '80 × 50 mm'], ['60x40', '60 × 40 mm'], ['50x30', '50 × 30 mm'], ['40x25', '40 × 25 mm'], ['30x20', '30 × 20 mm']]
};
const rlPx = mm => Math.round((mm * 96) / 25.4);
const rlMargem = m => (m.tipo === 'a4' ? 10 : 0); // mm de cada lado, fora da área de desenho
const rlUW = m => rlPx(m.larg - 2 * rlMargem(m)); // largura útil (px)
const rlBandasDe = m => (m.tipo === 'etiqueta' ? RL_BANDAS.filter(b => b[0] === 'det') : RL_BANDAS.filter(b => m.grp || !['gh', 'gf'].includes(b[0])));
const rlPipe = id => (RPT.pipes || []).find(p => p.id === id);
const rlCampo = (m, k) => (rlPipe(m.pipe)?.campos || []).find(c => c.k === k);

async function rptCarregar(mod = RPTMOD) {
  rptUsar(mod);
  const R = RPT;
  try {
    const [l, p] = await Promise.all([api(rptU('relatorios')).then(r => r.json()), api(rptU('relpipes')).then(r => r.json())]);
    R.lista = l.lista;
    R.ger = !!l.gerir;
    R.pipes = p.pipelines;
    R.erro = '';
  } catch (x) {
    R.lista = [];
    R.erro = x.message;
  }
  if (typeof tab === 'undefined') return;
  if (mod === 'maq' && tab === 'equ' && EQS.sub === 'rel') eqRepintar();
  else if ((mod === 'doc' && tab === 'drel') || (mod === 'rmm' && tab === 'rm_rel') || (mod === 'sol' && tab === 'sol_rel') || (mod === 'ge' && tab === 'ge_rel') || (mod === 'aut' && tab === 'aut_rl')) render();
}

// ------------------------------------------------------------------ ABA «RELATÓRIOS»
const eqRelV = () => rptListaV('maq');
const vRelDoc = () => rptListaV('doc');
/** Lista de modelos de relatório/etiqueta (lista padrão), uma por módulo (rpt_maq, rpt_doc, rpt_rmm, rpt_sol): criada na primeira vez que o módulo abre a aba. */
function rptLpGarantir(mod) {
  const id = 'rpt_' + mod;
  if (LP.def[id]) return id;
  const dados = k => rlPipe(k)?.n || k,
    etiq = mod === 'rmm' || mod === 'maq';
  LP.criar({
    id,
    ensina: { titulo: 'Ainda não há relatórios', texto: 'Crie um relatório (folha) ou uma etiqueta com QR e código de barras; depois use «Gerar» para o imprimir com os dados.', novo: '[data-eq="rlnovo"]' },
    pg: 'rpt' + mod,
    nome: 'Relatorios_' + mod,
    un: 'modelos',
    un1: 'modelo',
    busca: 'Pesquisar nome ou dados…',
    base: () => RPT.lista || [],
    chave: r => r.id,
    pesq: r => [r.nome, dados(r.pipe), r.por, r.tipo === 'etiqueta' ? 'etiqueta' : 'folha'].join(' '),
    abrir: r => (RPT.ger ? rptEditar(r.id) : rptGerar(r.id)),
    acoes: () => (RPT.ger ? `<button class="p" data-eq="rlnovo" data-t="a4">＋ Novo relatório (folha)</button>${etiq ? '<button class="p" data-eq="rlnovo" data-t="etiqueta">＋ Nova etiqueta</button>' : ''}` : ''),
    vazio: f => (f ? 'Nenhum modelo com estes filtros.' : 'Ainda não há relatórios.'),
    pilulas: [['', 'Todos', () => true], ['a4', 'Folhas', r => r.tipo !== 'etiqueta'], ['etiqueta', 'Etiquetas', r => r.tipo === 'etiqueta']],
    ordem: L => L.sort((a, b) => eqNat(a.nome, b.nome)),
    colunas: {
      nome: { rot: 'Nome', v: r => r.nome, cel: r => `<b>${e(r.nome)}</b>` },
      tipo: { rot: 'Tipo', v: r => r.tipo, cel: r => `${r.tipo === 'etiqueta' ? 'Etiqueta' : 'Folha'} ${+r.larg}×${+r.alt} mm` },
      dados: { rot: 'Dados', v: r => dados(r.pipe), cel: r => e(dados(r.pipe)) },
      em: { rot: 'Atualizado', v: r => r.em || '', cel: r => `${e((r.em || '').slice(0, 16))}${r.por ? `<small>${e(r.por)}</small>` : ''}` },
      acoes: {
        rot: 'Ações',
        acao: true,
        cel: r => `<button class="p" data-eq="rlger" data-x="${r.id}">Gerar</button>${RPT.ger ? ` <button class="s" data-eq="rled" data-x="${r.id}">Editar</button> <button class="s" data-eq="rldup" data-x="${r.id}">Duplicar</button> <button class="s perigo" data-eq="rlapagar" data-x="${r.id}">Apagar</button>` : ''}`
      }
    },
    defeito: ['nome', 'tipo', 'dados', 'em', 'acoes'],
    fixa: 'nome',
    semExp: ['acoes']
  });
  return id;
}
function rptListaV(mod) {
  rptUsar(mod);
  if (RPT.lista === null) {
    rptCarregar(mod);
    return '<p class="note">A carregar os relatórios…</p>';
  }
  return `${RPT.erro ? `<p class="bad">${e(RPT.erro)}</p>` : ''}${LP.corpo(rptLpGarantir(mod))}`;
}

// ------------------------------------------------------------------ MODELOS PRONTOS DE ETIQUETA
const RL_MODELOS = [
  { id: 'classica', nome: 'Clássica · 100 × 50 mm', desc: 'Designação, código, QR à direita e código de barras em baixo.' },
  { id: 'compacta', nome: 'Compacta · 60 × 40 mm', desc: 'QR à esquerda; código e designação à direita.' },
  { id: 'pequena', nome: 'Pequena · 40 × 25 mm', desc: 'QR e código, para peças pequenas.' },
  { id: 'soqr', nome: 'Só QR · 30 × 20 mm', desc: 'QR com o código por baixo.' },
  { id: 'barras', nome: 'Código de barras · 80 × 50 mm', desc: 'Designação e código de barras com o valor por baixo.' },
  { id: 'grande', nome: 'Grande · 100 × 150 mm', desc: 'Designação, código, QR grande e código de barras.' },
  { id: 'a4x21', nome: 'Folha A4 · 21 etiquetas (63,5 × 38,1 mm)', desc: '3 colunas × 7 linhas numa folha A4 autocolante; cada registo ocupa uma etiqueta. Confirme as margens com a sua folha.' }
];
function rlEscolherModelo() {
  eqDlg(modelo('maquinas/nova-etiqueta', { modelos: RL_MODELOS.map(m => `<button type="button" class="rl-mod" data-eq="rlmodelo" data-m="${m.id}"><b>${e(m.nome)}</b><span class="note">${e(m.desc)}</span></button>`).join('') }));
}
/** Troca o tamanho e o desenho da etiqueta inicial pelos do modelo escolhido (posições em px; 1 mm ≈ 3,78 px). */
function rlAplicarModelo(m, id, add, rm, doc) {
  const campo = rm ? 'designacao' : doc ? 'titulo' : 'nome',
    tam = { compacta: [60, 40], pequena: [40, 25], soqr: [30, 20], barras: [80, 50], grande: [100, 150], a4x21: [63.5, 38.1] }[id];
  if (!tam) return; // «clássica» = a etiqueta que já vem montada
  [m.larg, m.alt] = tam;
  m.h.det = rlPx(m.alt);
  m.it = [];
  m.nid = 1;
  m.z = 2;
  const W = rlPx(m.larg),
    H = rlPx(m.alt);
  if (id === 'compacta') {
    const q = H - 16;
    add({ b: 'det', t: 'qr', k: 'cod_qr', x: 6, y: 8, w: q, h: q });
    add({ b: 'det', t: 'field', k: 'codigo', x: q + 14, y: 8, w: W - q - 20, h: 24, fs: 15, bd: true });
    add({ b: 'det', t: 'field', k: campo, x: q + 14, y: 36, w: W - q - 20, h: H - 44, fs: 10, ql: true });
  } else if (id === 'pequena') {
    const q = H - 10;
    add({ b: 'det', t: 'qr', k: 'cod_qr', x: 4, y: 5, w: q, h: q });
    add({ b: 'det', t: 'field', k: 'codigo', x: q + 10, y: 5, w: W - q - 14, h: H - 10, fs: 11, bd: true, ql: true });
  } else if (id === 'soqr') {
    add({ b: 'det', t: 'qr', k: 'cod_qr', x: Math.round((W - (H - 18)) / 2), y: 2, w: H - 18, h: H - 18, leg: 'valor', legfs: 8, legal: 'center' });
  } else if (id === 'barras') {
    add({ b: 'det', t: 'field', k: campo, x: 8, y: 8, w: W - 16, h: 44, fs: 14, bd: true, ql: true });
    add({ b: 'det', t: 'barcode', k: 'cod_barras', x: 8, y: 58, w: W - 16, h: H - 68, txt: true });
  } else if (id === 'grande') {
    add({ b: 'det', t: 'field', k: campo, x: 12, y: 12, w: W - 24, h: 76, fs: 22, bd: true, ql: true });
    add({ b: 'det', t: 'field', k: 'codigo', x: 12, y: 92, w: W - 24, h: 30, fs: 16 });
    add({ b: 'det', t: 'qr', k: 'cod_qr', x: Math.round((W - 220) / 2), y: 132, w: 220, h: 220 });
    add({ b: 'det', t: 'barcode', k: 'cod_barras', x: 12, y: 372, w: W - 24, h: 140, txt: true });
  } else if (id === 'a4x21') {
    const q = H - 12;
    m.et = { modo: 'folha', cols: 3, gx: 3, gy: 0, mg: 7 };
    add({ b: 'det', t: 'qr', k: 'cod_qr', x: 4, y: 6, w: q, h: q });
    add({ b: 'det', t: 'field', k: 'codigo', x: q + 10, y: 6, w: W - q - 14, h: 24, fs: 13, bd: true });
    add({ b: 'det', t: 'field', k: campo, x: q + 10, y: 32, w: W - q - 14, h: H - 40, fs: 9, ql: true });
  }
  m.nome = '';
}

// ------------------------------------------------------------------ MODELOS INICIAIS
function rlModeloNovo(tipo, modelo) {
  const doc = RPTMOD === 'doc',
    rm = RPTMOD === 'rmm',
    so = RPTMOD === 'sol',
    ge = RPTMOD === 'ge',
    au = RPTMOD === 'aut',
    m = { id: 0, nome: '', pipe: au ? 'aut_prog' : ge ? 'ge_ind' : so ? 'sol_cert' : rm ? 'rmm_equip' : doc ? 'documentos' : 'materiais', tipo, larg: tipo === 'etiqueta' ? 100 : 210, alt: tipo === 'etiqueta' ? 50 : 297, grp: '', ord: tipo === 'etiqueta' ? '' : au ? 'cod' : ge ? 'num' : so ? 'vencimento' : doc || rm ? 'codigo' : 'nome', ff: '', fo: '=', fv: '', z: 1, h: { ...RL_H0 }, bp: {}, et: { modo: 'rolo', cols: 2, gx: 2, gy: 2, mg: 8 }, it: [], nid: 1 };
  RL_BANDAS.forEach(b => (m.bp[b[0]] = { fundo: '', linha: b[0] === 'det', zebra: b[0] === 'det' }));
  const add = o => m.it.push({ id: m.nid++, x: 0, y: 2, w: 100, h: 20, fs: 11, ...o });
  if (tipo === 'etiqueta') {
    m.h.det = rlPx(m.alt);
    m.z = 2;
    add({ b: 'det', t: 'field', k: rm ? 'designacao' : doc ? 'titulo' : 'nome', x: 6, y: 6, w: 250, h: 40, fs: 16, bd: true, ql: true });
    add({ b: 'det', t: 'field', k: 'codigo', x: 6, y: 48, w: 250, h: 18, fs: 12 });
    add({ b: 'det', t: 'qr', k: 'cod_qr', x: 268, y: 6, w: 104, h: 104 });
    add({ b: 'det', t: 'barcode', k: 'cod_barras', x: 6, y: 108, w: 250, h: 72, txt: true });
  } else {
    const uw = rlUW(m);
    m.h.det = 24;
    add({ b: 'tit', t: 'text', text: au ? 'Auditorias' : ge ? 'Indicadores da qualidade' : so ? 'Certificados de soldadores' : rm ? 'Lista de equipamentos' : doc ? 'Lista de documentos' : 'Relatório', x: 0, y: 8, w: Math.round(uw * 0.65), h: 30, fs: 20, bd: true });
    add({ b: 'tit', t: 'sys', s: 'data', x: Math.round(uw * 0.7), y: 14, w: Math.round(uw * 0.3), h: 20, fs: 11, al: 'right' });
    m.bp.cab.fundo = '#e8eef8';
    (au ? [['cod', 'Código', 0.14], ['classe', 'Classe', 0.14], ['tipo', 'Tipo', 0.28], ['planeada', 'Planeada', 0.14], ['estado', 'Estado', 0.3]] : ge ? [['num', 'Nº', 0.08], ['nome', 'Indicador', 0.42], ['meta_txt', 'Meta', 0.18], ['media', 'Resultado', 0.14], ['estado', 'Estado', 0.18]] : so ? [['soldador', 'Soldador', 0.28], ['codigo', 'Certificado', 0.28], ['vencimento', 'Vence', 0.16], ['situacao', 'Situação', 0.28]] : rm ? [['codigo', 'Código', 0.14], ['designacao', 'Equipamento', 0.46], ['proxima', 'Próxima', 0.18], ['estado_cal', 'Estado', 0.22]] : doc ? [['codigo', 'Código', 0.14], ['titulo', 'Título', 0.38], ['tipo', 'Tipo', 0.14], ['versao', 'Versão', 0.08], ['estado', 'Estado', 0.12], ['revisao', 'Revisão', 0.14]] : [['codigo', 'Código', 0.2], ['nome', 'Material', 0.55], ['qtd', 'Quantidade', 0.25]]).reduce((x, [k, l, f]) => {
      const w = Math.round(uw * f);
      add({ b: 'cab', t: 'text', text: l, x, y: 3, w, h: 20, bd: true, al: k === 'qtd' ? 'right' : 'left' });
      add({ b: 'det', t: 'field', k, x, y: 2, w, h: 20, al: k === 'qtd' ? 'right' : 'left', fmt: k === 'qtd' ? 'n2' : k === 'revisao' || k === 'proxima' || k === 'vencimento' ? 'd' : '' });
      return x + w;
    }, 0);
  }
  if (tipo === 'etiqueta' && modelo) rlAplicarModelo(m, modelo, add, rm, doc);
  return m;
}
const rlDoServidor = r => {
  const d = r.def || {};
  const m = { id: r.id, nome: r.nome, pipe: r.pipe, tipo: r.tipo, larg: r.larg, alt: r.alt, grp: d.grp || '', ord: d.ord || '', ff: d.ff || '', fo: d.fo || '=', fv: d.fv || '', z: d.z || 1, h: { ...RL_H0, ...(d.h || {}) }, bp: d.bp || {}, et: d.et || { modo: 'rolo', cols: 2, gx: 2, gy: 2, mg: 8 }, it: d.it || [] };
  RL_BANDAS.forEach(b => (m.bp[b[0]] = m.bp[b[0]] || { fundo: '', linha: false, zebra: false }));
  m.nid = Math.max(0, ...m.it.map(i => i.id)) + 1;
  return m;
};
const rlParaServidor = m => ({ nome: m.nome.trim(), pipe: m.pipe, tipo: m.tipo, larg: m.larg, alt: m.alt, def: { grp: m.grp, ord: m.ord, ff: m.ff, fo: m.fo, fv: m.fv, z: m.z, h: m.h, bp: m.bp, et: m.et, it: m.it } });

// ------------------------------------------------------------------ VALORES E DESENHO DOS ELEMENTOS (designer e relatório gerado)
function rlFmt(v, it, t) {
  if (v === '' || v == null) return '';
  const f = it.fmt || '';
  if (t === 'd' || f === 'd') {
    const m = String(v).match(/^(\d{4})-(\d\d)-(\d\d)/);
    return m ? `${m[3]}/${m[2]}/${m[1]}` : v;
  }
  if (typeof v === 'number') {
    const o = { n0: [0, 0], n2: [2, 2], eur: [2, 2], '': [0, 2] }[f] || [0, 2];
    const s = v.toLocaleString('pt-PT', { minimumFractionDigits: o[0], maximumFractionDigits: o[1] });
    return f === 'eur' ? s + ' €' : s;
  }
  return v;
}
function rlAgg(it, rows, campo) {
  const fn = it.fn || 'sum';
  if (fn === 'cnt' || !campo || campo.t !== 'n') return rows.length;
  const a = rows.map(r => +r[it.k] || 0);
  if (!a.length) return 0;
  return fn === 'avg' ? a.reduce((x, y) => x + y, 0) / a.length : fn === 'min' ? Math.min(...a) : fn === 'max' ? Math.max(...a) : a.reduce((x, y) => x + y, 0);
}
/** Valor de texto de um elemento. ctx = {m, row, rows, all, des}. */
function rlValor(it, ctx) {
  const c = rlCampo(ctx.m, it.k);
  if (it.t === 'text') return it.text || '';
  if (it.t === 'sys') return it.s === 'data' ? 'Emitido em ' + new Date().toLocaleDateString('pt-PT') : it.s === 'cont' ? `${ctx.all.length} registo(s)` : it.s === 'nome' ? ctx.m.nome || 'Relatório' : typeof U !== 'undefined' && U ? U.nome || U.username || '' : '';
  if (!c) return it.k ? '?' : '';
  if (it.b === 'gf' || it.b === 'res') return ctx.des ? `Σ ${c.l} (${RL_FN[it.fn || 'sum']})` : rlFmt(rlAgg(it, it.b === 'gf' ? ctx.rows : ctx.all, c), it, c.t === 'd' ? 'n' : c.t === 't' ? 'n' : c.t);
  const r = it.b === 'det' ? ctx.row : ctx.rows ? ctx.rows[0] : ctx.all[0];
  return r ? rlFmt(r[it.k], it, c.t) : ctx.des ? `[${c.l}]` : '';
}
const rlCor = v => (/^#[0-9a-f]{6}$/i.test(v || '') ? v : '');
function rlCaixa(it, Z) {
  const n = v => Math.round(v * Z * 100) / 100;
  let s = `left:${n(it.x)}px;top:${n(it.y)}px;width:${n(it.w)}px;height:${n(it.h)}px;`;
  if (['text', 'field', 'sys'].includes(it.t)) {
    s += `font-size:${n(it.fs || 12)}px;font-weight:${it.bd ? 700 : 400};font-style:${it.it ? 'italic' : 'normal'};text-align:${it.al || 'left'};color:${rlCor(it.cor) || '#111'};padding:0 ${n(2)}px;line-height:1.2;white-space:${it.ql ? 'normal' : 'nowrap'};word-break:break-word;`;
    if (rlCor(it.fundo)) s += `background:${it.fundo};`;
    if (rlCor(it.borda)) s += `border:${Math.max(1, n(1))}px solid ${it.borda};`;
  } else if (it.t === 'line') s += `background:${rlCor(it.cor) || '#000'};`;
  else if (it.t === 'rect') {
    s += `border:${n(it.esp || 0)}px solid ${rlCor(it.borda) || '#000'};border-radius:${n(it.raio || 0)}px;`;
    if (rlCor(it.fundo)) s += `background:${it.fundo};`;
  } else if (it.t === 'img' && rlCor(it.fundo)) s += `background:${it.fundo};`;
  return s;
}
/** Texto por baixo do QR / código de barras: «valor» (o que o código guarda) ou personalizado, com {campos} do relatório, ex.: «{codigo} · {designacao}». */
function rlLegenda(it, r, valor) {
  if (!it.leg) return '';
  if (it.leg === 'valor') return valor;
  return String(it.legt || '').replace(/\{(\w+)\}/g, (_, k) => (r && r[k] != null ? String(r[k]) : '')).trim();
}
function rlInterior(it, ctx) {
  if (it.t === 'line' || it.t === 'rect') return '';
  const c = rlCampo(ctx.m, it.k);
  if (it.t === 'qr' || it.t === 'barcode') {
    const r = ctx.row || (ctx.des ? ctx.all[0] : null);
    let v = it.k ? (r ? String(r[it.k] ?? '') : '') : it.text || '';
    if (it.k === 'lig_qr' && v.startsWith('#qr=') && typeof qrLigDe === 'function') v = qrLigDe(v); // ligação completa que abre a ficha no telemóvel
    if (!v) return `<div class="rl-ph">${it.t === 'qr' ? '▦ QR' : '▮▯▮ Barras'}</div>`;
    const cod = h => (it.t === 'qr' ? qrSvg(v, '100%', h) : barrasSvg(v, '100%', h, !!it.txt));
    const leg = rlLegenda(it, r, v);
    if (!leg) return cod('100%');
    const fs = Math.max(4, +it.legfs || 12),
      ch = Math.min(it.h * 0.6, Math.round(fs * 1.3)),
      larg = Math.max(10, it.w - 2),
      est = leg.length * fs * 0.56,
      al = it.legal || 'center',
      x = al === 'left' ? 1 : al === 'right' ? it.w - 1 : it.w / 2,
      anc = al === 'left' ? 'start' : al === 'right' ? 'end' : 'middle';
    return `<div style="width:100%;height:${((it.h - ch) / it.h) * 100}%">${cod('100%')}</div><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${it.w} ${ch}" preserveAspectRatio="xMidYMid meet" style="display:block;width:100%;height:${(ch / it.h) * 100}%;background:#fff"><text x="${x}" y="${ch * 0.78}" font-family="Arial,Helvetica,sans-serif" font-size="${fs}" font-weight="${it.legbd ? 700 : 400}" fill="${rlCor(it.legcor) || '#000'}" text-anchor="${anc}"${est > larg ? ` textLength="${larg}" lengthAdjust="spacingAndGlyphs"` : ''}>${e(leg)}</text></svg>`;
  }
  if (it.t === 'img') {
    let src = it.src || '';
    if (!src && it.k) {
      const r = ctx.row || (ctx.des ? ctx.all[0] : null);
      src = r && /^\/api\/equip\/foto\/\d+$/.test(r[it.k] || '') ? r[it.k] : '';
    }
    return src ? `<img src="${e(src)}" alt="" style="width:100%;height:100%;object-fit:${it.fit === 'cover' ? 'cover' : 'contain'};display:block">` : `<div class="rl-ph">🖼 ${e(c ? c.l : 'Imagem')}</div>`;
  }
  const t = rlValor(it, ctx);
  return it.ql ? e(t).replace(/\n/g, '<br>') : e(t);
}

// ------------------------------------------------------------------ DADOS: filtro, ordem, grupos
function rlDados(m, linhas) {
  let r = linhas.slice();
  const c = rlCampo(m, m.ff);
  if (m.ff && c && m.fv !== '') {
    const b = String(m.fv).toLowerCase();
    r = r.filter(x => {
      const a = x[m.ff];
      return m.fo === '=' ? String(a).toLowerCase() === b : m.fo === '~' ? String(a).toLowerCase().includes(b) : c.t === 'n' ? (m.fo === '>' ? +a > +m.fv : +a < +m.fv) : m.fo === '>' ? String(a) > m.fv : String(a) < m.fv;
    });
  }
  const cmp = k => (a, b) => (typeof a[k] === 'number' ? a[k] - b[k] : String(a[k]).localeCompare(String(b[k]), 'pt', { numeric: true }));
  if (m.ord) r.sort(cmp(m.ord));
  if (m.grp && m.tipo !== 'etiqueta') r.sort(cmp(m.grp));
  return r;
}
function rlBanda(m, id, ctx, extra) {
  const its = m.it.filter(i => i.b === id),
    bp = m.bp[id] || {};
  let st = `height:${m.h[id]}px;`;
  if (rlCor(bp.fundo)) st += `background:${bp.fundo};`;
  if (extra) st += extra;
  if (bp.linha) st += 'border-bottom:1px solid #b9c0cc;';
  return `<div class="rl-pb" style="${st}">${its.map(i => `<div class="rl-gi" style="${rlCaixa(i, 1)}">${rlInterior(i, ctx)}</div>`).join('')}</div>`;
}
/** HTML completo do relatório (folha A4) ou das etiquetas. */
function rlGerarHtml(m, linhas, copias = 1) {
  const all = rlDados(m, linhas);
  if (m.tipo === 'etiqueta') {
    const W = rlPx(m.larg),
      H = rlPx(m.alt),
      its = m.it.filter(i => i.b === 'det');
    const lab = r => `<div class="rl-lab" style="width:${W}px;height:${H}px">${its.map(i => `<div class="rl-gi" style="${rlCaixa(i, 1)}">${rlInterior(i, { m, row: r, rows: all, all })}</div>`).join('')}</div>`;
    const bloco = all.flatMap(r => Array.from({ length: Math.max(1, copias) }, () => lab(r))).join('');
    if (!all.length) return '<p class="note" style="padding:20px">Nenhum registo com este filtro.</p>';
    return m.et.modo === 'folha'
      ? `<div class="rl-grid" style="grid-template-columns:repeat(${m.et.cols},${W}px);gap:${m.et.gy}mm ${m.et.gx}mm;padding:${m.et.mg}mm;width:210mm;box-sizing:border-box">${bloco}</div>`
      : `<div class="rl-rolo">${bloco}</div>`;
  }
  let h = rlBanda(m, 'tit', { m, all, rows: all }) + rlBanda(m, 'cab', { m, all, rows: all });
  if (!all.length) return h + '<p class="note" style="padding:20px">Nenhum registo com este filtro.</p>' + rlBanda(m, 'res', { m, all, rows: all });
  const zebra = m.bp.det.zebra;
  const det = (g, r, i) => rlBanda(m, 'det', { m, all, rows: g, row: r }, zebra && i % 2 ? 'background:#f3f5f9;' : '');
  if (m.grp) {
    const gs = [];
    all.forEach(r => {
      let g = gs[gs.length - 1];
      if (!g || g.k !== r[m.grp]) gs.push((g = { k: r[m.grp], rows: [] }));
      g.rows.push(r);
    });
    gs.forEach(g => {
      h += rlBanda(m, 'gh', { m, all, rows: g.rows }) + g.rows.map((r, i) => det(g.rows, r, i)).join('') + rlBanda(m, 'gf', { m, all, rows: g.rows });
    });
  } else h += all.map((r, i) => det(all, r, i)).join('');
  return h + rlBanda(m, 'res', { m, all, rows: all });
}

// ------------------------------------------------------------------ ESTILOS (injetados uma só vez)
function rlEstilo() {
  if (document.getElementById('rl-css')) return;
  const s = document.createElement('style');
  s.id = 'rl-css';
  s.textContent = `
.rl-ov{position:fixed;inset:0;z-index:900;background:var(--rl-bg);display:flex;flex-direction:column;color:var(--rl-ink);font:13px system-ui,Segoe UI,Arial}
.rl-ov,.rl-gen{--rl-bg:#e9edf3;--rl-pn:#fff;--rl-ink:#1d2433;--rl-mut:#51607a;--rl-ln:#cfd6e2;--rl-ln2:#b9c3d3;--rl-fld:#f2f5fa;--rl-bl:#e3ebf7;--rl-blc:#3a557f;--rl-ac:#1f5fbf}
:root[data-theme=dark] .rl-ov,:root[data-theme=dark] .rl-gen{--rl-bg:#12191d;--rl-pn:#1a2429;--rl-ink:#e6edf0;--rl-mut:#93a4ad;--rl-ln:#2f3d44;--rl-ln2:#415360;--rl-fld:#223037;--rl-bl:#22333c;--rl-blc:#a9cadb;--rl-ac:#3f82cf;color-scheme:dark}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .rl-ov,:root:not([data-theme=light]) .rl-gen{--rl-bg:#12191d;--rl-pn:#1a2429;--rl-ink:#e6edf0;--rl-mut:#93a4ad;--rl-ln:#2f3d44;--rl-ln2:#415360;--rl-fld:#223037;--rl-bl:#22333c;--rl-blc:#a9cadb;--rl-ac:#3f82cf;color-scheme:dark}}
.rl-ov{color-scheme:light}.rl-gen{color-scheme:light}
:root[data-theme=dark] .rl-ov,:root[data-theme=dark] .rl-gen{color-scheme:dark}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .rl-ov,:root:not([data-theme=light]) .rl-gen{color-scheme:dark}}
.rl-ov option,.rl-ov optgroup,.rl-gen option,.rl-gen optgroup{background-color:var(--rl-pn);color:var(--rl-ink)}
.rl-ov input::placeholder,.rl-ov textarea::placeholder{color:var(--rl-mut);opacity:.8}
.rl-ov textarea{background:var(--rl-pn);color:var(--rl-ink);border:1px solid var(--rl-ln2);border-radius:6px;font:inherit}
.rl-ov button.rl-del{color:#b3261e}:root[data-theme=dark] .rl-ov button.rl-del{color:#f0a090}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .rl-ov button.rl-del{color:#f0a090}}
.rl-ov code{background:var(--rl-fld);color:var(--rl-ink);padding:0 3px;border-radius:3px}
.rl-ov button:hover:not(:disabled){filter:brightness(1.12)}
.rl-ov *{box-sizing:border-box}
.rl-top{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;padding:8px 12px;background:var(--rl-pn);border-bottom:1px solid var(--rl-ln)}
.rl-top label{display:flex;gap:4px;align-items:center;color:var(--rl-mut);white-space:nowrap}
.rl-ov select,.rl-ov input:not([type=checkbox]):not([type=color]),.rl-ov button{font:inherit;padding:4px 7px;border:1px solid var(--rl-ln2);border-radius:6px;background:var(--rl-pn);color:var(--rl-ink)}
.rl-ov input[type=color]{padding:0;height:26px;width:100%;border:1px solid var(--rl-ln2);border-radius:6px;background:var(--rl-pn)}
.rl-ov button{cursor:pointer}.rl-ov button.p{background:var(--rl-ac);color:#fff;border-color:var(--rl-ac)}.rl-ov button:disabled{opacity:.45;cursor:default}
.rl-main{flex:1;min-height:0;display:grid;grid-template-columns:230px 1fr 260px;gap:10px;padding:10px}
.rl-pn{background:var(--rl-pn);border:1px solid var(--rl-ln);border-radius:8px;padding:10px;overflow:auto}
.rl-pn h3{margin:8px 0 6px;font-size:12px;text-transform:uppercase;color:var(--rl-mut);letter-spacing:.04em}.rl-pn h3:first-child{margin-top:0}
.rl-fld{display:flex;justify-content:space-between;gap:6px;padding:5px 8px;margin:3px 0;background:var(--rl-fld);border:1px solid var(--rl-ln);border-radius:6px;cursor:grab}.rl-fld small{color:var(--rl-mut)}
.rl-tools{display:flex;flex-wrap:wrap;gap:5px}
.rl-centro{overflow:auto;padding:4px}
.rl-pg{background:#fff;margin:0 auto;box-shadow:0 2px 10px #0003;width:max-content}
.rl-bandw{position:relative}.rl-bl{background:var(--rl-bl);color:var(--rl-blc);font-size:11px;padding:2px 8px;cursor:pointer;user-select:none;display:flex;justify-content:space-between}
.rl-bandw.sel>.rl-bl{background:var(--rl-ac);color:#fff}
.rl-bb{position:relative;border-bottom:1px dashed var(--rl-ln2)}.rl-bb.over{outline:2px dashed var(--rl-ac);outline-offset:-2px}
.rl-it{position:absolute;overflow:hidden;cursor:move;border:1px solid transparent;user-select:none}
.rl-it.rl-f{background-color:#fff6d8;border-color:#e8d48a}.rl-it.s{outline:2px solid var(--rl-ac);z-index:3}
.rl-rz{position:absolute;right:0;bottom:0;width:9px;height:9px;background:var(--rl-ac);cursor:nwse-resize;display:none}.rl-it.s .rl-rz{display:block}
.rl-it>svg,.rl-gi>svg{display:block;width:100%;height:100%}
.rl-ph{display:flex;align-items:center;justify-content:center;width:100%;height:100%;font-size:11px;color:#8a96ab;border:1px dashed #b9c3d3;overflow:hidden}
.rl-row{display:grid;grid-template-columns:78px 1fr;gap:5px 6px;align-items:center;margin:5px 0}.rl-row input,.rl-row select{width:100%;min-width:0}
.rl-hint{color:var(--rl-mut);font-size:12px;line-height:1.4}
.rl-gen{position:fixed;inset:0;z-index:910;background:#000a;overflow:auto;padding:14px;display:block}
.rl-bar{position:sticky;top:0;z-index:2;display:flex;flex-wrap:wrap;gap:8px;justify-content:center;align-items:center;margin-bottom:12px;background:var(--rl-pn);padding:8px;border-radius:8px;color:var(--rl-ink);font:13px system-ui,Arial}
.rl-bar select,.rl-bar input,.rl-bar button{font:inherit;padding:4px 7px;border:1px solid var(--rl-ln2);border-radius:6px;background:var(--rl-pn);color:var(--rl-ink)}.rl-bar button.p{background:var(--rl-ac);color:#fff;border-color:var(--rl-ac)}
.rl-sheet{background:#fff;margin:0 auto;box-shadow:0 2px 14px #0008;width:max-content;max-width:none}
.rl-pb{position:relative;overflow:hidden;break-inside:avoid}.rl-gi,.rl-pb .rl-gi{position:absolute;overflow:hidden}
.rl-lab{position:relative;overflow:hidden;background:#fff;break-inside:avoid;outline:1px dotted #ccc}
.rl-rolo .rl-lab{margin:0 auto 8px}.rl-grid{display:grid;align-content:start}
@media print{body.rl-print>*:not(#rl-gen){display:none!important}body.rl-print #rl-gen{position:static!important;inset:auto!important;background:none!important;overflow:visible!important;padding:0!important}
body.rl-print .rl-bar{display:none!important}body.rl-print .rl-sheet{box-shadow:none!important;margin:0!important;zoom:1!important}
.rl-lab{outline:none!important;margin:0!important}.rl-rolo .rl-lab{break-after:page;page-break-after:always}.rl-rolo .rl-lab:last-child{break-after:auto;page-break-after:auto}}`;
  document.head.appendChild(s);
}
