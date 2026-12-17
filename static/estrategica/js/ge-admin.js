/* build:7 */
/* =====================================================================
   GESTÃO ESTRATÉGICA › Administração (módulo «geadm») — avisos, indicadores e metas, dados de base (cadastro), processos, objetivos, responsáveis e Reciclagem.
   Quem tem acesso à Gestão Estratégica define-se em Configurações › Utilizadores (nível de cada módulo + opções).
   ===================================================================== */

const geAdAbas = () => [['avisos', 'Avisos'], ['indicadores', 'Indicadores e metas'], ['dados', 'Dados de base'], ['processos', 'Processos'], ['objetivos', 'Objetivos'], ['pessoas', 'Responsáveis e Pessoas'], ['historico', 'Histórico de metas e cálculos'], ['fecho', 'Fecho do ano'], ['lixeira', 'Reciclagem']];

function geAdmin() {
  const abas = geAdAbas(),
    sub = abas.some(x => x[0] === geS.adSub) ? geS.adSub : 'avisos';
  const novo = { indicadores: ['geIndNovo', 'Novo indicador'], dados: ['geDdNovo', 'Novo dado de base'], processos: ['geProcNovo', 'Novo processo'], objetivos: ['geObjNovo', 'Novo objetivo'] }[sub];
  return modelo('estrategica/admin', {
    cabecalho: geCab('Administração', 'Avisos, cadastros com as suas ligações (indicadores → processos, dados de base → Pessoas, objetivos → indicadores) e Reciclagem.', novo && geAdEd() ? `<button class="p" data-ge="${novo[0]}">＋ ${novo[1]}</button>` : ''),
    abas: abas.map(([k, t]) => `<button role="tab" aria-selected="${sub === k}" data-ge="adSub" data-k="${k}">${t}</button>`).join(''),
    corpo: { avisos: geAdAvisos, indicadores: () => LP.corpo('ge_ad_in'), dados: () => LP.corpo('ge_ad_da'), processos: () => LP.corpo('ge_ad_pr'), objetivos: () => LP.corpo('ge_ad_ob'), pessoas: geAdPessoas, historico: geAdHistorico, fecho: () => `<p class="note">Fechar um ano «congela» os resultados, os dados de base e a revisão pela gestão desse ano: depois, só a administração do módulo os altera, e cada alteração fica na auditoria. Reabrir pede um motivo e também fica registado.</p>${LP.corpo('ge_ad_fe')}`, lixeira: vLix }[sub]()
  });
}
geA.adSub = d => {
  geS.adSub = d.k;
  geS.dest = null;
  geS.cfg = null;
  geS.lig = null;
  geS.hist = null;
  LIX = null;
  render();
};

// ---------------------------------------------------------------- avisos
function geAdAvisos() {
  if (geS.cfg === null) {
    geS.cfg = 'a';
    geGet('/api/ge/config')
      .then(r => {
        geS.cfg = r;
        if (tab === 'ge_ad') render();
      })
      .catch(x => toast(x.message, 'erro'));
  }
  if (geS.cfg === 'a') return '<div class="ge-vazio">A carregar…</div>';
  const c = geS.cfg,
    ed = geAdEd(),
    dis = ed ? '' : ' disabled';
  if (!geS.dest) geS.dest = [...(c.destinatariosIds || [])];
  const ck = (k, t) => `<label class="ck"><input type="checkbox" data-f="${k}"${c[k] ? ' checked' : ''}${dis}> ${t}</label>`;
  return modelo('estrategica/avisos', {
    quando: `Os avisos são criados à segunda-feira e no dia do mês escolhido, a partir das 07:00.`,
    tipos:
      ck('avisarDados', 'Dados de base por preencher (resumo para os destinatários)') +
      ck('avisarResponsaveis', 'Lembrar cada responsável dos <b>seus</b> dados e resultados por lançar') +
      ck('avisarResultados', 'Resultados de indicadores por lançar (cada responsável de indicador recebe os seus)') +
      ck('avisarIndicadores', 'Indicadores que não cumprem a meta') +
      ck('avisarRiscos', 'Riscos e oportunidades sem medida definida') +
      ck('avisarRevisao', 'Aproximação da revisão pela gestão'),
    destinatarios: geDestHtml(ed),
    revisao: `<div class="f">${geF('Dia do mês para lembrar os dados (1 a 28)', 'diaDados', c.diaDados, { type: 'number', dis: !ed, extra: ' min="1" max="28"' })}${geF('Data da próxima revisão pela gestão', 'revisaoData', c.revisaoData, { type: 'date', dis: !ed })}${geF('Avisar quantos dias antes', 'revisaoDias', c.revisaoDias, { type: 'number', dis: !ed, extra: ' min="0" max="365"' })}</div>`,
    ativos: c.alertasAtivos ? 'checked' : '',
    desativar: ed ? '' : ' disabled',
    ultimo: c.ultimoAlerta ? `Último dia em que foram criados avisos: ${e(c.ultimoAlerta)}.` : 'Ainda não foram criados avisos.',
    botoes: ed ? '<div class="bar"><button class="p" data-ge="cfgOk">Guardar</button><button class="s" data-ge="avisosJa">Criar os avisos agora</button><button class="s" data-ge="prev">Ver o resumo de hoje</button></div>' : '<div class="bar"><button class="s" data-ge="prev">Ver o resumo de hoje</button></div>'
  });
}
geA.cfgOk = async () => {
  const o = geLer('#ge-fcfg');
  const dest = geS.dest || [];
  await geEnviar('PUT', '/api/ge/config', { ...o, diaDados: +o.diaDados, revisaoDias: +o.revisaoDias, destinatariosIds: dest });
  toast('Configuração guardada.');
  geS.cfg = null;
  geS.dest = null;
  await geCarregar();
};
geA.avisosJa = async () => {
  const r = await geEnviar('POST', '/api/ge/alertas/enviar', {});
  toast(r.criadas + ' aviso(s) criado(s) nas Notificações.');
};
geA.prev = async () => {
  const r = await geGet('/api/ge/alertas/previsao');
  geDlg(modelo('estrategica/resumo-dia', { n: r.n + (r.n === 1 ? ' aviso' : ' avisos'), destinatarios: r.destinatarios.length ? e(r.destinatarios.join(', ')) : '<b>ninguém ainda</b> (é preciso uma conta ligada a uma Pessoa)', texto: e(r.texto || 'Nada pede atenção hoje.') }), 'geadm');
};

/** Destinatários: etiquetas das pessoas escolhidas + caixa de busca; clicar numa sugestão (ou Enter) adiciona, × retira. */
function geDestHtml(ed) {
  const L = geS.cfg.pessoas || [],
    nome = id => (L.find(p => p.id === id) || {}).nome || '#' + id;
  const chips = (geS.dest || []).map(id => `<span class="ge-chip">${e(nome(id))}${ed ? `<button type="button" class="ge-chip-x" data-ge="destX" data-id="${id}" title="Retirar" aria-label="Retirar ${e(nome(id))}">×</button>` : ''}</span>`).join('');
  return `<div class="ge-chips" id="ge-dest-chips">${chips || '<span class="note">Ninguém escolhido: recebem as contas que editam ou administram o módulo.</span>'}</div>
    ${ed ? '<input type="search" id="ge-destq" data-gei="destq" placeholder="Escreva para procurar uma pessoa e clique para adicionar…" autocomplete="off"><div class="ge-sug" id="ge-dest-sug" hidden></div>' : ''}`;
}
const geDestRepintar = () => {
  const c = $('#ge-dest-chips');
  if (c) c.outerHTML = geDestHtml(geAdEd()).split('\n')[0];
  geDestSug();
};
function geDestSug() {
  const q = geSem(($('#ge-destq') || {}).value || '').trim(),
    box = $('#ge-dest-sug');
  if (!box) return;
  const L = (geS.cfg.pessoas || []).filter(p => !(geS.dest || []).includes(p.id) && (!q || geSem(p.nome + ' ' + (p.cargo || '')).includes(q))).slice(0, 12);
  box.hidden = !L.length || document.activeElement !== $('#ge-destq');
  box.innerHTML = L.map(p => `<button type="button" class="ge-sug-op" data-ge="destAdd" data-id="${p.id}">${e(p.nome)}${p.cargo ? `<small>${e(p.cargo)}</small>` : ''}</button>`).join('');
}
document.addEventListener('input', ev => ev.target.dataset && ev.target.dataset.gei === 'destq' && geDestSug());
document.addEventListener('focusin', ev => ev.target.id === 'ge-destq' && geDestSug());
document.addEventListener('mousedown', ev => {
  const b = $('#ge-dest-sug');
  if (b && !ev.target.closest('#ge-dest-sug') && ev.target.id !== 'ge-destq') b.hidden = true;
});
document.addEventListener('keydown', ev => {
  if (ev.target.id !== 'ge-destq') return;
  if (ev.key === 'Enter') {
    ev.preventDefault();
    const o = document.querySelector('#ge-dest-sug .ge-sug-op');
    if (o) geA.destAdd({ id: o.dataset.id });
  } else if (ev.key === 'Escape') $('#ge-dest-sug').hidden = true;
});
geA.destAdd = d => {
  if (!geS.dest.includes(+d.id)) geS.dest.push(+d.id);
  $('#ge-destq').value = '';
  geDestRepintar();
  $('#ge-destq').focus();
};
geA.destX = d => {
  geS.dest = geS.dest.filter(x => x !== +d.id);
  geDestRepintar();
};

// ---------------------------------------------------------------- listas de cadastro
const geBt = (acao, id, tx) => `<button class="s" data-ge="${acao}" data-id="${e(id)}">${tx}</button>`;
const geAtivoChip = a => (a ? '<span class="ge-c c">Ativo</span>' : '<span class="ge-c s">Inativo</span>');

LP.criar({
  id: 'ge_ad_in', pg: 'geadin', nome: 'Gestao_Estrategica_cadastro_indicadores', un: 'indicadores', un1: 'indicador', fixa: 'nome', busca: 'Pesquisar (nº, indicador ou processo…)',
  chave: x => x.id, base: () => (geS.d ? geS.d.indicadores : []), pesq: x => [x.num, x.nome, x.processo, x.resp].join(' '),
  linha: x => `data-ge="geIndEd" data-id="${x.id}"`, ordem: L => L.sort((a, b) => a.ordem - b.ordem),
  pilulas: [['t', 'Todos', () => true], ['a', 'Ativos', x => x.ativo], ['i', 'Inativos', x => !x.ativo], ['m', 'Meta a definir', x => !x.sentido], ['r', 'Sem responsável', x => x.ativo && !x.pessoaId]],
  filtros: [{ k: 'pr', todos: 'Todos os processos', opcoes: () => geProcOpc(), teste: (x, v) => String(x.processoId) === v }],
  colunas: {
    num: { rot: 'Nº', v: x => x.num, cel: x => `<b>${e(x.num)}</b>` },
    nome: { rot: 'Indicador', v: x => x.nome, cel: x => `<b>${e(x.nome)}</b>${x.formulaTxt ? `<small>${e(x.formulaTxt)}</small>` : ''}` },
    proc: { rot: 'Processo', v: x => x.processo, cel: x => e(x.processo) },
    resp: { rot: 'Responsável', v: x => x.resp, cel: x => (x.resp ? e(x.resp) : '<span class="note">sem responsável</span>') },
    meta: { rot: 'Meta', v: x => x.meta, cel: x => e(geMeta(x)) },
    monit: { rot: 'Monitorização', v: x => x.monit, cel: x => e(x.monit) },
    tipo: { rot: 'Origem', v: x => +x.calculado, cel: x => (x.calculado ? 'Calculado' : 'Preenchido à mão') },
    est: { rot: 'Situação', v: x => +x.ativo, cel: x => geAtivoChip(x.ativo) },
    acoes: { rot: 'Ações', acao: true, cel: x => geBt('geIndEd', x.id, geAdEd() ? 'Editar' : 'Ver') }
  },
  defeito: ['num', 'nome', 'proc', 'resp', 'meta', 'monit', 'tipo', 'est', 'acoes']
});
LP.criar({
  id: 'ge_ad_da', pg: 'geadda', nome: 'Gestao_Estrategica_cadastro_dados_de_base', un: 'dados de base', un1: 'dado de base', fixa: 'desc', busca: 'Pesquisar (dado ou responsável…)',
  chave: x => x.chave, base: () => (geS.d ? geS.d.dados : []), pesq: x => [x.descricao, x.resp].join(' '),
  linha: x => `data-ge="geDdEd" data-id="${e(x.chave)}"`, ordem: L => L.sort((a, b) => a.ordem - b.ordem),
  pilulas: [['t', 'Todos', () => true], ['a', 'Ativos', x => x.ativo], ['i', 'Inativos', x => !x.ativo], ['s', 'Sem pessoa ligada', x => !x.pessoaId]],
  filtros: [{ k: 'rp', todos: 'Todos os responsáveis', opcoes: b => [...new Set(b.map(x => x.resp).filter(Boolean))].sort().map(r => [r, r]), teste: (x, v) => x.resp === v }],
  colunas: {
    desc: { rot: 'Dado de base', v: x => x.descricao, cel: x => `<b>${e(x.descricao)}</b><small>${e(x.chave)}</small>` },
    resp: { rot: 'Responsável', v: x => x.resp, cel: x => (x.pessoaId ? e(x.resp) : x.resp ? `${e(x.resp)} <small>sem pessoa ligada</small>` : '<span class="note">sem responsável</span>') },
    unid: { rot: 'Unidade', v: x => x.unidade, cel: x => e(x.unidade) },
    tipo: { rot: 'No ano', v: x => x.tipo, cel: x => (x.tipo === 'a' ? 'Média' : 'Soma') },
    freq: { rot: 'Periodicidade', v: x => x.freq, cel: x => e(GE_FREQ[x.freq] || '') },
    est: { rot: 'Situação', v: x => +x.ativo, cel: x => geAtivoChip(x.ativo) },
    acoes: { rot: 'Ações', acao: true, cel: x => geBt('geDdEd', x.chave, geAdEd() ? 'Editar' : 'Ver') }
  },
  defeito: ['desc', 'resp', 'unid', 'tipo', 'freq', 'est', 'acoes']
});
LP.criar({
  id: 'ge_ad_pr', pg: 'geadpr', nome: 'Gestao_Estrategica_processos', un: 'processos', un1: 'processo', fixa: 'nome', busca: 'Pesquisar processo…',
  chave: x => x.id, base: () => (geS.d ? geS.d.processos : []), pesq: x => x.nome,
  linha: x => `data-ge="geProcEd" data-id="${x.id}"`, ordem: L => L.sort((a, b) => a.ordem - b.ordem),
  pilulas: [['t', 'Todos', () => true], ['a', 'Ativos', x => x.ativo], ['i', 'Inativos', x => !x.ativo]],
  colunas: {
    nome: { rot: 'Processo', v: x => x.nome, cel: x => `<b>${e(x.nome)}</b>` },
    n: { rot: 'Indicadores ativos', v: x => geNInd(x), cel: x => geNInd(x) },
    est: { rot: 'Situação', v: x => +x.ativo, cel: x => geAtivoChip(x.ativo) },
    acoes: { rot: 'Ações', acao: true, cel: x => geBt('geProcEd', x.id, geAdEd() ? 'Editar' : 'Ver') }
  },
  defeito: ['nome', 'n', 'est', 'acoes']
});
const geNInd = p => geS.d.indicadores.filter(i => i.ativo && i.processoId === p.id).length;
LP.criar({
  id: 'ge_ad_ob', pg: 'geadob', nome: 'Gestao_Estrategica_objetivos', un: 'objetivos', un1: 'objetivo', fixa: 'texto', busca: 'Pesquisar objetivo…',
  chave: x => x.id, base: () => (geS.d ? geS.d.objetivos : []), pesq: x => x.texto,
  linha: x => `data-ge="geObjEd" data-id="${x.id}"`, ordem: L => L.sort((a, b) => a.ordem - b.ordem),
  pilulas: [['t', 'Todos', () => true]],
  colunas: {
    texto: { rot: 'Objetivo', v: x => x.texto, cel: x => `<b>${e(x.texto)}</b>` },
    ind: { rot: 'Indicador ligado', v: x => x.num, cel: x => { const i = geInd(x.indId); return i ? e(i.num + ' · ' + i.nome) : '—'; } },
    acoes: { rot: 'Ações', acao: true, cel: x => geBt('geObjEd', x.id, geAdEd() ? 'Editar' : 'Ver') + (geAdEd() ? ' ' + geBt('geObjApagar', x.id, 'Apagar').replace('class="s"', 'class="s perigo"') : '') }
  },
  defeito: ['texto', 'ind', 'acoes']
});

const geAtivoCk = v => `<label class="ck w"><input type="checkbox" data-f="ativo"${v ? ' checked' : ''}${geAdEd() ? '' : ' disabled'}> Ativo</label>`;
const geRodape = (gravar, id) => `<div class="bar ge-fim"><span class="sp"></span><button class="s" data-ge="fechar">Fechar</button>${geAdEd() ? `<button class="p" data-ge="${gravar}" data-id="${e(id == null ? '' : id)}">Guardar</button>` : ''}</div>`;
const geSalvou = async () => {
  geS.hist = null; // o histórico de alterações volta a ser pedido ao servidor
  toast('Guardado.');
  geFechar();
  await geCarregar();
};

// ---- indicadores
const GE_CALCULOS = [['', 'Preenchido à mão (sem fórmula)'], ['r', 'Razão: A ÷ B × multiplicador'], ['a', 'Média de um dado de base'], ['s', 'Soma de um dado de base'], ['m', 'Rentabilidade (orçado − custo) ÷ orçado × 100'],
  ['v', 'Crescimento do volume de negócios'], ['c', 'Carteira de encomendas (meses de faturação)'], ['h', 'Horas de formação por colaborador']];
const geCalcLinha = (v, dis) => {
  const dd = [['', '— escolha —'], ...geS.d.dados.map(x => [x.chave, x.descricao])],
    c = v.calculo || { tipo: '', a: '', b: '', mult: '' };
  return `<div class="w ge-calc"><b>Como se calcula</b>
    ${geSel('Tipo de cálculo', 'ctipo', GE_CALCULOS, c.tipo, { dis, w: 1 }).replace('<select', '<select data-gec="indCalc"')}
    <div class="f"><span class="ge-cc ge-cc-a">${geSel('Dado A', 'ca', dd, c.a, { dis })}</span><span class="ge-cc ge-cc-b">${geSel('Dado B (divisor)', 'cb', dd, c.b, { dis })}</span><span class="ge-cc ge-cc-m">${geF('Multiplicador', 'cmult', c.mult === '' ? '' : String(c.mult), { dis, ph: '100 para %' })}</span></div>
    <p class="note ge-cc-nota"></p></div>`;
};
geC.indCalc = () => {
  const t = (document.querySelector('#ge-fri [data-f=ctipo]') || {}).value || '';
  document.querySelectorAll('#ge-fri .ge-cc-a').forEach(x => (x.hidden = !['r', 'a', 's'].includes(t)));
  document.querySelectorAll('#ge-fri .ge-cc-b, #ge-fri .ge-cc-m').forEach(x => (x.hidden = t !== 'r'));
  const n = document.querySelector('#ge-fri .ge-cc-nota');
  if (n) n.textContent = t === '' ? 'Os resultados lançam-se à mão na ficha do indicador.' : 'O resultado de cada mês passa a vir dos dados de base. Mudar o cálculo muda o resultado de todos os anos; fica registado no histórico.';
};
function geIndForm(i) {
  const v = i || { num: '', nome: '', processoId: '', pessoaId: '', sentido: '', meta: '', unidade: '', monit: 'M', nota: '', ativo: true, calculo: null },
    dis = !geAdEd();
  geDlg(
    `<h2>${i ? 'Indicador ' + e(i.num) : 'Novo indicador'}</h2>
    <div class="f" id="ge-fri">${geF('Nº', 'num', v.num, { type: 'number', dis: dis || !!i, ph: 'automático' })}${geSel('Processo', 'processoId', [['', '— escolha —'], ...geProcOpc()], v.processoId, { ob: 1, dis })}
      <label class="w">Indicador *<input data-f="nome" value="${e(v.nome)}"${dis ? ' disabled' : ''}></label>
      ${geSel('Responsável (Pessoa)', 'pessoaId', gePessoasOpc(v.pessoaId), v.pessoaId || '', { dis })}
      ${geSel('Meta', 'sentido', GE_SENTIDOS, v.sentido, { dis })}${geF('Valor da meta', 'meta', geVal(v.meta), { dis })}${geF('Unidade', 'unidade', v.unidade, { dis, ph: '%, h, €…' })}
      ${geSel('Monitorização', 'monit', [['M', 'Mensal'], ['T', 'Trimestral'], ['S', 'Semestral'], ['A', 'Anual']], v.monit, { dis })}
      ${geCalcLinha(v, dis)}
      <label class="w">Nota (lacunas, observações)<textarea data-f="nota" rows="2"${dis ? ' disabled' : ''}>${e(v.nota)}</textarea></label>
      ${i ? `<label class="w">Motivo da alteração da meta ou do cálculo (fica no histórico)<input data-f="motivo" maxlength="200"${dis ? ' disabled' : ''}></label>` : ''}${geAtivoCk(v.ativo)}</div>
    <p class="note">Sem sentido de meta, o indicador fica «a definir». O responsável lança os resultados do indicador e recebe o aviso quando falta lançar um mês. Indicadores apagados não existem: desative-os (o histórico mantém-se).</p>${geRodape('geIndOk', i ? i.id : '')}`,
    'geadm'
  );
  geC.indCalc();
}
geA.geIndNovo = () => geIndForm(null);
geA.geIndEd = d => geIndForm(geInd(+d.id));
geA.geIndOk = async d => {
  const f = geLer('#ge-fri'),
    meta = geNum(f.meta),
    mult = geNum(f.cmult);
  if (!f.nome.trim()) return toast('Escreva o nome do indicador.', 'erro');
  if (!f.processoId) return toast('Escolha o processo.', 'erro');
  if (f.sentido && (meta == null || Number.isNaN(meta))) return toast('Escreva o valor da meta (um número).', 'erro');
  if (f.ctipo === 'r' && (!f.ca || !f.cb)) return toast('Na razão escolha o dado A e o dado B.', 'erro');
  if (['a', 's'].includes(f.ctipo) && !f.ca) return toast('Escolha o dado de base.', 'erro');
  if (f.ctipo === 'r' && f.cmult.trim() && (Number.isNaN(mult) || !(mult > 0))) return toast('O multiplicador tem de ser um número maior que zero.', 'erro');
  const corpo = { nome: f.nome, processoId: +f.processoId, pessoaId: f.pessoaId ? +f.pessoaId : null, sentido: f.sentido, meta: f.sentido ? meta : null, unidade: f.unidade, monit: f.monit, nota: f.nota,
    ativo: f.ativo, num: f.num ? +f.num : null, motivo: f.motivo || '', calculo: { tipo: f.ctipo, a: f.ca, b: f.cb, mult: mult == null || Number.isNaN(mult) ? 1 : mult } };
  if (d.id) {
    const i = geInd(+d.id),
      c0 = i.calculo || {},
      mudouCalc = (c0.tipo || '') !== f.ctipo || (f.ctipo === 'r' && (c0.a !== f.ca || c0.b !== f.cb || Number(c0.mult) !== corpo.calculo.mult)) || (['a', 's'].includes(f.ctipo) && c0.a !== f.ca);
    if (mudouCalc && !(await confirmar('Mudar o cálculo muda o resultado de TODOS os anos deste indicador. A alteração fica registada no histórico. Continuar?', { ok: 'Mudar o cálculo' }))) return;
    await geEnviar('PUT', '/api/ge/indicadores/' + d.id, corpo);
  } else await geEnviar('POST', '/api/ge/indicadores', corpo);
  await geSalvou();
};

// ---- dados de base
function geDdForm(x) {
  const v = x || { descricao: '', unidade: '', pessoaId: '', respTexto: '', tipo: 's', freq: 'M', ordem: '', ativo: true },
    dis = !geAdEd();
  geDlg(
    `<h2>${x ? 'Dado de base' : 'Novo dado de base'}</h2>
    <div class="f" id="ge-fri"><label class="w">Descrição *<input data-f="descricao" value="${e(v.descricao)}"${dis ? ' disabled' : ''}></label>
      ${geF('Unidade', 'unidade', v.unidade, { dis, ph: '€, h, nº…' })}${geSel('Responsável (Pessoa)', 'pessoaId', gePessoasOpc(v.pessoaId), v.pessoaId || '', { dis })}
      ${geF('Responsável em texto (se não houver Pessoa)', 'respTexto', v.respTexto, { dis })}
      ${geSel('Valor do ano', 'tipo', [['s', 'Soma dos meses'], ['a', 'Média dos meses']], v.tipo, { dis })}${geSel('Periodicidade', 'freq', Object.entries(GE_FREQ), v.freq, { dis })}
      ${geF('Ordem', 'ordem', v.ordem, { type: 'number', dis })}${geAtivoCk(v.ativo)}</div>
    <p class="note">Só o responsável (a Pessoa ligada ao utilizador) preenche este dado, salvo quem tenha «preencher os dados de qualquer responsável». Um dado usado no cálculo de um indicador não pode ser desativado.</p>${geRodape('geDdOk', x ? x.chave : '')}`,
    'geadm'
  );
}
geA.geDdNovo = () => geDdForm(null);
geA.geDdEd = d => geDdForm(geS.d.dados.find(z => z.chave === d.id));
geA.geDdOk = async d => {
  const f = geLer('#ge-fri');
  if (!f.descricao.trim()) return toast('Escreva a descrição.', 'erro');
  const corpo = { descricao: f.descricao, unidade: f.unidade, pessoaId: f.pessoaId ? +f.pessoaId : null, respTexto: f.respTexto, tipo: f.tipo, freq: f.freq, ordem: f.ordem ? +f.ordem : null, ativo: f.ativo };
  if (d.id) await geEnviar('PUT', '/api/ge/dados-def/' + encodeURIComponent(d.id), corpo);
  else await geEnviar('POST', '/api/ge/dados-def', corpo);
  await geSalvou();
};

// ---- processos
function geProcForm(p) {
  geDlg(`<h2>${p ? 'Processo' : 'Novo processo'}</h2><div class="f" id="ge-fri"><label class="w">Nome *<input data-f="nome" value="${e(p ? p.nome : '')}"${geAdEd() ? '' : ' disabled'}></label>${geAtivoCk(p ? p.ativo : true)}</div>${geRodape('geProcOk', p ? p.id : '')}`, 'geadm');
}
geA.geProcNovo = () => geProcForm(null);
geA.geProcEd = d => geProcForm(geS.d.processos.find(z => z.id === +d.id));
geA.geProcOk = async d => {
  const f = geLer('#ge-fri');
  if (!f.nome.trim()) return toast('Escreva o nome do processo.', 'erro');
  if (d.id) await geEnviar('PUT', '/api/ge/processos/' + d.id, { nome: f.nome, ativo: f.ativo });
  else await geEnviar('POST', '/api/ge/processos', { nome: f.nome, ativo: true });
  await geSalvou();
};

// ---- objetivos
function geObjForm(o) {
  const dis = !geAdEd();
  geDlg(
    `<h2>${o ? 'Objetivo' : 'Novo objetivo'}</h2><div class="f" id="ge-fri"><label class="w">Objetivo *<input data-f="texto" value="${e(o ? o.texto : '')}"${dis ? ' disabled' : ''}></label>
    ${geSel('Indicador ligado', 'indId', [['', '— escolha —'], ...geS.d.indicadores.filter(i => i.ativo).map(i => [i.id, i.num + ' · ' + i.nome])], o ? o.indId : '', { ob: 1, dis })}</div>${geRodape('geObjOk', o ? o.id : '')}`,
    'geadm'
  );
}
geA.geObjNovo = () => geObjForm(null);
geA.geObjEd = d => geObjForm(geS.d.objetivos.find(z => z.id === +d.id));
geA.geObjOk = async d => {
  const f = geLer('#ge-fri');
  if (!f.texto.trim()) return toast('Escreva o objetivo.', 'erro');
  if (!f.indId) return toast('Escolha o indicador.', 'erro');
  const corpo = { texto: f.texto, indId: +f.indId };
  if (d.id) await geEnviar('PUT', '/api/ge/objetivos/' + d.id, corpo);
  else await geEnviar('POST', '/api/ge/objetivos', corpo);
  await geSalvou();
};
geA.geObjApagar = async d => {
  if (!(await confirmar('Apagar este objetivo? Vai para a Reciclagem.', { perigo: true, ok: 'Apagar' }))) return;
  await geEnviar('DELETE', '/api/ge/objetivos/' + d.id);
  toast('Enviado para a Reciclagem.');
  await geCarregar();
};

// ---------------------------------------------------------------- responsáveis e pessoas
function geAdPessoas() {
  if (geS.lig == null) {
    geS.lig = 'a';
    geGet('/api/ge/por-ligar')
      .then(r => {
        geS.lig = r;
        if (tab === 'ge_ad') render();
      })
      .catch(x => toast(x.message, 'erro'));
  }
  if (geS.lig === 'a') return '<div class="ge-vazio">A carregar…</div>';
  const L = geS.lig,
    ed = geAdEd(),
    opc = (sug) => `<option value="">— escolha —</option>${L.pessoas.map(p => `<option value="${p.id}"${p.id === sug ? ' selected' : ''}>${e(p.nome)}</option>`).join('')}`;
  const linhas = (lista, at, rot) => lista.map(x => `<tr><td>${rot(x)}</td><td>${e(x.resp || '—')}</td><td><select ${at}="${e(x.chave || x.id)}"${ed ? '' : ' disabled'}>${opc(x.sugestao)}</select></td></tr>`).join('');
  const vazio = !L.dados.length && !L.itens.length;
  return modelo('estrategica/ligar', {
    aviso: vazio ? 'Todos os dados de base e riscos já estão ligados a uma Pessoa do cadastro.' : 'Os responsáveis vindos do programa anterior estão só em texto. Ligue cada um a uma Pessoa do cadastro: é assim que cada responsável vê e preenche os seus dados e recebe os avisos. As sugestões vêm do nome ou do cargo.',
    botoes: ed && !vazio ? '<div class="bar"><button class="s" data-ge="ligAuto">Ligar automaticamente os que têm correspondência única</button><button class="p" data-ge="ligOk">Guardar ligações</button></div>' : '',
    dados: linhas(L.dados, 'data-gld', x => e(x.descricao)) || '<tr><td colspan="3" class="ge-vazio">Nada por ligar.</td></tr>',
    itens: linhas(L.itens, 'data-gli', x => `<b>${e(x.ref)}</b> ${e(x.descricao)}`) || '<tr><td colspan="3" class="ge-vazio">Nada por ligar.</td></tr>'
  });
}
geA.ligAuto = async () => {
  const r = await geEnviar('POST', '/api/ge/ligar-auto', {});
  toast(r.ligados + ' ligação(ões) feita(s).');
  geS.lig = null;
  await geCarregar();
};
geA.ligOk = async () => {
  const dados = [...document.querySelectorAll('#ge-lig-d select')].filter(s => s.value).map(s => ({ chave: s.dataset.gld, pessoaId: +s.value })),
    itens = [...document.querySelectorAll('#ge-lig-i select')].filter(s => s.value).map(s => ({ id: +s.dataset.gli, pessoaId: +s.value }));
  if (!dados.length && !itens.length) return toast('Escolha pelo menos uma Pessoa.', 'erro');
  await geEnviar('PUT', '/api/ge/ligar', { dados, itens });
  toast('Ligações guardadas.');
  geS.lig = null;
  await geCarregar();
};

// ---------------------------------------------------------------- histórico de metas e cálculos
LP.criar({
  id: 'ge_ad_hi', pg: 'geadhi', nome: 'Gestao_Estrategica_historico_metas_calculos', un: 'alterações', un1: 'alteração', fixa: 'quando', busca: 'Pesquisar (indicador, campo, quem…)',
  chave: x => x.id, base: () => (Array.isArray(geS.hist) ? geS.hist : []), pesq: x => [x.num, x.indicador, x.campo, x.antes, x.depois, x.por, x.motivo].join(' '),
  ordem: L => L.sort((a, b) => b.id - a.id),
  pilulas: [['t', 'Todas', () => true], ['m', 'Metas', x => ['meta', 'sentido', 'unidade'].includes(x.campo)], ['c', 'Cálculos', x => ['cálculo', 'monitorização'].includes(x.campo)], ['o', 'Outras', x => !['meta', 'sentido', 'unidade', 'cálculo', 'monitorização'].includes(x.campo)]],
  filtros: [{ k: 'in', todos: 'Todos os indicadores', opcoes: b => [...new Map(b.map(x => [String(x.indId), x.num + ' · ' + x.indicador])).entries()].sort((a, b) => parseInt(a[1]) - parseInt(b[1])), teste: (x, v) => String(x.indId) === v }],
  colunas: {
    quando: { rot: 'Quando', v: x => x.em, cel: x => e(geDataHora(x.em)) },
    ind: { rot: 'Indicador', v: x => x.num, cel: x => `<b>${e(x.num)}</b> · ${e(x.indicador)}` },
    campo: { rot: 'Campo', v: x => x.campo, cel: x => e(x.campo) },
    antes: { rot: 'Antes', v: x => x.antes, cel: x => e(x.antes || '—') },
    depois: { rot: 'Depois', v: x => x.depois, cel: x => e(x.depois || '—') },
    por: { rot: 'Quem', v: x => x.por, cel: x => e(x.por) },
    motivo: { rot: 'Motivo', v: x => x.motivo, cel: x => e(x.motivo || '') }
  },
  defeito: ['quando', 'ind', 'campo', 'antes', 'depois', 'por', 'motivo']
});
function geAdHistorico() {
  if (geS.hist == null) {
    geS.hist = 'a';
    geGet('/api/ge/historico')
      .then(r => {
        geS.hist = r.linhas;
        if (tab === 'ge_ad') render();
      })
      .catch(x => toast(x.message, 'erro'));
  }
  if (geS.hist === 'a') return '<div class="ge-vazio">A carregar…</div>';
  return '<p class="note">Tudo o que mudou nas metas, nos cálculos (fórmulas), nos responsáveis e na situação dos indicadores: quem, quando, antes e depois. Não se edita nem se apaga. Serve de prova nas auditorias.</p>' + LP.corpo('ge_ad_hi');
}

// ---- fecho do ano
LP.criar({
  id: 'ge_ad_fe', pg: 'geadfe', nome: 'Gestao_Estrategica_fecho_do_ano', un: 'anos', un1: 'ano', fixa: 'ano', busca: 'Pesquisar ano…',
  chave: x => x.ano, base: () => (geS.d ? geS.d.anos.map(a => ({ ano: a, f: geS.d.fechos[String(a)] || null })) : []), pesq: x => [x.ano, x.f ? 'fechado ' + x.f.por + ' ' + x.f.nota : 'aberto'].join(' '),
  ordem: L => L.sort((a, b) => b.ano - a.ano),
  pilulas: [['t', 'Todos', () => true], ['a', 'Abertos', x => !x.f], ['f', 'Fechados', x => !!x.f]],
  colunas: {
    ano: { rot: 'Ano', v: x => x.ano, cel: x => `<b>${x.ano}</b>` },
    est: { rot: 'Situação', v: x => +!!x.f, cel: x => (x.f ? '<span class="ge-c n">🔒 Fechado</span>' : '<span class="ge-c c">Aberto</span>') },
    por: { rot: 'Fechado por', v: x => (x.f ? x.f.por : ''), cel: x => (x.f ? e(x.f.por) : '') },
    em: { rot: 'Fechado em', v: x => (x.f ? x.f.em : ''), cel: x => (x.f ? e(geDataHora(x.f.em)) : '') },
    nota: { rot: 'Nota', v: x => (x.f ? x.f.nota : ''), cel: x => (x.f ? e(x.f.nota) : '') },
    acoes: { rot: 'Ações', acao: true, cel: x => (geAdEd() ? (x.f ? geBt('geReabrir', x.ano, 'Reabrir') : geBt('geFechar', x.ano, 'Fechar o ano')) : '') }
  },
  defeito: ['ano', 'est', 'por', 'em', 'nota', 'acoes']
});
geA.geFechar = d => {
  geDlg(
    `<h2>Fechar o ano ${e(d.id)}</h2><p class="note">Depois de fechado, só a administração altera os resultados, os dados de base e a revisão pela gestão de ${e(d.id)}. Pode reabrir a qualquer momento.</p>
    <div class="f" id="ge-fri"><label class="w">Nota (opcional)<input data-f="nota" maxlength="500" placeholder="Ex.: revisão pela gestão realizada em 15/01"></label></div>
    <div class="bar ge-fim"><span class="sp"></span><button class="s" data-ge="fechar">Cancelar</button><button class="p" data-ge="geFecharOk" data-id="${e(d.id)}">Fechar o ano</button></div>`,
    'ge'
  );
};
geA.geFecharOk = async d => {
  await geEnviar('POST', '/api/ge/fecho', { ano: +d.id, nota: geLer('#ge-fri').nota });
  await geSalvou();
};
geA.geReabrir = d => {
  geDlg(
    `<h2>Reabrir o ano ${e(d.id)}</h2><p class="note">Explique porque se reabre (fica registado na auditoria).</p>
    <div class="f" id="ge-fri"><label class="w">Motivo *<input data-f="motivo" maxlength="500"></label></div>
    <div class="bar ge-fim"><span class="sp"></span><button class="s" data-ge="fechar">Cancelar</button><button class="p" data-ge="geReabrirOk" data-id="${e(d.id)}">Reabrir</button></div>`,
    'ge'
  );
};
geA.geReabrirOk = async d => {
  const m = geLer('#ge-fri').motivo.trim();
  if (!m) return toast('Escreva o motivo.', 'erro');
  await geEnviar('POST', '/api/ge/reabrir', { ano: +d.id, motivo: m });
  await geSalvou();
};
