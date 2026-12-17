/* build:3 */
/* =====================================================================
   RESUMO GERAL — página aberta pelo botão «Ver Resumo» do Início. Mostra, em detalhe, o que a faixa do Início resume
   (documentos a rever, tarefas em atraso, intervenções preventivas de máquinas, NC e ações em atraso, RMMs). Só entram os módulos a que a pessoa tem acesso.
   O corpo da página está em capa/html/resumo-geral.html; as linhas das listas (pequenas) são feitas aqui.
   ===================================================================== */

/** Dados pedidos ao servidor para esta página (NC, RMM, Soldadura, Gestão Estratégica, Orçamentação, Auditorias e Dossiers); Máquinas, Documentos e Tarefas já estão em memória. */
const RGE = { nc: null, rm: null, sol: null, ge: null, orc: null, aut: null, dos: null, t: 0, busy: false };

/** Quantos itens mostra cada lista antes do «+ N mais». */
const RGE_MAX = 6;

/** Dias de atraso de uma data ISO (positivo = já passou; negativo = falta). */
const rgDias = iso => Math.round((new Date(today) - new Date(iso)) / 864e5);

/** Etiqueta de prazo: «há 12 dias» / «hoje» / «em 5 dias», com classe de cor. */
function rgPrazo(iso) {
  const d = rgDias(iso);
  if (d > 0) return `<span class="rg-b mau">há ${d} ${d === 1 ? 'dia' : 'dias'}</span>`;
  if (d === 0) return '<span class="rg-b av">hoje</span>';
  return `<span class="rg-b av">em ${-d} ${d === -1 ? 'dia' : 'dias'}</span>`;
}

/** Uma linha de lista: título, detalhe, e a etiqueta à direita. */
const rgLinha = (tk, titulo, detalhe, etiqueta) =>
  `<button type="button" class="rg-r" data-ft="${tk}"><span class="rg-rt"><b>${e(titulo)}</b><small>${e(detalhe)}</small></span>${etiqueta}</button>`;

/** Barra de distribuição: partes = [[rótulo, valor, cor]]. Vazia se o total for 0. */
function rgBarra(partes) {
  const P = partes.filter(p => p[1] > 0),
    tot = P.reduce((n, p) => n + p[1], 0);
  if (!tot) return '';
  return `<div class="rg-bar" role="img" aria-label="${e(P.map(p => p[0] + ': ' + p[1]).join(', '))}">${P.map(p => `<i style="flex:${p[1]};background:${p[2]}" title="${e(p[0])}: ${p[1]}"></i>`).join('')}</div><div class="rg-leg">${P.map(p => `<span><i style="background:${p[2]}"></i>${e(p[0])} <b>${p[1]}</b></span>`).join('')}</div>`;
}

/** Cartão de detalhe de um indicador (usa o modelo capa/resumo-secao). */
function rgSecao(o) {
  const mais = o.itens.length - RGE_MAX;
  return modelo('capa/resumo-secao', {
    cor: o.cor, icone: ic(o.ico, 22), titulo: o.titulo, contagem: String(o.total), legenda: o.legenda, barra: o.barra || '',
    itens: o.itens.length ? o.itens.slice(0, RGE_MAX).join('') : `<div class="rg-sem">${e(o.semItens)}</div>`,
    rodape: (mais > 0 ? `<span class="rg-mais">+ ${mais} ${mais === 1 ? 'outro' : 'outros'}</span>` : '<span></span>') + `<button type="button" class="s" data-ft="${o.tk}">${e(o.botao)}</button>`
  });
}

/** Constrói os indicadores e os cartões de detalhe, só com o que a pessoa pode ver. */
function rgConteudo() {
  const ind = [],
    sec = [];
  const indicador = (cor, ico, tk, n, titulo, sub) =>
    ind.push(modelo('capa/resumo-indicador', { cor, tk, tem: n ? ' tem' : '', numero: String(n), titulo, subtitulo: sub, icone: ic(ico, 26), classeNumero: n ? '' : ' zero' }));
  if (podeSecao('doc') && podeVer('docs')) {
    const L = S.docs.filter(d => d.est !== 'Obsoleto' && d.rev && d.rev <= add(30)).sort((a, b) => a.rev.localeCompare(b.rev)),
      venc = L.filter(d => d.rev < today).length;
    indicador('#3b5bdb', 'calendario', 'resumo', L.length, 'Documentos a rever', 'vencidos ou em 30 dias');
    sec.push(rgSecao({ cor: '#3b5bdb', ico: 'calendario', tk: 'docs', titulo: 'Documentos a rever', total: L.length, legenda: 'Revisão vencida ou a vencer em 30 dias', botao: 'Abrir Documentos',
      barra: rgBarra([['Vencidos', venc, '#e03131'], ['Em 30 dias', L.length - venc, '#f59f00']]), semItens: 'Nenhum documento a rever neste prazo.',
      itens: L.map(d => rgLinha('docs', d.cod + (d.tit ? ' · ' + d.tit : ''), 'Revisão em ' + fmt(d.rev) + (d.resp ? ' · ' + d.resp : ''), rgPrazo(d.rev))) }));
  }
  if (podeSecao('doc') && podeVer('plan')) {
    const L = S.tasks.filter(emAtraso).sort((a, b) => a.prazo.localeCompare(b.prazo)),
      d = t => rgDias(t.prazo);
    indicador('#f59f00', 'alerta', 'plan', L.length, 'Tarefas em atraso', 'no planeamento');
    sec.push(rgSecao({ cor: '#f59f00', ico: 'alerta', tk: 'plan', titulo: 'Tarefas em atraso', total: L.length, legenda: 'Planeamento: prazo já passou e a tarefa não está concluída', botao: 'Abrir Planeamento',
      barra: rgBarra([['Até 7 dias', L.filter(t => d(t) <= 7).length, '#f59f00'], ['8 a 30 dias', L.filter(t => d(t) > 7 && d(t) <= 30).length, '#f76707'], ['Mais de 30 dias', L.filter(t => d(t) > 30).length, '#e03131']]),
      semItens: 'Nenhuma tarefa em atraso.', itens: L.map(t => rgLinha('plan', t.tit, 'Prazo ' + fmt(t.prazo) + (t.resp ? ' · ' + t.resp : '') + (t.area ? ' · ' + t.area : ''), rgPrazo(t.prazo))) }));
  }
  if (podeSecao('maq') && podeVer('equ') && typeof EQ !== 'undefined' && EQ && !EQ.erro && EQ.equipamentos && typeof eqLinhas === 'function') {
    const L = [];
    EQ.equipamentos.filter(m => m.ativo).forEach(m => eqLinhas(m).filter(y => y.s === 'at').forEach(y => L.push({ m, y })));
    L.sort((a, b) => a.y.dd - b.y.dd);
    indicador('#e8890c', 'maquina', 'equ', L.length, 'Intervenções preventivas', 'de máquinas em atraso');
    sec.push(rgSecao({ cor: '#e8890c', ico: 'maquina', tk: 'equ', titulo: 'Intervenções preventivas de máquinas', total: L.length, legenda: 'Intervenção preventiva (plano) de máquinas ativas já passadas do prazo', botao: 'Abrir Máquinas',
      barra: rgBarra([['Até 7 dias', L.filter(x => -x.y.dd <= 7).length, '#f59f00'], ['8 a 30 dias', L.filter(x => -x.y.dd > 7 && -x.y.dd <= 30).length, '#f76707'], ['Mais de 30 dias', L.filter(x => -x.y.dd > 30).length, '#e03131']]),
      semItens: 'Nenhuma intervenção preventiva em atraso.', itens: L.map(x => rgLinha('equ', x.m.cod + (x.m.desc ? ' · ' + x.m.desc : ''), x.y.t + ' · devia ser feita em ' + fmt(x.y.nx), rgPrazo(x.y.nx))) }));
  }
  if (podeSecao('nc') && podeVer('nc') && RGE.nc) {
    const R = RGE.nc.registos.filter(n => !n.arquivada && !n.legado && ['Aberta', 'Atrasada'].includes(n.c.e)),
      A = [];
    RGE.nc.registos.filter(n => !n.arquivada && !n.legado && !String(n.c.e).startsWith('Fechada')).forEach(n => n.acoes.filter(a => a.e === 'Atrasada').forEach(a => A.push({ n, a })));
    R.sort((a, b) => (b.c.atraso || 0) - (a.c.atraso || 0));
    A.sort((x, y) => (y.a.atraso || 0) - (x.a.atraso || 0));
    indicador('#e11d48', 'escudo', 'nc_reg', R.length, 'NC em aberto', 'registos por fechar');
    indicador('#d6336c', 'alerta', 'nc_ac', A.length, 'Ações em atraso', 'nas não conformidades');
    const atrasadas = R.filter(n => n.c.e === 'Atrasada').length;
    sec.push(rgSecao({ cor: '#e11d48', ico: 'escudo', tk: 'nc_reg', titulo: 'Não conformidades em aberto', total: R.length, legenda: 'Registos ainda por fechar', botao: 'Abrir registos',
      barra: rgBarra([['No prazo', R.length - atrasadas, '#37b24d'], ['Atrasadas', atrasadas, '#e03131']]), semItens: 'Nenhuma não conformidade em aberto.',
      itens: R.map(n => rgLinha('nc_reg', n.ref + (n.descricao ? ' · ' + String(n.descricao).slice(0, 70) : ''), (n.tipo || 'NC') + ' · aberta em ' + fmt(n.dataAbertura), n.c.e === 'Atrasada' ? `<span class="rg-b mau">atrasada${n.c.atraso ? ' ' + n.c.atraso + ' d' : ''}</span>` : '<span class="rg-b ok">no prazo</span>')) }));
    sec.push(rgSecao({ cor: '#d6336c', ico: 'alerta', tk: 'nc_ac', titulo: 'Ações em atraso', total: A.length, legenda: 'Ações das não conformidades com o prazo ultrapassado', botao: 'Abrir ações', barra: '', semItens: 'Nenhuma ação em atraso.',
      itens: A.map(x => rgLinha('nc_ac', (x.a.desc ? String(x.a.desc).slice(0, 80) : 'Ação') , x.n.ref + (x.a.resp ? ' · ' + x.a.resp : '') + (x.a.prazo ? ' · prazo ' + fmt(x.a.prazo) : ''), x.a.prazo ? rgPrazo(x.a.prazo) : '<span class="rg-b mau">atrasada</span>')) }));
  }
  if (podeSecao('rmm') && podeVer('rmm') && RGE.rm) {
    const R = RGE.rm.resumo || {},
      c = R.contagem || {},
      ids = new Set(R.naoUtilizaveis || []),
      L = (RGE.rm.equipamentos || []).filter(x => ids.has(x.id)).sort((a, b) => (a.proxima || '').localeCompare(b.proxima || '') || String(a.codigo).localeCompare(String(b.codigo), 'pt', { numeric: true }));
    indicador('#37b24d', 'medicao', 'rm_pn', L.length, 'RMMs', 'vencidos ou sem verificação');
    sec.push(rgSecao({ cor: '#37b24d', ico: 'medicao', tk: 'rm_pn', titulo: 'RMMs que não podem ser usados', total: L.length, legenda: (R.sujeitos || 0) + ' RMMs sujeitos a verificação · aviso a ' + (R.avisoDias || 0) + ' dias', botao: 'Abrir RMM',
      barra: rgBarra([['Em dia', c['Em dia'] || 0, '#37b24d'], ['A vencer', (c['A vencer'] || 0) + (c['Urgente'] || 0), '#f59f00'], ['Vencidos', c['Vencido'] || 0, '#e03131'], ['Não conformes', c['Não conforme'] || 0, '#a61e4d'], ['Sem verificação', c['Sem verificação'] || 0, '#868e96']]),
      semItens: 'Todos os RMMs sujeitos a verificação podem ser usados.',
      itens: L.map(x => rgLinha('rm_pn', x.codigo + ' · ' + x.designacao, x.estado_cal + (x.proxima ? ' · validade ' + fmt(x.proxima) : ''), x.proxima && x.estado_cal === 'Vencido' ? rgPrazo(x.proxima) : `<span class="rg-b ${x.estado_cal === 'Sem verificação' ? 'neu' : 'mau'}">${e(x.estado_cal)}</span>`)) }));
  }

  if (podeSecao('sol') && podeVer('sol') && RGE.sol) {
    const L = RGE.sol.certs.filter(x => x.prazos && (x.se === 0 || x.si === 0)).sort((a, b) => String(a.nome).localeCompare(String(b.nome), 'pt')),
      k = RGE.sol.kpis;
    indicador('#a855f7', 'chama', 'sol_ce', k.ee + k.ie, 'Soldadura', 'certificados vencidos ou revalidações em atraso');
    sec.push(rgSecao({ cor: '#a855f7', ico: 'chama', tk: 'sol_ce', titulo: 'Soldadura: certificados em atraso', total: k.ee + k.ie, legenda: 'Certificados externos vencidos e revalidações internas em atraso', botao: 'Abrir Soldadura',
      barra: rgBarra([['Externos vencidos', k.ee, '#e03131'], ['Internas em atraso', k.ie, '#f76707'], ['A vencer', k.es + k.is, '#f59f00']]), semItens: 'Nenhum certificado vencido ou em atraso.',
      itens: L.map(x => rgLinha('sol_ce', x.nome, 'Nº ' + x.num + (x.codigo ? ' · ' + x.codigo : ''), `<span class="rg-b mau">${x.se === 0 ? 'externo vencido' : 'interno em atraso'}</span>`)) }));
  }
  if (podeSecao('ge') && podeVer('ge') && RGE.ge) {
    const ano = RGE.ge.ano,
      L = RGE.ge.indicadores.filter(i => i.ativo && i.serie && i.serie[String(ano)] && i.serie[String(ano)].e === 'n').sort((a, b) => a.num - b.num),
      k = RGE.ge.kpis;
    indicador('#14b8a6', 'alvo', 'ge_in', k.naoCumprem, 'Gestão Estratégica', 'indicadores que não cumprem a meta');
    sec.push(rgSecao({ cor: '#14b8a6', ico: 'alvo', tk: 'ge_in', titulo: 'Indicadores que não cumprem a meta', total: k.naoCumprem, legenda: 'Ano ' + ano + (k.eficacia == null ? '' : ' · eficácia do SGQ ' + k.eficacia + ' %'), botao: 'Abrir Indicadores',
      barra: rgBarra([['Cumprem', k.cumprem, '#37b24d'], ['Não cumprem', k.naoCumprem, '#e03131'], ['Sem dados', k.semDados, '#868e96'], ['A definir', k.aDefinir, '#adb5bd']]), semItens: 'Todos os indicadores com meta cumprem.',
      itens: L.map(i => rgLinha('ge_in', (i.num != null ? i.num + ' · ' : '') + i.nome, (i.processo ? i.processo + ' · ' : '') + 'ano ' + ano, '<span class="rg-b mau">não cumpre</span>')) }));
  }
  if (podeSecao('orc') && podeVer('orc') && RGE.orc) {
    const p = RGE.orc.painel,
      ids = new Set([...p.expirados, ...p.expirar]),
      L = RGE.orc.orcamentos.filter(o => ids.has(o.id)).sort((a, b) => String(a.validade).localeCompare(String(b.validade)));
    indicador('#ea580c', 'calculadora', 'orc_lt', L.length, 'Orçamentação', 'orçamentos a acabar a validade');
    sec.push(rgSecao({ cor: '#ea580c', ico: 'calculadora', tk: 'orc_lt', titulo: 'Orçamentos com a validade a acabar', total: L.length, legenda: 'Em elaboração ou enviados, com a validade acabada ou a acabar em ' + RGE.orc.diasAviso + ' dias', botao: 'Abrir Orçamentos',
      barra: rgBarra([['Validade acabada', p.expirados.length, '#e03131'], ['A acabar', p.expirar.length, '#f59f00']]), semItens: 'Nenhum orçamento com a validade a acabar.',
      itens: L.map(o => rgLinha('orc_lt', o.num + (o.rev ? ' rev. ' + o.rev : '') + (o.cliente ? ' · ' + o.cliente : ''), (o.obra || 'Sem obra') + ' · ' + o.estado + ' · válido até ' + fmt(o.validade), rgPrazo(o.validade))) }));
  }
  if (podeSecao('aut') && podeVer('aut') && RGE.aut) {
    const A = RGE.aut.prog.filter(x => String(x.estadoCalc).startsWith('Sem evid')).sort((a, b) => String(a.planeada).localeCompare(String(b.planeada))),
      E = RGE.aut.efic.filter(x => x.estadoCalc === 'Em atraso').sort((a, b) => String(a.prazo).localeCompare(String(b.prazo))),
      n = A.length + E.length;
    indicador('#2563eb', 'auditoria', 'aut_pn', n, 'Auditorias', 'auditorias e ações de eficácia em atraso');
    sec.push(rgSecao({ cor: '#2563eb', ico: 'auditoria', tk: 'aut_pn', titulo: 'Auditorias e eficácia em atraso', total: n, legenda: 'Auditorias planeadas para uma data passada, sem data de realização, e verificações de eficácia com o prazo ultrapassado', botao: 'Abrir Auditorias',
      barra: rgBarra([['Auditorias', A.length, '#e03131'], ['Eficácia', E.length, '#f76707']]), semItens: 'Nenhuma auditoria nem verificação de eficácia em atraso.',
      itens: A.map(x => rgLinha('aut_pn', 'Auditoria ' + x.cod, 'Planeada para ' + fmt(x.planeada) + (x.tipo ? ' · ' + x.tipo : ''), rgPrazo(x.planeada))).concat(E.map(x => rgLinha('aut_ef', 'Eficácia ' + x.ocorr, 'Prazo ' + fmt(x.prazo) + (x.resp ? ' · ' + x.resp : ''), rgPrazo(x.prazo)))) }));
  }
  if (podeSecao('dos') && podeVer('dos') && RGE.dos) {
    const L = RGE.dos.dossiers.filter(x => x.estado === 'Em preparação').sort((a, b) => String(a.num).localeCompare(String(b.num), 'pt', { numeric: true }));
    indicador('#b1835f', 'dossier', 'dos_lt', L.length, 'Dossiers', 'dossiers em preparação');
    sec.push(rgSecao({ cor: '#b1835f', ico: 'dossier', tk: 'dos_lt', titulo: 'Dossiers em preparação', total: L.length, legenda: 'Dossiers de obra ainda não emitidos', botao: 'Abrir Dossiers',
      barra: '', semItens: 'Nenhum dossier em preparação.',
      itens: L.map(x => rgLinha('dos_lt', x.num + ' rev. ' + x.rev + (x.obra ? ' · ' + x.obra : ''), (x.cli || 'Sem cliente') + (x.geradoEm ? ' · PDF gerado em ' + fmt(x.geradoEm.slice(0, 10)) : ' · ainda sem PDF'), '<span class="rg-b neu">em preparação</span>')) }));
  }
  return { ind, sec };
}

/** Pede ao servidor os dados de NC e RMM (no máximo 1 vez por minuto) e redesenha a página quando chegam. */
async function carregarResumoGeral() {
  if (!U || RGE.busy || Date.now() - RGE.t < 60000) return;
  RGE.busy = true;
  try {
    const p = [];
    if (podeSecao('maq') && podeVer('equ') && typeof carregarEqu === 'function') p.push(carregarEqu());
    if (podeSecao('nc') && podeVer('nc')) p.push(api('/api/nc/dados').then(r => r.json()).then(d => (RGE.nc = d)));
    if (podeSecao('rmm') && podeVer('rmm')) p.push(api('/api/rmm/dados').then(r => r.json()).then(d => (RGE.rm = d)));
    const pega = (mod, url, chave) => {
      if (podeSecao(mod) && podeVer(mod)) p.push(api(url).then(r => r.json()).then(d => (RGE[chave] = d)));
    };
    pega('sol', '/api/sol/dados', 'sol');
    pega('ge', '/api/ge/dados', 'ge');
    pega('orc', '/api/orc/dados', 'orc');
    pega('aut', '/api/aut/dados', 'aut');
    pega('dos', '/api/dos/dados', 'dos');
    await Promise.allSettled(p);
    RGE.t = Date.now();
    if (capaResumo && tab === 'capa') render();
  } catch (x) {
    /* fica com o que já existe */
  }
  RGE.busy = false;
}

/** Página «Resumo geral». Chamada por vCapa() quando capaResumo está ligado. */
function vResumoGeral() {
  const { ind, sec } = rgConteudo(),
    aCarregar = !RGE.t;
  return modelo('capa/resumo-geral', {
    data: fmt(today),
    indicadores: ind.join(''),
    vazio: aCarregar ? modelo('capa/resumo-a-carregar') : ind.length && sec.every(s => s.includes('rg-sem')) ? modelo('capa/resumo-tudo-ok') : '',
    secoes: sec.join('')
  });
}

/** Liga a página: botão «Voltar», cartões e linhas (abrem a aba com o filtro) e o pedido de dados. */
function ligarResumoGeral() {
  const v = document.getElementById('rg-voltar');
  if (v) v.onclick = () => ((capaResumo = false), render());
  document.querySelectorAll('.rg [data-ft]').forEach(b => (b.onclick = () => iniAbrir(b.dataset.ft, b.classList.contains('tem') || b.classList.contains('rg-r') || b.tagName === 'BUTTON')));
  carregarResumoGeral();
}
