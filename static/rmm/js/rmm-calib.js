/* build:22 */
/* =====================================================================
   RMM › CALIBRAÇÕES — lista, escolha do RMM, editor (leituras e resultado calculado enquanto se escreve), conclusão e impressão.
   O cálculo é o mesmo do servidor (sgq/rmm/calculo.py); o servidor volta a calcular ao guardar e é ele que decide.
   ===================================================================== */

const rmR6 = x => Number(x.toFixed(6));
function rmCalcLinha(l, rel, regra, limCrit, epDef, icDef) {
  const o = { ...l },
    ev = l.v_eq,
    p = l.v_padrao;
  if (ev == null) return { ...o, erro: null, erro_total: null, resultado: null };
  const base = p != null ? Math.abs(p) : Math.abs(ev),
    abs = x => (rel ? (x / 100) * base : x),
    erro = p != null ? ev - p : ev,
    ep = l.erro_padrao != null ? l.erro_padrao : epDef,
    ic = l.incerteza != null ? l.incerteza : icDef,
    total = regra === 'conservadora' ? Math.abs(erro) + abs(Math.abs(ep || 0)) + abs(Math.abs(ic || 0)) : Math.abs(erro);
  let lim = l.limite;
  if (lim == null && limCrit != null) lim = rel ? (base * limCrit) / 100 : limCrit;
  const E = rmR6(erro),
    T = rmR6(total),
    L = lim == null ? null : rmR6(lim),
    res = L == null ? 'Sem limite' : regra === 'conservadora' ? (T < L ? 'Aprovado' : 'Não aprovado') : T <= L ? 'Aprovado' : 'Não aprovado';
  return { ...o, erro: E, erro_total: T, limite: L, resultado: res };
}
function rmResGlobal(ls) {
  const ok = ls.filter(l => l.v_eq != null);
  if (!ok.length) return null;
  const rs = ok.map(l => l.resultado);
  if (rs.includes('Sem limite')) return 'Incompleto';
  return rs.includes('Não aprovado') ? 'Não aprovado' : 'Aprovado';
}

/** Estado de uma verificação: ✔ concluída, vazio nas restantes, «!» a vermelho se a validade da última verificação do RMM já passou. */
const rmEstIco = c => (c.ultrapassada ? '<span class="rm-ico rm-ico-ven" role="img" aria-label="Validade ultrapassada" title="Validade ultrapassada: falta fazer nova verificação">!</span>' : c.estado === 'Concluída' ? '<span class="rm-ico rm-ico-ok" role="img" aria-label="Concluída" title="Concluída">✔</span>' : c.estado === 'Rascunho' ? '<span class="rm-b rm-b-warn" title="Ainda não concluída: só conta para o estado do RMM depois de concluída e assinada">Rascunho</span>' : c.estado === 'Anulada' ? '<span class="rm-b rm-b-bad" title="Registo anulado: não conta para o estado do RMM">Anulada</span>' : '');
const rmEstTxt = c => (c.ultrapassada ? 'Validade ultrapassada' : c.estado === 'Concluída' ? 'Concluída' : c.estado === 'Rascunho' || c.estado === 'Anulada' ? c.estado : '');

// ---------------------------------------------------------------- lista
async function rmCalCarregar() {
  const r = await rmGet('/api/rmm/calibracoes?tam=' + (rmS.calTam || 300));
  rmS.cal = r.itens;
  rmS.calTotal = r.total;
  rmS.calMais = r.temMais;
  if (['rm_cal'].includes(tab)) render();
}
rmColDefs.cal = [
  { k: 'data', rot: 'Data', def: 1, fixa: 1, cel: c => fmt(c.data) },
  { k: 'equipamento', rot: 'RMM', def: 1, get: c => c.codigo, cel: c => `<b>${e(c.codigo)}</b> · ${e(c.designacao)}` },
  { k: 'grupo', rot: 'Família', cel: c => e(c.grupo || '—') },
  { k: 'familia', rot: 'Grupo', cel: c => e(c.familia || '—') },
  { k: 'marca', rot: 'Marca', cel: c => e(c.marca || '—') },
  { k: 'modelo', rot: 'Modelo', cel: c => e(c.modelo || '—') },
  { k: 'n_serie', rot: 'N.º de série', cel: c => e(c.n_serie || '—') },
  { k: 'localizacao', rot: 'Localização', cel: c => e(c.localizacao || '—') },
  { k: 'tipo', rot: 'Tipo', def: 1, cel: c => e(c.tipo) },
  { k: 'resultado', rot: 'Resultado', def: 1, cel: c => rmRes(c.resultado) || '—' },
  { k: 'padrao_cod', rot: 'Padrão de referência', cel: c => e(c.padrao_cod || '—') },
  { k: 'crit_nome', rot: 'Critério de aceitação', cel: c => e(c.crit_nome || '—') },
  { k: 'proxima', rot: 'Validade', def: 1, cel: c => (c.proxima ? fmt(c.proxima) : '—') },
  { k: 'executante', rot: 'Executante / entidade', def: 1, get: c => c.executante || c.entidade, cel: c => `${e(c.executante || c.entidade || '—')}${c.origem ? `<div class="note">${e(c.origem)}</div>` : ''}` },
  { k: 'entidade', rot: 'Entidade externa', cel: c => e(c.entidade || '—') },
  { k: 'certificado', rot: 'Certificado', cel: c => e(c.certificado || '—') },
  { k: 'n_fich', rot: 'Anexos', cel: c => (c.n_fich ? `📎 ${c.n_fich}` : '—') },
  { k: 'estado', rot: 'Estado', def: 1, get: rmEstTxt, cel: rmEstIco },
  { k: 'situacao', rot: 'Situação do registo', cel: c => `<span class="rm-b rm-b-${c.estado === 'Concluída' ? 'ok' : c.estado === 'Anulada' ? 'bad' : 'warn'}">${e(c.estado)}</span>`, get: c => c.estado }
];
/* A lista de Verificações usa a lista padrão (LP). Abre na semana atual (segunda a domingo), como antes. */
LP.criar({
  id: 'rmm_cal',
  ensina: { titulo: 'Ainda não há verificações', texto: 'Cada verificação (calibração) fica ligada a um RMM, com data, resultado e certificado. Escolha um RMM e registe a primeira.', novo: '[data-rm="calEscolher"]' },
  pg: 'rmcal',
  nome: 'Verificacoes_RMM',
  un: 'verificações',
  un1: 'verificação',
  busca: 'Pesquisar RMM, executante, certificado…',
  base: () => rmS.cal || [],
  chave: c => c.id,
  pesq: c => [c.codigo, c.designacao, c.executante, c.entidade, c.certificado, c.padrao_cod, c.grupo, c.familia].join(' '),
  abrir: c => rmA.calAbrir({ id: c.id }),
  acoes: () => `${rmEd() ? '<button class="p" data-rm="calEscolher">＋ Nova verificação</button>' : ''}${rmXlBotoes('rm_cal')}<a href="/api/rmm/exportar/calibracoes.csv" download><button class="s">Exportar (Excel/CSV)</button></a><button class="s" data-lpx="calSemana" title="Mostra só as verificações desta semana">Esta semana</button><button class="s" data-lpx="calTodas" title="Tira o filtro de datas">Todas as datas</button>`,
  selExtra: () => '<button class="p" data-rm="selImprimir" data-l="cal">🖨 Imprimir selecionados</button>',
  vazio: () => (rmS.cal && rmS.cal.length ? 'Nenhuma verificação com estes filtros. Use «Todas as datas» para ver as de outras semanas.' : 'Ainda não há verificações.' + (rmEd() ? ' Use «＋ Nova verificação» para registar a primeira.' : '')),
  pilulas: [
    ['', 'Todas', () => true],
    ['Rascunho', 'Rascunhos', c => c.estado === 'Rascunho'],
    ['Concluída', 'Concluídas', c => c.estado === 'Concluída'],
    ['Anulada', 'Anuladas', c => c.estado === 'Anulada'],
    ['Ultrapassada', 'Validade ultrapassada', c => c.ultrapassada]
  ],
  periodo: { rot: 'Data', valor: c => c.data },
  ordem: L => L.sort((a, b) => (a.data < b.data ? 1 : a.data > b.data ? -1 : 0)),
  colunas: rmLpCols(rmColDefs.cal),
  defeito: rmColDefs.cal.filter(d => d.def).map(d => d.k),
  fixa: 'data'
});
Object.assign(LP.est.rmm_cal, { de: rmSemana().de, ate: rmSemana().ate });
document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-lpx]');
  if (!b || !['calSemana', 'calTodas'].includes(b.dataset.lpx)) return;
  Object.assign(LP.est.rmm_cal, b.dataset.lpx === 'calSemana' ? rmSemana() : { de: '', ate: '' });
  if (b.dataset.lpx === 'calSemana') Object.assign(LP.est.rmm_cal, { de: rmSemana().de, ate: rmSemana().ate });
  render();
});
function rmCalV() {
  if (rmS.cal === null) {
    rmCalCarregar();
    return rmCab('Verificações', '') + '<div class="rm-vazio">A carregar…</div>';
  }
  return modelo('rmm/verificacoes', { cabecalho: rmCab('Verificações', 'Registos de verificação dos RMMs. Um registo concluído é definitivo (só se anula com motivo). Clique numa linha (ou prima Enter) para a abrir.', ''), lista: LP.corpo('rmm_cal') + LP.mais('rmcal', rmS.calMais, (rmS.cal || []).length, rmS.calTotal) });
}

// ---------------------------------------------------------------- escolher o RMM
rmA.calEscolher = () => {
  rmDlg(modelo('rmm/nova-verificacao', { lista: rmPickLinhas('') }));
  setTimeout(() => $('#rm-pq') && $('#rm-pq').focus(), 50);
};
function rmPickLinhas(q) {
  q = normT(q);
  const l = rmS.d.equipamentos.filter(x => x.sujeito && x.estado !== 'Inativo' && (!q || normT(x.codigo + ' ' + x.designacao + ' ' + x.detentor).includes(q))).slice(0, 60);
  return l.map(x => `<button class="rm-pk" data-rm="calNova" data-id="${x.id}"><b>${e(x.codigo)}</b> ${e(x.designacao)} <span>${rmBadge(x.estado_cal)}</span></button>`).join('') || '<div class="rm-vazio">Nenhum RMM.</div>';
}
rmI.pick = t => ($('#rm-pick').innerHTML = rmPickLinhas(t.value));

// ---------------------------------------------------------------- editor
const rmCols = {
  Interna: [['descricao', 'Ponto / descrição', 'text'], ['v_padrao', 'Leitura do padrão', 'n'], ['v_eq', 'Leitura do RMM', 'n'], ['unidade', 'Unid.', 'text']],
  Externa: [['descricao', 'Ponto (certificado)', 'text'], ['v_padrao', 'Valor nominal', 'n'], ['v_eq', 'Valor medido', 'n'], ['unidade', 'Unid.', 'text'], ['incerteza', 'Incerteza (U)', 'n']],
  Verificação: [['descricao', 'Ensaio / provete', 'text'], ['v_eq', 'Valor medido (desvio)', 'n'], ['unidade', 'Unid.', 'text'], ['limite', 'Limite admissível', 'n']]
};
const rmSoLer = () => !rmS.C || rmS.C.estado !== 'Rascunho' || !rmEd();
rmA.calAbrir = async d => {
  rmS.volta = $('#dlg').open && rmS.fichaAberta ? rmS.fichaAberta : null; // aberta a partir da ficha de um RMM: ao fechar, volta à ficha
  rmS.C = await rmGet('/api/rmm/calibracoes/' + d.id);
  rmCalMostrar();
};
rmA.calNova = d => {
  rmS.volta = $('#dlg').open && rmS.fichaAberta ? rmS.fichaAberta : null;
  const x = rmEq(d.id),
    tp = rmS.d.tipos.find(t => t.id === x.tipo_id),
    insp = !!tp && tp.categoria === 'inspecao',
    pad = insp ? null : rmEq(x.padrao_id),
    k = rmS.d.criterios.find(q => q.id === x.criterio_id),
    pid = U.pessoaId || '';
  rmS.C = { id: null, equipamento_id: x.id, eq_codigo: x.codigo, eq_designacao: x.designacao, estado: 'Rascunho', categoria: insp ? 'inspecao' : 'verificacao', proxima: insp && x.periodicidade ? rmProx(rmHoje(), x.periodicidade) : '', tipo: x.e_padrao ? 'Externa' : x.modo || 'Interna', data: rmHoje(),
    padrao_id: x.padrao_id, padrao_cod: pad ? pad.codigo : '', erro_padrao: pad ? pad.erro_padrao : null, incerteza_padrao: pad ? pad.incerteza_padrao : x.incerteza_padrao,
    entidade: '', certificado: '', executante_id: pid, executante: pid ? '' : U.nome, obs: '', leituras: [{}, {}, {}] };
  rmCalCrit(insp ? null : k);
  rmCalMostrar();
};
function rmCalCrit(k) {
  Object.assign(rmS.C, k ? { criterio_id: k.id, crit_nome: k.nome, crit_valor: k.valor, crit_unidade: k.unidade, crit_relativo: k.relativo, crit_regra: k.regra, crit_fonte: k.fonte, crit_versao: k.versao }
    : { criterio_id: null, crit_nome: '', crit_valor: null, crit_unidade: '', crit_relativo: 0, crit_regra: 'conservadora', crit_fonte: '', crit_versao: null });
}
function rmCalRecalc() {
  const C = rmS.C;
  C.leituras = C.leituras.map(l => rmCalcLinha(l, !!C.crit_relativo, C.crit_regra || 'conservadora', C.crit_valor, C.erro_padrao, C.incerteza_padrao));
  C.resultado_calc = rmResGlobal(C.leituras);
}
function rmInfoCrit() {
  const C = rmS.C;
  if (!C.criterio_id) return C.tipo === 'Verificação' ? '<span class="warn">Sem critério geral: indique o limite em cada linha (norma de referência).</span>' : '<span class="bad">Sem critério de aceitação: escolha um (ou crie-o em Critérios) antes de concluir.</span>';
  return `Limite: <b>±${e(rmN(C.crit_valor))} ${e(C.crit_unidade)}</b>${C.crit_relativo ? ' (% da leitura)' : ''} · versão ${C.crit_versao} · regra ${C.crit_regra === 'conservadora' ? '<b>conservadora</b>: |erro| + erro do padrão + incerteza do padrão &lt; limite' : '<b>simples</b>: |erro| ≤ limite'}<br><span class="note">Fonte: ${e(C.crit_fonte)}</span>`;
}
function rmCalTabela(ro) {
  const C = rmS.C,
    cols = rmCols[C.tipo],
    cel = (l, i, c) => {
      const [f, , t] = c,
        v = l[f];
      return ro ? `<td>${e(t === 'n' ? rmN(v) : v == null ? '' : v)}</td>` : `<td><input data-rmi="leit" data-l="${f}" data-i="${i}" value="${e(t === 'n' ? rmN(v) : v == null ? '' : v)}"${t === 'n' ? ' inputmode="decimal"' : ''} aria-label="${e(c[1])}, linha ${i + 1}"></td>`;
    };
  return modelo('rmm/leituras', { cabecalhos: cols.map(c => `<th>${c[1]}</th>`).join(''), thExtra: ro ? '' : '<th></th>', linhas: C.leituras.map((l, i) => `<tr><td>${i + 1}</td>${cols.map(c => cel(l, i, c)).join('')}<td class="r" id="re${i}">${e(rmN(l.erro))}</td><td class="r" id="rt${i}">${e(rmN(l.erro_total))}</td><td class="r" id="rl${i}">${e(rmN(l.limite))}</td><td id="rr${i}">${rmRes(l.resultado)}</td>${ro ? '' : `<td><button class="s rm-x" data-rm="calDel" data-i="${i}" title="Apagar esta linha" aria-label="Apagar a linha ${i + 1}">×</button></td>`}</tr>`).join('') });
}
function rmCalAtualizar() {
  rmCalRecalc();
  const C = rmS.C,
    s = (id, v) => {
      const t = $('#' + id);
      if (t) t.innerHTML = v;
    };
  C.leituras.forEach((l, i) => {
    s('re' + i, e(rmN(l.erro)));
    s('rt' + i, e(rmN(l.erro_total)));
    s('rl' + i, e(rmN(l.limite)));
    s('rr' + i, rmRes(l.resultado));
  });
  const g = C.resultado_calc,
    b = $('#rm-cres');
  if (b) {
    b.className = 'rm-resbox ' + (!g ? '' : g === 'Aprovado' ? 'ok' : g === 'Incompleto' ? 'warn' : 'bad');
    b.innerHTML = g ? `<span>Resultado das leituras</span><b>${g === 'Incompleto' ? 'Incompleto' : g}</b>${g === 'Incompleto' ? '<small>faltam limites: escolha o critério ou indique o limite de cada linha</small>' : ''}` : '<span>Resultado das leituras</span><b>—</b><small>Ainda sem leituras.</small>';
  }
  const sem = !C.leituras.some(l => l.v_eq != null),
    man = $('#rm-cman');
  if (man) man.hidden = !sem;
  const nao = g === 'Não aprovado' || (sem && $('#rm-cmres') && $('#rm-cmres').value === 'Não aprovado'),
    ni = $('#rm-cnao');
  if (ni) ni.hidden = !nao;
}
function rmCalLer() {
  const C = rmS.C;
  document.querySelectorAll('#dlg [data-c]').forEach(t => {
    const f = t.dataset.c;
    C[f] = ['erro_padrao', 'incerteza_padrao'].includes(f) ? rmNum(t.value) : f === 'padrao_id' ? (t.value ? +t.value : null) : t.value;
  });
  if (C.executante_id === '_t') C.executante_id = '';
  else if (C.executante_id !== undefined) C.executante = '';
}
function rmCalMostrar() {
  const C = rmS.C,
    ro = rmSoLer(),
    x = rmEq(C.equipamento_id) || {},
    pads = rmS.d.equipamentos.filter(p => p.e_padrao && p.id !== C.equipamento_id),
    dis = ro ? ' disabled' : '',
    conc = C.estado === 'Concluída',
    anul = C.estado === 'Anulada';
  if (C.categoria === 'inspecao') return rmInspMostrar(ro, dis, x, conc, anul);
  rmCalRecalc();
  const prevCalc = x.periodicidade ? rmProx(C.data, x.periodicidade) : '';
  const exec = ro
    ? `<label>Executante<input value="${e(C.executante)}" disabled></label>`
    : `<label>Executante<select data-c="executante_id">${rmPessoasOpts(C.executante_id, C.executante)}</select></label>`;
  rmDlg(modelo('rmm/verificacao', { referencia: e(C.eq_codigo), designacao: e(C.eq_designacao), clsEstado: conc ? 'ok' : anul ? 'bad' : 'warn', estado: e(C.estado), resultado: C.resultado ? rmRes(C.resultado) : '', origem: C.origem ? `<p class="note">Origem: ${e(C.origem)}</p>` : '', aviso: anul ? `<p class="rm-aviso bad">Anulada por ${e(C.anulado_por)} em ${e(C.anulado_em)}: ${e(C.anulado_motivo)}</p>` : '', desativar: dis, opcoesTipo: rmOpts([['Interna', 'Interna (feita cá, com padrão)'], ['Externa', 'Externa (certificado de laboratório)'], ['Verificação', 'Verificação (ensaio)']], C.tipo), data: e(C.data), hoje: rmHoje(), exec, padrao: C.tipo === 'Interna' ? `<label class="w">Padrão utilizado<select data-c="padrao_id" data-rmc="calPadrao"${dis}>${rmOpts(pads.map(p => [p.id, p.codigo + ' · ' + p.designacao + ' (' + p.estado_cal + (p.proxima ? ', validade ' + fmt(p.proxima) : '') + ')']), C.padrao_id, '— escolha o padrão —')}</select></label>${x.e_padrao ? '<p class="rm-aviso" style="grid-column:1/-1">Este RMM é um <b>padrão</b>: não pode ser verificado contra si próprio. Um padrão costuma ser verificado por laboratório externo (certificado) — mude o <b>Tipo</b> para «Externa».</p>' : !pads.length ? '<p class="rm-aviso" style="grid-column:1/-1">Ainda não há nenhum RMM marcado como padrão (ficha do RMM › «É padrão»). Marque o padrão primeiro, ou use o tipo «Externa».</p>' : ''}
    <label>Erro do padrão<input data-c="erro_padrao" data-rmi="calEp" value="${e(rmN(C.erro_padrao))}"${dis}></label><label>Incerteza do padrão<input data-c="incerteza_padrao" data-rmi="calEp" value="${e(rmN(C.incerteza_padrao))}"${dis}></label>` : '', entidade: C.tipo === 'Externa' ? `<label>Entidade (laboratório)<input data-c="entidade" value="${e(C.entidade)}"${dis}></label><label>Nº do certificado<input data-c="certificado" value="${e(C.certificado)}"${dis}></label>
    <label>Incerteza do certificado (por defeito)<input data-c="incerteza_padrao" data-rmi="calEp" value="${e(rmN(C.incerteza_padrao))}"${dis}></label>` : '', opcoesCriterio: rmOpts(rmS.d.criterios.filter(k => k.ativo || k.id === C.criterio_id).map(k => [k.id, k.nome + ' (v' + k.versao + ')']), C.criterio_id, '— sem critério —'), infoCriterio: rmInfoCrit(), tabela: rmCalTabela(ro), botoesTabela: ro ? '' : '<div class="bar rm-leit-bt"><button class="s" data-rm="calAdd">＋ Linha</button><button class="s" data-rm="calCopiar">Copiar os pontos da última verificação</button></div>', obs: e(C.obs), rodapeConclusao: ro ? (conc ? `<div class="rm-info"><b>Próxima verificação: ${fmt(C.proxima)}</b><br>Concluída por ${e(C.concluido_por)} em ${e(C.concluido_em)}${C.acao ? `<br>Ação: ${e(C.acao)}<br>Impacto: ${e(C.impacto)}` : ''}${C.justificacao_prox ? `<br>Justificação da data: ${e(C.justificacao_prox)}` : ''}</div>` : '') :
  `<h4>3. Conclusão</h4><div class="f"><label>Próxima verificação<input type="date" id="rm-cprox" value="${e(prevCalc)}"></label><label>Justificação <small>(só se mudar a data calculada)</small><input id="rm-cjust"></label></div>
   <div id="rm-cman" hidden class="f"><label>Resultado (sem leituras)<select id="rm-cmres" data-rmc="calMres">${rmOpts([['Aprovado', 'Aprovado'], ['Não aprovado', 'Não aprovado']], 'Aprovado')}</select></label><label class="w">Avaliação feita ao certificado *<textarea id="rm-cav" rows="2"></textarea></label></div>
   <div id="rm-cnao" hidden class="f rm-nao"><label class="w">Ação tomada *<textarea id="rm-cacao" rows="2"></textarea></label><label class="w">Análise de impacto nas medições anteriores *<textarea id="rm-cimp" rows="2"></textarea></label></div>`, ficheiros: C.id ? `<h4>Certificado e ficheiros</h4>${(C.ficheiros || []).map(f => `<div class="rm-fich"><a href="/api/rmm/ficheiros/${f.id}" target="_blank" rel="noopener">📎 ${e(f.nome)}</a><span class="note">${e(f.criado_por)}</span></div>`).join('') || `<p class="note">${C.tipo === 'Externa' ? 'Ainda sem certificado anexado.' : 'Sem ficheiros.'}</p>`}${rmEd() && !anul ? '<label class="rm-upl"><input type="file" data-rmc="fichCal"> <span>＋ Anexar certificado ou relatório</span></label>' : ''}` : '<p class="note">Guarde o rascunho para poder anexar ficheiros.</p>', botaoGuardar: ro ? '' : '<button class="s" data-rm="calGuardar">Guardar rascunho</button><button class="p" data-rm="calConcluir">Concluir e assinar</button>', botaoEliminar: C.id && C.estado === 'Rascunho' && rmEd() ? '<button class="s rm-perigo" data-rm="calEliminar">Apagar rascunho</button>' : '', botaoAnular: conc && rmAnular() ? '<button class="s rm-perigo" data-rm="calAnular">Anular</button>' : '' }), true);
  rmCalAtualizar();
}
/** Inspeção visual: só data, próxima intervenção, tipo e executante (mais observações e anexos). */
function rmInspMostrar(ro, dis, x, conc, anul) {
  const C = rmS.C,
    exec = ro ? `<label>Executante<input value="${e(C.executante)}" disabled></label>` : `<label>Executante<select data-c="executante_id">${rmPessoasOpts(C.executante_id, C.executante)}</select></label>`;
  rmDlg(modelo('rmm/verificacao-simples', { referencia: e(C.eq_codigo), designacao: e(C.eq_designacao), clsEstado: conc ? 'ok' : anul ? 'bad' : 'warn', estado: e(C.estado), aviso: anul ? `<p class="rm-aviso bad">Anulada por ${e(C.anulado_por)} em ${e(C.anulado_em)}: ${e(C.anulado_motivo)}</p>` : '', desativar: dis, opcoesTipo: rmOpts([['Interna', 'Interna'], ['Externa', 'Externa'], ['Verificação', 'Verificação']], C.tipo), data: e(C.data), hoje: rmHoje(), exec, proxima: e(C.proxima || ''), obs: e(C.obs), concluida: conc ? `<div class="rm-info">Concluída por ${e(C.concluido_por)} em ${e(C.concluido_em)}</div>` : '', ficheiros: C.id ? `<h4>Ficheiros</h4>${(C.ficheiros || []).map(f => `<div class="rm-fich"><a href="/api/rmm/ficheiros/${f.id}" target="_blank" rel="noopener">📎 ${e(f.nome)}</a><span class="note">${e(f.criado_por)}</span></div>`).join('') || '<p class="note">Sem ficheiros anexados.</p>'}` : '<p class="note">Guarde o rascunho para poder anexar ficheiros.</p>', botaoGuardar: ro ? '' : '<button class="s" data-rm="calGuardar">Guardar rascunho</button><button class="p" data-rm="calConcluir">Concluir e assinar</button>', botaoEliminar: C.id && C.estado === 'Rascunho' && rmEd() ? '<button class="s rm-perigo" data-rm="calEliminar">Apagar rascunho</button>' : '', botaoAnular: conc && rmAnular() ? '<button class="s rm-perigo" data-rm="calAnular">Anular</button>' : '' }));
}
rmC.inspData = t => {
  rmCalLer();
  const x = rmEq(rmS.C.equipamento_id) || {};
  if (x.periodicidade && rmS.C.data) rmS.C.proxima = rmProx(rmS.C.data, x.periodicidade); // sugere a data pela periodicidade; pode ser alterada
  rmCalMostrar();
};
rmC.calTipo = t => {
  rmCalLer();
  rmS.C.tipo = t.value;
  rmCalMostrar();
};
rmC.calPadrao = t => {
  rmCalLer();
  const p = rmEq(t.value);
  if (p) {
    rmS.C.erro_padrao = p.erro_padrao;
    rmS.C.incerteza_padrao = p.incerteza_padrao;
  }
  rmCalMostrar();
};
rmC.calCrit = t => {
  rmCalCrit(rmS.d.criterios.find(k => k.id == t.value));
  $('#rm-cinfo').innerHTML = rmInfoCrit();
  rmCalAtualizar();
};
rmC.calMres = () => rmCalAtualizar();
rmI.calEp = t => {
  rmS.C[t.dataset.c] = rmNum(t.value);
  rmCalAtualizar();
};
rmI.leit = t => {
  rmS.C.leituras[+t.dataset.i][t.dataset.l] = ['descricao', 'unidade'].includes(t.dataset.l) ? t.value : rmNum(t.value);
  rmCalAtualizar();
};
rmA.calAdd = () => {
  rmS.C.leituras.push({});
  $('#rm-ctab').innerHTML = rmCalTabela(false);
  rmCalAtualizar();
};
rmA.calDel = d => {
  rmS.C.leituras.splice(+d.i, 1);
  $('#rm-ctab').innerHTML = rmCalTabela(false);
  rmCalAtualizar();
};
rmA.calCopiar = async () => {
  const C = rmS.C,
    l = await rmGet('/api/rmm/calibracoes?equipamento=' + C.equipamento_id + '&estado=Conclu%C3%ADda'),
    ultima = l.find(c => c.tipo === C.tipo);
  if (!ultima) return toast('Não há verificação anterior deste tipo para copiar.', 'info');
  const d = await rmGet('/api/rmm/calibracoes/' + ultima.id);
  if (!d.leituras.length) return toast('A verificação anterior não tem leituras.', 'info');
  C.leituras = d.leituras.map(x => ({ descricao: x.descricao, v_padrao: x.v_padrao, unidade: x.unidade, limite: C.tipo === 'Verificação' ? x.limite : null }));
  $('#rm-ctab').innerHTML = rmCalTabela(false);
  rmCalAtualizar();
};
function rmCalCorpo() {
  rmCalLer();
  const C = rmS.C;
  return { equipamento_id: C.equipamento_id, tipo: C.tipo, data: C.data, proxima: C.categoria === 'inspecao' ? C.proxima || '' : undefined, padrao_id: C.tipo === 'Interna' ? C.padrao_id || null : null, criterio_id: C.criterio_id ? +C.criterio_id : null,
    erro_padrao: C.erro_padrao, incerteza_padrao: C.incerteza_padrao, entidade: C.entidade, certificado: C.certificado, executante_id: C.executante_id || null, executante: C.executante, obs: C.obs,
    leituras: C.leituras.map(l => ({ descricao: l.descricao, v_padrao: l.v_padrao, v_eq: l.v_eq, unidade: l.unidade, erro_padrao: l.erro_padrao, incerteza: l.incerteza, limite: l.limite })) };
}
async function rmCalSalvar() {
  const C = rmS.C,
    corpo = rmCalCorpo();
  rmS.C = await rmEnviar(C.id ? 'PUT' : 'POST', '/api/rmm/calibracoes' + (C.id ? '/' + C.id : ''), corpo);
}
rmA.calGuardar = async () => {
  await rmCalSalvar();
  toast('Rascunho guardado.', 'ok');
  rmS.cal = null;
  rmCalMostrar();
};
rmA.calConcluir = async () => {
  const v = id => ($(id) || {}).value,
    extra = { proxima: v('#rm-cprox') || undefined, justificacao_prox: v('#rm-cjust'), acao: v('#rm-cacao'), impacto: v('#rm-cimp'), resultado: $('#rm-cman') && !$('#rm-cman').hidden ? v('#rm-cmres') : undefined, avaliacao: v('#rm-cav') };
  await rmCalSalvar();
  if (rmS.C.tipo === 'Externa' && !(rmS.C.ficheiros || []).length && !(await confirmar('Esta verificação externa ainda não tem o certificado anexado.\nConcluir mesmo assim? (Depois de concluída fica definitiva; pode anexar o certificado mais tarde.)', { perigo: false, ok: 'Concluir sem certificado' }))) return;
  if (!(await confirmar('Concluir e assinar este registo?\nDepois de concluído fica definitivo (só quem tem permissão o pode anular, com motivo).', { perigo: false, ok: 'Concluir e assinar' }))) return rmCalMostrar();
  const r = await rmEnviar('POST', '/api/rmm/calibracoes/' + rmS.C.id + '/concluir', extra);
  rmS.C = r;
  if (r.aviso) toast(r.aviso, 'erro', 9000);
  else toast('Verificação concluída.', 'ok');
  await rmRecarregar();
  rmCalMostrar();
};
rmA.calAnular = async () => {
  rmDlgMotivo('Anular verificação', 'Indique o motivo da anulação (fica registado).', async motivo => {
    rmS.C = await rmEnviar('POST', '/api/rmm/calibracoes/' + rmS.C.id + '/anular', { motivo });
    toast('Verificação anulada.', 'ok');
    await rmRecarregar();
    rmCalMostrar();
  });
};
/** Pequena janela a pedir um texto obrigatório. */
function rmDlgMotivo(titulo, texto, fn) {
  const d = document.createElement('dialog');
  d.className = 'cdlg';
  d.innerHTML = modelo('rmm/motivo', { titulo: e(titulo), texto: e(texto) });
  document.body.appendChild(d);
  d.querySelector('[data-no]').onclick = () => d.close();
  d.querySelector('[data-ok]').onclick = async () => {
    const m = d.querySelector('#rm-mot').value.trim();
    if (!m) return toast('Escreva o motivo.', 'erro');
    try {
      await fn(m);
      d.close();
    } catch (x) {
      toast(x.message, 'erro');
    }
  };
  d.addEventListener('close', () => d.remove());
  d.showModal();
  d.querySelector('#rm-mot').focus();
}
rmA.calEliminar = async () => {
  if (!(await confirmar('Apagar este rascunho?'))) return;
  await api('/api/rmm/calibracoes/' + rmS.C.id, { method: 'DELETE' });
  rmFechar();
  toast('Rascunho apagado.', 'ok');
  await rmRecarregar();
};
rmC.fichCal = async t => {
  const f = t.files[0];
  if (!f) return;
  await rmUpload('/api/rmm/ficheiros?calibracao=' + rmS.C.id, f);
  toast('Ficheiro anexado.', 'ok');
  rmS.C = await rmGet('/api/rmm/calibracoes/' + rmS.C.id);
  rmCalMostrar();
};

// ---------------------------------------------------------------- impressão
const RM_CSS_IMP = 'table{border-collapse:collapse;width:100%;margin:8px 0}td,th{border:1px solid #444;padding:4px 6px;text-align:left}th{background:#eee}.etiq{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.et{border:1.5px solid #000;border-radius:4px;padding:8px 10px;break-inside:avoid;font-size:12px}.et h4{margin:0 0 6px;text-align:center;font-size:13px;letter-spacing:.08em}.et div{display:flex;justify-content:space-between;gap:8px;padding:2px 0;border-bottom:1px dotted #999}.ass{display:flex;gap:40px;margin-top:40px}.ass div{flex:1;border-top:1px solid #000;padding-top:4px}';
function rmImprimirHTML(titulo, corpo) {
  imprimirPagina({ titulo, subtitulo: 'Equipamentos e RMM', corpo: corpo.replace(/^\s*<h1>.*?<\/h1>/, ''), css: RM_CSS_IMP });
}
rmA.calImprimir = () => {
  rmCalLer();
  const C = rmS.C,
    x = rmEq(C.equipamento_id) || {};
  if (C.categoria === 'inspecao')
    return rmImprimirHTML('Registo de inspeção ' + C.eq_codigo, `<h1>Registo de inspeção visual</h1><table><tr><th>RMM</th><td>${e(C.eq_codigo)} · ${e(C.eq_designacao)}</td><th>Detentor</th><td>${e(x.detentor)}</td></tr>
   <tr><th>Tipo</th><td>${e(C.tipo)}</td><th>Data</th><td>${fmt(C.data)}</td></tr><tr><th>Executante</th><td>${e(C.concluido_por || C.executante)}</td><th>Próxima intervenção</th><td>${C.proxima ? fmt(C.proxima) : '—'}</td></tr></table>
   <p><b>Estado do registo:</b> ${e(C.estado)}</p>${C.obs ? `<p>${e(C.obs)}</p>` : ''}<div class="ass"><div>Executante: ${e(C.concluido_por || C.executante)}</div><div>Responsável da qualidade</div></div><p style="color:#555">Registo n.º ${C.id || 'rascunho'} · impresso em ${fmt(rmHoje())}</p>`);
  rmCalRecalc();
  rmImprimirHTML('Registo de verificação ' + C.eq_codigo, `<h1>Registo de verificação / verificação</h1><table><tr><th>RMM</th><td>${e(C.eq_codigo)} · ${e(C.eq_designacao)}</td><th>Detentor</th><td>${e(x.detentor)}</td></tr>
   <tr><th>Tipo</th><td>${e(C.tipo)}</td><th>Data</th><td>${fmt(C.data)}</td></tr>
   <tr><th>Padrão</th><td>${e(C.padrao_cod || '—')} (erro ${e(C.erro_padrao == null ? '—' : rmN(C.erro_padrao))}; incerteza ${e(C.incerteza_padrao == null ? '—' : rmN(C.incerteza_padrao))})</td><th>Entidade / certificado</th><td>${e(C.entidade)} ${e(C.certificado)}</td></tr>
   <tr><th>Critério</th><td colspan="3">${C.criterio_id ? '±' + e(rmN(C.crit_valor)) + ' ' + e(C.crit_unidade) + (C.crit_relativo ? ' (% da leitura)' : '') + ' · v' + e(C.crit_versao) + ' · regra ' + e(C.crit_regra) + ' · fonte: ' + e(C.crit_fonte) : 'Limites indicados por linha'}</td></tr></table>
   <table><tr><th>#</th><th>Descrição</th><th>Padrão</th><th>RMM</th><th>Unid.</th><th>Erro</th><th>Erro total</th><th>Limite</th><th>Resultado</th></tr>${C.leituras.map((l, i) => `<tr><td>${i + 1}</td><td>${e(l.descricao)}</td><td>${e(rmN(l.v_padrao))}</td><td>${e(rmN(l.v_eq))}</td><td>${e(l.unidade)}</td><td>${e(rmN(l.erro))}</td><td>${e(rmN(l.erro_total))}</td><td>${e(rmN(l.limite))}</td><td>${e(l.resultado || '')}</td></tr>`).join('')}</table>
   <p><b>Resultado:</b> ${e(C.resultado || C.resultado_calc || '—')} &nbsp; <b>Próxima verificação:</b> ${fmt(C.proxima)} &nbsp; <b>Estado do registo:</b> ${e(C.estado)}</p>${C.acao ? `<p><b>Ação:</b> ${e(C.acao)}<br><b>Impacto:</b> ${e(C.impacto)}</p>` : ''}${C.obs ? `<p>${e(C.obs)}</p>` : ''}
   <div class="ass"><div>Executante: ${e(C.concluido_por || C.executante)}</div><div>Responsável da qualidade</div></div><p style="color:#555">Registo n.º ${C.id || 'rascunho'} · impresso em ${fmt(rmHoje())}</p>`);
};


// «Carregar mais»: pede ao servidor mais 300 verificações
document.addEventListener('click', async ev => {
  if (!ev.target.closest('[data-lpmais="rmcal"]')) return;
  rmS.calTam = (rmS.calTam || 300) + 300;
  try {
    await rmCalCarregar();
  } catch (x) {
    toast(x.message, 'erro');
  }
});
