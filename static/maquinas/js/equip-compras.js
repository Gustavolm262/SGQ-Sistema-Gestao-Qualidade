/* build:2 */
/* =====================================================================
   MÁQUINAS › MATERIAIS — Histórico de preços de um material e
   Contagem de inventário em lote. (continuação de equip-stock.js; carrega logo a seguir)
   ===================================================================== */
// ------------------------------------------------------------------ HISTÓRICO DE PREÇOS (na ficha do material)
async function eqPrecos(mid) {
  let r;
  try {
    r = await (await api('/api/equip/materiais/' + mid + '/precos')).json();
  } catch (z) {
    return toast(z.message, 'erro');
  }
  const L = r.linhas,
    W = 520,
    H = 110,
    P = 14,
    mn = Math.min(...L.map(x => x.custo)),
    mx = Math.max(...L.map(x => x.custo)),
    x = i => (L.length > 1 ? P + (i * (W - 2 * P)) / (L.length - 1) : W / 2),
    y = v => (mx === mn ? H / 2 : H - P - ((v - mn) / (mx - mn)) * (H - 2 * P)),
    grafico = L.length > 1 ? `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Evolução do preço de ${e(r.material)}" style="max-width:${W}px"><polyline fill="none" stroke="currentColor" stroke-width="2" points="${L.map((v, i) => x(i) + ',' + y(v.custo)).join(' ')}"/>${L.map((v, i) => `<circle cx="${x(i)}" cy="${y(v.custo)}" r="3.5" fill="currentColor"><title>${dt(v.quando)}: ${eqMoeda(v.custo)}</title></circle>`).join('')}</svg>` : '';
  eqDlg(`<h2 style="margin-top:0">Histórico de preços — ${e(r.material)}</h2>${
    L.length
      ? `<p>Preço atual <b>${eqMoeda(r.atual)}</b> · mínimo <b>${eqMoeda(r.min)}</b> · máximo <b>${eqMoeda(r.max)}</b> · médio <b>${eqMoeda(r.medio)}</b> <span class="note">(por unidade-base; só compras e entradas com valor, sem as estornadas)</span></p>${grafico}
 <div class="tw"><table><tr><th>Data</th><th>Tipo</th><th>Fornecedor</th><th>Documento</th><th>Quantidade</th><th>Preço unitário</th><th>Variação</th></tr>${[...L].reverse().map(v => `<tr class="eqclk" tabindex="0" data-eq="mvver" data-x="${v.id}" title="Ver o movimento"><td>${dt(v.quando)}</td><td>${v.tipo === 'compra' ? 'Compra' : 'Entrada'}</td><td>${e(v.forn) || '—'}</td><td>${e(v.doc) || '—'}</td><td>${eqNum(v.q)} ${e(v.un)}</td><td><b>${eqMoeda(v.custo)}</b></td><td>${v.var === null ? '—' : `<span class="${v.var > 0 ? 'bad' : v.var < 0 ? 'ok' : 'note'}">${v.var > 0 ? '▲ +' : v.var < 0 ? '▼ ' : ''}${String(v.var).replace('.', ',')}%</span>`}</td></tr>`).join('')}</table></div>`
      : '<p class="note">Ainda não há compras ou entradas com valor registado para este material. Registe-as em Materiais › Movimentos › Novo movimento, indicando o valor.</p>'
  }
 <div class="bar" style="margin:16px 0 0"><button class="s" data-eq="cmed" data-x="${mid}">Voltar ao material</button><span class="sp"></span><button class="p" data-eq="fechar">Fechar</button></div>`);
}

// ------------------------------------------------------------------ CONTAGEM DE INVENTÁRIO (em lote)
/* EQS.ct = { q: { idMaterial: 'texto da quantidade contada' }, obs } — fica guardado ao pesquisar/ordenar a lista; só se envia com «Aplicar contagem». */
const eqCtEst = () => (EQS.ct = EQS.ct || { q: {}, obs: '' });
const eqCtValor = m => {
  const v = eqCtEst().q[m.id];
  return v === undefined || v === '' || isNaN(+v) ? null : +v;
};
const eqCtDif = m => (eqCtValor(m) === null ? null : Math.round((eqCtValor(m) - m.qtd) * 1000) / 1000);
LP.criar({
  id: 'cont',
  pg: 'eqcont',
  nome: 'Contagem_de_inventario',
  un: 'materiais',
  un1: 'material',
  busca: 'Pesquisar material, código, família, localização…',
  base: () => (EQ ? EQ.materiais.filter(m => m.ativo) : []),
  chave: m => m.id,
  pesq: m => [m.nome, m.codigo, m.grupo, m.familia, m.local].join(' '),
  vazio: f => (f ? 'Nenhum material com estes filtros.' : 'Ainda não há materiais ativos.'),
  pilulas: [
    ['todos', 'Todos', () => true],
    ['porcontar', 'Por contar', m => eqCtValor(m) === null],
    ['contados', 'Contados', m => eqCtValor(m) !== null],
    ['dif', 'Com diferença', m => eqCtDif(m) !== null && eqCtDif(m) !== 0]
  ],
  filtros: [
    { k: 'fam', todos: 'Todas as famílias', opcoes: b => [...new Set(b.map(m => m.grupo).filter(Boolean))].sort(eqNat).map(g => [g, g]), teste: (m, v) => m.grupo === v },
    { k: 'loc', todos: 'Todas as localizações', opcoes: b => [...new Set(b.map(m => m.local).filter(Boolean))].sort(eqNat).map(g => [g, g]), teste: (m, v) => m.local === v }
  ],
  ordem: L => L.sort((a, b) => eqNat(a.nome, b.nome)),
  acoes: () => {
    const n = Object.keys(eqCtEst().q).filter(k => eqCtValor(EQ.materiais.find(m => m.id === +k) || {}) !== null).length;
    return podeAjustarStock() ? `<button class="p" data-eq="ctapl"${n ? '' : ' disabled'} id="ct-apl">Aplicar contagem (${n})</button><button class="s" data-eq="ctlimpar"${n ? '' : ' disabled'}>Limpar contagem</button>` : '';
  },
  aoPintar: () => eqCtResumo(),
  colunas: {
    nome: { rot: 'Material', v: m => m.nome, cel: m => `<b>${e(m.nome)}</b>` },
    codigo: { rot: 'Código', v: m => m.codigo || '', cel: m => `<span class="note">${e(m.codigo) || '—'}</span>` },
    grupo: { rot: 'Família › Grupo', v: m => m.grupo || '', cel: m => `<span class="note">${e(m.grupo) ? e(m.grupo) + (m.familia ? ' › ' + e(m.familia) : '') : '—'}</span>` },
    local: { rot: 'Localização', v: m => m.local || '', cel: m => `<span class="note">${e(m.local) || '—'}</span>` },
    qtd: { rot: 'Stock no sistema', v: m => m.qtd, cel: m => eqNum(m.qtd) + ' ' + e(eqUnRot(m.unId)) },
    cont: { rot: 'Contado', v: m => (eqCtValor(m) === null ? -1 : eqCtValor(m)), cel: m => `<input type="number" step="any" min="0" class="ctq" data-eq="ctq" data-x="${m.id}" value="${e(eqCtEst().q[m.id] ?? '')}" style="width:96px" aria-label="Quantidade contada de ${e(m.nome)}"> <span class="note">${e(eqUnRot(m.unId))}</span>` },
    dif: { rot: 'Diferença', v: m => (eqCtDif(m) === null ? -1e12 : eqCtDif(m)), cel: m => eqCtDifHtml(m) }
  },
  defeito: ['nome', 'codigo', 'grupo', 'local', 'qtd', 'cont', 'dif'],
  fixa: 'nome'
});
const eqCtDifHtml = m => {
  const d = eqCtDif(m);
  return `<span class="ctd" id="ctd${m.id}">${d === null ? '—' : d === 0 ? '<span class="ok">igual</span>' : `<span class="${d < 0 ? 'bad' : 'ok'}">${d > 0 ? '+' : ''}${eqNum(d)}</span>`}</span>`;
};
/** Atualiza a diferença da linha e o botão «Aplicar» sem redesenhar a lista (para não perder o cursor). */
function eqCtEditar(id, valor) {
  const o = eqCtEst();
  if (valor === '') delete o.q[id];
  else o.q[id] = valor;
  const m = EQ.materiais.find(x => x.id === id),
    el = document.getElementById('ctd' + id);
  if (m && el) el.outerHTML = eqCtDifHtml(m);
  eqCtResumo();
}
function eqCtResumo() {
  const o = eqCtEst(),
    cont = EQ.materiais.filter(m => m.ativo && eqCtValor(m) !== null),
    difs = cont.filter(m => eqCtDif(m) !== 0),
    b = document.getElementById('ct-apl');
  if (b) {
    b.textContent = `Aplicar contagem (${cont.length})`;
    b.disabled = !cont.length;
  }
  const r = document.getElementById('ct-res');
  if (r) r.innerHTML = `<b>${cont.length}</b> material(is) contado(s) de ${EQ.materiais.filter(m => m.ativo).length} · <b>${difs.length}</b> com diferença (vão gerar um ajuste de stock)`;
  void o;
}
function eqContV() {
  return modelo('maquinas/contagem', { lista: LP.corpo('cont'), podeAjustar: podeAjustarStock() ? '' : '<p class="note">Pode consultar, mas para aplicar a contagem precisa da opção «ajustar o stock dos materiais».</p>' });
}
function eqContAplicar() {
  const o = eqCtEst(),
    itens = EQ.materiais.filter(m => m.ativo && eqCtValor(m) !== null).map(m => ({ mid: m.id, q: eqCtValor(m) })),
    difs = EQ.materiais.filter(m => m.ativo && eqCtValor(m) !== null && eqCtDif(m) !== 0);
  if (!itens.length) return;
  eqDlg(`<h2 style="margin-top:0">Aplicar a contagem de inventário</h2>
 <p><b>${itens.length}</b> material(is) contado(s); <b>${difs.length}</b> com diferença vão gerar um ajuste de stock (movimento «Contagem de inventário»). Os que estão iguais não mudam.</p>
 ${difs.length ? `<div class="tw" style="max-height:260px;overflow:auto"><table><tr><th>Material</th><th>Sistema</th><th>Contado</th><th>Diferença</th></tr>${difs.map(m => `<tr><td>${e(m.nome)}</td><td>${eqNum(m.qtd)}</td><td>${eqNum(eqCtValor(m))} ${e(eqUnRot(m.unId))}</td><td class="${eqCtDif(m) < 0 ? 'bad' : 'ok'}">${eqCtDif(m) > 0 ? '+' : ''}${eqNum(eqCtDif(m))}</td></tr>`).join('')}</table></div>` : ''}
 <div class="f"><label class="w">Observação (ex.: «Armazém A», «Inventário anual»)<input id="ctobs" maxlength="200" value="${e(o.obs)}"></label></div><p id="em" class="bad"></p>
 <div class="bar" style="margin:16px 0 0"><button class="p" data-eq="ctgo">Aplicar</button><button class="s" data-eq="fechar">Cancelar</button></div>`);
}
async function eqContAplicarGo() {
  const o = eqCtEst(),
    itens = EQ.materiais.filter(m => m.ativo && eqCtValor(m) !== null).map(m => ({ mid: m.id, q: eqCtValor(m) }));
  o.obs = $('#ctobs').value;
  const r = await jpost('/api/equip/contagem', 'POST', { itens, obs: o.obs });
  EQS.ct = { q: {}, obs: '' };
  $('#dlg').close();
  await eqAtualizar();
  toast(`Contagem aplicada: ${r.ajustados} ajuste(s) de stock, ${r.semDiferenca} sem diferença.`, 'info');
}
