/* build:25 */
/* =====================================================================
   SOLDADURA — certificados de soldadores, prazos de validade e habilitações por EPS.
   Este ficheiro: estado, permissões, ajudas, comunicação com o servidor, eventos e as abas de consulta
   (Prazos, Por soldador, EPS e habilitados, Dados a corrigir) e a Administração.
   Os certificados (lista, criar, editar, nova versão, apagar e PDF) estão em sol-cert.js.
   Convenção: tudo o que é da Soldadura começa por «sol» (solS = estado, solA = ações dos botões, solI = escrita, solC = escolhas).
   Os cálculos (estado de cada prazo, habilitações) são feitos no servidor (sgq/soldadura/calculo.py): aqui só se mostram.
   ===================================================================== */

const solS = {
  d: null, // dados do servidor: certs (já calculados), eps, notas, kpis, config
  carregando: false,
  vista: '', // aba para a qual os dados já foram atualizados
  f: 'p', // filtro da aba Prazos: p, ee, es, ie, is, t
  q: '', // pesquisa (Prazos e Por soldador)
  ref: '', // data de referência (vazio = hoje)
  le: '', // aviso externo (dias); vazio até chegarem os da configuração
  li: '', // aviso interno (dias)
  eps: 1, // EPS aberta
  w: null, // soldador aberto (nº)
  vv: 'int', // aba dentro de Validações: int (Internas) ou ext (Externas)
  cv: 'pr', // vista dentro da aba Certificados: pr (Prazos), so (Por soldador), li (Lista completa)
  cq: '', // pesquisa na lista completa
  cf: 'v', // filtro da aba Certificados
  ord: {}, // ordenação por tabela: {chave, sentido} (1 crescente, -1 decrescente); sem entrada = ordem normal
  adSub: 'alertas',
  cfg: null // configuração dos alertas
};

// ---------------------------------------------------------------- permissões
const solEd = () => podeEditar('sol');
const solEdAd = () => podeEditar('soladm');
const solApagar = () => !!U && (U.papel === 'admin' || (!!U.permissoes?.solApagar && solEd()));
const solManterValido = () => !!U && (U.papel === 'admin' || (!!U.permissoes?.solManterValido && solEd()));

// ---------------------------------------------------------------- ajudas
const solGet = url => api(url).then(r => r.json());
const solEnviar = (m, url, b) => jpost(url, m, b);
const solN = v => (v == null || v === '' ? '' : String(v).replace('.', ','));
const solLer = sel => {
  const o = {};
  document.querySelectorAll(sel + ' [data-f]').forEach(t => (o[t.dataset.f] = t.type === 'checkbox' ? t.checked : t.value));
  return o;
};
const solF = (rot, k, v, o = {}) =>
  `<label${o.w ? ' class="w"' : ''}>${rot}${o.ob ? ' *' : ''}<input data-f="${k}" type="${o.type || 'text'}" value="${e(v == null ? '' : v)}"${o.dis ? ' disabled' : ''}${o.ph ? ` placeholder="${e(o.ph)}"` : ''}${o.extra || ''}></label>`;
const solPesq = (...t) => t.join(' ').toLowerCase();
const solSemAcento = s => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
const SOL_ESTADO = ['Em atraso / vencido', 'A expirar', 'Em dia'];

/** Etiqueta de prazo: s = estado (0 vencido, 1 a expirar, 2 em dia, 3 substituído), d = dias, kind = «e» (externo) ou «i» (interno). */
function solChip(s, d, kind, rp) {
  if (s === 3) return `<span class="sol-c sol-s3">Substituído${rp ? ' por ' + e(rp) : ''}</span>`;
  const t = s === 0 ? (kind === 'e' ? `Vencido há ${-d} d` : `Em atraso ${-d} d`) : s === 1 ? (d === 0 ? 'Vence hoje' : `Faltam ${d} d`) : `OK · ${d} d`;
  return `<span class="sol-c sol-s${s}">${t}</span>`;
}
const solDesc = x => [x.processo && 'Proc. ' + x.processo, x.junta, x.posicoes].filter(Boolean).join(' · ');
const solCert = id => (solS.d ? solS.d.certs.find(x => x.id === id) : null);

// ---------------------------------------------------------------- dados
function solUrl() {
  const p = [];
  if (solS.ref) p.push('ref=' + encodeURIComponent(solS.ref));
  if (solS.le !== '' && !isNaN(+solS.le)) p.push('le=' + Math.max(0, +solS.le));
  if (solS.li !== '' && !isNaN(+solS.li)) p.push('li=' + Math.max(0, +solS.li));
  return '/api/sol/dados' + (p.length ? '?' + p.join('&') : '');
}
async function solCarregar(silencioso) {
  solS.carregando = true;
  try {
    const d = await solGet(solUrl());
    const mudou = !solS.d || JSON.stringify(d) !== JSON.stringify(solS.d);
    solS.d = d;
    if (solS.le === '') solS.le = d.le;
    if (solS.li === '') solS.li = d.li;
    solS.carregando = false;
    if (mudou || !silencioso) solRepintar();
  } catch (x) {
    solS.carregando = false;
    toast(x.message || String(x), 'erro');
  }
}
/** Redesenha a aba, mas mantém o campo onde a pessoa está a escrever (os filtros fazem novo pedido ao servidor). */
function solRepintar() {
  const a = document.activeElement,
    id = a && a.id && a.id.startsWith('sol-') ? a.id : '',
    ini = id && a.selectionStart != null ? [a.selectionStart, a.selectionEnd] : null;
  if (!secao || secao !== 'sol') return;
  render();
  if (id && $('#' + id)) {
    $('#' + id).focus();
    if (ini)
      try {
        $('#' + id).setSelectionRange(...ini);
      } catch (_) {}
  }
}
async function solRecarregar() {
  await solCarregar();
}

/** Janela (usa o diálogo comum do programa). */
function solDlg(html, larga) {
  const d = $('#dlg');
  d.classList.remove('ro');
  d.classList.add('soldlg');
  if (d.open) {
    d.innerHTML = '<button type="button" class="dlg-close" aria-label="Fechar" title="Fechar">×</button>' + html;
    d.querySelector('.dlg-close').onclick = () => d.close();
    d.scrollTo({ top: 0, behavior: 'smooth' }); // a janela já estava aberta (ex.: «Ver» uma versão anterior): volta ao topo para se ver que o conteúdo mudou
  } else {
    d.innerHTML = html;
    d.addEventListener('close', () => d.classList.remove('soldlg'), { once: true });
    dlgMod = 'sol';
    abrirDialogo();
  }
  return d;
}
const solFechar = () => {
  const d = $('#dlg');
  if (d.open) d.close();
};

// ---------------------------------------------------------------- eventos (uma só vez)
const solA = {},
  solI = {},
  solC = {};
document.addEventListener('click', ev => {
  const t = ev.target.closest('[data-sol]');
  if (!t || !solA[t.dataset.sol]) return;
  if (t.tagName === 'A' && !t.hasAttribute('download')) ev.preventDefault();
  Promise.resolve(solA[t.dataset.sol](t.dataset, t, ev)).catch(x => toast(x.message || String(x), 'erro'));
});
document.addEventListener('input', ev => {
  const t = ev.target;
  if (t.dataset && t.dataset.soli && solI[t.dataset.soli]) solI[t.dataset.soli](t);
});
document.addEventListener('change', ev => {
  const t = ev.target;
  if (t.dataset && t.dataset.solc && solC[t.dataset.solc]) Promise.resolve(solC[t.dataset.solc](t)).catch(x => toast(x.message || String(x), 'erro'));
});
solA.fechar = solFechar;

// ---------------------------------------------------------------- entrada das abas
const solCab = (titulo, sub, botoes) => `<div class="sol-cab"><div><h2>${titulo}</h2>${sub ? `<p class="note">${sub}</p>` : ''}</div><div class="sol-cab-bt">${botoes || ''}</div></div>`;
const solPagina = (titulo, sub, corpo, botoes) => modelo('soldadura/pagina', { cabecalho: solCab(titulo, sub, botoes), corpo });
const SOL_VISTAS = () => ({ sol_pn: solPainel, sol_ce: solCertificados, sol_va: solValidacoes, sol_ep: solEps, sol_co: solCorrigir, sol_rel: () => solPagina('Relatórios', 'Relatório por período (com ZIP dos PDFs) e relatórios personalizados dos certificados: desenhe as folhas, escolha os dados e gere o PDF.', solRelPeriodo() + rptListaV('sol')), sol_ad: solAdmin });
function vSol() {
  if (tab === 'sol_rel' || tab === 'sol_ad') return SOL_VISTAS()[tab](); // estas abas pedem os seus próprios dados
  if (!solS.d) {
    if (!solS.carregando) solCarregar();
    return '<div class="sol-vazio">A carregar a Soldadura…</div>';
  }
  if (solS.vista !== tab) {
    solS.vista = tab;
    solCarregar(true); // atualiza em segundo plano e só redesenha se algo mudou
  }
  return (SOL_VISTAS()[tab] || solPainel)();
}

// ---------------------------------------------------------------- ordenar tabelas (clicar no título da coluna: crescente → decrescente → ordem normal)
const solTh = (tb, k, rot) => {
  const o = solS.ord[tb];
  return `<th aria-sort="${o && o.k === k ? (o.d > 0 ? 'ascending' : 'descending') : 'none'}"><button class="sol-ord" data-sol="ordenar" data-tb="${tb}" data-k="${k}" title="Ordenar por esta coluna">${rot}<i>${o && o.k === k ? (o.d > 0 ? '▲' : '▼') : '↕'}</i></button></th>`;
};
/** Ordena a lista L pela coluna escolhida; «chaves» diz como obter o valor de cada coluna. Vazios ficam sempre no fim. Sem escolha, mantém a ordem normal. */
function solOrdenar(tb, L, chaves) {
  const o = solS.ord[tb];
  if (!o || !chaves[o.k]) return L;
  const f = chaves[o.k],
    vazio = v => v == null || v === '' || v === 9e9;
  return L.sort((a, b) => {
    const x = f(a),
      y = f(b);
    if (vazio(x) || vazio(y)) return vazio(x) && vazio(y) ? 0 : vazio(x) ? 1 : -1;
    return o.d * (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y), 'pt', { numeric: true, sensitivity: 'base' }));
  });
}
solA.ordenar = d => {
  const o = solS.ord[d.tb];
  if (!o || o.k !== d.k) solS.ord[d.tb] = { k: d.k, d: 1 };
  else if (o.d === 1) solS.ord[d.tb] = { k: d.k, d: -1 };
  else delete solS.ord[d.tb];
  render();
};

// ---------------------------------------------------------------- PAINEL
/** Painel da Soldadura: o que exige atenção agora, o que vence em breve e as EPS sem soldador habilitado. */
function solPainel() {
  const d = solS.d,
    A = d.certs.filter(x => x.prazos && x.se !== 3 && !x.arq),
    urg = x => Math.min(x.de ?? 9e9, x.di ?? 9e9),
    atencao = A.filter(x => x.se === 0 || (x.si === 0 && x.se !== 0)).sort((a, b) => urg(a) - urg(b)),
    breve = A.filter(x => !atencao.includes(x) && (x.se === 1 || x.si === 1)).sort((a, b) => urg(a) - urg(b)),
    emDia = A.length - atencao.length - breve.length,
    semHab = d.eps.filter(z => !z.hab.some(([cid]) => (solCert(cid) || {}).s_hab > 0)),
    nCorr = d.certs.filter(x => x.problemas.length).length + d.notas.length;
  const K = [
    ['Soldadores', d.pessoas, '', 'sol_ce', 'so', ''],
    ['Certificados em prazos', A.length, '', 'sol_ce', 'pr', 't'],
    ['Externos vencidos', d.kpis.ee, d.kpis.ee ? 'r' : '', 'sol_ce', 'pr', 'ee'],
    ['Revalidações internas em atraso', d.kpis.ie, d.kpis.ie ? 'r' : '', 'sol_ce', 'pr', 'ie'],
    ['Externos a vencer', d.kpis.es, d.kpis.es ? 'a' : '', 'sol_ce', 'pr', 'es'],
    ['Revalidações internas a vencer', d.kpis.is, d.kpis.is ? 'a' : '', 'sol_ce', 'pr', 'is'],
    ['EPS sem soldador habilitado', semHab.length, semHab.length ? 'a' : '', 'sol_ep', '', 's'],
    ['Dados a corrigir', nCorr, nCorr ? 'a' : '', 'sol_co', '', '']
  ];
  const linha = x => {
    const ext = x.se === 0 || (x.si !== 0 && x.se === 1);
    return `<tr class="sol-lk" data-sol="abrir" data-id="${x.id}"><td>${e(x.nome)}<small>Nº ${e(x.num)} · ${e(x.codigo)}</small></td><td>${ext ? 'Externo' : 'Interno'}<br>${solChip(ext ? x.se : x.si, ext ? x.de : x.di, ext ? 'e' : 'i', x.substituto)}</td></tr>`;
  };
  const tabela = (L, vazio) =>
    L.length
      ? `<div class="sol-w"><table class="sol-tab sol-tabp"><tbody>${L.slice(0, 8).map(linha).join('')}</tbody></table></div>${L.length > 8 ? `<p class="note">E mais ${L.length - 8}. <a href="#" data-sol="pnIr" data-t="sol_ce" data-cv="pr" data-f="t">Ver todos em Certificados › Prazos</a></p>` : ''}`
      : `<p class="sol-n">${vazio}</p>`;
  // Vencimentos dos próximos 12 meses: «em atraso» + um grupo de barras (externos / revalidações internas) por mês
  const G = Array.from({ length: 13 }, () => ({ e: 0, i: 0 }));
  A.forEach(x => {
    const b = solMesVenc(x, d.ref);
    if (b.e >= 0) G[b.e].e++;
    if (b.i >= 0) G[b.i].i++;
  });
  const gmax = Math.max(1, ...G.flatMap(g => [g.e, g.i])),
    nomeMes = k => solNomeMes(k, d.ref),
    grafico = `<div class="sol-grf" aria-label="Vencimentos e revalidações nos próximos 12 meses">${G.map((g, k) => `<div class="sol-grc${k === 0 ? ' atraso' : ''}"><div class="sol-grb">${solGcol(g.e, 'e', k, nomeMes(k), 110 * g.e / gmax)}${solGcol(g.i, 'i', k, nomeMes(k), 110 * g.i / gmax)}</div><small>${e(nomeMes(k))}</small></div>`).join('')}</div><p class="note"><i class="sol-lg ext"></i> Certificados externos a vencer &nbsp; <i class="sol-lg int"></i> Revalidações internas a fazer &nbsp;·&nbsp; clique numa barra para ver os certificados.</p>`;
  // Validações (externas e internas) por situação: vencidas / a vencer / em dia, com os mesmos dias de aviso da Administração
  const nExt = [0, 1, 2].map(k => A.filter(x => x.se === k).length),
    nInt = [0, 1, 2].map(k => A.filter(x => x.se !== 0 && x.si === k).length),
    VAL = [
      ['Vencidas', 'r', 0, 'ee', 'ie'],
      ['A vencer', 'a', 1, 'es', 'is'],
      ['Em dia', 'v', 2, 'd', 'd']
    ],
    destN = (d.config.destinatariosIds || []).length,
    validacoes = VAL.map(
      ([t, c, k, fe, fi]) =>
        `<div class="sol-k ${c}" role="group" aria-label="${t}"><b>${nExt[k] + nInt[k]}</b><span>${t}</span><span><button class="s" data-sol="pnIr" data-t="sol_ce" data-cv="pr" data-f="${fe}">Externas: ${nExt[k]}</button> <button class="s" data-sol="pnIr" data-t="sol_ce" data-cv="pr" data-f="${fi}">Internas: ${nInt[k]}</button></span></div>`
    ).join('');
  // Vencidos a conferir: certificados cuja data de vencimento já passou e ainda não foram renovados, juntos a outro nem arquivados
  const VENC = d.certs.filter(x => x.s < 3 && x.se === 0 && !x.arq).sort((a, b) => (a.de ?? 0) - (b.de ?? 0)),
    vencidos = VENC.length
      ? `<p class="note">${VENC.length} certificado(s) com o vencimento já passado e sem renovação registada. Confira: se foi renovado, «Nova versão» ou «Juntar» ao novo; se já não interessa, «Arquivar» (deixa de contar nos prazos e alertas); se a data estiver errada, abra o certificado e corrija.</p>
      <div class="sol-w"><table class="sol-tab" style="min-width:0;width:100%"><thead><tr><th>Soldador</th><th>Certificado</th><th>Vencimento</th><th>Vencido há</th><th>Conferir</th><th></th></tr></thead><tbody>${VENC.slice(0, 10)
        .map(x => {
          const y = solPossivelSubstituto(x);
          return `<tr><td><b>${e(x.nome)}</b><br><small class="note">Nº ${e(x.num)}</small></td><td>${e(x.codigo)}</td><td>${fmt(x.venc)}</td><td><b class="sol-act">${-(x.de ?? 0)} dia(s)</b></td><td>${y ? `<span class="note">Possível substituto: <b>${e(y.codigo)}</b> (vence ${fmt(y.venc)})</span>` : '<span class="note">Sem renovação do mesmo processo</span>'}</td><td style="white-space:nowrap"><button class="s" data-sol="abrir" data-id="${x.id}">Abrir</button>${solEd() ? ` <button class="s" data-sol="versao" data-id="${x.id}">Nova versão</button> <button class="s" data-sol="juntar" data-id="${x.id}">Juntar</button> <button class="s" data-sol="arquivar" data-id="${x.id}" data-v="1">Arquivar</button>` : ''}</td></tr>`;
        })
        .join('')}</tbody></table></div>${VENC.length > 10 ? `<p class="note">A mostrar os 10 mais antigos de ${VENC.length}. <button class="s" data-sol="pnIr" data-t="sol_ce" data-cv="pr" data-f="ee">Ver todos em Certificados</button></p>` : ''}`
      : '<p class="note">Nenhum certificado vencido por tratar.</p>';
  const tot = A.length || 1,
    pc = n => ((100 * n) / tot).toFixed(1);
  return modelo('soldadura/painel', {
    cabecalho: solCab('Painel', `Situação dos certificados de soldadores, a ${fmt(d.ref)}.`, '<a class="s" href="/api/sol/exportar/certificados.csv" download>⬇ Exportar CSV</a>'),
    kpis: K.map(([t, n, c, tb, cv, f]) => `<button class="sol-k ${c}" data-sol="pnIr" data-t="${tb}" data-cv="${cv}" data-f="${f}"><b>${n}</b><span>${t}</span></button>`).join(''),
    distribuicao: `<div class="sol-dist" role="img" aria-label="Distribuição dos certificados"><i class="d2" style="flex:${emDia}"></i><i class="d1" style="flex:${breve.length}"></i><i class="d0" style="flex:${atencao.length}"></i></div><p class="sol-leg"><span><b class="d2"></b>${emDia} em dia</span><span><b class="d1"></b>${breve.length} a vencer</span><span><b class="d0"></b>${atencao.length} com atenção imediata</span><em>de ${A.length} certificados em prazos</em></p>`,
    validacoes,
    vencidos,
    validacoesNota: `Avisos: validação externa ${d.le} dias antes do vencimento, validação interna ${d.li} dias antes. Recebem os avisos: ${destN ? destN + ' pessoa(s) escolhida(s)' : 'as contas que editam a Soldadura'} (Administração › Alertas e prazos).`,
    grafico,
    atencao: tabela(atencao, 'Nenhum certificado vencido ou em atraso.'),
    aviso: tabela(breve, `Nada a vencer nos próximos ${d.le} dias (externos) / ${d.li} dias (internos).`),
    dias: `${d.le} dias (externos) / ${d.li} dias (internos)`,
    eps: semHab.length
      ? `<section class="sol-cartao sol-larga sol-eps-sem"><h3>EPS sem soldador habilitado <span class="sol-c sol-s1">${semHab.length}</span></h3><p class="note">Nenhum certificado em dia habilita estas EPS. Clique numa EPS para a abrir.</p><div class="sol-chips">${semHab.map(z => `<button class="sol-chip" data-sol="irEps" data-n="${z.n}" title="Abrir a EPS ${z.n}">EPS ${z.n}</button>`).join('')}</div></section>`
      : ''
  });
}
/** Em que «mês» (0 = em atraso, 1 = mês da data de referência … 12) vence o certificado externo (e) e a revalidação interna (i); -1 = fora do gráfico. */
function solMesVenc(x, ref) {
  const m0 = new Date(ref + 'T00:00:00'),
    mes = (iso, em) => {
      if (!iso) return -1;
      if (em != null && em < 0) return 0;
      const dt = new Date(iso + 'T00:00:00');
      return (dt.getFullYear() - m0.getFullYear()) * 12 + dt.getMonth() - m0.getMonth() + 1;
    },
    ok = k => (k >= 0 && k <= 12 ? k : -1);
  if (!x.prazos || x.se === 3 || x.arq) return { e: -1, i: -1 };
  return { e: ok(mes(x.vencimento, x.de)), i: x.se === 0 ? -1 : ok(mes(x.due, x.di)) };
}
/** Nome do mês do gráfico: «Em atraso» ou «12/26». */
function solNomeMes(k, ref) {
  const m0 = new Date(ref + 'T00:00:00');
  return k === 0 ? 'Em atraso' : new Date(m0.getFullYear(), m0.getMonth() + k - 1, 1).toLocaleDateString('pt-PT', { month: 'short', year: '2-digit' }).replace('.', '');
}
/** Uma barra do gráfico do painel: com valor é um botão que abre Certificados › Prazos já filtrado (tipo e mês). */
function solGcol(n, t, k, mes, h) {
  const nome = t === 'e' ? 'externo(s) a vencer' : 'revalidação(ões) interna(s) a fazer',
    barra = `<i class="${t === 'e' ? 'ext' : 'int'}" style="height:${Math.round(h)}px"></i>`;
  return n
    ? `<button type="button" class="sol-gcol" data-sol="grfIr" data-t="${t}" data-m="${k}" title="${n} ${nome} · ${e(mes)} — ver a lista" aria-label="${n} ${nome}, ${e(mes)}"><b>${n}</b>${barra}</button>`
    : `<div class="sol-gcol"><b></b>${barra}</div>`;
}
/** Clique numa barra do gráfico: abre Certificados › Prazos filtrado pelo tipo (externos / internas) e pelo mês. */
solA.grfIr = d => {
  solS.cv = 'pr';
  const S = LP.est.sol_pr;
  S.p = 't';
  S.q = '';
  S.f = { vt: d.t, vm: d.m };
  tab = 'sol_ce';
  render();
};
solA.pnIr = d => {
  if (d.cv) solS.cv = d.cv;
  if (d.t === 'sol_ep') {
    solS.epsAberta = null;
    if (LP.est.sol_epsl) Object.assign(LP.est.sol_epsl, { p: d.f || 't', q: '', f: {}, sel: new Set() });
  } else if (d.f) LP.est.sol_pr.p = d.f;
  tab = d.t;
  render();
};

// ---------------------------------------------------------------- POR SOLDADOR (dados e ficha; a lista está em sol-lista.js)
/** Um soldador por certificado agrupado: estado pior entre os certificados em vigor (w) e contagens [vencidos, a expirar, em dia, substituídos]. */
function solGrupos() {
  const G = {};
  solS.d.certs.forEach(x => (G[x.num] = G[x.num] || { n: x.num, name: x.nome, I: [] }).I.push(x));
  return Object.values(G).map(g => {
    const a = g.I.filter(i => !i.arq && i.s < 3);
    g.w = a.length ? Math.min(...a.map(i => i.s)) : 2;
    g.c = [0, 1, 2, 3].map(s => g.I.filter(i => i.s === s && (s === 3 || !i.arq)).length);
    g.vig = a.length;
    return g;
  });
}
/** EPS em que o soldador está habilitado: { nº da EPS: { s: 1 a expirar | 2 em dia, f: espessura inteira?, p: Set de posições } }. */
function solEpsSoldador(g) {
  const sm = {};
  g.I.forEach(i => {
    if (i.s < 1 || i.s > 2 || i.arq) return;
    (i.eps_ap || []).forEach(([n, inteira]) => {
      const o = (sm[n] = sm[n] || { s: 0, p: new Set(), f: 0 });
      o.s = Math.max(o.s, i.s);
      o.f |= inteira;
      const ep = solS.d.eps.find(z => z.n === n);
      if (ep && ep.p === 'all') ((i.qual && i.qual.ps) || []).forEach(p => o.p.add(p));
    });
  });
  return sm;
}
/** Etiquetas das EPS (verde = certificado em dia, âmbar = só a expirar); * = espessura só parcial. */
function solEpsEtiquetas(sm, so) {
  const L = Object.keys(sm).map(Number).sort((a, b) => a - b).filter(n => !so || sm[n].s === so);
  return L.map(n => `<a href="#" class="sol-c sol-s${sm[n].s}" data-sol="irEps" data-n="${n}" title="${sm[n].s === 2 ? 'Certificado em dia' : 'Só com certificado a expirar'}">EPS ${n}${sm[n].f ? '' : '*'}${sm[n].p.size ? ' · ' + [...sm[n].p].join(', ') : ''}</a>`).join(' ');
}
/** Ficha do soldador (abre ao clicar na linha da lista): números, EPS habilitadas e certificados. */
solA.soldador = d => {
  const g = solGrupos().find(z => z.n === d.n);
  if (!g) return;
  const sm = solEpsSoldador(g),
    emp = g.I.filter(i => i.arq && i.s < 3).length,
    rows = g.I.slice().sort((a, b) => a.arq - b.arq || a.s - b.s || (a.de ?? 9e9) - (b.de ?? 9e9)),
    kp = (n, t, c) => `<div><b class="${c || ''}">${n}</b><span>${t}</span></div>`;
  const tabela = rows
    .map(i => {
      const el = i.s < 3 && i.se > 0 ? (i.eps_ap || []).map(z => z[0]) : [];
      return `<tr class="sol-lk ${i.arq || i.s === 3 ? 'sol-fraco' : ''}" data-sol="abrir" data-id="${i.id}"><td>${e(i.codigo)}<small>${e(solDesc(i))}${i.arq ? ' · arquivo' : ''}</small></td><td>${fmt(i.venc)}<br>${solChip(i.se, i.de, 'e', i.substituto)}</td><td>${i.due && i.s < 3 && !i.arq ? fmt(i.due) + '<br>' + solChip(i.si, i.di, 'i') : '—'}</td><td>${el.length ? el.join(', ') : '—'}</td><td data-sol="nada">${solCelulaPdf(i)}</td></tr>`;
    })
    .join('');
  solDlg(
    modelo('soldadura/soldador', {
      nome: e(g.name),
      num: e(g.n),
      sit: `<span class="sol-c sol-s${g.w}">${SOL_ESTADO[g.w]}</span>`,
      kpis: kp(g.vig, 'Em vigor') + kp(g.c[0], 'Em atraso / vencidos', g.c[0] ? 'sol-t0' : '') + kp(g.c[1], 'A expirar', g.c[1] ? 'sol-t1' : '') + kp(Object.keys(sm).length, 'EPS habilitadas'),
      eps: solEpsEtiquetas(sm) || '<span class="note">Nenhuma EPS habilitada com os certificados atuais.</span>',
      resto: `${g.c[3]} substituído(s) · ${emp} vencido(s) em arquivo`,
      tabela
    }),
    true
  );
};
solA.irEps = d => {
  solFechar();
  solS.eps = solS.epsAberta = +d.n;
  tab = 'sol_ep';
  render();
};
/** Coluna do PDF: quantos ficheiros tem; abre a ficha do certificado, onde se vêem e se anexam. */
const solCelulaPdf = x => (x.nfich ? `<button class="s" data-sol="abrir" data-id="${x.id}" data-sec="fich" title="Ver os ficheiros deste certificado">📎 ${x.nfich}</button>` : solEd() ? `<button class="s" data-sol="abrir" data-id="${x.id}" data-sec="fich">Anexar PDF</button>` : '<span class="note">—</span>');
