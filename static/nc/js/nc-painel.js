/* build:5 */
/* =====================================================================
   NC — Painel (números, anos, tipos, departamentos, o que pede atenção) e aba Custos.
   Todos os números são calculados aqui a partir dos registos que o servidor devolve (cada registo traz o seu estado em «c»).
   ===================================================================== */

ncS.pnAno = ''; // ano escolhido no Painel e nos Custos ('' = todos)
const ncAnos = () => [...new Set(ncS.d.registos.map(ncAno).filter(Boolean))].sort().reverse();
/** Registos considerados nos números: os que não estão arquivados e, se houver, do ano escolhido. */
const ncBase = () => ncS.d.registos.filter(n => !n.arquivada && (!ncS.pnAno || ncAno(n) === ncS.pnAno));
const ncPct = (a, b) => (b ? Math.round((a * 100) / b) + '%' : '—');
const ncSoma = (l, f) => l.reduce((s, x) => s + (f(x) || 0), 0);
const ncSeletorAno = () => `<label class="note">Ano <select data-ncc="pnAno" aria-label="Ano">${ncOpts(ncAnos(), ncS.pnAno, 'Todos')}</select></label>`;
ncC.pnAno = t => {
  ncS.pnAno = t.value;
  render();
};

/** Leva à lista de Registos com um filtro já aplicado. */
function ncIrRegistos(f) {
  ncFiltrarReg(f);
  tab = 'nc_reg';
  render();
}
ncA.filtro = d => {
  if (d.alvo === 'acoes') {
    ncFiltrarAc(d.est || '');
    tab = 'nc_ac';
    return render();
  }
  ncIrRegistos({ est: d.est || '', dep: d.dep || '', ano: d.ano || ncS.pnAno });
};

function ncPainel() {
  const R = ncBase().filter(n => !n.legado),
    H = ncBase().filter(n => n.legado),
    abertos = R.filter(n => !n.dataFecho),
    atras = abertos.filter(n => n.c.e === 'Atrasada'),
    acAtr = abertos.reduce((s, n) => s + n.acoes.filter(a => a.e === 'Atrasada').length, 0),
    eficAtr = abertos.filter(n => n.c.vOver).length,
    fechados = R.filter(n => n.dataFecho),
    prontos = abertos.filter(n => n.c.pronto),
    kpi = (n, t, cls, est, alvo, dica) => `<button class="nc-k nc-k-${cls}" data-nc="filtro" data-est="${e(est)}" data-alvo="${alvo || ''}" title="${e(dica || 'Ver estes registos')}"><b>${n}</b><span>${t}</span></button>`;
  const porAno = {};
  R.forEach(n => {
    const a = ncAno(n) || '—',
      o = (porAno[a] = porAno[a] || { n: 0, ab: 0, at: 0, fe: 0, fp: 0, custo: 0, dias: [] });
    o.n++;
    o.custo += n.c.custo || 0;
    if (n.dataFecho) {
      o.fe++;
      if (n.c.e === 'Fechada fora do prazo') o.fp++;
      if (n.c.dias != null) o.dias.push(n.c.dias);
    } else {
      o.ab++;
      if (n.c.e === 'Atrasada') o.at++;
    }
  });
  const anos = Object.keys(porAno).sort().reverse();
  const porTipo = {};
  R.forEach(n => {
    const o = (porTipo[n.tipo] = porTipo[n.tipo] || { n: 0, ab: 0, at: 0, fe: 0 });
    o.n++;
    n.dataFecho ? o.fe++ : (o.ab++, n.c.e === 'Atrasada' && o.at++);
  });
  const porDep = {};
  const TODOS = ncBase(); // o departamento vem da identificação: contam também os registos «Histórico», para o número bater com a lista ao clicar
  TODOS.forEach(n => (n.departamento || []).forEach(d => (porDep[d] = (porDep[d] || 0) + 1)));
  const deps = Object.entries(porDep).sort((a, b) => b[1] - a[1]),
    maxDep = deps.length ? deps[0][1] : 1;
  const atencao = abertos
    .filter(n => n.c.e === 'Atrasada' || n.c.pronto)
    .sort((a, b) => (b.c.atraso || 0) - (a.c.atraso || 0))
    .slice(0, 12);
  const linha = n => `<tr class="c" data-nc="abrir" data-ref="${e(n.ref)}"><td class="nc-cod">${e(n.ref)}</td><td>${e(n.tipo)}</td><td>${e((n.descricao || '').slice(0, 90))}${(n.descricao || '').length > 90 ? '…' : ''}</td><td>${ncBadge(n.c.e)}${n.c.pronto ? ' <span class="nc-b nc-b-ok" title="Todas as ações concluídas e eficácia decidida">Pronta a fechar</span>' : ''}${n.c.atraso ? `<div class="note bad">${n.c.atraso} dia${n.c.atraso > 1 ? 's' : ''} de atraso</div>` : ''}</td></tr>`;
  const media = a => (a.length ? Math.round(a.reduce((s, x) => s + x, 0) / a.length) + ' dias' : '—');
  // o esqueleto da página está em nc/html/painel.html; aqui só se calculam os pedaços que variam
  const alerta = atras.length || acAtr
    ? `<div class="nc-alerta"><div><b>${atras.length} registo${atras.length === 1 ? '' : 's'} em atraso e ${acAtr} ação${acAtr === 1 ? '' : 'ões'} com prazo vencido</b><br><span>Conclua as ações ou ajuste os prazos na ficha do registo.</span></div><button class="p" data-nc="filtro" data-est="Atrasada">Ver registos em atraso</button></div>`
    : '';
  const kpis = kpi(R.length, 'Registos', 'acc', '', '', 'Ver todos') + kpi(abertos.length, 'Em aberto', 'warn', 'Aberta') + kpi(atras.length, 'Em atraso', 'bad', 'Atrasada') + kpi(acAtr, 'Ações em atraso', 'bad', '', 'acoes', 'Ver as ações com prazo vencido') + kpi(eficAtr, 'Eficácia por verificar (prazo vencido)', 'bad2', 'Atrasada') + kpi(prontos.length, 'Prontos a fechar', 'ok', 'Aberta') + kpi(fechados.length, 'Fechados', 'ok', 'Fechada') + (H.length ? kpi(H.length, 'Histórico (só identificação)', 'mut', 'Histórico') : '');
  const linhaAno = a => {
    const o = porAno[a];
    return `<tr${a === '—' ? '' : ` class="c" data-nc="filtro" data-ano="${a}" data-est="ficha" title="Ver os registos de ${a}"`}><td><b>${a}</b></td><td>${o.n}</td><td>${o.ab}</td><td class="${o.at ? 'bad' : ''}">${o.at}</td><td>${o.fe} <span class="note">(${ncPct(o.fe, o.n)})</span></td><td>${o.fp}</td><td>${media(o.dias)}</td><td>${ncEuro(o.custo)}</td></tr>`;
  };
  return modelo('nc/painel', {
    cabecalho: ncCab('Painel', 'Situação das não conformidades, reclamações e ações de melhoria, a ' + fmt(today) + '.', ncSeletorAno() + `<button class="s" data-nc="exportarPainel">⬇ Exportar painel (Excel)</button>`),
    alerta,
    kpis,
    atencao: atencao.length ? modelo('nc/painel-atencao', { linhas: atencao.map(linha).join('') }) : '<div class="nc-ok">✔ Nada a pedir atenção.</div>',
    departamentos: deps.length
      ? `<div class="nc-barras">${deps.map(([d, v]) => `<button type="button" class="nc-bl" data-nc="filtro" data-dep="${e(d)}" title="Ver os registos do departamento ${e(d)}"><span>${e(d)}</span><i style="--w:${Math.round((v * 100) / maxDep)}%"></i><b>${v} · ${ncPct(v, TODOS.length)}</b></button>`).join('')}</div>`
      : '<div class="nc-vazio">Sem departamentos indicados.</div>',
    linhasAno: anos.map(linhaAno).join('') || '<tr><td colspan="8" class="nc-vazio">Sem registos.</td></tr>',
    linhasTipo: Object.entries(porTipo).sort((a, b) => b[1].n - a[1].n).map(([t, o]) => `<tr><td><b>${e(t)}</b></td><td>${o.n}</td><td>${o.ab}</td><td class="${o.at ? 'bad' : ''}">${o.at}</td><td>${o.fe}</td></tr>`).join('') || '<tr><td colspan="5" class="nc-vazio">Sem registos.</td></tr>'
  });
}
ncA.exportarPainel = () => {
  const R = ncBase().filter(n => !n.legado),
    por = (f, tit, cab) => {
      const m = {};
      R.forEach(n => f(n).forEach(k => (m[k] = m[k] || []).push(n)));
      return { nome: tit, linhas: [cab, ...Object.entries(m).sort().map(([k, l]) => [k, l.length, l.filter(n => !n.dataFecho).length, l.filter(n => n.c.e === 'Atrasada').length, l.filter(n => n.dataFecho).length, Math.round(ncSoma(l, n => n.c.custo) * 100) / 100])], larguras: [28, 10, 10, 10, 10, 14] };
    },
    cab = k => [k, 'Registos', 'Em aberto', 'Em atraso', 'Fechados', 'Custo (€)'];
  baixarXlsx('NC_painel_' + today + '.xlsx', [por(n => [ncAno(n) || '—'], 'Por ano', cab('Ano')), por(n => [n.tipo], 'Por tipo', cab('Tipo')), por(n => (n.departamento.length ? n.departamento : ['(sem departamento)']), 'Por departamento', cab('Departamento'))]);
};

// ---------------------------------------------------------------- CUSTOS
function ncCustosV() {
  const R = ncBase().filter(n => !n.legado),
    cor = n => n.corrCusto || 0,
    aco = n => ncSoma(n.acoes, a => a.custo),
    out = n => n.custoOutros || 0,
    tot = l => ({ n: l.length, c: ncSoma(l, cor), a: ncSoma(l, aco), o: ncSoma(l, out), t: ncSoma(l, n => n.c.custo) });
  const por = f => {
    const m = {};
    R.forEach(n => (m[f(n)] = m[f(n)] || []).push(n));
    return Object.entries(m).sort((a, b) => b[1].reduce((s, n) => s + n.c.custo, 0) - a[1].reduce((s, n) => s + n.c.custo, 0));
  };
  const lin = ([k, l]) => { const t = tot(l); return `<tr><td><b>${e(k)}</b></td><td>${t.n}</td><td>${ncEuro(t.c)}</td><td>${ncEuro(t.a)}</td><td>${ncEuro(t.o)}</td><td><b>${ncEuro(t.t)}</b></td></tr>`; };
  const T = tot(R),
    top = R.filter(n => n.c.custo).sort((a, b) => b.c.custo - a.c.custo).slice(0, 15);
  // o esqueleto da página está em nc/html/custos.html
  return modelo('nc/custos', {
    cabecalho: ncCab('Custos', 'Custo da correção, das ações e outros custos de fecho. Soma por tipo e por ano.', ncSeletorAno() + `<button class="s" data-nc="exportarCustos">⬇ Exportar (Excel)</button>`),
    total: ncEuro(T.t),
    correcoes: ncEuro(T.c),
    acoes: ncEuro(T.a),
    outros: ncEuro(T.o),
    linhasTipo: por(n => n.tipo).map(lin).join('') || '<tr><td colspan="6" class="nc-vazio">Sem registos.</td></tr>',
    linhasAno: por(n => ncAno(n) || '—').sort((a, b) => b[0].localeCompare(a[0])).map(lin).join('') || '<tr><td colspan="6" class="nc-vazio">Sem registos.</td></tr>',
    linhasTop: top.map(n => `<tr class="c" data-nc="abrir" data-ref="${e(n.ref)}"><td class="nc-cod">${e(n.ref)}</td><td>${e(n.tipo)}</td><td>${e((n.descricao || '').slice(0, 100))}</td><td><b>${ncEuro(n.c.custo)}</b></td></tr>`).join('') || '<tr><td colspan="4" class="nc-vazio">Nenhum custo registado.</td></tr>'
  });
}
ncA.exportarCustos = () => {
  const R = ncBase().filter(n => !n.legado);
  baixarXlsx('NC_custos_' + today + '.xlsx', [
    {
      nome: 'Custos por registo',
      linhas: [['Ref.', 'Tipo', 'Data de abertura', 'Estado', 'Correção (€)', 'Ações (€)', 'Outros (€)', 'Total (€)'], ...R.filter(n => n.c.custo).map(n => [n.ref, n.tipo, n.dataAbertura, n.c.e, n.corrCusto || 0, ncSoma(n.acoes, a => a.custo), n.custoOutros || 0, n.c.custo])],
      larguras: [10, 26, 14, 20, 14, 12, 12, 12]
    }
  ]);
};
