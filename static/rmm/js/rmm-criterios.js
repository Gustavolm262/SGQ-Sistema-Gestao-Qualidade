/* build:15 */
/* =====================================================================
   RMM › CADASTROS: grupos e famílias, tipos de RMM e critérios de aceitação
   Cada alteração a um critério cria uma VERSÃO nova (a antiga fica guardada) e cada verificação regista a versão que aplicou.
   ===================================================================== */

/** Sub-abas dos Cadastros a que a pessoa tem acesso: as famílias e grupos seguem o acesso ao RMM; tipos e critérios, o acesso a «Critérios». */
const rmCadAbas = () => [['gf', 'Famílias e grupos'], ['tipos', 'Tipos de RMM'], ['crit', 'Critérios de aceitação']].filter(([k]) => k === 'gf' || podeVer('rmmcr'));
function rmCritV() {
  if (!rmCadAbas().some(x => x[0] === rmS.crSub)) rmS.crSub = 'gf';
  const sub = rmS.crSub;
  return modelo('rmm/cadastros', { cabecalho: rmCab('Cadastros', 'Os cadastros do RMM: famílias e grupos para classificar os RMMs, tipos (com o RMM padrão de cada um) e os critérios que decidem se uma verificação é aprovada.', sub === 'gf' ? '' : rmXlBotoes(sub === 'crit' ? 'rm_crit' : 'rm_tipos')), abas: rmCadAbas().map(([k, t]) => `<button role="tab" aria-selected="${sub === k}" data-rm="crSub" data-k="${k}">${t}</button>`).join(''), corpo: sub === 'gf' ? rmGfLista() : sub === 'crit' ? rmCritLista() : rmTiposLista() });
}
rmA.crSub = d => ((rmS.crSub = d.k), render());

// ---------------------------------------------------------------- grupos e famílias
function rmGfLista() {
  const ed = rmEd(),
    G = rmS.d.grupos;
  return modelo('rmm/gf-lista', { botaoNova: ed ? '<button class="p" data-rm="gfNovo" data-t="g">＋ Nova família</button>' : '', cartoes: G.map(
      g => `<div class="rm-cartao rm-gf"><div class="rm-gf-t"><b>${e(g.nome)}</b><span class="note">${g.uso} RMM(s) · ${g.familias.length} grupo(s)</span>${g.ativo ? '' : '<span class="rm-b rm-b-mut">inativa</span>'}<span class="sp"></span>${
        ed ? `<button class="s" data-rm="gfNovo" data-t="f" data-g="${g.id}">＋ Grupo</button><button class="s" data-rm="gfEd" data-t="g" data-id="${g.id}">Editar</button>` : ''
      }</div>${g.familias
        .map(
          f => `<div class="rm-gf-f"><span>${e(f.nome)}</span><span class="note">${f.uso} RMM(s)</span>${f.ativo ? '' : '<span class="rm-b rm-b-mut">inativa</span>'}<span class="sp"></span>${ed ? `<button class="s" data-rm="gfEd" data-t="f" data-id="${f.id}" data-g="${g.id}">Editar</button>` : ''}</div>`
        )
        .join('')}</div>`
    ).join('') || '<div class="rm-vazio">Ainda não há famílias. Crie a primeira para poder classificar os RMMs.</div>' });
}
rmA.gfNovo = d => rmGfDlg(d.t, null, +d.g || 0);
rmA.gfEd = d => rmGfDlg(d.t, +d.id, +d.g || 0);
function rmGfDlg(tipo, id, grupoId) {
  const G = rmS.d.grupos,
    g = tipo === 'g' ? G.find(x => x.id === id) : null,
    gr = G.find(x => x.id === grupoId),
    f = tipo === 'f' && id ? (gr ? gr.familias : []).find(x => x.id === id) : null,
    ob = g || f;
  rmDlg(modelo('rmm/gf-form', { titulo: ob ? e(ob.nome) : tipo === 'g' ? 'Nova família' : 'Novo grupo', familia: tipo === 'f' && gr ? `<p class="note">Família: <b>${e(gr.nome)}</b></p>` : '', campoNome: rmF('Nome *', 'nome', ob ? ob.nome : '', { w: 1 }), ativo: !ob || ob.ativo ? 'checked' : '', rotuloAtivo: tipo === 'g' ? 'Família ativa' : 'Grupo ativo', tipo, id: id || '', grupoId: grupoId || '', botaoApagar: ob && !ob.uso && !(g && g.familias.length) ? `<button class="s rm-perigo" data-rm="gfApagar" data-t="${tipo}" data-id="${id}">Apagar</button>` : '' }));
  setTimeout(() => document.querySelector('#rm-fg [data-f=nome]') && document.querySelector('#rm-fg [data-f=nome]').focus(), 50);
}
rmA.gfGuardar = async d => {
  const o = rmLer('#rm-fg'),
    corpo = { nome: o.nome, ativo: !!o.ativo };
  if (d.t === 'f') corpo.grupoId = +d.g;
  await rmEnviar(d.id ? 'PUT' : 'POST', '/api/rmm/' + (d.t === 'g' ? 'grupos' : 'familias') + (d.id ? '/' + d.id : ''), corpo);
  rmFechar();
  toast(d.t === 'g' ? 'Família guardada.' : 'Grupo guardado.', 'ok');
  await rmRecarregar();
};
rmA.gfApagar = async d => {
  if (!(await confirmar(d.t === 'g' ? 'Apagar esta família?' : 'Apagar este grupo?', { ok: 'Apagar' }))) return;
  await api('/api/rmm/' + (d.t === 'g' ? 'grupos' : 'familias') + '/' + d.id, { method: 'DELETE' });
  rmFechar();
  toast('Apagado.', 'ok');
  await rmRecarregar();
};

/** Lista de critérios de aceitação (lista padrão). A linha abre «Editar»; a coluna de ações tem Nova versão, Confirmar revisão e Aplicar ao tipo. */
const rmCritRever = () => new Set((rmS.d.resumo.criteriosRever || []).map(k => k.id));
LP.criar({
  id: 'rmm_crit',
  ensina: { titulo: 'Ainda não há critérios', texto: 'Um critério de aceitação define o limite e a regra que decidem se uma verificação é aprovada. Cada alteração cria uma versão nova.', novo: '[data-rm="critNovo"]' },
  pg: 'rmcrit',
  nome: 'Criterios_RMM',
  un: 'critérios',
  un1: 'critério',
  busca: 'Pesquisar critério, tipo, fonte…',
  base: () => (rmS.d ? rmS.d.criterios.filter(k => LP.est.rmm_crit.x.hist || k.ativo) : []),
  chave: k => k.id,
  pesq: k => [k.nome, k.tipo, k.fonte, k.regra, k.notas].join(' '),
  abrir: k => (rmEdCr() && k.ativo ? rmCritDlg(k, 'editar') : undefined),
  acoes: () => (rmEdCr() ? '<button class="p" data-rm="critNovo">＋ Novo critério</button>' : ''),
  vazio: f => (f ? 'Nenhum critério com estes filtros.' : 'Ainda não há critérios.'),
  pilulas: [
    ['', 'Todos', () => true],
    ['rever', 'Por rever', k => k.ativo && rmCritRever().has(k.id)],
    ['sem', 'Sem RMM a usar', k => k.ativo && !k.n_equip]
  ],
  filtros: [
    { k: 'tipo', todos: 'Todos os tipos', opcoes: () => rmS.d.tipos.map(t => [t.nome, t.nome]), teste: (k, v) => k.tipo === v },
    { k: 'regra', todos: 'Todas as regras', opcoes: () => [['conservadora', 'Conservadora'], ['simples', 'Simples']], teste: (k, v) => k.regra === v }
  ],
  extras: [{ k: 'hist', rot: 'mostrar versões anteriores', teste: () => true }], // o efeito está em «base»
  ordem: L => L.sort((a, b) => rmCmp(a.nome, b.nome) || b.versao - a.versao),
  colunas: {
    nome: { rot: 'Critério', v: k => k.nome, cel: k => `<span style="${k.ativo ? '' : 'opacity:.6'}"><b>${e(k.nome)}</b> <span class="rm-b rm-b-mut">v${k.versao}</span>${k.ativo ? '' : ' <span class="rm-b rm-b-mut">anterior</span>'}</span>` },
    tipo: { rot: 'Tipo', v: k => k.tipo || '', cel: k => e(k.tipo || '—') },
    valor: { rot: 'Limite', v: k => k.valor, cel: k => `±${e(rmN(k.valor))} ${e(k.unidade)}${k.relativo ? '<small>(% da leitura)</small>' : ''}` },
    regra: { rot: 'Regra', v: k => k.regra, cel: k => (k.regra === 'conservadora' ? 'Conservadora' : 'Simples') },
    fonte: { rot: 'Fonte', v: k => k.fonte || '', cel: k => `<span title="${e(k.fonte)}">${e((k.fonte || '').slice(0, 90))}</span>${k.notas ? `<small class="warn">${e(k.notas)}</small>` : ''}` },
    desde: { rot: 'Vigência', v: k => k.valido_desde, cel: k => `${fmt(k.valido_desde)} → ${k.valido_ate ? fmt(k.valido_ate) : 'atual'}` },
    revisto: { rot: 'Revisão', v: k => k.revisto_em || '', cel: k => `${k.revisto_em ? fmt(k.revisto_em) : '—'}${k.revisto_por ? `<small>${e(k.revisto_por)}</small>` : ''}${k.ativo && rmCritRever().has(k.id) ? ' <span class="rm-b rm-b-warn">por rever</span>' : ''}` },
    n: { rot: 'Equip.', v: k => k.n_equip, cel: k => k.n_equip },
    acoes: {
      rot: 'Ações',
      acao: true,
      cel: k => (rmEdCr() && k.ativo
        ? `<button class="s" data-rm="critEd" data-id="${k.id}" title="Corrigir nome, tipo, fonte e notas (e apagar o critério)">Editar</button> <button class="s" data-rm="critVer" data-id="${k.id}">Nova versão</button> <button class="s" data-rm="critRever" data-id="${k.id}">Confirmar revisão</button> <button class="s" data-rm="critAplicar" data-id="${k.id}" title="Aplica este critério a todos os RMMs internos do mesmo tipo que ainda não têm critério">Aplicar ao tipo</button>`
        : '')
    }
  },
  defeito: ['nome', 'tipo', 'valor', 'regra', 'fonte', 'desde', 'revisto', 'n', 'acoes'],
  fixa: 'nome',
  semExp: ['acoes']
});
function rmCritLista() {
  return modelo('rmm/criterios', { meses: rmS.d.config.reverMeses, lista: LP.corpo('rmm_crit') });
}
/** «Histórico de versões» do critério k (todas as versões do mesmo grupo), com «Restaurar» nas que já não são a atual. */
function rmCritHistorico(k) {
  const vs = rmS.d.criterios.filter(x => x.grupo === k.grupo).sort((a, b) => b.versao - a.versao),
    atual = vs.find(x => x.ativo),
    linhas = vs
      .map(
        x => `<tr><td><b>v${x.versao}</b>${x.ativo ? ' <span class="rm-b rm-b-ok">atual</span>' : ''}</td><td>${fmt(x.valido_desde)} → ${x.valido_ate ? fmt(x.valido_ate) : 'atual'}</td><td>±${e(rmN(x.valor))} ${e(x.unidade || '')}${x.relativo ? ' (%)' : ''}<div class="note">${e(x.regra)}</div></td><td class="rm-fonte" title="${e(x.fonte || '')}">${e((x.fonte || '').slice(0, 60))}${x.notas ? `<div class="note">${e(x.notas)}</div>` : ''}</td><td>${x.n_cal || 0}</td><td class="rm-acoes">${!x.ativo && atual && x.versao === atual.versao - 1 ? `<button type="button" class="s" data-rm="critRestVer" data-id="${x.id}" title="Volta a esta versão e apaga a atual (v${atual.versao})">Restaurar</button>` : ''}</td></tr>`
      )
      .join('');
  return modelo('rmm/criterio-historico', { total: vs.length === 1 ? 'só a versão atual' : vs.length + ' versões', linhas });
}
/** Janela do critério. modo: 'novo', 'versao' (nova versão de k) ou 'editar' (corrigir k sem criar versão; só aqui há «Apagar»). */
function rmCritDlg(k, modo = k ? 'versao' : 'novo') {
  const ed = modo === 'editar',
    trancado = ed && k.n_cal > 0, // já foi usado em verificações: o limite e a regra só mudam com uma nova versão
    titulo = ed ? 'Editar «' + e(k.nome) + '» (v' + k.versao + ')' : k ? 'Nova versão de «' + e(k.nome) + '» (v' + (k.versao + 1) + ')' : 'Novo critério',
    aviso = ed
      ? trancado
        ? `Este critério já foi usado em ${k.n_cal} verificação(ões): aqui só se corrigem o nome, o tipo, a fonte e as notas. Para mudar o limite, a unidade ou a regra use «Nova versão» (assim o histórico não muda).`
        : 'Ainda nenhuma verificação usou este critério: pode corrigir tudo, sem criar uma versão nova.'
      : k ? 'A versão atual fica guardada com a data de fim de vigência. Os RMMs que a usam passam para a nova.' : 'Defina o limite e a fonte (norma ou procedimento).',
    campoDesde = ed ? '' : rmF('Em vigor desde', 'valido_desde', rmHoje(), { type: 'date' });
  rmDlg(modelo('rmm/criterio-form', {
    titulo,
    aviso,
    campoNome: rmF('Nome *', 'nome', k ? k.nome : '', { w: 1 }),
    campoTipo: rmSel('Tipo de RMM', 'tipo_id', rmOpts(rmS.d.tipos.map(t => [t.id, t.nome]), k ? k.tipo_id : '', '—')),
    campoLimite: rmF('Limite (±) *', 'valor', k ? rmN(k.valor) : '', { extra: ' inputmode="decimal"', dis: trancado }),
    campoUnidade: rmF('Unidade', 'unidade', k ? k.unidade : '', { dis: trancado }),
    campoRelativo: rmSel('Limite relativo', 'relativo', rmOpts([[0, 'Não (na unidade da medição)'], [1, 'Sim (% da leitura)']], k ? k.relativo : 0), { dis: trancado }),
    campoRegra: rmSel('Regra de decisão', 'regra', rmOpts([['conservadora', 'Conservadora: |erro|+erro padrão+incerteza < limite'], ['simples', 'Simples: |erro| ≤ limite']], k ? k.regra : 'conservadora'), { dis: trancado }),
    campoDesde,
    campoFonte: rmF('Fonte (norma, cláusula ou procedimento) *', 'fonte', ed ? k.fonte || '' : '', { w: 1, ph: 'Ex.: PGQ 71.1 rev. 3, quadro 2; EN 1090-2 cl. 6.4.3' }),
    notas: ed ? e(k.notas || '') : '',
    acao: ed ? 'critEditar' : 'critGuardar',
    historico: ed ? rmCritHistorico(k) : '',
    botaoApagar: ed ? `<button class="s perigo" data-rm="critApagar" data-id="${k.id}" title="Apagar este critério (fica na Reciclagem)">🗑 Apagar</button>` : '',
    id: k ? k.id : ''
  }));
}
rmA.critNovo = () => rmCritDlg(null);
rmA.critVer = d => rmCritDlg(rmS.d.criterios.find(k => k.id == d.id));
rmA.critRestVer = async d => {
  const x = rmS.d.criterios.find(k => k.id == d.id);
  if (!x) return;
  const atual = rmS.d.criterios.find(k => k.grupo === x.grupo && k.ativo);
  if (!atual) return;
  const linhas = [`Restaurar a versão v${x.versao} de «${x.nome}»?`, `A v${x.versao} volta a ser a atual (limite ±${rmN(x.valor)} ${x.unidade || ''}, regra «${x.regra}») e a v${atual.versao} é apagada (fica na Reciclagem e pode ser recuperada).`];
  if (atual.n_equip) linhas.push(`${atual.n_equip} RMM(s) que usam o critério passam para a v${x.versao}.`);
  if (atual.n_cal) linhas.push(`${atual.n_cal} verificação(ões) feitas com a v${atual.versao} guardam a sua própria cópia e não mudam.`);
  if (!(await confirmar(linhas.join('\n'), { ok: 'Restaurar v' + x.versao }))) return;
  const r = await rmEnviar('POST', '/api/rmm/criterios/' + d.id + '/restaurar-versao', {});
  rmFechar();
  toast('Versão v' + r.versao + ' restaurada; a v' + r.apagada + ' foi para a Reciclagem.', 'ok');
  await rmRecarregar();
};
rmA.critEd = d => rmCritDlg(rmS.d.criterios.find(k => k.id == d.id), 'editar');
rmA.critEditar = async d => {
  const r = await rmEnviar('PUT', '/api/rmm/criterios/' + d.id, rmLer('#rm-fc'));
  rmFechar();
  toast(r.alterado ? 'Critério atualizado.' : 'Nada foi alterado.', 'ok');
  await rmRecarregar();
};
rmA.critApagar = async d => {
  const k = rmS.d.criterios.find(x => x.id == d.id);
  if (!k) return;
  const ant = rmS.d.criterios.filter(x => x.grupo === k.grupo && x.versao < k.versao).sort((a, b) => b.versao - a.versao)[0],
    linhas = [`Apagar o critério «${k.nome}» (v${k.versao})?`];
  if (k.n_equip) linhas.push(ant && k.ativo ? `${k.n_equip} RMM(s) que o usam passam para a versão anterior (v${ant.versao}).` : `${k.n_equip} RMM(s) ficam sem critério até lhes escolher outro.`);
  else if (ant && k.ativo) linhas.push(`A versão anterior (v${ant.versao}) volta a ser a atual.`);
  if (k.n_cal) linhas.push(`${k.n_cal} verificação(ões) já feitas guardam a sua própria cópia do critério e não mudam.`);
  linhas.push('Fica na Reciclagem (Administração › Reciclagem) e pode ser restaurado.');
  if (!(await confirmar(linhas.join('\n'), { ok: 'Apagar critério' }))) return;
  const r = await api('/api/rmm/criterios/' + d.id, { method: 'DELETE' }).then(x => x.json());
  rmFechar();
  toast('Critério apagado' + (r.voltouVersao ? ' — voltou a versão v' + r.voltouVersao + '.' : '.'), 'ok');
  await rmRecarregar();
};
rmA.critRever = async d => {
  await rmEnviar('POST', '/api/rmm/criterios/' + d.id + '/rever', {});
  toast('Revisão confirmada.', 'ok');
  await rmRecarregar();
};
rmA.critAplicar = async d => {
  if (!(await confirmar('Aplicar este critério a todos os RMMs internos do mesmo tipo que ainda não têm critério?', { perigo: false }))) return;
  const r = await rmEnviar('POST', '/api/rmm/criterios/' + d.id + '/aplicar-tipo', {});
  toast(r.aplicados + ' RMM(s) atualizado(s).', 'ok');
  await rmRecarregar();
};
rmA.critGuardar = async d => {
  await rmEnviar('POST', d.id ? '/api/rmm/criterios/' + d.id + '/nova-versao' : '/api/rmm/criterios', rmLer('#rm-fc'));
  rmFechar();
  toast('Critério guardado.', 'ok');
  await rmRecarregar();
};

// ---------------------------------------------------------------- tipos de RMM
const RM_CATS = [['inspecao', 'Inspeção visual', 'Registo simples: data, próxima intervenção, tipo e executante.'], ['verificacao', 'Verificação interna/externa', 'Registo completo: leituras, critério de aceitação, padrão ou certificado.']];
LP.criar({
  id: 'rmm_tipos',
  ensina: { titulo: 'Ainda não há tipos', texto: 'Um tipo de RMM (paquímetro, manómetro…) agrupa os RMMs parecidos e define o seu RMM padrão.', novo: '[data-rm="tipoNovo"]' },
  pg: 'rmtipos',
  nome: 'Tipos_RMM',
  un: 'tipos',
  un1: 'tipo',
  busca: 'Pesquisar tipo ou RMM padrão…',
  base: () => (rmS.d ? rmS.d.tipos : []),
  chave: t => t.id,
  pesq: t => [t.nome, (rmEq(t.padrao_id) || {}).codigo, (rmEq(t.padrao_id) || {}).designacao].join(' '),
  abrir: t => (rmEd() ? rmTipoDlg(t) : undefined),
  acoes: () => (rmEd() ? '<button class="p" data-rm="tipoNovo" data-cat="verificacao">＋ Novo tipo</button>' : ''),
  vazio: f => (f ? 'Nenhum tipo com estes filtros.' : 'Ainda não há tipos.'),
  pilulas: [['', 'Todos', () => true], ...RM_CATS.map(([cat, nome]) => [cat, nome, t => (t.categoria || 'verificacao') === cat])],
  ordem: L => L.sort((a, b) => rmCmp(a.categoria || 'verificacao', b.categoria || 'verificacao') * -1 || rmCmp(a.nome, b.nome)),
  colunas: {
    nome: { rot: 'Tipo', v: t => t.nome, cel: t => `<b>${e(t.nome)}</b>` },
    cat: { rot: 'Grupo', v: t => t.categoria || 'verificacao', cel: t => e((RM_CATS.find(c => c[0] === (t.categoria || 'verificacao')) || [0, '—'])[1]) },
    padrao: { rot: 'RMM padrão', v: t => (rmEq(t.padrao_id) || {}).codigo || '', cel: t => { const q = rmEq(t.padrao_id); return q ? `${e(q.codigo)} · ${e(q.designacao)}` : '—'; } },
    n: { rot: 'RMMs', v: t => t.n, cel: t => t.n },
    acoes: { rot: 'Ações', acao: true, cel: t => (rmEd() ? `<button class="s" data-rm="tipoEd" data-id="${t.id}">Editar</button>` : '') }
  },
  defeito: ['nome', 'cat', 'padrao', 'n', 'acoes'],
  fixa: 'nome',
  semExp: ['acoes']
});
function rmTiposLista() {
  return LP.corpo('rmm_tipos');
}
function rmTipoDlg(t, cat) {
  cat = t ? t.categoria || 'verificacao' : cat || 'verificacao';
  const padroes = rmS.d.equipamentos.filter(p => p.e_padrao).map(p => [p.id, p.codigo + ' · ' + p.designacao]);
  rmDlg(modelo('rmm/tipo-form', { titulo: t ? 'Tipo «' + e(t.nome) + '»' : 'Novo tipo de RMM', campoNome: rmF('Nome *', 'nome', t ? t.nome : '', { w: 1 }), campoGrupo: rmSel('Grupo *', 'categoria', rmOpts(RM_CATS.map(([k, n]) => [k, n]), cat)), campoPadrao: rmSel('RMM padrão', 'padrao_id', rmOpts(padroes, t ? t.padrao_id : '', '— nenhum —')), id: t ? t.id : '', botaoApagar: t && !t.n ? `<button class="s rm-perigo" data-rm="tipoApagar" data-id="${t.id}">Apagar</button>` : '' }));
}
rmA.tipoNovo = d => rmTipoDlg(null, d.cat);
rmA.tipoEd = d => rmTipoDlg(rmS.d.tipos.find(t => t.id == d.id));
rmA.tipoGuardar = async d => {
  await rmEnviar(d.id ? 'PUT' : 'POST', '/api/rmm/tipos' + (d.id ? '/' + d.id : ''), rmLer('#rm-ft'));
  rmFechar();
  toast('Tipo guardado.', 'ok');
  await rmRecarregar();
};
rmA.tipoApagar = async d => {
  if (!(await confirmar('Apagar este tipo de RMM?'))) return;
  await api('/api/rmm/tipos/' + d.id, { method: 'DELETE' });
  rmFechar();
  await rmRecarregar();
};
