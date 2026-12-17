/* build:29 */
/* =====================================================================
   RMM › EQUIPAMENTOS — lista com filtros e a ficha de cada equipamento (dados, verificações, ficheiros e movimentos).
   O detentor é uma Pessoa do cadastro (Configurações › Pessoas).
   ===================================================================== */

/** Família e grupo (Cadastros › Famílias e grupos): só os ativos, mais o valor que o equipamento já tem. */
const rmOptsGrupo = atual => rmOpts(rmS.d.grupos.filter(g => g.ativo || g.nome === atual).map(g => [g.nome, g.nome]), atual, '—');
const rmOptsFamilia = (grupo, atual) => rmOpts(((rmS.d.grupos.find(g => g.nome === grupo) || {}).familias || []).filter(f => f.ativo || f.nome === atual).map(f => [f.nome, f.nome]), atual, '—');
rmC.eqGrp = t => {
  const fam = t.closest('.f, .lote-val').querySelector('[data-f=familia]');
  if (fam) fam.innerHTML = rmOptsFamilia(t.value, '');
};

const rmEstChips = [['', 'Todos'], ['nu', 'Não podem ser usados'], ['A vencer', 'A vencer'], ['Em dia', 'Em dia'], ['Sem verificação', 'Sem verificação'], ['Fora de serviço', 'Fora de serviço'], ['Não sujeito', 'Não sujeitos']];

const rmEstOk = (x, est) => !est || (est === 'nu' ? (rmS.d.resumo.naoUtilizaveis || []).includes(x.id) : est === 'A vencer' ? ['A vencer', 'Urgente'].includes(x.estado_cal) : x.estado_cal === est);
const rmSN = v => (v ? 'Sim' : '—');
/** Foto do RMM; sem foto usa o logótipo definido em Aparência (ou, se também não houver, um ícone). */
const rmFotoProp = x => !!x.foto;
const rmFotoSrc = x => (x.foto ? `/api/rmm/foto/${x.id}?v=${encodeURIComponent(x.foto)}` : APAR.logo ? '/api/logo?v=' + encodeURIComponent(APAR.logoV) : '');
const rmFotoImg = (x, cls) => {
  const src = rmFotoSrc(x);
  return src ? `<img class="${cls}${x.foto ? '' : ' rm-logo'}" loading="lazy" src="${src}" alt="${x.foto ? 'Foto de ' + e(x.codigo) : 'Logótipo (este RMM não tem foto)'}">` : `<span class="${cls} sem" aria-hidden="true">🖥️</span>`;
};
rmColDefs.eq = [
  { k: 'foto', rot: 'Foto', def: 1, get: x => (x.foto ? 'Sim' : 'Não'), cel: x => rmFotoImg(x, 'rm-th') },
  { k: 'codigo', rot: 'Código', def: 1, fixa: 1, cls: 'rm-cod', cel: x => e(x.codigo) },
  { k: 'designacao', rot: 'RMM', def: 1, cel: x => `<b>${e(x.designacao)}</b><div class="note">${e([x.grupo ? x.grupo + (x.familia ? ' › ' + x.familia : '') : '', x.marca, x.modelo, x.tipo].filter(Boolean).join(' · '))}</div>${(pend => (pend.length ? `<div class="note warn">⚠ ${e(pend.join(' · '))}</div>` : ''))(x.problemas.filter(p => p !== 'Sem critério de aceitação' && p !== 'Sem padrão definido'))}${[x.criterio_nome && 'Critério: ' + x.criterio_nome, x.padrao_cod && 'Padrão: ' + x.padrao_cod].filter(Boolean).length ? `<div class="note">${e([x.criterio_nome && 'Critério: ' + x.criterio_nome, x.padrao_cod && 'Padrão: ' + x.padrao_cod].filter(Boolean).join(' · '))}</div>` : ''}` },
  { k: 'tipo', rot: 'Tipo de RMM', cel: x => e(x.tipo || '—') },
  { k: 'grupo', rot: 'Família', cel: x => e(x.grupo || '—') },
  { k: 'familia', rot: 'Grupo', cel: x => e(x.familia || '—') },
  { k: 'marca', rot: 'Marca', cel: x => e(x.marca || '—') },
  { k: 'modelo', rot: 'Modelo', cel: x => e(x.modelo || '—') },
  { k: 'n_serie', rot: 'N.º de série', cel: x => e(x.n_serie || '—') },
  { k: 'localizacao', rot: 'Localização', cel: x => e(x.localizacao || '—') },
  { k: 'detentor', rot: 'Detentor', def: 1, cel: x => `${e(x.detentor || '—')}${x.detentor_setor ? `<div class="note">${e(x.detentor_setor)}</div>` : ''}` },
  { k: 'detentor_setor', rot: 'Setor do detentor', cel: x => e(x.detentor_setor || '—') },
  { k: 'modo', rot: 'Verificação', def: 1, cel: x => `${e(x.modo || '—')}<div class="note">${x.periodicidade ? 'de ' + x.periodicidade + ' em ' + x.periodicidade + ' meses' : 'sem periodicidade'}</div>` },
  { k: 'periodicidade', rot: 'Periodicidade (meses)', cel: x => (x.periodicidade ? x.periodicidade : '—') },
  { k: 'padrao_cod', rot: 'Padrão de referência', cel: x => e(x.padrao_cod || '—') },
  { k: 'criterio_nome', rot: 'Critério de aceitação', cel: x => e(x.criterio_nome || '—') },
  { k: 'ultima', rot: 'Última', def: 1, cel: x => (x.ultima ? fmt(x.ultima) : '—') },
  { k: 'ultima_resultado', rot: 'Resultado da última', cel: x => rmRes(x.ultima_resultado) || '—' },
  { k: 'ultima_tipo', rot: 'Tipo da última', cel: x => e(x.ultima_tipo || '—') },
  { k: 'ultima_padrao', rot: 'Padrão usado na última', cel: x => e(x.ultima_padrao || '—') },
  { k: 'ultima_certificado', rot: 'Certificado da última', cel: x => e(x.ultima_certificado || '—') },
  { k: 'ultima_executante', rot: 'Executante / entidade da última', cel: x => e(x.ultima_executante || '—') },
  { k: 'proxima', rot: 'Validade', def: 1, cel: x => `${x.proxima ? fmt(x.proxima) : '—'}<div class="note ${rmClasseDias(x)}">${e(rmPrazo(x))}</div>` },
  { k: 'dias', rot: 'Dias até à validade', cel: x => (x.dias == null ? '—' : x.dias) },
  { k: 'estado_cal', rot: 'Estado', def: 1, cel: x => `${rmBadge(x.estado_cal)}${x.estado !== 'Ativo' ? `<div class="note">${e(x.estado)}</div>` : ''}` },
  { k: 'estado', rot: 'Situação do RMM', cel: x => e(x.estado || '—') },
  { k: 'sujeito', rot: 'Sujeito a verificação', cel: x => rmSN(x.sujeito) },
  { k: 'e_padrao', rot: 'É padrão', cel: x => rmSN(x.e_padrao) },
  { k: 'n_cal', rot: 'N.º de verificações', cel: x => x.n_cal },
  { k: 'n_fich', rot: 'Ficheiros', cel: x => x.n_fich },
  { k: 'obs', rot: 'Observações', cel: x => e(x.obs || '—') }
];
/* A lista de RMM usa a lista padrão (LP): é a origem do desenho que as outras listas copiam. As colunas (rmColDefs.eq) vêm de cima. */
const rmLpCols = defs => Object.fromEntries(defs.filter((d, i) => defs.findIndex(z => z.k === d.k) === i).map(d => [d.k, { rot: d.rot, v: d.get || (x => x[d.k]), cel: d.cel }]));
/** Os ids (números) das linhas selecionadas de «eq» ou «cal». */
const rmSelIds = l => [...LP.est['rmm_' + l].sel].map(Number);
LP.criar({
  id: 'rmm_eq',
  ensina: { titulo: 'Ainda não há RMMs', texto: 'RMM são os recursos de monitorização e medição (paquímetros, manómetros…) que precisam de verificação periódica. Crie o primeiro, ou importe-os de Excel, e o programa passa a avisar quando vencem.', novo: '[data-rm="eqNovo"]' },
  pg: 'rmeq',
  nome: 'RMM',
  un: 'RMMs',
  un1: 'RMM',
  busca: 'Pesquisar código, nome, detentor, marca, nº de série, padrão…',
  base: () => (rmS.d ? rmS.d.equipamentos.filter(x => LP.est.rmm_eq.x.abat || x.estado !== 'Inativo') : []),
  chave: x => x.id,
  pesq: x => [x.codigo, x.designacao, x.detentor, x.marca, x.modelo, x.n_serie, x.localizacao, x.grupo, x.familia, x.padrao_cod, x.ultima_certificado].join(' '),
  abrir: x => rmA.eqAbrir({ id: x.id }),
  acoes: () => `${rmEd() && podeFlag('rmmCriar') ? '<button class="p" data-rm="eqNovo">＋ Novo RMM</button>' : ''}${typeof qrLeitorBotao === 'function' ? qrLeitorBotao() : ''}${rmXlBotoes('rm_equip')}<a href="/api/rmm/exportar/plano.csv" download><button class="s">Exportar (Excel/CSV)</button></a>`,
  selExtra: () => `${rmEd() ? '<button class="s" data-rm="loteAbrir">✎ Editar selecionados</button>' : ''}<button class="p" data-rm="selImprimir" data-l="eq">🖨 Imprimir selecionados</button>`,
  vazio: f => (f ? 'Nenhum RMM com estes filtros.' : rmS.d.equipamentos.length ? 'Nenhum RMM para mostrar.' : 'Ainda não há RMMs.' + (rmEd() ? ' Use «＋ Novo RMM» ou importe de Excel para começar.' : '')),
  pilulas: rmEstChips.map(([k, t]) => [k, t, x => rmEstOk(x, k)]),
  pilulasFiltradas: true,
  filtros: [
    { k: 'modo', todos: 'Interna e externa', opcoes: () => [['Interna', 'Verificação interna'], ['Externa', 'Verificação externa']], teste: (x, v) => x.modo === v },
    { k: 'tipo', todos: 'Todos os tipos', opcoes: () => rmS.d.tipos.map(t => [String(t.id), t.nome]), teste: (x, v) => String(x.tipo_id) === v },
    { k: 'grupo', todos: 'Todas as famílias', opcoes: () => rmS.d.grupos.map(g => [g.nome, g.nome]), teste: (x, v) => x.grupo === v },
    { k: 'det', todos: 'Todos os detentores', opcoes: () => [...new Set(rmS.d.equipamentos.map(x => x.detentor).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'pt')).map(x => [x, x]), teste: (x, v) => x.detentor === v },
    { k: 'prob', todos: 'Dados completos e em falta', opcoes: b => [['todos', 'Qualquer dado em falta'], ...[...new Set(b.flatMap(x => x.problemas))].sort().map(x => [x, x])], teste: (x, v) => (v === 'todos' ? x.problemas.length > 0 : x.problemas.includes(v)) }
  ],
  extras: [{ k: 'abat', rot: 'mostrar inativos', teste: () => true }], // o efeito está em «base»
  ordem: L => L.sort((a, b) => rmCmp(a.codigo, b.codigo)),
  colunas: rmLpCols(rmColDefs.eq),
  defeito: rmColDefs.eq.filter(d => d.def).map(d => d.k),
  fixa: 'codigo'
});
/** Leva à lista de RMM com a aba e o filtro de dados em falta já escolhidos. */
function rmFiltrarEq(est, prob) {
  Object.assign(LP.est.rmm_eq, { p: est || '', q: '', f: prob ? { prob: prob === true ? 'todos' : prob } : {}, x: {}, ab: '' });
  LP.est.rmm_eq.sel.clear();
}
function rmEquipV() {
  return modelo('rmm/lista', { cabecalho: rmCab('RMMs', 'Todos os RMMs (recursos de monitorização e medição). Clique num (ou prima Enter) para ver a ficha, o histórico e registar uma verificação.', ''), lista: LP.corpo('rmm_eq') });
}
rmC.eqTipoSel = t => {
  const tp = rmS.d.tipos.find(q => q.id == t.value),
    p = document.querySelector('#rm-fe [data-f=padrao_id]');
  if (tp && tp.padrao_id && p) p.value = String(tp.padrao_id); // ao ligar o tipo, o RMM padrão do tipo passa para o RMM
};
/** Reduz a foto para no máximo 800 px (JPEG) antes de a enviar. */
async function rmRedim(f, max = 800) {
  const bm = await createImageBitmap(f),
    k = Math.min(1, max / Math.max(bm.width, bm.height)),
    cv = document.createElement('canvas');
  cv.width = Math.round(bm.width * k);
  cv.height = Math.round(bm.height * k);
  cv.getContext('2d').drawImage(bm, 0, 0, cv.width, cv.height);
  return new Promise(r => cv.toBlob(r, 'image/jpeg', 0.8));
}
/** Envia a foto; se o servidor ainda for o antigo (não foi reiniciado após a atualização), explica o que fazer em vez do erro técnico. */
async function rmFotoEnviar(id, blob) {
  try {
    await api('/api/rmm/foto/' + id, { method: 'POST', body: blob });
  } catch (x) {
    if (/utf-8|codec|decode/i.test(x.message || '') || x.status === 404) throw new Error('O servidor ainda está na versão anterior ao envio de fotos. Reinicie o SGQ (feche e abra o servidor) e tente de novo.');
    throw x;
  }
}
rmC.eqFoto = async t => {
  const f = t.files && t.files[0];
  if (!f) return;
  const b = await rmRedim(f);
  await rmFotoEnviar(t.dataset.id, b);
  toast('Foto guardada.', 'ok');
  await rmRecarregar();
  await rmA.eqAbrir({ id: t.dataset.id, keep: 1 });
};
rmA.eqFotoX = async d => {
  if (!(await confirmar('Remover a foto deste RMM? Passa a mostrar o logótipo.', { ok: 'Remover' }))) return;
  await api('/api/rmm/foto/' + d.id, { method: 'DELETE' });
  toast('Foto removida.', 'ok');
  await rmRecarregar();
  await rmA.eqAbrir({ id: d.id, keep: 1 });
};
rmC.eqFotoNova = async t => {
  const f = t.files && t.files[0];
  if (!f) return;
  if (rmS.nf) URL.revokeObjectURL(rmS.nf.url);
  const blob = await rmRedim(f);
  rmS.nf = { blob, url: URL.createObjectURL(blob) };
  $('#rm-nprev').innerHTML = `<img class="rm-ph" src="${rmS.nf.url}" alt="">`;
  $('#rm-nfx').hidden = false;
};
rmA.eqFotoNovaX = () => {
  if (rmS.nf) URL.revokeObjectURL(rmS.nf.url);
  rmS.nf = null;
  $('#rm-nprev').innerHTML = '<span class="rm-ph sem">Sem foto</span>';
  $('#rm-nfx').hidden = true;
  const i = document.querySelector('#dlg input[type=file]');
  if (i) i.value = '';
};

// ---------------------------------------------------------------- novo equipamento
rmA.eqNovo = () => {
  rmS.nf = null;
  const ult = rmS.d.equipamentos.map(x => x.codigo).filter(c => /^\d+$/.test(c)).map(Number),
    sug = ult.length ? String(Math.max(...ult) + 1) : '';
  rmDlg(modelo('rmm/novo', { campoCodigo: rmF('Código *', 'codigo', sug), campoDesignacao: rmF('Designação *', 'designacao', ''), campoTipo: rmSel('Tipo', 'tipo_id', rmOpts(rmS.d.tipos.map(t => [t.id, t.nome]), '', '—')), opcoesGrupo: rmOptsGrupo(''), opcoesFamilia: rmOptsFamilia('', ''), opcoesDetentor: rmPessoasOpts('', ''), campoSujeito: rmSel('Sujeito a verificação', 'sujeito', rmOpts([[1, 'Sim'], [0, 'Não']], 1)), campoModo: rmSel('Verificação', 'modo', rmOpts([['Interna', 'Interna (feita cá)'], ['Externa', 'Externa (laboratório)']], '', '— por definir —')), campoPeriodicidade: rmF('Periodicidade (meses)', 'periodicidade', '', { type: 'number' }) }));
};
rmA.fechar = () => rmFechar();
/** Duplicar um RMM: copia os dados (menos código, n.º de série, verificações e ficheiros) para um RMM novo. */
rmA.eqDup = async d => {
  const x = await rmGet('/api/rmm/equipamentos/' + d.id),
    ult = rmS.d.equipamentos.map(q => q.codigo).filter(c => /^\d+$/.test(c)).map(Number);
  rmS.dup = x;
  rmDlg(modelo('rmm/duplicar', { codigo: e(x.codigo), designacao: e(x.designacao), campoCodigo: rmF('Código *', 'codigo', ult.length ? String(Math.max(...ult) + 1) : ''), campoDesignacao: rmF('Designação *', 'designacao', x.designacao + ' (cópia)'), campoSerie: rmF('N.º de série', 'n_serie', ''), id: x.id }));
};
rmA.eqDupOk = async () => {
  const x = rmS.dup,
    n = rmLer('#rm-fd'),
    corpo = {};
  ['marca', 'modelo', 'localizacao', 'obs', 'grupo', 'familia', 'tipo_id', 'sujeito', 'modo', 'detentor_id', 'detentor', 'periodicidade', 'padrao_id', 'criterio_id', 'e_padrao', 'erro_padrao', 'incerteza_padrao', 'un_padrao'].forEach(k => (corpo[k] = x[k] == null ? '' : x[k]));
  if (corpo.detentor_id) corpo.detentor = '';
  corpo.estado = 'Ativo';
  Object.assign(corpo, n);
  const r = await rmEnviar('POST', '/api/rmm/equipamentos', corpo);
  toast('RMM duplicado.', 'ok');
  await rmRecarregar();
  rmA.eqAbrir({ id: r.id });
};
rmA.eqNovoOk = async () => {
  const r = await rmEnviar('POST', '/api/rmm/equipamentos', rmLer('#rm-fn'));
  if (rmS.nf) {
    try {
      await rmFotoEnviar(r.id, rmS.nf.blob);
    } catch (x) {
      toast('O RMM foi criado, mas a foto não: ' + x.message, 'erro');
    }
    URL.revokeObjectURL(rmS.nf.url);
    rmS.nf = null;
  }
  toast('RMM criado.', 'ok');
  await rmRecarregar();
  rmA.eqAbrir({ id: r.id });
};

// ---------------------------------------------------------------- ficha do equipamento
const rmEqPane = (k, t, n) => `<button role="tab" aria-selected="${rmS.eqTab === k}" data-rm="eqTab" data-k="${k}">${t}${n != null ? ` <small>${n}</small>` : ''}</button>`;
rmA.eqTab = d => {
  rmS.eqTab = d.k;
  document.querySelectorAll('.rm-abas button').forEach(b => b.setAttribute('aria-selected', b.dataset.k === d.k));
  document.querySelectorAll('.rm-pane').forEach(p => (p.hidden = p.dataset.k !== d.k));
};
rmA.eqAbrir = async d => {
  if (!d.keep) rmS.eqTab = 'dados';
  const x = await rmGet('/api/rmm/equipamentos/' + d.id);
  rmEqFicha(x);
};
function rmEqFicha(x) {
  rmS.fichaAberta = x.id;
  rmS.volta = null;
  const ed = rmEd(),
    dis = ed ? '' : ' disabled',
    padroes = rmS.d.equipamentos.filter(p => p.e_padrao && p.id !== x.id).map(p => [p.id, p.codigo + ' · ' + p.designacao + ' (' + p.estado_cal + ')']),
    crs = rmS.d.criterios.filter(k => k.ativo || k.id === x.criterio_id).map(k => [k.id, k.nome + ' (v' + k.versao + ')']);
  const resumo = modelo('rmm/ficha-resumo', { ultima: x.ultima ? fmt(x.ultima) : '—', classeDias: rmClasseDias(x), proxima: x.proxima ? fmt(x.proxima) : '—', prazo: e(rmPrazo(x)), detentor: e(x.detentor || '—'), setor: e(x.detentor_setor || ''), modo: e(x.modo || 'por definir'), periodicidade: x.periodicidade ? x.periodicidade + ' meses' : '' });
  const dados = modelo('rmm/ficha-dados', { oculto: rmS.eqTab === 'dados' ? '' : 'hidden', foto: rmFotoImg(x, 'rm-ph'), botaoFoto: ed ? `<label class="s rm-flbl">📷 ${x.foto ? 'Trocar foto' : 'Escolher foto'}<input type="file" accept="image/*" data-rmc="eqFoto" data-id="${x.id}" hidden></label><label class="s rm-flbl so-toque">📸 Tirar foto<input type="file" accept="image/*" capture="environment" data-rmc="eqFoto" data-id="${x.id}" hidden></label> ${x.foto ? `<button type="button" class="s" data-rm="eqFotoX" data-id="${x.id}">Remover foto</button>` : ''}` : '', dicaFoto: x.foto ? 'Ajuda a reconhecer o RMM (aparece na lista e na ficha).' : 'Sem foto: aparece o logótipo definido em Aparência.', notaFoto: ed ? 'A foto é reduzida automaticamente.' : '', campoCodigo: rmF('Código *', 'codigo', x.codigo, { dis: !ed }), campoDesignacao: rmF('Designação *', 'designacao', x.designacao, { dis: !ed }), campoTipo: rmSel('Tipo', 'tipo_id', rmOpts(rmS.d.tipos.map(t => [t.id, t.nome]), x.tipo_id, '—'), { dis: !ed, ch: 'eqTipoSel' }), desativar: dis, opcoesGrupo: rmOptsGrupo(x.grupo), opcoesFamilia: rmOptsFamilia(x.grupo, x.familia), campoMarca: rmF('Marca', 'marca', x.marca, { dis: !ed }), campoModelo: rmF('Modelo', 'modelo', x.modelo, { dis: !ed }), campoSerie: rmF('Nº de série', 'n_serie', x.n_serie, { dis: !ed }), opcoesDetentor: rmPessoasOpts(x.detentor_id, x.detentor), detentorTexto: e(x.detentor_id ? '' : x.detentor || ''), campoLocal: rmF('Localização', 'localizacao', x.localizacao, { dis: !ed }), campoSujeito: rmSel('Sujeito a verificação', 'sujeito', rmOpts([[1, 'Sim'], [0, 'Não']], x.sujeito), { dis: !ed }), campoModo: rmSel('Verificação', 'modo', rmOpts([['Interna', 'Interna (feita cá)'], ['Externa', 'Externa (laboratório)']], x.modo, '— por definir —'), { dis: !ed }), campoPeriodicidade: rmF('Periodicidade (meses)', 'periodicidade', x.periodicidade, { type: 'number', dis: !ed }), campoEstado: rmSel('Estado do RMM', 'estado', rmOpts(['Ativo', 'Fora de serviço', 'Em reparação', 'Inativo'].map(s => [s, s]), x.estado), { dis: !ed }), campoPadrao: rmSel('Padrão usado (verificação interna)', 'padrao_id', rmOpts(padroes, x.padrao_id, '—'), { dis: !ed }), campoCriterio: rmSel('Critério de aceitação', 'criterio_id', rmOpts(crs, x.criterio_id, '— sem critério —'), { dis: !ed }), abrirPadrao: x.e_padrao ? ' open' : '', campoEPadrao: rmSel('É padrão de referência', 'e_padrao', rmOpts([[0, 'Não'], [1, 'Sim']], x.e_padrao), { dis: !ed }), campoUnidade: rmF('Unidade (erro/incerteza)', 'un_padrao', x.un_padrao, { dis: !ed }), campoErro: rmF('Erro do padrão (certificado)', 'erro_padrao', rmN(x.erro_padrao), { dis: !ed }), campoIncerteza: rmF('Incerteza do padrão (certificado)', 'incerteza_padrao', rmN(x.incerteza_padrao), { dis: !ed }), obs: e(x.obs) });
  const cals = modelo('rmm/ficha-verificacoes', { oculto: rmS.eqTab === 'cals' ? '' : 'hidden', tabela: x.calibracoes.length ? `<div class="tw"><table class="rm-tab"><thead><tr><th>Data</th><th>Tipo</th><th>Resultado</th><th>Validade</th><th>Entidade / certificado / padrão</th><th>Anexos</th><th>Estado</th></tr></thead><tbody>${x.calibracoes.map(c => `<tr class="c" data-rm="calAbrir" data-id="${c.id}"><td>${fmt(c.data)}</td><td>${e(c.tipo)}</td><td>${rmRes(c.resultado) || '—'}</td><td>${c.proxima ? fmt(c.proxima) : '—'}</td><td>${e([c.entidade, c.certificado, c.padrao_cod && 'padrão ' + c.padrao_cod].filter(Boolean).join(' · ') || '—')}${c.origem ? `<div class="note">${e(c.origem)}</div>` : ''}</td><td>${c.n_fich ? '📎 ' + c.n_fich : c.tipo === 'Externa' && c.estado === 'Concluída' ? '<span class="note warn">sem certificado</span>' : '—'}</td><td>${rmEstIco(c)}</td></tr>`).join('')}</tbody></table></div>` : '<div class="rm-vazio">Ainda não há verificações registadas.</div>', botaoNova: ed && x.sujeito ? `<div class="bar"><button class="p" data-rm="calNova" data-id="${x.id}">＋ Nova verificação</button></div>` : '' });
  const fich = modelo('rmm/ficha-ficheiros', { oculto: rmS.eqTab === 'fich' ? '' : 'hidden', ficheirosCal: (x.ficheiros_cal || []).length ? `<h4>Certificados e anexos das verificações</h4>${x.ficheiros_cal.map(f => `<div class="rm-fich"><a href="/api/rmm/ficheiros/${f.id}" target="_blank" rel="noopener">📎 ${e(f.nome)}</a><span class="note">verificação ${e(f.tipo)} de ${fmt(f.data)} · ${e(f.estado)}</span><button class="s" data-rm="calAbrir" data-id="${f.calibracao_id}">Abrir verificação</button></div>`).join('')}<h4>Ficheiros do RMM</h4>` : '', ficheiros: x.ficheiros.map(f => `<div class="rm-fich"><a href="/api/rmm/ficheiros/${f.id}" target="_blank" rel="noopener">📎 ${e(f.nome)}</a><span class="note">${e(f.criado_por)} · ${e((f.criado_em || '').slice(0, 10).split('-').reverse().join('/'))}</span>${rmAnular() ? `<button class="s" data-rm="fichDel" data-id="${f.id}" data-eq="${x.id}">Remover</button>` : ''}</div>`).join('') || '<div class="rm-vazio">Sem ficheiros.</div>', anexar: ed ? `<div class="bar"><label class="rm-upl"><input type="file" id="rm-fup" data-rmc="fichEq" data-eq="${x.id}"> <span>＋ Anexar ficheiro</span></label></div>` : '' });
  const movs = modelo('rmm/ficha-movimentos', { oculto: rmS.eqTab === 'movs' ? '' : 'hidden', movimentos: x.movimentos.map(m => `<div class="rm-mov"><b>${fmt(m.data)}</b> <span class="rm-b rm-b-mut">${e(m.tipo)}</span> ${e(m.de || '—')} → ${e(m.para || '—')} ${m.notas ? `<span class="note">· ${e(m.notas)}</span>` : ''}</div>`).join('') || '<div class="rm-vazio">Sem movimentos.</div>', formulario: ed ? `<div class="f rm-movf" id="rm-fm"><label>Tipo *<select data-f="tipo">${rmOpts(['Troca', 'Atribuição', 'Devolução', 'Reparação', 'Abate'].map(s => [s, s]))}</select></label><label>Para (pessoa)<select data-f="para_id">${rmPessoasOpts('', '')}</select></label><label class="w">Notas<input data-f="notas" placeholder="Opcional"></label></div><div class="bar"><button class="s" data-rm="movOk" data-id="${x.id}">Registar movimento</button></div>` : '' });
  const nRascunhos = x.calibracoes.filter(c => c.estado === 'Rascunho').length;
  rmDlg(modelo('rmm/ficha', { botaoEmail: emfBt('rmm', '', '', podeFlag('rmmExportar') ? [`/api/rmm/equipamentos/${x.id}/ficha.pdf`, `ficha-rmm-${x.codigo}.pdf`] : null), botaoPdf: !podeFlag('rmmExportar') ? '' : `<a class="s" href="/api/rmm/equipamentos/${x.id}/ficha.pdf" target="_blank" rel="noopener" title="PDF com os dados, a situação, as verificações, os ficheiros e os movimentos deste RMM">📄 Ficha em PDF</a>`, codigo: e(x.codigo), designacao: e(x.designacao), estado: rmBadge(x.estado_cal), avisoProblemas: (x.problemas.length ? `<p class="rm-aviso">⚠ ${e(x.problemas.join(' · '))}</p>` : '') + ((x.dependentes || []).length ? `<p class="rm-aviso">🔗 Este padrão é usado por ${x.dependentes.length} ${x.dependentes.length === 1 ? 'RMM' : 'RMMs'} (${e(x.dependentes.slice(0, 8).map(d => d.codigo).join(', '))}${x.dependentes.length > 8 ? '…' : ''}). Se a validade dele acabar, ${x.dependentes.length === 1 ? 'esse RMM deixa' : 'esses RMMs deixam'} de poder ser verificado${x.dependentes.length === 1 ? '' : 's'} internamente.</p>` : '') + (nRascunhos ? `<p class="rm-aviso">📝 ${nRascunhos === 1 ? 'Há 1 verificação em rascunho' : 'Há ' + nRascunhos + ' verificações em rascunho'}: só conta depois de aberta e concluída (botão «Concluir e assinar»).</p>` : ''), resumo, abaDados: rmEqPane('dados', 'Dados'), abaCals: rmEqPane('cals', 'Verificações', x.calibracoes.length), abaFich: rmEqPane('fich', 'Ficheiros', x.ficheiros.length), abaMovs: rmEqPane('movs', 'Movimentos', x.movimentos.length), dados, cals, fich, movs, botaoGuardar: ed ? `<button class="p" data-rm="eqGuardar" data-id="${x.id}">Guardar alterações</button>` : '', botaoNovaVerif: ed && x.sujeito ? `<button class="s" data-rm="calNova" data-id="${x.id}">＋ Nova verificação</button>` : '', botaoDuplicar: ed ? `<button class="s" data-rm="eqDup" data-id="${x.id}" title="Cria outro RMM com estes dados">⧉ Duplicar</button>` : '', botaoEliminar: rmAnular() ? `<button class="s rm-perigo" data-rm="eqEliminar" data-id="${x.id}" data-cod="${e(x.codigo)}">Apagar</button>` : '' }), true);
}
const rmDadosEq = () => {
  const o = rmLer('#rm-fe'),
    v = o.detentor_id;
  if (v === '_t') o.detentor_id = '';
  else o.detentor = '';
  return o;
};
rmA.eqGuardar = async d => {
  await rmEnviar('PUT', '/api/rmm/equipamentos/' + d.id, rmDadosEq());
  rmFechar();
  toast('RMM guardado.', 'ok');
  await rmRecarregar();
};
rmA.eqEliminar = async d => {
  if (!(await confirmar('Apagar o RMM ' + d.cod + '? Só é possível se não tiver verificações; senão passe-o a «Inativo».'))) return;
  await api('/api/rmm/equipamentos/' + d.id, { method: 'DELETE' });
  rmFechar();
  toast('RMM apagado.', 'ok');
  await rmRecarregar();
};
rmA.fichDel = async d => {
  if (!(await confirmar('Remover este ficheiro?'))) return;
  await api('/api/rmm/ficheiros/' + d.id, { method: 'DELETE' });
  await rmRecarregar();
  rmA.eqAbrir({ id: d.eq, keep: 1 });
};
rmA.movOk = async d => {
  const o = rmLer('#rm-fm');
  await rmEnviar('POST', '/api/rmm/movimentos', { equipamento_id: +d.id, tipo: o.tipo, para_id: o.para_id === '_t' ? '' : o.para_id, notas: o.notas });
  toast('Movimento registado.', 'ok');
  rmS.eqTab = 'movs';
  await rmRecarregar();
  rmA.eqAbrir({ id: d.id, keep: 1 });
};
rmC.fichEq = async t => {
  const f = t.files[0];
  if (!f) return;
  await rmUpload('/api/rmm/ficheiros?equipamento=' + t.dataset.eq, f);
  toast('Ficheiro anexado.', 'ok');
  rmS.eqTab = 'fich';
  await rmRecarregar();
  rmA.eqAbrir({ id: t.dataset.eq, keep: 1 });
};


/* ---------- edição em lote dos equipamentos selecionados ---------- */
rmA.loteAbrir = () => {
  const n = rmSelIds('eq').length,
    it = (k, rot, html) => `<div class="lote-it f" data-k="${k}"><label class="chk"><input type="checkbox" class="lote-on"> ${rot}</label><div class="lote-val">${html}</div></div>`,
    ativos = rmS.d.criterios.filter(c => c.ativo).map(c => [c.id, c.nome]),
    padroes = rmS.d.equipamentos.filter(x => x.e_padrao && !rmSelIds('eq').includes(x.id)).map(x => [x.id, x.codigo + ' · ' + x.designacao]);
  rmDlg(modelo('rmm/lote', { nSelecionados: n, campoDetentor: it('detentor_id', 'Detentor (pessoa)', `<select data-v>${rmPessoasOpts('', '')}</select>`), campoTipo: it('tipo_id', 'Tipo de RMM', `<select data-v>${rmOpts(rmS.d.tipos.map(t => [t.id, t.nome]), '', '— nenhum —')}</select>`), campoGrupo: it('grupo', 'Família e grupo', `<select data-v="grupo" data-rmc="eqGrp">${rmOptsGrupo('')}</select><select data-v="familia" data-f="familia">${rmOptsFamilia('', '')}</select>`), campoModo: it('modo', 'Modo de verificação', `<select data-v>${rmOpts([['Interna', 'Interna'], ['Externa', 'Externa']], '', '— por definir —')}</select>`), campoPeriodicidade: it('periodicidade', 'Periodicidade (meses)', '<input data-v type="number" min="1" max="240">'), campoCriterio: it('criterio_id', 'Critério de aceitação', `<select data-v>${rmOpts(ativos, '', '— nenhum —')}</select>`), campoPadrao: it('padrao_id', 'Padrão de referência', `<select data-v>${rmOpts(padroes, '', '— nenhum —')}</select>`), campoEstado: it('estado', 'Estado do RMM', `<select data-v>${rmOpts(['Ativo', 'Fora de serviço', 'Em reparação', 'Inativo'].map(x => [x, x]), 'Ativo')}</select>`), campoSujeito: it('sujeito', 'Sujeito a verificação', `<select data-v>${rmOpts([['1', 'Sim'], ['0', 'Não']], '1')}</select>`), campoLocal: it('localizacao', 'Localização', '<input data-v>') }));
};
rmA.loteAplicar = async () => {
  const campos = {};
  document.querySelectorAll('#dlg .lote-it').forEach(r => {
    if (!r.querySelector('.lote-on').checked) return;
    const k = r.dataset.k,
      v = r.querySelector('[data-v]').value;
    if (k === 'grupo') {
      campos.grupo = v;
      campos.familia = r.querySelector('[data-v=familia]').value;
    } else if (k === 'sujeito') campos.sujeito = v === '1';
    else if (['detentor_id', 'tipo_id', 'criterio_id', 'padrao_id', 'periodicidade'].includes(k)) campos[k] = v === '' ? null : +v;
    else campos[k] = v;
  });
  if (!Object.keys(campos).length) throw new Error('Marque pelo menos um campo para alterar.');
  const res = await rmEnviar('POST', '/api/rmm/equipamentos/lote', { ids: rmSelIds('eq'), campos });
  rmFechar();
  LP.est.rmm_eq.sel.clear();
  await rmRecarregar();
  toast(res.alterados + ' RMM(s) atualizado(s)' + (res.erros.length ? '. Não alterados: ' + res.erros.join(' | ') : '.'), res.erros.length ? 'erro' : 'ok');
};
