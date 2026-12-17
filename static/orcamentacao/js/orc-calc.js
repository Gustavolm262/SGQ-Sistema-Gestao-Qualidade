/* build:2 */
/* =====================================================================
   ORÇAMENTAÇÃO › calculadoras do Resumo de custos.
   Cada casa de custo (preparação, aquisição, fabrico, soldadura…) abre uma pequena calculadora com a fórmula dessa coluna:
   preenche-se, vê-se o resultado e a conta, e «Confirmar» grava o valor na linha (ov) e os números usados (cc) para se poder reabrir.
   Os números de partida vêm dos Parâmetros e da linha (mesmas fórmulas do servidor, sgq/orcamentacao/calculo.py); o valor confirmado é um valor manual da linha.
   ===================================================================== */

const orcNz = x => +x || 0;
const orcF4 = n => (+n || 0).toLocaleString('pt-PT', { minimumFractionDigits: 2, maximumFractionDigits: 4 });
const orcF0 = n => (+n || 0).toLocaleString('pt-PT', { maximumFractionDigits: 2 });
/** €/h de montagem do escalão do orçamento (automático: pela distância). */
const orcMontRate = o => {
  const m = o.montSel || 'auto',
    km = +o.km || 0;
  return orcS.par.montT[m === 'auto' ? (km <= 50 ? 't1' : km <= 200 ? 't2' : 't3') : m];
};
const ORC_PCT = (t, pk, base, lab) => ({
  t,
  d: 'Percentagem aplicada sobre ' + lab + '.',
  F: [
    { k: 'p', l: 'Percentagem', u: '%', def: X => X.P[pk] },
    { k: 'b', l: 'Base: ' + lab, u: '€/un', def: base }
  ],
  f: v => (v.p / 100) * v.b,
  tx: v => `${orcF0(v.p)}% × ${orcF4(v.b)} €`
});
const ORC_ITEM = (t, pr) => ({
  t,
  d: 'Custo do artigo por unidade da linha.',
  F: [
    { k: 'p', l: 'Preço do artigo', u: '€', def: pr || (() => 0) },
    { k: 'q', l: 'Quantidade do artigo por unidade da linha', def: () => 1 },
    { k: 'x', l: 'Perda / desperdício', u: '%', def: () => 0 }
  ],
  f: v => v.p * v.q * (1 + orcNz(v.x) / 100),
  tx: v => `${orcF4(v.p)} € × ${orcF0(v.q)}${orcNz(v.x) ? ` × (1 + ${orcF0(v.x)}%)` : ''}`
});
const ORC_CALC = () => ({
  prep: {
    t: 'Preparação',
    d: 'Cálculo do custo unitário baseado na fórmula de preparação.',
    F: [
      { k: 'sem', l: 'Semanas de preparação', u: 'sem', def: X => (X.l.tipo === 'rev' ? X.P.sRev : X.P.sEst) },
      { k: 'pes', l: 'Nº de preparadores', def: X => X.P.pess },
      { k: 'h', l: 'Horas semanais', u: 'h', def: () => 40 },
      { k: 'eur', l: 'Custo horário', u: '€/h', def: X => X.P.prepH },
      { k: 'bt', l: 'Repartir por', s: ['kg estrutura', 'm² revestimento'], def: X => (X.l.tipo === 'rev' ? 'm² revestimento' : 'kg estrutura') },
      { k: 'b', l: 'Quantidade total (kg ou m²)', def: X => (X.l.tipo === 'rev' ? X.C.m2 : X.C.kg) }
    ],
    chg: (v, k, X) => {
      if (k === 'bt') v.b = v.bt[0] === 'k' ? X.C.kg : X.C.m2;
    },
    tot: v => v.sem * v.pes * v.h * v.eur,
    f: v => (v.b ? (v.sem * v.pes * v.h * v.eur) / v.b : 0),
    tx: v => `(${v.sem} sem. × ${v.pes} prep. × ${v.h} h × ${orcF4(v.eur)} €) / ${orcF0(v.b)}`
  },
  aq: {
    t: 'Aquisição',
    d: 'Preço do material por unidade da linha.',
    F: [
      { k: 'p', l: 'Preço do material', def: X => X.pm },
      { k: 'u', l: 'Unidade do preço', s: ['€/ton', '€/kg', '€ por unidade da linha'], def: X => (X.l.tipo === 'kg' ? '€/ton' : '€ por unidade da linha') },
      { k: 'w', l: 'Peso por unidade da linha (se €/ton ou €/kg)', u: 'kg', def: () => 1 }
    ],
    f: v => (v.u === '€/ton' ? (v.p / 1000) * v.w : v.u === '€/kg' ? v.p * v.w : +v.p),
    tx: v => (v.u === '€/ton' ? `${orcF0(v.p)} €/ton ÷ 1000 × ${orcF4(v.w)} kg` : v.u === '€/kg' ? `${orcF4(v.p)} €/kg × ${orcF4(v.w)} kg` : `${orcF4(v.p)} € por unidade`)
  },
  fab: {
    t: 'Fabrico',
    d: 'Horas de fabrico × custo horário.',
    F: [
      { k: 'h', l: 'Horas de fabrico', u: 'h', def: X => (X.l.tipo === 'kg' ? X.P.fab[X.l.cat] : 0) },
      { k: 'e', l: 'Custo horário de fabrico', u: '€/h', def: X => X.P.fabH },
      { k: 'b', l: 'As horas são por', s: ['tonelada', 'unidade da linha'], def: () => 'tonelada' }
    ],
    f: v => (v.b === 'tonelada' ? (v.h * v.e) / 1000 : v.h * v.e),
    tx: v => `${orcF4(v.h)} h${v.b === 'tonelada' ? '/ton' : ''} × ${orcF4(v.e)} €/h${v.b === 'tonelada' ? ' ÷ 1000' : ''}`
  },
  sold: ORC_PCT('Soldadura', 'sold', X => X.k.c.aq, 'aquisição'),
  lig: ORC_PCT('Ligações', 'lig', X => X.k.c.aq, 'aquisição'),
  desp: ORC_PCT('Desperdícios', 'desp', X => X.k.c.aq, 'aquisição'),
  trat: {
    t: 'Tratamento',
    d: 'Esquema de tratamento anticorrosivo × kg.',
    F: [
      { k: 'es', l: 'Esquema', s: Object.entries(orcS.est.trn), def: X => X.l.trat || X.o.esq },
      { k: 'p', l: 'Preço do esquema', u: '€/kg', def: X => X.P.trat[X.l.trat || X.o.esq] || 0 },
      { k: 'w', l: 'kg por unidade da linha', u: 'kg', def: () => 1 }
    ],
    chg: (v, k, X) => {
      if (k === 'es') v.p = X.P.trat[v.es] || 0;
    },
    f: v => v.p * v.w,
    tx: v => `${orcF4(v.p)} €/kg × ${orcF4(v.w)} kg`
  },
  transp: {
    t: 'Transporte',
    d: 'Viagens × distância × custo por km ÷ carga do camião.',
    F: [
      { k: 'km', l: 'Distância à obra', u: 'km', def: X => X.o.km },
      { k: 'e', l: 'Custo por km', u: '€/km', def: X => X.P.kmP },
      { k: 'v', l: 'Viagens (2 = ida e volta)', def: () => 2 },
      { k: 'c', l: 'Carga por camião (unidades da linha)', def: X => (X.l.tipo === 'kg' ? X.P.camKg : 0) }
    ],
    tot: v => v.v * v.km * v.e,
    f: v => (v.c ? (v.v * v.km * v.e) / v.c : 0),
    tx: v => `(${v.v} × ${orcF0(v.km)} km × ${orcF4(v.e)} €) / ${orcF0(v.c)}`
  },
  mont: {
    t: 'Montagem',
    d: 'Equipa + equipamentos por semana ÷ produtividade semanal.',
    F: [
      { k: 'hom', l: 'Homens em montagem', def: X => X.P.hom },
      { k: 'h', l: 'Horas semanais', u: 'h', def: () => 40 },
      { k: 'eur', l: 'Custo horário (escalão por distância)', u: '€/h', def: X => orcMontRate(X.o) },
      { k: 'eq', l: 'Equipamentos', u: '€/dia', def: X => X.P.nEmp * X.P.dEmp + X.P.nPlat * X.P.dPlat },
      { k: 'd', l: 'Dias por semana', def: () => 5 },
      { k: 'pr', l: 'Produtividade semanal (unidades da linha)', def: X => (X.l.tipo === 'kg' ? X.P.prodKg[X.l.mont] || 0 : X.l.tipo === 'rev' ? X.P.prod[X.l.prod] || 0 : 0) }
    ],
    tot: v => v.hom * v.h * v.eur + v.eq * v.d,
    f: v => (v.pr ? (v.hom * v.h * v.eur + v.eq * v.d) / v.pr : 0),
    tx: v => `(${v.hom} × ${v.h} h × ${orcF4(v.eur)} € + ${orcF4(v.eq)} € × ${v.d} dias) / ${orcF0(v.pr)}`
  },
  outros: ORC_ITEM('Outros / acessórios'),
  rem: ORC_ITEM('Remates'),
  ladroes: ORC_ITEM('Ladrões', X => (X.l.tipo === 'cal' ? X.P.cal.ladrao : 0)),
  lumieiras: ORC_ITEM('Lumieiras'),
  conectores: ORC_ITEM('Conectores'),
  consumiveis: ORC_ITEM('Consumíveis'),
  chumbadouros: ORC_ITEM('Chumbadouros'),
  remos: ORC_ITEM('Remos'),
  tarugos: ORC_ITEM('Tarugos'),
  mg: ORC_PCT('Margem', 'marg', X => X.k.custo, 'custo'),
  imp: ORC_PCT('Imprevistos', 'imprev', X => X.k.custo, 'custo'),
  ng: ORC_PCT('Negociação', 'neg', X => X.k.custo + X.k.mg + X.k.imp, 'custo + margem + imprevistos')
});

let ORC_CM = null; // calculadora aberta: {id, key, sp, X, v, man, q}
const orcNv = v => Object.fromEntries(Object.entries(v).map(([k, x]) => [k, x === '' || x == null || isNaN(+x) ? x : +x]));
const orcCalcRes = () => (ORC_CM.man !== '' && ORC_CM.man != null ? +ORC_CM.man : Math.round((+ORC_CM.sp.f(orcNv(ORC_CM.v)) || 0) * 10000) / 10000);

orcA.calc = d => {
  if (!orcEdF() || !orcEdCus() || !orcS.par) return;
  const o = orcS.o,
    l = o.lines.find(x => x.id === +d.id),
    sp = ORC_CALC()[d.k];
  if (!l || !sp) return;
  const k = o.calc.linhas[l.id] || { c: {} },
    X = { l, o, P: orcS.par, C: o.calc.C, k, pm: Math.round((k.c.aq || 0) * 100000) / 100 },
    v = {},
    sv = l.cc && l.cc[d.k];
  sp.F.forEach(f => {
    const df = typeof f.def === 'function' ? f.def(X) : f.def;
    v[f.k] = sv && sv[f.k] != null ? sv[f.k] : typeof df === 'number' ? Math.round(df * 10000) / 10000 : (df ?? '');
  });
  ORC_CM = { id: l.id, key: d.k, sp, X, v, man: sv && sv.__man != null ? sv.__man : '', q: k.q || 0 };
  const opt = x => (Array.isArray(x) ? x : [x, x]);
  const campos = sp.F.map(
    f =>
      `<label>${e(f.l)}${f.u ? ' (' + e(f.u) + ')' : ''}${
        f.s
          ? `<select data-orcc="cm" data-k="${f.k}">${f.s.map(opt).map(([a, b]) => `<option value="${e(a)}"${a == v[f.k] ? ' selected' : ''}>${e(b)}</option>`).join('')}</select>`
          : `<input type="number" step="any" data-orcc="cm" data-k="${f.k}" value="${e(v[f.k])}">`
      }</label>`
  ).join('');
  const man = `<label>Ou escreva o valor diretamente (€/un)<input type="number" step="any" data-orcc="cm" data-k="__man" value="${e(ORC_CM.man)}" placeholder="opcional"></label>`;
  mnDlg(modelo('orcamentacao/calculadora', { titulo: sp.t, desc: sp.d, linha: l.desc || '(sem descrição)', campos: campos + man }), 'orc');
  orcCalcAtualizar();
};
function orcCalcAtualizar() {
  if (!ORC_CM) return;
  const { sp, v } = ORC_CM,
    r = orcCalcRes();
  $('#orc-cr').textContent = orcF4(r) + ' €/un';
  $('#orc-cx').textContent = ORC_CM.man !== '' ? 'Valor escrito diretamente' : sp.tx(orcNv(v));
  $('#orc-ct').textContent = (sp.tot && ORC_CM.man === '' ? 'Total da fórmula: ' + mnEur(sp.tot(orcNv(v))) + '  ·  ' : '') + 'Nesta linha (× ' + orcF0(ORC_CM.q) + '): ' + mnEur(r * ORC_CM.q);
}
/** Mudou um campo da calculadora (ao escrever e ao sair do campo): atualiza o estado, os campos ligados e o resultado. */
orcC.cm = t => {
  if (!ORC_CM) return;
  const k = t.dataset.k;
  if (k === '__man') ORC_CM.man = t.value;
  else {
    ORC_CM.v[k] = t.value;
    if (ORC_CM.sp.chg) {
      ORC_CM.sp.chg(ORC_CM.v, k, ORC_CM.X);
      ORC_CM.sp.F.forEach(f => {
        const el = document.querySelector(`#orc-calc [data-orcc="cm"][data-k="${f.k}"]`);
        if (el && el !== t) el.value = ORC_CM.v[f.k];
      });
    }
  }
  orcCalcAtualizar();
};
document.addEventListener('input', ev => {
  if (ev.target.dataset && ev.target.dataset.orcc === 'cm') orcC.cm(ev.target);
});
orcA.calcOk = () => {
  if (!ORC_CM) return;
  const { id, key, v, man } = ORC_CM,
    r = orcCalcRes();
  mnFechar();
  ORC_CM = null;
  return orcMudar(o => {
    const l = o.lines.find(x => x.id === id);
    if (!l) return;
    l.ov = l.ov || {};
    l.ov[key] = r;
    l.cc = l.cc || {};
    l.cc[key] = { ...orcNv(v), __man: man };
  }, false);
};
orcA.calcRepor = () => {
  if (!ORC_CM) return;
  const { id, key } = ORC_CM;
  mnFechar();
  ORC_CM = null;
  return orcMudar(o => {
    const l = o.lines.find(x => x.id === id);
    if (!l) return;
    if (l.ov) delete l.ov[key];
    if (l.cc) delete l.cc[key];
    if (l.ov && !Object.keys(l.ov).length) delete l.ov;
    if (l.cc && !Object.keys(l.cc).length) delete l.cc;
  }, false);
};
