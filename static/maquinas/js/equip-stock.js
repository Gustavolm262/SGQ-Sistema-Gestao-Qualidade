/* build:6 */
/* =====================================================================
   MÁQUINAS › MATERIAIS — Movimentos de stock e Consumo (relatório).
   (continuação de equip-cadastros.js; carrega logo a seguir, na mesma ordem em que o código já estava)
   ===================================================================== */
// ------------------------------------------------------------------ MOVIMENTOS (histórico de stock)
/* Lista padrão. Os movimentos vêm do servidor (os 5000 mais recentes, com os anexos contados); pesquisa, filtros, abas, colunas, ordem e exportação são da lista padrão. */
const eqMvEst = () => (EQS.mv = EQS.mv || { d: null, k: '' });
const EQ_MV_LIMITE = 5000;
async function eqMovCarregar() {
  const m = eqMvEst(),
    k = String(EQ.versao);
  if (m.k === k) return;
  m.k = k;
  try {
    const r = await (await api('/api/equip/movimentos?pag=0&tam=' + EQ_MV_LIMITE)).json();
    if (m.k === k) m.d = r;
  } catch (z) {
    m.d = { erro: z.message, linhas: [], total: 0 };
  }
  if (emEqu() && EQS.sub === 'mat' && EQS.cms === 'mov') eqRepintar();
}
/** «cancelado» (a compra/entrada/saída não chegou a concretizar-se) ou «estornado» (aconteceu e foi revertida). */
const eqMovAnulRot = l => (l.an === 'cancelamento' ? 'cancelado' : 'estornado');
/** Tipo mostrado: o lançamento inverso chama-se «Cancelamento» ou «Estorno» conforme o caso. */
const eqMovTipoRot = l => (l.tipo === 'estorno_man' && l.an === 'cancelamento' ? 'Cancelamento' : (EQ_MOV_TIPO[l.tipo] || [l.tipo])[0]);
const eqMovL = () => (EQS.mv && EQS.mv.d && !EQS.mv.d.erro ? EQS.mv.d.linhas : []);
const eqMovGrupo = l => ({ compra: 'compras', entrada: 'entradas', saida: 'saidas', saida_man: 'saidas', ajuste: 'ajustes', estorno: 'estornos', estorno_man: 'estornos' }[l.tipo] || 'outros');
const eqMovValor = l => (['compra', 'entrada'].includes(l.tipo) && l.custo > 0 ? Math.round(l.qtd * l.custo * 100) / 100 : 0);
LP.criar({
  id: 'mov',
  pg: 'eqmov',
  nome: 'Movimentos_de_stock',
  un: 'movimentos',
  un1: 'movimento',
  busca: 'Pesquisar (material, fornecedor, documento, motivo, equipamento…)',
  base: eqMovL,
  chave: l => l.id,
  pesq: l => [l.mat, l.forn, l.doc, l.motivo, l.eq, l.por, EQ_MOV_TIPO[l.tipo] ? EQ_MOV_TIPO[l.tipo][0] : l.tipo].join(' '),
  abrir: l => eqMovDetalhe(l.id),
  acoes: () => (podeEq('mat') ? '<button class="p" data-eq="mvnovo">Novo movimento</button>' : ''),
  vazio: f => (f ? 'Nenhum movimento com estes filtros.' : 'Ainda não há movimentos de stock.'),
  pilulas: [
    ['todos', 'Todos', () => true],
    ['compras', 'Compras', l => eqMovGrupo(l) === 'compras'],
    ['entradas', 'Entradas', l => eqMovGrupo(l) === 'entradas'],
    ['saidas', 'Saídas', l => eqMovGrupo(l) === 'saidas'],
    ['ajustes', 'Ajustes', l => eqMovGrupo(l) === 'ajustes'],
    ['estornos', 'Cancel. e estornos', l => eqMovGrupo(l) === 'estornos' || !!l.est]
  ],
  filtros: [
    { k: 'mat', todos: 'Todos os materiais', opcoes: b => [...new Map(b.map(l => [l.mid, l.mat]))].sort((x, y) => eqNat(x[1], y[1])).map(([v, t]) => [String(v), t]), teste: (l, v) => String(l.mid) === v },
    { k: 'forn', todos: 'Todos os fornecedores', opcoes: b => [...new Map(b.filter(l => l.fid).map(l => [l.fid, l.forn]))].sort((x, y) => eqNat(x[1], y[1])).map(([v, t]) => [String(v), t]), teste: (l, v) => String(l.fid) === v }
  ],
  periodo: { rot: 'Data', valor: l => l.quando.slice(0, 10) },
  ordem: L => L.sort((a, b) => b.id - a.id),
  fraco: l => !!l.est,
  colunas: {
    quando: { rot: 'Quando', v: l => l.quando, cel: l => dt(l.quando) },
    mat: { rot: 'Material', v: l => l.mat, cel: l => `<b>${e(l.mat)}</b>` },
    tipo: { rot: 'Tipo', v: l => eqMovTipoRot(l), cel: l => `${e(eqMovTipoRot(l))}${l.est ? ' <span class="note">(' + eqMovAnulRot(l) + ')</span>' : ''}${l.estde ? ' <span class="note">(de n.º ' + l.estde + ')</span>' : ''}` },
    qtd: { rot: 'Quantidade', v: l => l.qtd, cel: l => `<span class="${l.qtd < 0 ? 'bad' : 'ok'}">${l.qtd > 0 ? '+' : ''}${eqNum(l.qtd)} ${e(l.un)}</span>` },
    saldo: { rot: 'Saldo', v: l => (l.saldo === null ? -1e12 : l.saldo), cel: l => (l.saldo === null ? '—' : eqNum(l.saldo) + ' ' + e(l.un)) },
    forn: { rot: 'Fornecedor', v: l => l.forn, cel: l => e(l.forn) || '—' },
    doc: { rot: 'Documento', v: l => l.doc, cel: l => e(l.doc) || '—' },
    valor: { rot: 'Valor', v: eqMovValor, cel: l => (eqMovValor(l) ? eqMoeda(eqMovValor(l)) : '—') },
    motivo: { rot: 'Motivo / equipamento', v: l => l.motivo, cel: l => `<span class="note">${e(l.motivo)}${l.eq ? ' · ' + e(l.eq) : ''}</span>` },
    por: { rot: 'Quem', v: l => l.por, cel: l => `<span class="note">${e(l.por) || '—'}</span>` },
    nf: { rot: 'Anexos', v: l => l.nf || 0, cel: l => (l.nf ? '📎 ' + l.nf : '—') }
  },
  defeito: ['quando', 'mat', 'tipo', 'qtd', 'saldo', 'forn', 'valor', 'motivo', 'por'],
  fixa: 'mat'
});
function eqMovV() {
  eqMovCarregar();
  const d = eqMvEst().d;
  return modelo('maquinas/movimentos', {
    lista: d ? LP.corpo('mov') : '<p class="note">A carregar os movimentos…</p>',
    aviso: d && d.erro ? `<p class="bad">${e(d.erro)}</p>` : d && d.total > d.linhas.length ? `<p class="note">A mostrar os ${d.linhas.length} movimentos mais recentes de ${d.total}.</p>` : ''
  });
}

/** Detalhes de um movimento (clique na linha da lista): dados, anexos (fatura, guia…), estorno e atalhos para o material e o fornecedor. */
const eqMovAbertoId = () => +(($('#mv-det') || {}).dataset || {}).id || 0;
async function eqMovDetalhe(id) {
  const l = eqMovL().find(x => x.id === id);
  if (!l) return;
  let ficheiros = [];
  try {
    ficheiros = (await (await api('/api/equip/movimentos/' + id)).json()).ficheiros || [];
  } catch (z) {} // sem anexos visíveis: mostra o resto
  const t = [eqMovTipoRot(l)],
    entrada = ['compra', 'entrada'].includes(l.tipo),
    antes = l.saldo === null ? null : Math.round((l.saldo - l.qtd) * 1000) / 1000,
    f = l.fid && (EQ.fornecedores || []).find(x => x.id === l.fid),
    m = EQ.materiais.find(x => x.id === l.mid),
    ger = podeEq('mat'),
    estornavel = ['compra', 'entrada', 'saida_man'].includes(l.tipo) && !l.est && !!m && podeAjustarStock(),
    apagavel = ['compra', 'entrada', 'saida_man'].includes(l.tipo) && !!m && podeAjustarStock(),
    original = l.estde ? eqMovL().find(x => x.id === l.estde) : null,
    estorno = l.est ? eqMovL().find(x => x.id === l.est) : null,
    linha = (r, v) => (v === '' || v === null || v === undefined ? '' : `<tr><th style="text-align:left;width:38%">${r}</th><td>${v}</td></tr>`),
    anexos = ficheiros.length
      ? `<ul class="eqanx">${ficheiros.map(x => `<li><a href="${e(x.url)}" data-prev data-nome="${e(x.nome)}" target="_blank" rel="noopener">${e(x.nome)}</a> <span class="note">${eqKb(x.tamanho)} · ${e(x.por)} · ${dt(x.em)}</span>${ger ? ` <button class="s" data-eq="mvfdel" data-x="${x.id}" data-m="${id}" title="Apagar anexo (vai para a Reciclagem)">✕</button>` : ''}</li>`).join('')}</ul>`
      : '<p class="note">Sem anexos.</p>';
  eqDlg(`<div id="mv-det" data-id="${id}"><h2 style="margin-top:0">${t[0]} — ${e(l.mat)}${l.est ? ' <span class="note">(' + eqMovAnulRot(l) + ')</span>' : ''}</h2><div class="tw"><table>
 ${linha('Movimento n.º', id)}${linha('Data e hora', dt(l.quando))}${linha('Tipo', e(t[0]))}${linha('Material', e(l.mat) + (m ? '' : ' <span class="note">(já não está no cadastro)</span>'))}
 ${linha('Quantidade', `<b class="${l.qtd < 0 ? 'bad' : 'ok'}">${l.qtd > 0 ? '+' : ''}${eqNum(l.qtd)} ${e(l.un)}</b>`)}
 ${antes === null ? '' : linha('Stock antes → depois', eqNum(antes) + ' → <b>' + eqNum(l.saldo) + '</b> ' + e(l.un))}
 ${linha('Fornecedor', l.forn ? e(l.forn) + (f && f.telefone ? ' · ' + e(f.telefone) : '') + (f && f.email ? ' · ' + e(f.email) : '') : '')}
 ${linha('Documento', e(l.doc))}
 ${entrada && l.custo > 0 ? linha('Valor unitário', eqNum(l.custo) + ' € por ' + e(l.un)) + linha('Valor total', '<b>' + eqNum(Math.round(l.qtd * l.custo * 100) / 100) + ' €</b>') : ''}
 ${linha('Motivo / observações', e(l.motivo))}
 ${linha('Equipamento', e(l.eq))}${l.iid ? linha('Origem', 'Intervenção n.º ' + l.iid + ' (movimento automático)') : ''}
 ${estorno ? linha(l.an === 'cancelamento' ? 'Cancelado por' : 'Estornado por', `movimento n.º ${estorno.id} · ${dt(estorno.quando)} · ${e(estorno.por)}`) : ''}${l.estde ? linha(l.an === 'cancelamento' ? 'Cancelamento de' : 'Estorno de', `movimento n.º ${l.estde}${original ? ' · ' + e((EQ_MOV_TIPO[original.tipo] || [original.tipo])[0]) + ' de ' + dt(original.quando) : ''}`) : ''}
 ${linha('Registado por', e(l.por) || '—')}</table></div>
 <h3 style="margin:14px 0 4px">Anexos (fatura, guia…)</h3>${anexos}
 ${ger ? `<label class="s eqlbl">📎 Anexar ficheiro<input type="file" id="mv-fin" data-eq="mvfin" data-x="${id}" multiple hidden></label>` : ''}
 ${entrada && l.custo > 0 && !l.est ? '<p class="note">Ao cancelar ou estornar, o custo do material não volta ao valor anterior: se esta compra o tinha alterado, corrija-o na ficha do material.</p>' : ''}
 <div class="bar" style="margin:16px 0 0">${estornavel ? `<button class="s" data-eq="mvcanc" data-x="${id}" title="A compra, entrada ou saída não chegou a concretizar-se">Cancelar…</button><button class="s" data-eq="mvest" data-x="${id}" title="Aconteceu, mas é preciso revertê-la (devolução, engano…)">Estornar…</button>` : ''}${apagavel ? `<button class="s" data-eq="mvapg" data-x="${id}">Apagar…</button>` : ''}${m ? `<button class="s" data-eq="cmed" data-x="${l.mid}">Abrir material</button>` : ''}${f ? `<button class="s" data-eq="cfed" data-x="${f.id}">Abrir fornecedor</button>` : ''}<span class="sp"></span><button class="p" data-eq="fechar">Fechar</button></div></div>`);
}
const eqKb = n => (n >= 1048576 ? (n / 1048576).toFixed(1).replace('.', ',') + ' MB' : Math.max(1, Math.round((n || 0) / 1024)) + ' KB');
/** Pede o motivo e cancela ou estorna o movimento (lançamento inverso, ligado ao original).
 *  Cancelar = a compra/entrada/saída não chegou a concretizar-se; estornar = aconteceu e é preciso revertê-la (devolução, engano…). */
function eqMovEstornar(id, modo = 'estorno') {
  const l = eqMovL().find(x => x.id === id);
  if (!l) return;
  EQS.mvModo = modo;
  const canc = modo === 'cancelamento',
    t = (EQ_MOV_TIPO[l.tipo] || [l.tipo])[0];
  eqDlg(`<h2 style="margin-top:0">${canc ? 'Cancelar' : 'Estornar'} ${e(t.toLowerCase())}</h2>
 <p>${e(l.mat)}: <b>${l.qtd > 0 ? '+' : ''}${eqNum(l.qtd)} ${e(l.un)}</b>. O stock volta ao que era antes: <b>${l.qtd > 0 ? '−' : '+'}${eqNum(Math.abs(l.qtd))} ${e(l.un)}</b>. O movimento fica no histórico, marcado como ${canc ? 'cancelado (não chegou a concretizar-se, por isso não conta nas compras)' : 'estornado (aconteceu e foi revertido)'}.</p>
 <div class="f"><label class="w">Motivo do ${canc ? 'cancelamento' : 'estorno'} *<input id="mve" maxlength="300" autofocus></label></div><p id="em" class="bad"></p>
 <div class="bar" style="margin:16px 0 0"><button class="p" data-eq="mvestgo" data-x="${id}">${canc ? 'Cancelar movimento' : 'Estornar'}</button><button class="s" data-eq="mvdet" data-x="${id}">Voltar</button></div>`);
}
async function eqMovEstornarGo(id) {
  const canc = EQS.mvModo === 'cancelamento',
    motivo = $('#mve').value.trim();
  if (!motivo) return ($('#em').textContent = 'Indique o motivo do ' + (canc ? 'cancelamento.' : 'estorno.'));
  const r = await jpost('/api/equip/movimentos/' + id + '/estornar', 'POST', { motivo, modo: canc ? 'cancelamento' : 'estorno' });
  await eqAtualizar();
  eqMvEst().k = ''; // força a releitura da lista (o original passa a «cancelado»/«estornado»)
  await eqMovCarregar();
  toast('Movimento ' + (canc ? 'cancelado' : 'estornado') + '. Stock atual: ' + eqNum(r.saldo) + '.', 'info');
  eqMovDetalhe(id);
}
/** «Apagar»: o movimento (com o seu cancelamento/estorno e anexos) vai para a Reciclagem. Se ainda não foi cancelado nem estornado, cancela-se primeiro. */
function eqMovApagar(id) {
  const l = eqMovL().find(x => x.id === id);
  if (!l) return;
  const t = (EQ_MOV_TIPO[l.tipo] || [l.tipo])[0].toLowerCase();
  eqDlg(`<h2 style="margin-top:0">Apagar ${e(t)} n.º ${id}</h2>
 <p>${e(l.mat)}: <b>${l.qtd > 0 ? '+' : ''}${eqNum(l.qtd)} ${e(l.un)}</b>.
 ${l.est ? `Este movimento já foi ${eqMovAnulRot(l)}: o stock não muda.` : `Ainda não foi cancelado: vai ser <b>cancelado</b> primeiro, e o stock volta a <b>${l.qtd > 0 ? '−' : '+'}${eqNum(Math.abs(l.qtd))} ${e(l.un)}</b>.`}
 O movimento, o seu ${l.est && l.an !== 'cancelamento' ? 'estorno' : 'cancelamento'} e os anexos vão para a Reciclagem, de onde se podem restaurar.</p>
 ${l.est ? '' : '<div class="f"><label class="w">Motivo do cancelamento *<input id="mve" maxlength="300" autofocus></label></div>'}<p id="em" class="bad"></p>
 <div class="bar" style="margin:16px 0 0"><button class="p" data-eq="mvapggo" data-x="${id}" data-c="${l.est ? 0 : 1}">Apagar</button><button class="s" data-eq="mvdet" data-x="${id}">Voltar</button></div>`);
}
async function eqMovApagarGo(id, pedeMotivo) {
  const motivo = pedeMotivo ? $('#mve').value.trim() : '';
  if (pedeMotivo && !motivo) return ($('#em').textContent = 'Indique o motivo do cancelamento.');
  await jpost('/api/equip/movimentos/' + id + '/apagar', 'POST', { motivo });
  await eqAtualizar();
  eqMvEst().k = '';
  await eqMovCarregar();
  $('#dlg').close();
  toast('Movimento apagado (está na Reciclagem).', 'info');
}
/** Envia os ficheiros escolhidos para o movimento «id» (um pedido por ficheiro). */
async function eqMovAnexar(id, ficheiros) {
  for (const f of [...ficheiros]) await api('/api/equip/movfich?mov=' + id + '&nome=' + encodeURIComponent(f.name) + '&tipo=' + encodeURIComponent(f.type || ''), { method: 'POST', body: f });
}
/** «Novo movimento»: compra, entrada ou saída de stock, com material, quantidade, fornecedor, valor e documento. */
function eqNovoMov(matId) {
  const mats = eqMatsAtivos().sort((a, b) => eqNat(a.nome, b.nome));
  if (!mats.length) return toast('Ainda não há materiais ativos. Cadastre primeiro o material.', 'erro');
  eqDlg(modelo('maquinas/movimento-form', {
    opcoesTipo: [['compra', 'Compra (entra no stock, com fornecedor)'], ['entrada', 'Entrada (devolução, doação, transferência…)'], ['saida_man', 'Saída (consumo, perda, empréstimo…)']].map(([k, v]) => `<option value="${k}">${v}</option>`).join(''),
    opcoesMaterial: mats.map(m => `<option value="${m.id}"${m.id === matId ? ' selected' : ''}>${e(m.nome)}${m.codigo ? ' (' + e(m.codigo) + ')' : ''}</option>`).join(''),
    opcoesFornecedor: eqOptsFornecedor(null, '').replace('— sem fornecedor —', '— escolha —'),
    hoje: eqHoje()
  }));
  eqNovoMovAtualizar(true);
}
/** Mostra/esconde campos conforme o tipo e atualiza unidades, stock e fornecedor habitual conforme o material. */
function eqNovoMovAtualizar(trocouMaterial) {
  const tipo = $('#mn0').value,
    m = EQ.materiais.find(x => x.id === +$('#mn1').value),
    saida = tipo === 'saida_man';
  $('#mn-forn').hidden = $('#mn-val').hidden = $('#mn-doc').hidden = $('#mn-anx').hidden = saida;
  $('#mn-fr').textContent = tipo === 'compra' ? 'Fornecedor *' : 'Fornecedor';
  $('#mn-mr').textContent = saida ? 'Motivo *' : 'Observações';
  if (!m) return;
  if (trocouMaterial) {
    $('#mn3').innerHTML = eqUnsMat(m).map(u => `<option value="${u.id}">${e(u.rot)}${u.f !== 1 ? ' (= ' + eqNum(u.f) + ' ' + e(eqUnRot(m.unId)) + ')' : ''}</option>`).join('');
    const f = (EQ.fornecedores || []).find(x => x.id === m.fornecedorId && x.ativo);
    if (f) $('#mn4').value = f.id; // o fornecedor habitual do material vem escolhido
  }
  $('#mn-st').innerHTML = `Stock atual: <b>${eqNum(m.qtd)} ${e(eqUnRot(m.unId))}</b>${m.custo > 0 ? ' · custo atual ' + eqNum(m.custo) + ' € por ' + e(eqUnRot(m.unId)) : ''}`;
  const q = +$('#mn2').value,
    v = +$('#mn5').value;
  $('#mn-tot').textContent = !saida && q > 0 && v > 0 ? 'Total da linha: ' + eqNum(Math.round((($('#mn6').value === 'total' ? v : v * q)) * 100) / 100) + ' €' : '';
}
async function eqNovoMovGuardar() {
  const tipo = $('#mn0').value,
    corpo = { tipo, mid: +$('#mn1').value, q: $('#mn2').value, uid: +$('#mn3').value, data: $('#mn7').value, motivo: $('#mn9').value };
  if (!corpo.mid) return ($('#em').textContent = 'Escolha o material.');
  if (!(+corpo.q > 0)) return ($('#em').textContent = 'Indique a quantidade (maior que zero).');
  if (tipo === 'saida_man') {
    if (!corpo.motivo.trim()) return ($('#em').textContent = 'Indique o motivo da saída.');
  } else {
    if (tipo === 'compra' && !$('#mn4').value) return ($('#em').textContent = 'Escolha o fornecedor da compra.');
    Object.assign(corpo, { fornecedorId: $('#mn4').value || null, valor: $('#mn5').value, valorTipo: $('#mn6').value, documento: $('#mn8').value });
  }
  const fic = $('#mn-f') ? [...$('#mn-f').files] : [],
    r = await jpost('/api/equip/movimentos', 'POST', corpo);
  let aviso = '';
  try {
    await eqMovAnexar(r.id, fic);
  } catch (z) {
    aviso = ' Mas não foi possível anexar o ficheiro: abra o movimento e anexe de novo.';
  }
  $('#dlg').close();
  await eqAtualizar();
  toast('Movimento registado. Stock atual: ' + eqNum(r.saldo) + '.' + aviso, aviso ? 'erro' : 'info');
}

// ------------------------------------------------------------------ CONSUMO (relatório)
const eqCoEst = () => (EQS.co = EQS.co || { de: eqHoje().slice(0, 4) + '-01-01', ate: eqHoje(), agrupar: 'material', grupo: '', familia: '', mat: '', eq: '', d: null, k: '' });
async function eqConsCarregar() {
  const o = eqCoEst(),
    p = new URLSearchParams({ de: o.de, ate: o.ate, agrupar: o.agrupar, grupo: o.grupo, familia: o.familia, mat: o.mat, eq: o.eq }),
    k = p + '|' + EQ.versao;
  if (o.k === k) return;
  o.k = k;
  try {
    const r = await (await api('/api/equip/consumo?' + p)).json();
    if (o.k === k) o.d = r;
  } catch (z) {
    o.d = { erro: z.message, linhas: [], custoTotal: 0 };
  }
  if (emEqu() && EQS.sub === 'mat' && EQS.cms === 'cons') eqRepintar();
}
/* Consumo: o resultado do relatório (já filtrado no servidor por período, grupo, material e equipamento) numa lista padrão. */
const eqConsL = () => (EQS.co && EQS.co.d && !EQS.co.d.erro ? EQS.co.d.linhas : []);
LP.criar({
  id: 'cons',
  pg: 'eqcons',
  nome: 'Consumo_de_materiais',
  un: 'linhas',
  un1: 'linha',
  busca: 'Pesquisar no resultado…',
  base: eqConsL,
  chave: l => l.nome + '|' + (l.codigo || ''),
  pesq: l => [l.nome, l.codigo, l.grupo, l.familia].join(' '),
  vazio: f => (f ? 'Nenhuma linha com estes filtros.' : 'Sem consumo de materiais neste período.'),
  pilulas: [['todas', 'Todas', () => true]],
  ordem: L => L.sort((a, b) => (b.custo || 0) - (a.custo || 0) || eqNat(a.nome, b.nome)),
  colunas: () => {
    const ag = eqCoEst().agrupar,
      c = {
        nome: { rot: { material: 'Material', equipamento: 'Equipamento', grupo: 'Família', familia: 'Família › Grupo' }[ag], v: l => l.nome, cel: l => `<b>${e(l.nome)}</b>` }
      };
    if (ag === 'material') {
      c.codigo = { rot: 'Código', v: l => l.codigo || '', cel: l => `<span class="note">${e(l.codigo) || '—'}</span>` };
      c.grupo = { rot: 'Família › Grupo', v: l => l.grupo || '', cel: l => `<span class="note">${e(l.grupo) ? e(l.grupo) + (l.familia ? ' › ' + e(l.familia) : '') : '—'}</span>` };
      c.q = { rot: 'Quantidade', v: l => l.q, cel: l => eqNum(l.q) + ' ' + e(l.un) };
    }
    c.custo = { rot: 'Custo', v: l => l.custo || 0, cel: l => (l.custo ? eqMoeda(l.custo) : '—') };
    c.mov = { rot: 'Saídas', v: l => l.mov, cel: l => `<span class="note">${l.mov}</span>` };
    return c;
  },
  defeito: () => (eqCoEst().agrupar === 'material' ? ['nome', 'codigo', 'grupo', 'q', 'custo', 'mov'] : ['nome', 'custo', 'mov']),
  fixa: 'nome'
});
function eqConsV() {
  const o = eqCoEst();
  eqConsCarregar();
  const d = o.d,
    ag = o.agrupar,
    gr = eqGrupos(),
    fam = eqFamilias(o.grupo),
    L = d && !d.erro ? d.linhas : [];
  const th = { material: 'Material', equipamento: 'Equipamento', grupo: 'Família', familia: 'Família › Grupo' }[ag];
  return modelo('maquinas/consumos', { de: e(o.de), ate: e(o.ate), selMaterial: ag === 'material' ? ' selected' : '', selEquipamento: ag === 'equipamento' ? ' selected' : '', selGrupo: ag === 'grupo' ? ' selected' : '', selFamilia: ag === 'familia' ? ' selected' : '', filtroFamilia: gr.length ? `<select data-eq="cogr" aria-label="Família"><option value="">Todas as famílias</option>${gr.map(g => `<option${o.grupo === g ? ' selected' : ''}>${e(g)}</option>`).join('')}</select>` : '', filtroGrupo: fam.length ? `<select data-eq="cofa" aria-label="Grupo"><option value="">Todos os grupos</option>${fam.map(g => `<option${o.familia === g ? ' selected' : ''}>${e(g)}</option>`).join('')}</select>` : '', opcoesMaterial: [...EQ.materiais].sort((a, b) => eqNat(a.nome, b.nome)).map(x => `<option value="${x.id}"${String(x.id) === o.mat ? ' selected' : ''}>${e(x.nome)}</option>`).join(''), opcoesEquip: eqOptsEq(o.eq, false), exportarOff: L.length ? '' : ' disabled', resultado: !d ? '<p class="note">A carregar…</p>' : d.erro ? `<p class="bad">${e(d.erro)}</p>` : `<div class="tiles"><div class="tile"><b>${eqMoeda(d.custoTotal)}</b><span>custo dos materiais usados</span></div><div class="tile"><b>${L.length}</b><span>${{ material: 'materiais', equipamento: 'equipamentos', grupo: 'grupos', familia: 'famílias' }[ag]}</span></div></div>
${LP.corpo('cons')}` });
}
function eqConsExportar() {
  const o = EQS.co,
    ag = o.agrupar;
  baixarXlsx('Consumo_materiais_' + eqHoje() + '.xlsx', [
    {
      nome: 'Consumo',
      larguras: ag === 'material' ? [36, 14, 28, 14, 10, 14, 8] : [40, 14, 8],
      linhas: [(ag === 'material' ? ['Material', 'Código', 'Família › Grupo', 'Quantidade', 'Unidade', 'Custo', 'Saídas'] : [{ equipamento: 'Equipamento', grupo: 'Família', familia: 'Família › Grupo' }[ag], 'Custo', 'Saídas'])].concat(
        o.d.linhas.map(l => (ag === 'material' ? [l.nome, l.codigo, l.grupo ? l.grupo + (l.familia ? ' › ' + l.familia : '') : '', l.q, l.un, l.custo, l.mov] : [l.nome, l.custo, l.mov]))
      )
    }
  ]);
}
