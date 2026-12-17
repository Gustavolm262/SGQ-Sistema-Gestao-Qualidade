/* build:3 */
/* =====================================================================
   ECRÃ «MATRIZ DE CONFORMIDADE» — que documento responde a cada requisito.
   Duas listas no desenho padrão (LP): «Por requisito» (mxr) e «Por documento» (mxd). Clicar numa linha (ou Enter) abre o detalhe por baixo dela.
   ===================================================================== */

const mxOpts = (lista, atual, vazio) => `<option value="">${vazio}</option>` + lista.map(([v, l]) => `<option value="${e(v)}"${v === atual ? ' selected' : ''}>${e(l)}</option>`).join('');
const mxVista = vista => `<select id="fv" aria-label="Vista"><option value="req"${vista === 'req' ? ' selected' : ''}>Por requisito</option><option value="doc"${vista === 'doc' ? ' selected' : ''}>Por documento</option></select>`;
const mxNormas = () => `<select id="fn" aria-label="Norma">${mxOpts(NK().map(n => [n, N[n]]), fN, 'Todas as normas')}</select>`;
const mxRelatorio = '<button class="s" id="rel-xls" title="Relatório para auditoria em Excel">Relatório Excel</button><button class="s" id="rel-pdf" title="Abre a janela de impressão: escolha Guardar como PDF">Relatório PDF</button>';
const mxEstado = r => (cov(r.id).length ? 'com' : pla(r.id).length ? 'criar' : 'lacuna');
const mxResumo = r => {
  const c = cov(r.id),
    p = pla(r.id);
  return c.length || p.length ? `${c.length ? c.length + ' documento' + (c.length === 1 ? '' : 's') : ''}${c.length && p.length ? ' · ' : ''}${p.length ? `<span class="warn">${p.length} a criar</span>` : ''}` : '<span class="bad">Lacuna</span>';
};

LP.criar({
  id: 'mxr',
  pg: 'mxr',
  nome: 'Matriz_requisitos',
  un: 'requisitos',
  un1: 'requisito',
  busca: 'Pesquisar por palavra, número…',
  base: () => REQ.filter(r => !fN || r.n === fN),
  chave: r => r.id,
  pesq: r => [N[r.n], r.c, r.t, CH[r.id] || ''].join(' '),
  acoes: () => `${mxVista('req')}${mxNormas()}${mxRelatorio}`,
  pilulas: [['', 'Todos', () => true], ['com', 'Com documento', r => mxEstado(r) === 'com'], ['criar', 'Só a criar', r => mxEstado(r) === 'criar'], ['lacuna', 'Lacuna', r => mxEstado(r) === 'lacuna']],
  filtros: [{ k: 'c', todos: 'Todos os pontos', opcoes: b => [...new Set(b.map(r => r.c))].sort((a, z) => a.localeCompare(z, 'pt', { numeric: true })).map(x => [x, x]), teste: (r, v) => r.c === v }],
  extras: [
    { k: 'lac', rot: 'só lacunas', teste: r => !cov(r.id).length },
    { k: 'com', rot: 'só com documento', teste: r => cov(r.id).length > 0 }
  ],
  classe: r => 'mxr' + (LP.est.mxr.ab === String(r.id) ? ' aberto' : ''),
  detClasse: 'mxd',
  vazio: () => 'Nenhum requisito corresponde aos filtros.',
  detalhe: r => {
    const c = cov(r.id),
      p = pla(r.id);
    return `<div class="mxdet"><b>Documentos que respondem:</b> ${c.map(d => linksAnexos(d)).join(' ')}${p.map(d => `<span class="warn" title="${e(d.tit)}">${linksAnexos(d)} (a criar)</span>`).join(' ')}${c.length || p.length ? '' : '<span class="bad">Lacuna</span>'}${CH[r.id] ? `<div class="note"><b>Novidade ou nota:</b> ${e(CH[r.id])}</div>` : ''}</div>`;
  },
  // os anexos dos documentos que respondem só se leem ao abrir o detalhe (ver carregarFichDoc em documentos.js)
  aoAbrir: r => Promise.all([...cov(r.id), ...pla(r.id)].map(d => carregarFichDoc(d))),
  colunas: {
    n: { rot: 'Norma', v: r => N[r.n], cel: r => tagNorma(r.n, N[r.n]) },
    c: { rot: 'Ponto', v: r => r.c, cel: r => e(r.c) },
    t: { rot: 'Requisito', v: r => r.t, cel: r => `<span class="eqsq">▸</span> ${e(r.t)}` },
    docs: { rot: 'Documentos', v: r => cov(r.id).length * 1000 + pla(r.id).length + 1e6, cel: mxResumo },
    nota: { rot: 'Novidade ou nota', v: r => CH[r.id] || '', cel: r => e(CH[r.id] || '') || '—' }
  },
  defeito: ['n', 'c', 't', 'docs'],
  fixa: 't'
});

const mxPontos = d => d.reqs.filter(r => !fN || r.startsWith(fN + '-')).length;
LP.criar({
  id: 'mxd',
  pg: 'mxd',
  nome: 'Matriz_documentos',
  un: 'documentos',
  un1: 'documento',
  busca: 'Pesquisar por palavra, número…',
  base: () => S.docs.filter(d => d.est !== 'Obsoleto' && d.reqs.some(r => !fN || r.startsWith(fN + '-'))),
  chave: d => d.id,
  pesq: d => [d.cod, d.tit, d.tipo, d.resp, d.reqs.map(r => r.replace('-', ' ')).join(' ')].join(' '),
  acoes: () => `${mxVista('doc')}${mxNormas()}${mxRelatorio}`,
  pilulas: [['', 'Todos', () => true]],
  filtros: [
    { k: 'tit', todos: 'Todos os tipos', opcoes: b => [...new Set(b.map(d => d.tipo).filter(Boolean))].sort((a, z) => a.localeCompare(z, 'pt')).map(x => [x, x]), teste: (d, v) => d.tipo === v },
    { k: 'p', todos: 'Todas as normas dos pontos', opcoes: () => NK().map(n => [n, N[n]]), teste: (d, v) => d.reqs.some(r => r.startsWith(v + '-')) }
  ],
  classe: d => 'mxr' + (LP.est.mxd.ab === String(d.id) ? ' aberto' : ''),
  detClasse: 'mxd',
  vazio: () => 'Nenhum documento corresponde aos filtros.',
  detalhe: d => {
    const nn = NK().filter(n => (!fN || n === fN) && d.reqs.some(r => r.startsWith(n + '-')));
    return `<div class="mxdet">${d.nFich ? `<div class="matrix-files">${linksAnexos(d)}</div>` : ''}${nn.map(n => `<div><b>${N[n]}:</b> ${d.reqs.filter(r => r.startsWith(n + '-')).map(r => e(r.slice(n.length + 1))).join(', ')}</div>`).join('')}</div>`;
  },
  // os anexos só se leem ao abrir o detalhe (ver carregarFichDoc em documentos.js)
  aoAbrir: d => carregarFichDoc(d),
  colunas: {
    cod: { rot: 'Código', v: d => d.cod, cel: d => e(d.cod) },
    tit: { rot: 'Título', v: d => d.tit, cel: d => `<span class="eqsq">▸</span> ${e(d.tit)}` },
    p: {
      rot: 'Pontos a que responde',
      v: d => mxPontos(d) + 1e6,
      cel: d => {
        const nn = NK().filter(n => (!fN || n === fN) && d.reqs.some(r => r.startsWith(n + '-'))),
          npt = nn.reduce((t, n) => t + d.reqs.filter(r => r.startsWith(n + '-')).length, 0);
        return `${npt} ponto${npt === 1 ? '' : 's'} · ${nn.map(n => e(N[n])).join(', ')}`;
      }
    },
    tipo: { rot: 'Tipo', v: d => d.tipo || '', cel: d => e(d.tipo) },
    resp: { rot: 'Responsável', v: d => d.resp || '', cel: d => e(d.resp) || '—' }
  },
  defeito: ['cod', 'tit', 'p'],
  fixa: 'tit'
});

/** Mostra a Matriz com o filtro «só lacunas» ou «só com documento» (usado pelos Indicadores). */
function mxFiltrar({ lac = false, com = false } = {}) {
  fN = '';
  fV = 'req';
  Object.assign(LP.est.mxr, { p: '', q: '', f: {}, x: { lac, com }, ab: '' });
}

/** Desenha a Matriz de conformidade (por requisito ou por documento). */
function vReq() {
  return modelo('documental/matriz', { lista: LP.corpo(fV === 'doc' ? 'mxd' : 'mxr') });
}

/** Matriz de conformidade: relatório, norma e vista. Chamada por bind() depois de cada render(). */
function ligarMatriz() {
  const q = s => $(s);
  if (q('#rel-xls')) q('#rel-xls').onclick = exportarRelatorioExcel;
  if (q('#rel-pdf')) q('#rel-pdf').onclick = imprimirRelatorio;
  if (q('#fn'))
    q('#fn').onchange = x => {
      fN = x.target.value;
      LP.est.mxr.ab = LP.est.mxd.ab = '';
      render();
    };
  if (q('#fv'))
    q('#fv').onchange = x => {
      fV = x.target.value;
      render();
    };
}
