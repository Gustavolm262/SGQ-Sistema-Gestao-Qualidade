/* build:18 */
/* =====================================================================
   SOLDADURA › LISTAS PADRÃO (Certificados › Prazos e Lista completa)
   Só configura as três listas da Soldadura; o desenho (abas de filtro, pesquisa, ⚙ Colunas, Exportar, seleção, ordenação, paginação)
   vem do componente comum LP (static/nucleo/js/lista-padrao.js). Uma lista nova com colunas é só mais uma configuração.
   ===================================================================== */

const solSk = x => (x.se === 3 ? 9e9 : Math.min(x.de ?? 9e9, x.di ?? 9e9)); // urgência: dias até ao próximo prazo
/** Um anexo é imagem pelo tipo ou pela extensão (igual a e_imagem em sgq/soldadura/dados.py). */
const solEImagem = f => (/^image\//i.test(f.mime || '') ? !/svg/i.test(f.mime) : /\.(png|jpe?g|gif|webp|bmp)$/i.test(f.nome || ''));
/** Coluna «Imagem»: até duas miniaturas (a imagem da qualificação) e «+N» se houver mais; sem imagem fica o traço. */
function solCelulaImagem(x) {
  const L = x.imgs || [];
  if (!L.length) return '<span class="note">—</span>';
  return `<span class="sol-imgs">${L.slice(0, 2).map(f => `<img class="sol-cth" loading="lazy" src="/api/sol/imagens/${f.id}?mini=1" alt="${e(f.nome)}" title="${e(f.nome)}">`).join('')}${L.length > 2 ? `<small>+${L.length - 2}</small>` : ''}</span>`;
}
/** Catálogo de colunas das duas listas: rot = título, v = valor para ordenar, cel = conteúdo da célula. */
const SOL_COLS = {
  nome: { rot: 'Soldador', v: x => x.nome, cel: x => `${e(x.nome)}<small>Nº ${e(x.num)}</small>` },
  // «Imagem» fica sempre em 2.º lugar por padrão: a ordem padrão das colunas é a ordem deste catálogo (cada pessoa pode mudá-la em ⚙ Colunas)
  img: { rot: 'Imagem', v: x => x.nimg || 0, cel: x => solCelulaImagem(x) },
  cod: { rot: 'Certificado', v: x => x.codigo, cel: x => `${e(x.codigo)}${x.manterValido ? ' <span class="sol-c sol-s2" title="Marcado para ficar sempre válido, mesmo que outro certificado cubra tudo o que ele qualifica">Mantido válido</span>' : ''}<small>${e(solDesc(x))}${x.arq ? ' · arquivo' : ''}</small>` },
  // Colunas dos campos preenchidos no certificado (ficam disponíveis em ⚙ Colunas; a «Lista completa» já mostra as principais)
  proc: { rot: 'Processo', v: x => x.processo, cel: x => (x.processo ? e(x.processo) : '<span class="note">—</span>') },
  junta: { rot: 'Junta', v: x => x.junta, cel: x => (x.junta ? e(x.junta) : '<span class="note">—</span>') },
  pos: { rot: 'Posições', v: x => x.posicoes, cel: x => (x.posicoes ? e(x.posicoes) : '<span class="note">—</span>') },
  pass: { rot: 'Passes', v: x => (x.qual && x.qual.ml) || '', cel: x => ({ ml: 'Multipasse', sl: 'Passe único' }[x.qual && x.qual.ml] || '<span class="note">—</span>') },
  eps: { rot: 'EPS do ensaio', v: x => [...solEpsMarcadas(x)].sort((a, b) => a - b).join(' '), cel: x => { const L = [...solEpsMarcadas(x)].sort((a, b) => a - b); return L.length ? L.map(n => `<span class="sol-c sol-s2">EPS ${e(n)}</span>`).join(' ') : '<span class="note">—</span>'; } },
  ult: { rot: 'Última validação interna', v: x => x.ult, cel: x => (x.ult ? fmt(x.ult) : '<span class="note">—</span>') },
  obs: { rot: 'Observações', v: x => x.obs, cel: x => (x.obs ? `<span title="${e(x.obs)}">${e(x.obs.length > 60 ? x.obs.slice(0, 60) + '…' : x.obs)}</span>` : '<span class="note">—</span>') },
  exec: { rot: 'Execução', v: x => x.execucao, cel: x => fmt(x.execucao) },
  venc: { rot: 'Vencimento (externo)', v: x => x.venc, cel: x => `${fmt(x.venc)}<br>${solChip(x.se, x.de, 'e', x.substituto)}` },
  due: { rot: 'Revalidação interna', v: x => (x.arq || x.s === 3 ? '' : x.due), cel: x => (x.due && !x.arq && x.s < 3 ? fmt(x.due) + '<br>' + solChip(x.si, x.di, 'i') : '—') },
  acao: { rot: 'Ação necessária', v: solSk, cel: x => (x.acao.length ? `<b class="sol-act">${x.acao.map(e).join('<br>')}</b>` : '<span class="note">Nenhuma</span>') },
  sit: { rot: 'Situação', v: x => x.s, cel: x => solSit(x) },
  ver: { rot: 'Versão', v: x => x.versao, cel: x => `v${x.versao}${x.nversoes > 1 ? `<br><button class="s" data-sol="abrir" data-id="${x.id}" data-sec="hist">${x.nversoes} versões</button>` : ''}` },
  pdf: { rot: 'PDF', v: x => x.nfich, cel: x => solCelulaPdf(x) },
  acoes: {
    rot: 'Ações',
    acao: true,
    cel: x => `${solEd() ? `<button class="s" data-sol="versao" data-id="${x.id}">Nova versão</button>` : ''}${solEd() && x.substituto ? ` <button class="s" data-sol="juntar" data-id="${x.id}" title="Junta este certificado, como versão anterior, ao que o substitui">Juntar</button>` : ''}${solApagar() ? ` <button class="s perigo" data-sol="apagar" data-id="${x.id}">Apagar</button>` : ''}`
  }
};
/** Itens da lista «Por soldador»: um por soldador, com o estado, o próximo prazo e as EPS em que está habilitado. */
function solSoldadoresItens() {
  return solGrupos().map(g => {
    const act = g.I.filter(i => !i.arq && i.s < 3).sort((a, b) => solSk(a) - solSk(b)),
      sm = solEpsSoldador(g);
    return {
      id: g.n, num: g.n, nome: g.name, w: g.w, c: g.c, vig: g.vig, sm,
      prox: act[0] || null,
      nfich: g.I.reduce((t, i) => t + (i.nfich || 0), 0),
      procs: [...new Set(g.I.flatMap(solProcs))],
      txt: solPesq(g.n, g.name, g.I.map(i => i.codigo + ' ' + i.processo).join(' ')),
      nok: Object.values(sm).filter(o => o.s === 2).length,
      nexp: Object.values(sm).filter(o => o.s === 1).length
    };
  });
}
const SOL_COLS_SO = {
  nome: { rot: 'Soldador', v: x => x.nome, cel: x => `<b class="sol-nw">${e(x.nome)}</b><small>Nº ${e(x.num)}</small>` },
  cert: { rot: 'Certificados', v: x => x.vig, cel: x => `${x.vig} em vigor${x.c[3] ? `<small>${x.c[3]} substituído(s)</small>` : ''}` },
  sit: { rot: 'Situação', v: x => x.w, cel: x => `<span class="sol-c sol-s${x.w}">${SOL_ESTADO[x.w]}</span>${x.c[0] ? `<small>${x.c[0]} em atraso${x.c[1] ? ' · ' + x.c[1] + ' a expirar' : ''}</small>` : x.c[1] ? `<small>${x.c[1]} a expirar</small>` : ''}` },
  prox: { rot: 'Próximo prazo', v: x => (x.prox ? solSk(x.prox) : 9e9), cel: x => (x.prox ? `${fmt(x.prox.se <= x.prox.si ? x.prox.venc : x.prox.due)}<br>${solSit(x.prox)}` : '—') },
  epsok: { rot: 'EPS em dia', v: x => x.nok, cel: x => solEpsEtiquetas(x.sm, 2) || '—' },
  epsexp: { rot: 'EPS a expirar', v: x => x.nexp, cel: x => solEpsEtiquetas(x.sm, 1) || '—' },
  pdf: { rot: 'PDF', v: x => x.nfich, cel: x => (x.nfich ? `📎 ${x.nfich}` : '<span class="note">—</span>') },
  acoes: { rot: 'Ações', acao: true, cel: x => (podeFlag('solExportar') ? `<a class="s" href="/api/sol/soldadores/${encodeURIComponent(x.num)}/ficha.pdf" target="_blank" rel="noopener" title="PDF com os certificados, validações e EPS deste soldador">📄 Ficha PDF</a>` : '') }
};
const SOL_DEF = { pr: ['nome', 'img', 'cod', 'venc', 'due', 'acao'], li: ['nome', 'img', 'cod', 'proc', 'junta', 'pos', 'pass', 'eps', 'exec', 'venc', 'ult', 'due', 'ver', 'pdf', 'acoes'], so: ['nome', 'cert', 'sit', 'prox', 'epsok', 'epsexp', 'acoes'] };
const solProcs = x => [...new Set(String(x.processo || '').split(/[^0-9A-Za-z]+/).filter(Boolean))];
const solOpSold = base => [...new Map(base.map(x => [x.num, x.nome + ' · Nº ' + x.num])).entries()].sort((a, b) => a[1].localeCompare(b[1], 'pt'));
const solOpProc = fn => base => [...new Set(base.flatMap(fn))].sort().map(p => [p, p]);
const solPesqCert = x => solPesq(x.num, x.nome, x.codigo, x.processo, x.junta, x.posicoes, x.obs);
const solLinhaCert = x => `data-sol="abrir" data-id="${x.id}"`;
const solFracoCert = x => x.arq || x.s === 3;
/** Opções do filtro «Imagem»: as imagens do cadastro que os certificados da lista usam. */
const solOpImg = base => [...new Map(base.flatMap(x => x.imgs || []).map(i => [String(i.id), solImgNome(i.nome)]))].sort((a, b) => a[1].localeCompare(b[1], 'pt', { numeric: true }));
const SOL_FILTROS_CERT = [
  { k: 's', todos: 'Todos os soldadores', opcoes: solOpSold, teste: (x, v) => x.num === v },
  { k: 'pc', todos: 'Todos os processos', opcoes: solOpProc(solProcs), teste: (x, v) => solProcs(x).includes(v) },
  { k: 'im', todos: 'Todas as imagens', opcoes: solOpImg, teste: (x, v) => (x.imgs || []).some(i => String(i.id) === v) }
];
const SOL_EXTRAS_CERT = [{ k: 'np', rot: 'só sem PDF', teste: x => !x.nfich }];
const SOL_CERT = { chave: x => x.id, pesq: solPesqCert, colunas: SOL_COLS, filtros: SOL_FILTROS_CERT, extras: SOL_EXTRAS_CERT, linha: solLinhaCert, fraco: solFracoCert, un: 'certificados', un1: 'certificado', busca: 'Pesquisar (nome, nº, certificado, processo…)', semExp: ['acoes'] };

LP.criar({
  ...SOL_CERT, id: 'sol_pr', pg: 'solpr', nome: 'Soldadura_prazos', defeito: SOL_DEF.pr, fixa: 'nome',
  base: () => solS.d.certs.filter(x => x.prazos),
  filtros: [
    ...SOL_FILTROS_CERT,
    // vindos do gráfico do painel: tipo de prazo e mês em que vence (0 = em atraso)
    { k: 'vt', todos: 'Todos os prazos', opcoes: () => [['e', 'Externos a vencer'], ['i', 'Revalidações internas a fazer']], teste: (x, v) => solMesVenc(x, solS.d.ref)[v] >= 0 },
    {
      k: 'vm', todos: 'Todos os meses', opcoes: () => Array.from({ length: 13 }, (_, k) => [String(k), solNomeMes(k, solS.d.ref)]),
      teste: (x, v) => { const b = solMesVenc(x, solS.d.ref), t = LP.est.sol_pr.f.vt; return (t !== 'i' && b.e === +v) || (t !== 'e' && b.i === +v); }
    }
  ],
  ordem: L => L.sort((a, b) => solSk(a) - solSk(b)),
  pilulas: [
    ['t', 'Todos', () => true],
    ['ee', 'Externos vencidos', x => x.se === 0],
    ['ie', 'Revalidações em atraso', x => x.si === 0 && x.se !== 0],
    ['es', 'Externos a vencer', x => x.se === 1],
    ['is', 'Revalidações a vencer', x => x.si === 1 && x.se !== 0],
    ['d', 'Em dia', x => x.se >= 2 && x.si >= 2]
  ]
});
LP.criar({
  ...SOL_CERT, id: 'sol_li', pg: 'solli', nome: 'Soldadura_certificados', defeito: SOL_DEF.li, fixa: 'nome',
  base: () => solS.d.certs,
  pilulas: [
    ['v', 'Em vigor', x => !x.arq && x.s < 3],
    ['a', 'Com alerta', x => x.s < 2 && !x.arq],
    ['s', 'Substituídos', x => x.s === 3],
    ['r', 'Em arquivo (vencidos)', x => x.arq],
    ['t', 'Todos', () => true]
  ]
});
LP.est.sol_li.p = 'v';
LP.criar({
  id: 'sol_so', pg: 'solso', nome: 'Soldadura_soldadores', un: 'soldadores', un1: 'soldador', busca: 'Pesquisar (soldador, nº, certificado, processo…)',
  base: solSoldadoresItens, chave: x => x.id, pesq: x => x.txt, colunas: SOL_COLS_SO, defeito: SOL_DEF.so, fixa: 'nome',
  filtros: [{ k: 'pc', todos: 'Todos os processos', opcoes: solOpProc(x => x.procs), teste: (x, v) => x.procs.includes(v) }],
  ordem: L => L.sort((a, b) => a.w - b.w || a.nome.localeCompare(b.nome, 'pt')),
  linha: x => `data-sol="soldador" data-n="${e(x.num)}"`,
  pilulas: [
    ['t', 'Todos', () => true],
    ['0', 'Com atraso', x => x.w === 0],
    ['1', 'A expirar', x => x.w === 1],
    ['2', 'Em dia', x => x.w === 2],
    ['n', 'Sem EPS habilitada', x => !x.nok && !x.nexp]
  ]
});
solA.nada = () => {};

/* EPS e habilitados: os soldadores cujo certificado cobre a EPS escolhida (a EPS escolhe-se nos botões por cima da lista). */
LP.criar({
  id: 'sol_eps', pg: 'soleps', nome: 'Soldadura_EPS_habilitados', un: 'soldadores', un1: 'soldador', busca: 'Pesquisar (soldador, nº, certificado)…',
  base: () => (solS.d.eps.length ? solEpsLinhas(solEpsAtual()) : []),
  chave: o => o.c.id,
  pesq: o => [o.c.nome, o.c.num, o.c.codigo, (o.c.qual || {}).pv].join(' '),
  linha: o => `data-sol="abrir" data-id="${o.c.id}"`,
  vazio: f => (f ? 'Nenhum soldador com estes filtros.' : 'Nenhum soldador com certificado aplicável a esta EPS.'),
  pilulas: [
    ['t', 'Todos', () => true],
    ['2', 'Em dia', o => o.c.s_hab === 2],
    ['1', 'A expirar', o => o.c.s_hab === 1],
    ['0', 'Vencidos', o => o.c.s_hab === 0]
  ],
  ordem: L => L.sort((a, b) => b.c.s_hab - a.c.s_hab || a.c.nome.localeCompare(b.c.nome, 'pt')),
  colunas: {
    nome: { rot: 'Soldador', v: o => o.c.nome, cel: o => `${e(o.c.nome)}<small>Nº ${e(o.c.num)}</small>` },
    cod: {
      rot: 'Certificado',
      v: o => o.c.codigo,
      cel: o => {
        const ep = solEpsAtual(),
          ql = o.c.qual || {},
          th = solThn(ep, ql);
        return `${e(o.c.codigo)}<small>${e(ql.pv || '')}${(ep.sp === 'tub' || ep.sp === 'chs') && ql.dia ? ' · Ø ' + e(ql.dia) : ''}</small>${(ql.eps || []).includes(ep.n) ? '<span class="sol-c sol-s2">EPS do ensaio</span> ' : ''}${th ? `<span class="sol-c sol-s1">espessura ${e(th)}</span>` : ''}`;
      }
    },
    pos: { rot: 'Posições', cel: o => ((o.c.qual || {}).ps || []).length ? e(o.c.qual.ps.join(', ')) : '<span class="sol-c sol-s1">sem posição no Registo</span>' },
    venc: { rot: 'Validade / revalidação', v: o => o.c.venc, cel: o => `<span class="sol-c sol-s${o.c.s_hab}">${SOL_HAB[o.c.s_hab]}</span><small>Vence ${fmt(o.c.venc)}${o.c.due ? ' · reval. ' + fmt(o.c.due) : ''}</small>` },
    pdf: { rot: 'PDF', v: o => o.c.nfich, cel: o => solCelulaPdf(o.c) }
  },
  defeito: ['nome', 'cod', 'pos', 'venc', 'pdf'], fixa: 'nome'
});

/* EPS: a lista de todas as EPS (clicar numa linha abre a EPS, com os soldadores habilitados). */
const solEpsNHab = ep => ep.hab.filter(([cid]) => (solCert(cid) || {}).s_hab > 0).length;
LP.criar({
  id: 'sol_epsl', pg: 'solepsl', nome: 'Soldadura_EPS', un: 'EPS', un1: 'EPS', busca: 'Pesquisar (nº, nome, processo, RQPS)…',
  base: () => (solS.d ? solS.d.eps : []),
  chave: x => x.n,
  pesq: x => [x.n, x.t, (x.pr || []).join(' '), x.j, x.q, x.th, x.p].join(' '),
  linha: x => `data-sol="eps" data-n="${x.n}"`,
  vazio: f => (f ? 'Nenhuma EPS com estes filtros.' : 'Não há EPS registadas.'),
  pilulas: [
    ['t', 'Todas', () => true],
    ['h', 'Com soldador habilitado', x => solEpsNHab(x) > 0],
    ['s', 'Sem soldador habilitado', x => !solEpsNHab(x)],
    ['a', 'Sem anexo', x => !x.img]
  ],
  filtros: [{ k: 'j', todos: 'Todas as juntas', opcoes: b => [...new Set(b.map(x => x.j).filter(Boolean))].sort().map(a => [a, a]), teste: (x, v) => x.j === v }],
  ordem: L => L.sort((a, b) => a.n - b.n),
  colunas: {
    n: { rot: 'EPS', v: x => x.n, cel: x => `<b>${x.n}</b>` },
    t: { rot: 'Nome', v: x => x.t, cel: x => e(x.t) },
    pr: { rot: 'Processos', v: x => (x.pr || []).join(' '), cel: x => e((x.pr || []).join(', ')) },
    j: { rot: 'Junta', v: x => x.j, cel: x => e(x.j) },
    p: { rot: 'Posição', v: x => x.p, cel: x => (x.p === 'all' ? 'Todas' : e(x.p)) },
    th: { rot: 'Espessuras', v: x => x.tm, cel: x => (x.th ? e(x.th) + ' mm' : '—') },
    q: { rot: 'RQPS', v: x => x.q, cel: x => e(x.q || '—') },
    v: { rot: 'Versão', v: x => x.v, cel: x => e(x.v || '—') },
    hab: { rot: 'Habilitados', v: solEpsNHab, cel: x => { const n = solEpsNHab(x); return `<span class="sol-c sol-s${n ? 2 : 1}">${n}</span> <small>em dia ou a expirar, de ${x.hab.length}</small>`; } },
    anx: { rot: 'Anexo', v: x => (x.img ? 1 : 0), cel: x => (x.img ? '📎' : '<span class="note">—</span>') },
    acoes: {
      rot: 'Ações',
      acao: true,
      cel: x => `<span class="sol-acs"><button class="s" data-sol="eps" data-n="${x.n}">Abrir</button>${solEd() ? `<button class="s" data-sol="epsEd" data-n="${x.n}">Editar</button>` : ''}${solApagar() ? `<button class="s perigo" data-sol="epsApagar" data-n="${x.n}">Apagar</button>` : ''}</span>`
    }
  },
  defeito: ['n', 't', 'pr', 'j', 'p', 'th', 'hab', 'anx', 'acoes'], fixa: 'n'
});

/* Dados a corrigir: um registo por diferença encontrada (cálculo das revalidações e notas da importação). */
const solCorrLinhas = () => [
  ...solS.d.certs.filter(x => x.problemas.length).map(x => ({ id: 'c' + x.id, grupo: 'Cálculo das revalidações', nome: x.nome, num: x.num, cod: x.codigo, txt: x.problemas[0], cid: x.id })),
  ...solS.d.notas.flatMap((n, i) => n.itens.map((t, j) => ({ id: 'n' + i + '_' + j, grupo: n.titulo, nome: '', num: '', cod: '', txt: t, cid: 0 })))
];
LP.criar({
  id: 'sol_corr', pg: 'solcorr', nome: 'Soldadura_dados_a_corrigir', un: 'diferenças', un1: 'diferença', busca: 'Pesquisar (soldador, certificado, texto)…',
  base: () => (solS.d ? solCorrLinhas() : []),
  chave: x => x.id,
  pesq: x => [x.grupo, x.nome, x.num, x.cod, x.txt].join(' '),
  linha: x => (x.cid ? `data-sol="abrir" data-id="${x.cid}"` : ''),
  vazio: f => (f ? 'Nada com estes filtros.' : 'Sem diferenças a corrigir.'),
  pilulas: [
    ['t', 'Todas', () => true],
    ['c', 'Cálculo das revalidações', x => x.cid > 0],
    ['n', 'Notas da importação', x => !x.cid]
  ],
  filtros: [{ k: 'g', todos: 'Todos os grupos', opcoes: b => [...new Set(b.map(x => x.grupo))].map(a => [a, a]), teste: (x, v) => x.grupo === v }],
  colunas: {
    grupo: { rot: 'Origem', v: x => x.grupo, cel: x => e(x.grupo) },
    nome: { rot: 'Soldador', v: x => x.nome, cel: x => (x.nome ? `${e(x.nome)}<small>Nº ${e(x.num)}</small>` : '—') },
    cod: { rot: 'Certificado', v: x => x.cod, cel: x => e(x.cod || '—') },
    txt: { rot: 'Diferença', v: x => x.txt, cel: x => e(x.txt) },
    acoes: { rot: 'Ações', acao: true, cel: x => (x.cid ? `<button class="s" data-sol="abrir" data-id="${x.cid}">Abrir</button>` : '') }
  },
  defeito: ['grupo', 'nome', 'cod', 'txt', 'acoes'], fixa: 'grupo'
});

// ---------------------------------------------------------------- VENCIDOS (conferir e ajustar — secção do Painel)
/** Certificado do mesmo soldador, ainda dentro do prazo, que pode ter substituído o vencido (mesmo processo, ou o mais recente). */
function solPossivelSubstituto(x) {
  const L = solS.d.certs.filter(y => y.num === x.num && y.grupo !== x.grupo && y.prazos && !y.arq && y.s < 3 && y.se > 0);
  return L.find(y => y.processo && y.processo === x.processo) || null;
}
solA.arquivar = async d => {
  const v = d.v === '1',
    L = solS.d.certs.find(x => x.id === +d.id);
  if (!(await confirmar(v ? `Arquivar «${L ? L.codigo : ''}»? Deixa de contar nos prazos e nos alertas; pode ser reativado em Certificados › Lista completa › «Em arquivo (vencidos)».` : 'Voltar a controlar este certificado nos prazos e alertas?', { ok: v ? 'Arquivar' : 'Reativar' }))) return;
  await solEnviar('POST', '/api/sol/certificados/arquivar', { ids: [+d.id], arquivar: v });
  toast(v ? 'Certificado arquivado.' : 'Certificado reativado.');
  await solRecarregar();
  render();
};
