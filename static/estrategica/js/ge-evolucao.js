/* build:2 */
/* =====================================================================
   GESTÃO ESTRATÉGICA › Evolução e análise — escolhe-se um indicador: gráfico de todos os anos, quadro por ano com tendência e lacunas de dados.
   ===================================================================== */

LP.criar({
  id: 'ge_ev', pg: 'geev', nome: 'Gestao_Estrategica_evolucao', un: 'indicadores', un1: 'indicador', fixa: 'nome', busca: 'Pesquisar (nº ou indicador…)',
  chave: x => x.id,
  base: () => (geS.d ? geS.d.indicadores.filter(i => i.ativo) : []),
  pesq: x => [x.num, x.nome, x.processo].join(' '),
  linha: x => `data-ge="evEsc" data-id="${x.id}"`,
  ordem: L => L.sort((a, b) => a.ordem - b.ordem),
  pilulas: [
    ['t', 'Todos', () => true],
    ['m', 'A melhorar', x => x.tend === 'melhora'],
    ['p', 'A piorar', x => x.tend === 'piora'],
    ['l', 'Com lacunas', x => !!x.nota]
  ],
  filtros: [{ k: 'pr', todos: 'Todos os processos', opcoes: () => geProcOpc(), teste: (x, v) => String(x.processoId) === v }],
  colunas: (() => {
    const c = {
      num: { rot: 'Nº', v: x => x.num, cel: x => `<b>${e(x.num)}</b>` },
      nome: { rot: 'Indicador', v: x => x.nome, cel: x => `<b>${e(x.nome)}</b>` },
      meta: { rot: 'Meta', v: x => x.meta, cel: x => e(geMeta(x)) },
      tend: { rot: 'Tendência', v: x => x.tend, cel: x => (x.tend === 'melhora' ? '<span class="ge-ok">▲ melhora</span>' : x.tend === 'piora' ? '<span class="ge-ko">▼ piora</span>' : x.tend === 'igual' ? '→ igual' : '—') },
      nota: { rot: 'Lacunas de dados', v: x => x.nota, cel: x => (x.nota ? `<small>${e(x.nota)}</small>` : '') },
      acoes: { rot: 'Ações', acao: true, cel: x => `<button class="s" data-ge="evEsc" data-id="${x.id}">Gráfico</button>` }
    };
    // um resultado anual por cada ano do programa (todos os anos existem em geS.d.anos; mostram-se por omissão os do quadro de 5 anos)
    for (let k = 0; k < 6; k++) c['a' + k] = { rot: 'Ano', v: x => (geAnoK(k) ? x.serie[geAnoK(k)].a : null), cel: x => (geAnoK(k) ? geN(x.serie[geAnoK(k)].a) : '') };
    return c;
  })(),
  defeito: ['num', 'nome', 'meta', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'tend', 'acoes']
});
const geAnoK = k => (geS.d && geS.d.anos[k] != null ? String(geS.d.anos[k]) : '');

function geEvolucao() {
  const D = geS.d,
    ativos = D.indicadores.filter(i => i.ativo);
  if (!geS.ev || !ativos.find(i => i.id === geS.ev)) geS.ev = ativos.length ? ativos[0].id : 0;
  // rótulos das colunas por ano (o cabeçalho é desenhado pela LP a partir de «rot»)
  for (let k = 0; k < 6; k++) LP.def.ge_ev.colunas['a' + k].rot = geAnoK(k) || '—';
  const i = ativos.find(x => x.id === geS.ev);
  let corpo = '';
  if (i && geS.evVista !== 'quadro') {
    const series = D.anos.map(a => ({ nome: String(a), pts: i.serie[String(a)].v })),
      cores = ['#9ca3af', '#a78bfa', '#0d9488', '#f59e0b', '#2563eb', '#dc2626'];
    series.forEach((s, k) => (s.cor = cores[k % cores.length]));
    corpo = `<div class="ge-cartao ge-larga"><h3>${e(i.num)} · ${e(i.nome)}</h3>
      <p class="note">${e(i.processo)} · meta ${e(geMeta(i))}${i.nota ? `<br>Lacunas: ${e(i.nota)}` : ''}</p>
      <label>Indicador <select data-gec="evInd">${ativos.map(x => `<option value="${x.id}"${x.id === i.id ? ' selected' : ''}>${e(x.num + ' · ' + x.nome)}</option>`).join('')}</select></label>
      ${geGrafico(series, i.sentido ? i.meta : null, GE_MESES, '')}
      <div class="ge-w"><table class="ge-tab"><thead><tr><th>Ano</th><th>Resultado</th><th>Estado</th></tr></thead><tbody>${D.anos.map(a => `<tr><td><b>${a}</b></td><td>${i.serie[String(a)].a == null ? '–' : geN(i.serie[String(a)].a) + ' ' + e(i.unidade)}</td><td>${geChip(i.serie[String(a)].e)}</td></tr>`).join('')}</tbody></table></div></div>`;
  }
  return modelo('estrategica/pagina', {
    cabecalho: geCab('Evolução e análise', 'Resultados de todos os anos, tendência (compara os dois últimos anos com dados) e lacunas de dados.', geVista('evVista', geS.evVista || 'grafico', [['grafico', 'Gráfico'], ['quadro', 'Quadro por ano']])),
    corpo: geS.evVista === 'quadro' || !i ? LP.corpo('ge_ev') : corpo
  });
}
geC.evInd = t => {
  geS.ev = +t.value;
  render();
};
geA.evEsc = d => {
  geS.ev = +d.id;
  geS.evVista = 'grafico';
  render();
  window.scrollTo?.({ top: 0 });
};
