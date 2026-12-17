/* build:29 */
/* =====================================================================
   MÁQUINAS › CADASTROS — Equipamentos, Tipos de intervenção preventiva, Materiais e Unidades de medida.
   Os materiais têm stock e uma unidade; podem ter unidades de conversão (ex.: 1 caixa = 100 un) para dar baixa
   em unidades ou em caixas completas ao registar uma intervenção.
   ===================================================================== */
const EQ_CAD = [['eq', 'Equipamentos'], ['tp', 'Tipos de intervenção preventiva'], ['gf', 'Famílias e grupos de materiais'], ['un', 'Unidades'], ['for', 'Fornecedores']]; // «Materiais» é uma aba do topo (maq_mt), não um cadastro
const EQ_CAD_MOD = { eq: 'eqeq', tp: 'eqtp', mat: 'eqmt', gf: 'eqmt', for: 'eqmt', un: 'equn' }; // as famílias de materiais e os fornecedores seguem o acesso aos Materiais; as de equipamentos, o acesso aos Equipamentos
/** Aba «Materiais» (lista, movimentos e consumos): tem acesso quem tem acesso aos Materiais. */
const eqTemMat = () => nivelMod('eqmt') !== 'nada';
/** Só os cadastros a que o utilizador tem acesso (nível diferente de «Sem acesso»). */
const eqCadAbas = () => EQ_CAD.filter(([k]) => nivelMod(EQ_CAD_MOD[k]) !== 'nada');

/** Segundo nível de abas, dentro de «Cadastros». */
const eqCadNav = () =>
  `<div class="subnav sub2" role="tablist" aria-label="Cadastros">${eqCadAbas().map(([k, l]) => `<button role="tab" aria-selected="${k === EQS.sub}" data-eq="sub" data-x="${k}">${l}</button>`).join('')}</div>`;

/** Corpo da aba de Máquinas escolhida (as de «Cadastros» levam o segundo nível de abas por cima). */
function eqCorpo() {
  const f = { hoje: eqHojeV, eq: eqListaV, reg: eqRegV, tmp: eqTmpV, mx: eqMxV, tp: eqTpV, mat: eqMatV, gf: () => eqGfV('m'), for: eqForV, un: eqUnV, rel: eqRelV }[EQS.sub]();
  return eqCadAbas().some(x => x[0] === EQS.sub) ? eqCadNav() + f : f;
}

const eqUn = id => (EQ.unidades || []).find(u => u.id === id);
const eqUnRot = id => {
  const u = eqUn(id);
  return u ? u.sigla || u.nome : '?';
};
const eqNum = n => String(Math.round(n * 1000) / 1000).replace('.', ',');

// ------------------------------------------------------------------ MATERIAIS
/** Stock negativo (mais saídas do que entradas): é o que o programa assinala. */
const eqAbaixo = m => m.ativo && m.qtd < 0;
/** Opções do seletor de fornecedor: os ativos do cadastro (e o atual, mesmo inativo). «atual» = id escolhido. */
const eqOptsFornecedor = (atual, legado) =>
  `<option value="">— sem fornecedor —</option>${legado ? `<option value="" data-legado="1" selected>${e(legado)} (não cadastrado)</option>` : ''}` +
  (EQ.fornecedores || [])
    .filter(f => f.ativo || f.id === atual)
    .sort((a, b) => eqNat(a.nome, b.nome))
    .map(f => `<option value="${f.id}"${f.id === atual ? ' selected' : ''}>${e(f.nome)}${f.ativo ? '' : ' (inativo)'}</option>`)
    .join('');
/** Campo «Fornecedor» do material: escolher do cadastro + botão «＋» (atalho para cadastrar um fornecedor novo sem sair da janela). */
const eqCampoFornecedor = (m, d) =>
  `<label>Fornecedor<span class="eqfor"><select id="mt11"${d}>${eqOptsFornecedor(m.fornecedorId, !m.fornecedorId && m.fornecedor ? m.fornecedor : '')}</select>${podeEq('mat') ? '<button type="button" class="s" data-eq="cfmini" title="Cadastrar um fornecedor novo (fica logo escolhido)" aria-label="Cadastrar fornecedor">＋</button>' : ''}</span></label>` +
  `<div class="w eqfor-mini" id="mt-fn" hidden><b>Novo fornecedor</b><div class="f"><label>Nome *<input id="fn1" maxlength="100"></label><label>Telefone<input id="fn2" maxlength="40"></label><label>E-mail<input id="fn3" maxlength="120"></label><label>Pessoa de contacto<input id="fn4" maxlength="100"></label></div><p id="fn-m" class="bad"></p><div class="bar"><button type="button" class="p" data-eq="cfmsv">Guardar fornecedor</button><button type="button" class="s" data-eq="cfmx">Cancelar</button><span class="note">Os restantes dados preenchem-se em Cadastros › Fornecedores.</span></div></div>`;
const eqMoeda = n => (n || n === 0 ? new Intl.NumberFormat('pt-PT', { style: 'currency', currency: 'EUR' }).format(n) : '—');
/** Grupos e famílias vêm do cadastro (Cadastros › Grupos e famílias). */
const eqGrupos = () => (EQ.grupos || []).map(g => g.nome).sort(eqNat);
const eqFamilias = g => [...new Set((EQ.grupos || []).filter(x => !g || x.nome === g).flatMap(x => x.familias.map(f => f.nome)))].sort(eqNat);
/** Opções de grupo (ou de família) para escolher num material: só os ativos, mais o valor atual do material se já estiver inativo. */
const eqOptsGrupo = atual => `<option value=""></option>${(EQ.grupos || []).filter(g => g.ativo || g.nome === atual).map(g => `<option${g.nome === atual ? ' selected' : ''}>${e(g.nome)}</option>`).join('')}`;
const eqOptsFamilia = (grupo, atual) => `<option value=""></option>${((EQ.grupos || []).find(g => g.nome === grupo)?.familias || []).filter(f => f.ativo || f.nome === atual).map(f => `<option${f.nome === atual ? ' selected' : ''}>${e(f.nome)}</option>`).join('')}`;

/** Aba «Materiais»: stock, movimentos e consumo. */
function eqMatV() {
  EQS.cms = EQS.cms || 'lista';
  const sec = [['lista', 'Stock'], ['mov', 'Movimentos'], ['cont', 'Contagem'], ['cons', 'Consumo']];
  const corpo = { lista: eqMatLista, mov: eqMovV, cont: eqContV, cons: eqConsV }[EQS.cms]();
  return `<div class="bar mats-sec" role="tablist" aria-label="Materiais">${sec.map(([k, l]) => `<button class="${EQS.cms === k ? 'p' : 's'}" role="tab" aria-selected="${EQS.cms === k}" data-eq="cmsec" data-x="${k}">${l}</button>`).join('')}</div>${corpo}`;
}

// ------------------------------------------------------------------ GRUPOS E FAMÍLIAS (aba de Cadastros: «m» = dos materiais)
const EQ_GF = {
  m: { lista: () => EQ.grupos || [], rota: ['grupos', 'familias'], uso: 'material(is)', quem: 'materiais', ger: () => podeEq('mat'), onde: 'Materiais › escolher a Família e o Grupo', ex: ['Lubrificantes', 'Óleos hidráulicos'] },
};
function eqGfV(cat) {
  const C = EQ_GF[cat],
    ger = C.ger(),
    G = C.lista();
  return modelo('maquinas/familias-grupos', { quem: C.quem, onde: C.onde, botaoNova: ger ? `<button class="p" data-eq="cmgfg" data-c="${cat}" data-x="0">＋ Nova família</button>` : '', cartoes: G.map(
     g => `<div class="rm-cartao rm-gf"><div class="rm-gf-t"><b>${e(g.nome)}</b><span class="note">${g.uso} ${C.uso} · ${g.familias.length} grupo(s)</span>${g.ativo ? '' : '<span class="rm-b rm-b-mut">inativa</span>'}<span class="sp"></span>${ger ? `<button class="s" data-eq="cmgfn" data-c="${cat}" data-x="${g.id}">＋ Grupo</button><button class="s" data-eq="cmgfe" data-c="${cat}" data-x="${g.id}">Editar</button>` : ''}</div>${g.familias
       .map(f => `<div class="rm-gf-f"><span>${e(f.nome)}</span><span class="note">${f.uso} ${C.uso}</span>${f.ativo ? '' : '<span class="rm-b rm-b-mut">inativo</span>'}<span class="sp"></span>${ger ? `<button class="s" data-eq="cmgff" data-c="${cat}" data-x="${f.id}">Editar</button>` : ''}</div>`)
       .join('')}</div>`
   ).join('') || `<div class="rm-vazio">Ainda não há famílias. Crie a primeira para poder classificar os ${C.quem}.</div>` });
}
/** Janela para criar/editar um grupo (tipo «g») ou uma família (tipo «f»). */
function eqGfForm(tipo, id, grupoId, cat = 'm') {
  const C = EQ_GF[cat],
    G = C.lista(),
    g = tipo === 'g' ? G.find(x => x.id === id) : null,
    f = tipo === 'f' && id ? G.flatMap(x => x.familias).find(x => x.id === id) : null,
    ob = g || f || { nome: '', ativo: true, uso: 0 },
    gr = tipo === 'f' ? G.find(x => x.id === (f ? f.grupoId : grupoId)) : null;
  EQS.gf = { tipo, id, grupoId: gr ? gr.id : 0, cat };
  eqDlg(modelo('maquinas/familia-form', { titulo: id ? e(ob.nome) : tipo === 'g' ? 'Nova família' : 'Novo grupo', familia: gr ? `<div class="note">Família: <b>${e(gr.nome)}</b></div>` : '', nome: e(ob.nome), exemplo: C.ex[tipo === 'g' ? 0 : 1], campoEstado: sel('Estado', 'gf2', ob.ativo ? '1' : '0', [['1', 'Ativo'], ['0', 'Inativo (deixa de poder ser escolhido)']]), aviso: id ? `<p class="note">Em uso em ${ob.uso} ${C.uso}. Se mudar o nome, os registos acompanham.</p>` : '', botaoApagar: id ? '<button class="s" data-eq="cmgfx">Apagar</button>' : '' }));
  setTimeout(() => $('#gf1')?.focus(), 50);
}

/* Materiais: lista padrão (LP) — abas Todos · Stock baixo · Ativos · Inativos com contagem, pesquisa + seletores, ⚙ Colunas, Exportar lista,
   caixas de seleção (imprimir etiquetas/relatórios e «Editar selecionados»), ordenação por coluna e linha clicável. */
const eqUnTxt = m => e(eqUnRot(m.unId));
LP.criar({
  id: 'mat',
  ensina: { titulo: 'Ainda não há materiais', texto: 'Os materiais têm stock e unidade e dão baixa quando se regista uma intervenção. Crie o primeiro (óleo, filtros, fusíveis…) ou importe de Excel.', novo: '[data-eq="cmnovo"]' },
  pg: 'eqmat',
  nome: 'Materiais',
  un: 'materiais',
  un1: 'material',
  busca: 'Pesquisar materiais (nome, código, família, fornecedor, local)…',
  base: () => EQ.materiais,
  chave: m => m.id,
  pesq: m => [m.nome, m.codigo, m.grupo, m.familia, m.fornecedor, m.local, eqUn(m.unId)?.nome, m.obs].join(' '),
  abrir: m => eqMatForm(m.id),
  acoes: () => `${podeEq('mat') ? '<button class="p" data-eq="cmnovo">Novo material</button>' + (typeof botaoImportar === 'function' ? botaoImportar('materiais') : '') : ''}<button class="s" data-eq="cmxls" title="Descarregar a lista de materiais em Excel">Exportar Excel</button>`,
  selExtra: () => `${podeEq('mat') ? '<button class="s" data-lpx="eqmatlote">✎ Editar selecionados</button>' : ''}<button class="p" data-lpx="eqmatimp">🖨 Imprimir selecionados</button>`,
  vazio: f => (f ? 'Nenhum material com estes filtros.' : 'Ainda não há materiais.' + (podeEq('mat') ? ' Use «Novo material» ou «Importar Excel».' : '')),
  pilulas: [
    ['todos', 'Todos', () => true],
    ['baixo', 'Stock negativo', eqAbaixo],
    ['ativos', 'Ativos', m => m.ativo],
    ['inativos', 'Inativos', m => !m.ativo]
  ],
  filtros: [
    { k: 'grupo', todos: 'Todas as famílias', opcoes: b => eqDist(b, m => m.grupo), teste: (m, v) => m.grupo === v },
    { k: 'familia', todos: 'Todos os grupos', opcoes: b => eqDist(b, m => m.familia), teste: (m, v) => m.familia === v }
  ],
  ordem: L => L.sort((a, b) => eqNat(a.nome, b.nome)),
  colunas: {
    codigo: { rot: 'Código', v: m => m.codigo || '', cel: m => `<span class="note">${e(m.codigo) || '—'}</span>` },
    nome: {
      rot: 'Material',
      v: m => m.nome,
      cel: m => `<b>${e(m.nome)}</b>${m.grupo ? `<div class="note">${e(m.grupo)}${m.familia ? ' › ' + e(m.familia) : ''}</div>` : ''}${m.conv.length ? `<div class="note">${m.conv.map(c => '1 ' + e(eqUnRot(c.unId)) + ' = ' + eqNum(c.fator) + ' ' + eqUnTxt(m)).join(' · ')}</div>` : ''}`
    },
    qtd: {
      rot: 'Em stock',
      v: m => m.qtd,
      cel: m => `<span class="${m.qtd < 0 || eqAbaixo(m) ? 'bad' : ''}">${eqNum(m.qtd)} ${eqUnTxt(m)}${eqAbaixo(m) ? ' <span class="tag" title="Stock negativo">negativo</span>' : ''}</span>${m.conv.length ? `<div class="note">${m.conv.map(c => eqNum(m.qtd / c.fator) + ' ' + e(eqUnRot(c.unId))).join(' · ')}</div>` : ''}`
    },
    custo: { rot: 'Custo unit.', v: m => m.custo || 0, cel: m => (m.custo ? eqMoeda(m.custo) + ' / ' + eqUnTxt(m) : '—') },
    valor: { rot: 'Valor em stock', v: m => m.qtd * m.custo, cel: m => (m.custo ? eqMoeda(Math.round(m.qtd * m.custo * 100) / 100) : '—') },
    fornecedor: { rot: 'Fornecedor', v: m => m.fornecedor || '', cel: m => e(m.fornecedor) || '—' },
    local: { rot: 'Localização', v: m => m.local || '', cel: m => `<span class="note">${e(m.local) || '—'}</span>` },
    ativo: { rot: 'Estado', v: m => (m.ativo ? 'Ativo' : 'Inativo'), cel: m => `<span class="${m.ativo ? 'ok' : 'note'}">${m.ativo ? 'Ativo' : 'Inativo'}</span>` }
  },
  defeito: ['codigo', 'nome', 'qtd', 'custo', 'fornecedor', 'local', 'ativo'],
  fixa: 'nome'
});
document.addEventListener('click', ev => {
  const x = ev.target.closest('[data-lpx]')?.dataset.lpx;
  if (x === 'eqmatimp') rptImprimirSel('maq', 'materiais', [...LP.est.mat.sel].map(Number));
  else if (x === 'eqmatlote') eqLoteMateriais();
});
function eqMatLista() {
  return modelo('maquinas/materiais', { lista: LP.corpo('mat') });
}

function eqMatExportar() {
  baixarXlsx('Materiais_' + eqHoje() + '.xlsx', [
    {
      nome: 'Materiais',
      larguras: [14, 36, 18, 18, 12, 12, 12, 14, 22, 22, 10],
      linhas: [['Código', 'Material', 'Família', 'Grupo', 'Unidade', 'Em stock', 'Custo unitário', 'Valor em stock', 'Fornecedor', 'Localização', 'Estado']].concat(
        [...EQ.materiais].sort((a, b) => eqNat(a.nome, b.nome)).map(m => [m.codigo, m.nome, m.grupo, m.familia, eqUnRot(m.unId), m.qtd, m.custo, Math.round(m.qtd * m.custo * 100) / 100, m.fornecedor, m.local, m.ativo ? 'Ativo' : 'Inativo'])
      )
    }
  ]);
}

const eqConvRow = (unBase, c) =>
  `<div class="eqr cvr"><span>1</span><select class="cvu">${EQ.unidades.filter(u => u.ativo || u.id === c?.unId).map(u => `<option value="${u.id}"${c && c.unId === u.id ? ' selected' : ''}>${e(u.nome)} (${e(u.sigla)})</option>`).join('')}</select><span>contém</span><input class="cvf" type="number" step="any" min="0" style="width:90px" value="${c ? c.fator : ''}" placeholder="ex.: 100"><span class="cvb note">${e(eqUnRot(unBase))}</span><button class="s" data-eq="cvx" title="Retirar" type="button">✕</button></div>`;

/** Próximo código sequencial (1, 2, 3…) a sugerir num material novo; pode ser editado (o servidor confere se já existe). */
function eqProxCodigo() {
  const usados = new Set(EQ.materiais.map(m => String(m.codigo || '').trim().toLowerCase()));
  let n = Math.max(0, ...[...usados].filter(k => /^\d{1,11}$/.test(k)).map(Number)) + 1;
  while (usados.has(String(n))) n++;
  return String(n);
}

function eqMatForm(id) {
  const m = id ? EQ.materiais.find(x => x.id === id) : { nome: '', codigo: eqProxCodigo(), grupo: '', familia: '', fornecedor: '', local: '', custo: 0, fornecedorId: null, unId: (EQ.unidades.find(u => u.ativo) || {}).id, qtd: 0, ativo: true, obs: '', conv: [] },
    ger = podeEq('mat'),
    d = ger ? '' : ' disabled';
  eqDlg(modelo('maquinas/material-form', { titulo: id ? e(m.nome) : 'Novo material', nome: e(m.nome), desativar: d, codigo: e(m.codigo), opcoesGrupo: eqOptsGrupo(m.grupo), opcoesFamilia: eqOptsFamilia(m.grupo, m.familia), avisoFamilias: (EQ.grupos || []).length ? '' : '<p class="note w" style="margin:0">Ainda não há famílias: crie-as em Cadastros › Famílias e grupos de materiais.</p>', opcoesUnidade: EQ.unidades.filter(u => u.ativo || u.id === m.unId).map(u => `<option value="${u.id}"${u.id === m.unId ? ' selected' : ''}>${e(u.nome)} (${e(u.sigla)})</option>`).join(''), rotuloStock: id ? 'Quantidade em stock' : 'Stock inicial', stock: m.qtd, stockOff: id ? ' disabled title="Para mudar o stock use «Registar entrada» ou «Ajustar stock»"' : d, custo: m.custo || '', campoFornecedor: eqCampoFornecedor(m, d), local: e(m.local), campoEstado: sel('Estado', 'mt4', m.ativo ? '1' : '0', [['1', 'Ativo'], ['0', 'Inativo (deixa de poder ser escolhido nas intervenções)']]), obs: e(m.obs), stockAtual: id ? `<p class="note" style="margin:4px 0">Stock atual: <b class="${eqAbaixo(m) || m.qtd < 0 ? 'bad' : ''}">${eqNum(m.qtd)} ${e(eqUnRot(m.unId))}</b>${m.custo ? ` · valor em stock ${eqMoeda(m.qtd * m.custo)}` : ''}</p>${ger ? `<div class="bar"><button class="s" type="button" data-eq="cment" data-x="${id}">＋ Registar entrada</button>${podeAjustarStock() ? `<button class="s" type="button" data-eq="cmajs" data-x="${id}">⇄ Ajustar stock (contagem)</button>` : ''}</div>` : ''}` : '', conversoes: m.conv.map(c => eqConvRow(m.unId, c)).join(''), botaoConversao: ger ? '<button class="s" type="button" data-eq="cvadd">＋ Unidade de conversão</button>' : '', movimentos: id ? `<h3>Últimos movimentos</h3><div id="mt-mov" class="note">A carregar…</div>` : '', historico: id ? eqHistSecao('material', id) : '', auditoria: id ? `<p class="note">${aud(m)}</p>` : '', botaoGuardar: ger ? `<button class="p" data-eq="cmsv" data-x="${id || ''}">Guardar</button>` : '', rotuloCancelar: ger ? 'Cancelar' : 'Fechar', botaoApagar: ger && id ? `<button class="s" data-eq="cmdel" data-x="${id}">Apagar</button>` : '' }));
  if (!ger) document.querySelectorAll('#dlg select, #dlg input, #dlg textarea').forEach(x => (x.disabled = true));
  if (id) eqMatMovMini(id);
}

const EQ_MOV_TIPO = { compra: ['Compra', 'ok'], entrada: ['Entrada', 'ok'], ajuste: ['Ajuste', 'warn'], saida: ['Saída', ''], saida_man: ['Saída (manual)', ''], estorno: ['Estorno', 'note'], estorno_man: ['Estorno', 'note'] };
async function eqMatMovMini(id) {
  try {
    const r = await (await api('/api/equip/movimentos?mat=' + id + '&tam=8')).json(),
      el = $('#mt-mov');
    if (!el) return;
    el.className = '';
    el.innerHTML = r.linhas.length
      ? `<div class="tw"><table><tr><th>Quando</th><th>Tipo</th><th>Qtd</th><th>Saldo</th><th>Motivo</th></tr>${r.linhas.map(l => `<tr><td>${dt(l.quando)}</td><td>${EQ_MOV_TIPO[l.tipo][0]}</td><td class="${l.qtd < 0 ? 'bad' : 'ok'}">${l.qtd > 0 ? '+' : ''}${eqNum(l.qtd)} ${e(l.un)}</td><td>${l.saldo === null ? '—' : eqNum(l.saldo)}</td><td class="note">${e(l.motivo)}${l.eq ? ' · ' + e(l.eq) : ''}${l.por ? ' · ' + e(l.por) : ''}</td></tr>`).join('')}</table></div>${r.total > r.linhas.length ? `<p class="note">${r.total} movimentos no total — veja todos na aba Movimentos.</p>` : ''}`
      : '<p class="note">Ainda sem movimentos.</p>';
    el.insertAdjacentHTML('beforeend', `<button class="s" data-eq="cpreco" data-x="${id}" style="margin-top:6px">📈 Histórico de preços</button>`);
  } catch (z) {}
}

/** Entrada de stock (compra, receção) ou ajuste por contagem. */
function eqMovForm(id, tipo) {
  const m = EQ.materiais.find(x => x.id === id);
  if (!m) return;
  const ent = tipo === 'entrada',
    un = eqUnsMat(m);
  eqDlg(modelo('maquinas/stock-form', { titulo: ent ? 'Registar entrada' : 'Ajustar stock', nome: e(m.nome), stock: eqNum(m.qtd), unidade: e(eqUnRot(m.unId)), rotuloQtd: ent ? 'Quantidade que entrou *' : 'Stock contado *', valorQtd: ent ? '' : `value="${m.qtd}"`, opcoesUnidade: un.map(u => `<option value="${u.id}">${e(u.rot)}${u.f !== 1 ? ' (= ' + eqNum(u.f) + ' ' + e(eqUnRot(m.unId)) + ')' : ''}</option>`).join(''), campoCusto: ent ? `<label>Custo unitário (€ por unidade escolhida)<input id="mv3" type="number" step="any" min="0" placeholder="opcional — atualiza o custo do material"></label>` : '', rotuloMotivo: ent ? 'Fornecedor / documento (opcional)' : 'Motivo do ajuste *', exemploMotivo: ent ? 'ex.: Fatura 2026/123' : 'ex.: Contagem de inventário, perda, avaria', id, tipo }));
}
