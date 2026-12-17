/* build:2 */
/* =====================================================================
   PLANEAMENTO › POR ÁREA / POR RESPONSÁVEL — quadro de contagens das tarefas.
   Clicar num número abre a vista «Geral» já filtrada por esse setor (ou responsável) e estado.
   ===================================================================== */

let ppAgr = 'area'; // 'area' ou 'resp'

/** Estados contados no quadro (o filtro «Geral» usa os mesmos nomes; «__atr» = em atraso). */
const PP_COLS = [
  ['Por iniciar', 'Por iniciar'],
  ['Em curso', 'Em curso'],
  ['Concluída', 'Concluídas'],
  ['__atr', 'Em atraso']
];

/** Linhas do quadro: por grupo (setor ou responsável), contagens por estado e total. */
function linhasPainel() {
  const chave = t => (ppAgr === 'area' ? t.area : t.resp) || '';
  const mapa = new Map();
  if (ppAgr === 'area') AREAS.filter(a => a.ativo).forEach(a => mapa.set(a.nome, []));
  S.tasks.forEach(t => {
    const k = chave(t);
    if (!mapa.has(k)) mapa.set(k, []);
    mapa.get(k).push(t);
  });
  const coll = new Intl.Collator('pt', { sensitivity: 'base' });
  return [...mapa.entries()]
    .sort((a, b) => (a[0] === '' ? 1 : b[0] === '' ? -1 : coll.compare(a[0], b[0])))
    .map(([k, L]) => ({
      k,
      nome: k || (ppAgr === 'area' ? '(sem setor)' : '(sem responsável)'),
      n: {
        'Por iniciar': L.filter(t => t.est === 'Por iniciar').length,
        'Em curso': L.filter(t => t.est === 'Em curso').length,
        Concluída: L.filter(t => t.est === 'Concluída').length,
        __atr: L.filter(emAtraso).length
      },
      total: L.length
    }));
}

/** Desenha o quadro Por setor / Por responsável. */
function vPainelPlan() {
  const L = linhasPainel(),
    tot = { total: S.tasks.length, n: {} };
  PP_COLS.forEach(([k]) => (tot.n[k] = L.reduce((s, x) => s + x.n[k], 0)));
  const cel = (g, k, v) =>
    v
      ? `<td class="n"><button type="button" class="lnk${k === '__atr' ? ' bad' : ''}" data-pp="${e(g)}" data-pe="${k}" title="Ver estas tarefas na vista Geral">${v}</button></td>`
      : `<td class="n note">0</td>`;
  const linha = x => {
    const pct = x.total ? Math.round((100 * x.n.Concluída) / x.total) : 0;
    return `<tr><td>${e(x.nome)}</td>${PP_COLS.map(([k]) => cel(x.k, k, x.n[k])).join('')}${cel(x.k, '', x.total)}<td><span class="pbar"><i style="width:${pct}%"></i></span> ${pct}%</td></tr>`;
  };
  // o corpo da página está em documental/html/plan-painel.html
  return modelo('documental/plan-painel', {
    optSetorSel: ppAgr === 'area' ? ' selected' : '',
    optRespSel: ppAgr === 'resp' ? ' selected' : '',
    grupo: ppAgr === 'area' ? 'Setor' : 'Responsável',
    colunas: PP_COLS.map(([, l]) => `<th class="n">${l}</th>`).join(''),
    linhas: L.map(linha).join('') || '<tr><td colspan="7" class="note">Ainda não há tarefas.</td></tr>',
    totais: PP_COLS.map(([k]) => `<td class="n"><b>${tot.n[k]}</b></td>`).join(''),
    total: tot.total
  });
}

/** Linhas do quadro para exportar para Excel. */
function linhasPainelExcel() {
  return [[ppAgr === 'area' ? 'Setor' : 'Responsável'].concat(PP_COLS.map(([, l]) => l), ['Total', 'Concluídas (%)'])].concat(
    linhasPainel().map(x => [x.nome].concat(PP_COLS.map(([k]) => x.n[k]), [x.total, x.total ? Math.round((100 * x.n.Concluída) / x.total) : 0]))
  );
}

/** Liga os controlos do quadro. Chamada por ligarPlaneamento(). */
function ligarPainelPlan() {
  const q = s => $(s);
  if (q('#pp-agr'))
    q('#pp-agr').onchange = x => {
      ppAgr = x.target.value;
      render();
    };
  if (q('#pp-exp'))
    q('#pp-exp').onclick = () =>
      baixarXlsx('tarefas-por-' + (ppAgr === 'area' ? 'area' : 'responsavel') + '-' + hojeNome() + '.xlsx', [
        { nome: 'Quadro', linhas: linhasPainelExcel(), larguras: [30, 14, 12, 12, 12, 10, 14] }
      ]);
  document.querySelectorAll('button[data-pp]').forEach(b => {
    b.onclick = () => {
      const g = b.dataset.pp,
        est = b.dataset.pe;
      planFiltrar({ est: est || '', f: { [ppAgr]: g === '' ? '__v' : g } });
      render();
    };
  });
}
