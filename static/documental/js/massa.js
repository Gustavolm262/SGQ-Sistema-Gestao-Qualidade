/* build:2 */
/* Ações em massa: escolher várias tarefas (Planeamento › Lista) ou documentos e alterar um campo de uma vez.
   As caixas de seleção são as da lista padrão (LP): a seleção é a própria de cada lista (LP.est[lista].sel). Quando há linhas selecionadas,
   a lista mostra «✎ Alterar campos…»; este ficheiro desenha a barra de baixo, com os campos, e aplica a alteração. */
const MASSA_LISTA = { tarefas: 'plan', docs: 'docs' }; // tipo → id da lista padrão
const MASSA = {
  ativo: false,
  tipo: '',
  vals: {},
  /** A seleção da lista (um Set de chaves em texto). */
  get sel() {
    return LP.est[MASSA_LISTA[MASSA.tipo || 'docs']].sel;
  }
};

/** Campos que se podem alterar em massa. «vazio» = aceita limpar o campo. */
function camposMassa(tipo) {
  const pessoas = [['', '— sem responsável —']].concat(P.filter(p => p.ativo).map(p => ['p' + p.id, p.nome]));
  if (tipo === 'tarefas')
    return [
      { k: 'resp', rot: 'Responsável', op: pessoas, vazio: true },
      { k: 'est', rot: 'Estado', op: so(ESTADOS_TAREFA) },
      { k: 'area', rot: 'Setor', op: [['', '— sem setor —']].concat(so(AREAS.filter(a => a.ativo).map(a => a.nome))), vazio: true },
      { k: 'tipo', rot: 'Tipo', op: so(TIPOS_TAREFA) },
      { k: 'prazo', rot: 'Prazo (data)', data: true, vazio: true },
      { k: 'adiar', rot: 'Adiar prazo (dias)', num: true }
    ];
  return [
    { k: 'resp', rot: 'Responsável', op: pessoas, vazio: true },
    { k: 'est', rot: 'Estado', op: so(ESTADOS_DOC) },
    { k: 'tipo', rot: 'Tipo', op: so(TIPOS_DOC) },
    { k: 'rev', rot: 'Data de revisão', data: true, vazio: true }
  ];
}

const idsVisiveis = () => LP.filtrada(MASSA_LISTA[MASSA.tipo]).map(x => String(x.id));

function massaSair() {
  MASSA.ativo = false;
  MASSA.vals = {};
  document.getElementById('massa-barra')?.remove();
}

/** Botão «✎ Alterar campos…» da lista (ligado uma só vez, para todo o programa). */
document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-massa]');
  if (!b) return;
  const tipo = b.dataset.massa === 'plan' ? 'tarefas' : 'docs';
  if (MASSA.ativo && MASSA.tipo === tipo) massaSair();
  else {
    MASSA.ativo = true;
    MASSA.tipo = tipo;
    MASSA.vals = {};
  }
  ligarMassa();
});
/** A seleção da lista mudou: atualiza o contador e os botões da barra. */
document.addEventListener('lp-sel', () => massaEstado());

/** Chamada depois de cada desenho do ecrã (ver bind()): mostra a barra enquanto a lista em causa estiver à vista. */
function ligarMassa() {
  const naLista = MASSA.tipo === 'tarefas' ? tab === 'plan' && planVista === 'lista' : tab === 'docs';
  if (MASSA.ativo && !naLista) massaSair(); // mudou de ecrã (ou de vista): termina
  if (!MASSA.ativo) {
    document.getElementById('massa-barra')?.remove();
    return;
  }
  massaBarra();
}

function massaBarra() {
  let b = document.getElementById('massa-barra');
  if (!b) {
    b = document.createElement('div');
    b.id = 'massa-barra';
    b.className = 'massa-barra';
    document.body.appendChild(b);
  }
  const campos = camposMassa(MASSA.tipo),
    nome = MASSA.tipo === 'tarefas' ? 'tarefa(s)' : 'documento(s)';
  const ctrl = c => {
    const v = MASSA.vals[c.k] ?? '';
    if (c.data)
      return `<input type="date" data-mk="${c.k}" value="${e(v)}"> <label class="massa-lim" title="Apaga a data nas linhas escolhidas"><input type="checkbox" data-mlim="${c.k}"${MASSA.vals[c.k + '_lim'] ? ' checked' : ''}> limpar</label>`;
    if (c.num) return `<input type="number" data-mk="${c.k}" value="${e(v)}" placeholder="ex.: 7" min="-3650" max="3650" style="width:5.5em" title="Dias a somar (negativo para antecipar)">`;
    return `<select data-mk="${c.k}"><option value="">— não alterar —</option>${c.op.map(([ov, l]) => `<option value="${e(ov === '' ? '__limpar' : ov)}"${(ov === '' ? '__limpar' : ov) === v ? ' selected' : ''}>${e(l)}</option>`).join('')}</select>`;
  };
  // o corpo da barra está em documental/html/massa-barra.html
  b.innerHTML = modelo('documental/massa-barra', { nSelecionados: MASSA.sel.size, nome, campos: campos.map(c => `<label class="massa-c">${c.rot}${ctrl(c)}</label>`).join('') });
  massaEstado();
  b.querySelectorAll('[data-mk]').forEach(x => {
    x.onchange = x.oninput = () => (MASSA.vals[x.dataset.mk] = x.value);
  });
  b.querySelectorAll('[data-mlim]').forEach(x => {
    x.onchange = () => (MASSA.vals[x.dataset.mlim + '_lim'] = x.checked);
  });
  $('#massa-vis').onclick = () => {
    idsVisiveis().forEach(id => MASSA.sel.add(id));
    render();
  };
  $('#massa-lim').onclick = () => {
    MASSA.sel.clear();
    render();
  };
  $('#massa-sair').onclick = () => {
    massaSair();
    render();
  };
  $('#massa-ap').onclick = massaAplicar;
  $('#massa-imp').onclick = () => rptImprimirSel('doc', MASSA.tipo === 'tarefas' ? 'tarefas' : 'documentos', [...MASSA.sel]);
}

/** Atualiza só o contador e os botões (sem redesenhar a barra, para não perder o que já foi preenchido). */
function massaEstado() {
  const n = MASSA.sel.size;
  const b = document.getElementById('massa-barra');
  if (!b) return;
  b.querySelector('.massa-n b').textContent = n;
  b.querySelector('#massa-lim').disabled = !n;
  b.querySelector('#massa-ap').disabled = !n;
  b.querySelector('#massa-imp').disabled = !n;
}

async function massaAplicar() {
  const lista = MASSA.tipo === 'tarefas' ? S.tasks : S.docs;
  const campos = camposMassa(MASSA.tipo);
  const nomeLinha = MASSA.tipo === 'tarefas' ? 'tarefa(s)' : 'documento(s)';
  // alterações pedidas: [campo, valor, texto para a confirmação]
  const pedidos = [];
  for (const c of campos) {
    const v = (MASSA.vals[c.k] ?? '').toString().trim();
    if (c.data) {
      if (MASSA.vals[c.k + '_lim']) pedidos.push([c, '', 'vazio']);
      else if (v) pedidos.push([c, v, fmt(v)]);
    } else if (c.num) {
      if (v) {
        if (!/^-?\d+$/.test(v)) return alert('Indique um número inteiro de dias.');
        pedidos.push([c, v, `+${v} dias`]);
      }
    } else if (v) pedidos.push([c, v === '__limpar' ? '' : v, (c.op.find(o => o[0] === (v === '__limpar' ? '' : v)) || [0, v])[1]]);
  }
  if (!pedidos.length) return alert('Escolha pelo menos um campo a alterar.');
  if (pedidos.some(p => p[0].k === 'prazo') && pedidos.some(p => p[0].k === 'adiar')) return alert('Escolha «Prazo» ou «Adiar prazo», não os dois.');
  const alvo = lista.filter(x => MASSA.sel.has(String(x.id)));
  // o que cada linha passa a ter (só os campos que realmente mudam)
  const mudanca = x => {
    const m = {};
    for (const [c, v] of pedidos) {
      if (c.k === 'resp') {
        const p = v ? P.find(q => 'p' + q.id === v) : null;
        if (!((x.respId || null) === (p ? p.id : null) && (x.resp || '') === (p ? p.nome : ''))) Object.assign(m, { respId: p ? p.id : null, resp: p ? p.nome : '' });
      } else if (c.k === 'adiar') {
        if (!x.prazo) continue;
        const d = new Date(x.prazo + 'T12:00:00');
        d.setDate(d.getDate() + parseInt(v, 10));
        const nv = d.toISOString().slice(0, 10);
        if (nv !== x.prazo) m.prazo = nv;
      } else if ((x[c.k] || '') !== v) m[c.k] = v;
    }
    return Object.keys(m).length ? m : null;
  };
  const mudar = alvo.map(x => [x, mudanca(x)]).filter(([, m]) => m);
  if (!mudar.length) return toast('Nada a alterar: as linhas escolhidas já estão assim.');
  const resumo = pedidos.map(([c, , t]) => `• ${c.rot}: ${t}`).join('\n');
  if (!(await confirmar(`Alterar ${mudar.length} ${nomeLinha}?\n${resumo}${mudar.length < alvo.length ? `\n(${alvo.length - mudar.length} já estavam assim e não mudam.)` : ''}`, { ok: 'Alterar', perigo: false }))) return;
  mudar.forEach(([x, m]) => Object.assign(x, m));
  MASSA_PEND = { entidade: MASSA.tipo === 'tarefas' ? 'tarefa' : 'documento', n: mudar.length, ids: mudar.map(([x]) => x.id), resumo: pedidos.map(([c, , t]) => `${c.rot}: ${t}`).join('; ') };
  const ok = await save();
  if (ok) toast(`${mudar.length} ${nomeLinha} alterada(s).`, 'ok');
  MASSA.sel.clear();
  MASSA.vals = {};
  render();
}
