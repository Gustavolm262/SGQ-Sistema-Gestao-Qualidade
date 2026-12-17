/* build:7 */
/* =====================================================================
   COLUNAS À ESCOLHA — botão «⚙ Colunas» das listas (Pessoas, Equipamentos, Setores, Documentos…).
   Cada lista regista as suas colunas possíveis; cada pessoa escolhe quais ver e em que ordem (guardado no servidor, no seu utilizador)
   e pode guardar a escolha como «cenário» com nome, que qualquer outra pessoa pode escolher.
   COLS.reg(lista, () => [{ k, rot, def, fixa, acao }], { repintar, semOrdem })   — chamar uma vez por lista
   `acao: true` = coluna de botões de ação (Ver, Restaurar, Apagar, Editar…): SEMPRE visível, no fim, fora do ⚙ Colunas e da exportação. Toda coluna de botões leva `acao: true`.
   COLS.chaves(lista)  → chaves das colunas a mostrar, na ordem      COLS.botao(lista) → HTML do botão
   ===================================================================== */
const COLS = {
  listas: {},
  cen: {}, // lista → cenários vindos do servidor (cache)
  ed: null,
  reg(lista, defs, op) {
    this.listas[lista] = { defs, op: op || {} };
  },
  defs: lista => (COLS.listas[lista] ? COLS.listas[lista].defs() : []),
  /** Cenário escolhido pela pessoa para esta lista (já carregado), se houver. */
  _escolha(lista) {
    return (U && U.pref && U.pref.cols && U.pref.cols[lista]) || null;
  },
  chaves(lista) {
    const defs = COLS.defs(lista),
      ok = k => defs.some(d => d.k === k),
      esc = COLS._escolha(lista);
    let sel = null;
    if (esc && esc.chaves) sel = esc.chaves;
    else if (esc && esc.cenario) {
      const c = (COLS.cen[lista] || []).find(x => x.id === esc.cenario);
      if (c) sel = c.chaves;
      else if (!COLS.cen[lista]) COLS.carregar(lista); // ainda não veio do servidor: pede e repinta
    }
    sel = sel ? sel.filter(ok) : [];
    if (!sel.length) sel = defs.filter(d => d.def).map(d => d.k);
    defs.filter(d => d.fixa && !sel.includes(d.k)).forEach(d => sel.unshift(d.k));
    // colunas de AÇÕES (botões Ver, Restaurar, Apagar, Editar…): nunca são opcionais; vêm sempre, no fim, e não aparecem em «⚙ Colunas»
    const acoes = defs.filter(d => d.acao).map(d => d.k);
    return [...sel.filter(k => !acoes.includes(k)), ...acoes];
  },
  /** Definições das colunas a mostrar, pela ordem escolhida. */
  mostrar(lista) {
    const defs = COLS.defs(lista);
    return COLS.chaves(lista).map(k => defs.find(d => d.k === k));
  },
  async carregar(lista) {
    if (COLS._a && COLS._a[lista]) return;
    (COLS._a = COLS._a || {})[lista] = 1;
    try {
      COLS.cen[lista] = (await (await api('/api/cenarios?lista=' + lista)).json()).cenarios;
      const esc = COLS._escolha(lista);
      if (esc && esc.cenario && !COLS.ed) COLS.repintar(lista);
    } catch (_) {
      COLS.cen[lista] = COLS.cen[lista] || [];
    } finally {
      COLS._a[lista] = 0;
    }
  },
  repintar(lista) {
    const f = COLS.listas[lista] && COLS.listas[lista].op.repintar;
    if (f) f();
    else render();
  },
  /** Botões «⚙ Colunas» e «⬇ Exportar lista» (Excel só com o que está filtrado e as colunas escolhidas). */
  botao: lista =>
    `<button class="s" data-cols="${lista}" title="Escolher, ordenar e guardar as colunas desta lista">⚙ Colunas</button>${COLS.listas[lista] && COLS.listas[lista].op.exportar === 0 || !podeExportar() ? '' : `<button class="s" data-colx="${lista}" title="Descarrega em Excel a lista como está agora: com os filtros aplicados e só as colunas escolhidas">⬇ Exportar lista</button>`}`,
  itens: {}, // lista → todos os itens filtrados (não só a página), guardados pela própria lista ao desenhar
  _txt(html) {
    const t = document.createElement('template');
    t.innerHTML = '<table><tbody><tr>' + html + '</tr></tbody></table>';
    return (t.content.textContent || '').replace(/\s+/g, ' ').replace(/^—$/, '').trim();
  },
  /** Descarrega em Excel a lista visível. A lista pode trazer o seu próprio op.exportar() → { cab, linhas }. */
  exportar(lista) {
    const L = COLS.listas[lista];
    if (!L) return;
    let cab, linhas;
    if (typeof L.op.exportar === 'function') ({ cab, linhas } = L.op.exportar());
    else {
      const itens = COLS.itens[lista] || [],
        cols = COLS.mostrar(lista);
      cab = cols.map(d => d.rot);
      linhas = itens.map(x => {
        const a = L.op.ctx ? L.op.ctx(x) : undefined;
        return cols.map(d => COLS._txt(String((d.td || d.cel)(x, a))));
      });
    }
    if (!linhas.length) return toast('Não há linhas para exportar com estes filtros.', 'info');
    baixarXlsx((L.op.nome || lista) + '_' + new Date().toISOString().slice(0, 10) + '.xlsx', [{ nome: L.op.nome || 'Lista', linhas: [cab, ...linhas], larguras: cab.map((c, i) => Math.min(48, Math.max(c.length + 2, ...linhas.slice(0, 50).map(l => String(l[i] || '').length + 2)))) }]);
  },
  _gravar(lista, v) {
    const cols = Object.assign({}, (U.pref && U.pref.cols) || {});
    if (v == null) delete cols[lista];
    else cols[lista] = v;
    U.pref = Object.assign({}, U.pref, { cols });
    return api('/api/preferencias', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ cols: { [lista]: v } }) }).catch(x => toast('Não foi possível guardar as colunas: ' + x.message, 'erro'));
  },
  async abrir(lista) {
    const defs = COLS.defs(lista),
      cur = COLS.chaves(lista),
      esc = COLS._escolha(lista);
    COLS.ed = { lista, ord: [...cur, ...defs.map(d => d.k).filter(k => !cur.includes(k))].filter(k => !defs.find(d => d.k === k).acao), on: [...cur].filter(k => !defs.find(d => d.k === k).acao), cen: esc && esc.cenario ? esc.cenario : 0 };
    COLS.cen[lista] = null;
    COLS._a && (COLS._a[lista] = 0);
    try {
      COLS.cen[lista] = (await (await api('/api/cenarios?lista=' + lista)).json()).cenarios;
    } catch (_) {
      COLS.cen[lista] = [];
    }
    COLS.dlg();
    abrirDialogo();
  },
  dlg() {
    const w = COLS.ed,
      lista = w.lista,
      defs = COLS.defs(lista),
      so = COLS.listas[lista].op.semOrdem,
      cens = COLS.cen[lista] || [];
    const proprio = c => c.donoId === (U && U.id);
    const rolo0 = $('#dlg .rm-colsel') ? $('#dlg .rm-colsel').scrollTop : 0, // ao mudar a ordem, a lista fica onde estava
      dlgRolo0 = $('#dlg').scrollTop;
    const fechar = $('#dlg').open ? '<button type="button" class="dlg-close" aria-label="Fechar" title="Fechar">×</button>' : ''; // na 1.ª vez o «×» é posto por abrirDialogo
    $('#dlg').innerHTML = modelo('nucleo/bloco', { fechar, opcoesCenarios: cens.map(c => `<option value="${c.id}"${w.cen === c.id ? ' selected' : ''}>${e(c.nome)} (${proprio(c) ? 'meu' : e(c.dono)})</option>`).join(''), so: so ? '' : ' e use as setas para mudar a ordem', ord: w.ord
    .map(k => {
      const d = defs.find(x => x.k === k);
      return `<div class="rm-colit"><label class="chk"><input type="checkbox" data-cm="${e(k)}" ${w.on.includes(k) ? 'checked' : ''} ${d.fixa ? 'disabled' : ''}> ${e(d.rot)}</label><span class="sp"></span>${so ? '' : `<button class="s" data-cv="${e(k)}" data-d="-1" aria-label="Subir">↑</button><button class="s" data-cv="${e(k)}" data-d="1" aria-label="Descer">↓</button>`}</div>`;
    })
    .join('') });
    if (rolo0) $('#dlg .rm-colsel').scrollTop = rolo0;
    if (dlgRolo0) $('#dlg').scrollTop = dlgRolo0;
    if ($('#dlg .dlg-close')) $('#dlg .dlg-close').onclick = () => {
      $('#dlg').close();
      COLS.ed = null;
    };
    $('#cn-novo').onclick = () => {
      $('#cn-nv').hidden = false;
      $('#cn-nome').focus();
    };
    $('#cn-nx').onclick = () => ($('#cn-nv').hidden = true);
    document.querySelectorAll('#dlg [data-cm]').forEach(c => (c.onchange = () => (w.on = c.checked ? [...w.on, c.dataset.cm] : w.on.filter(k => k !== c.dataset.cm))));
    document.querySelectorAll('#dlg [data-cv]').forEach(b => (b.onclick = () => {
      const i = w.ord.indexOf(b.dataset.cv),
        j = i + +b.dataset.d;
      if (j < 0 || j >= w.ord.length) return;
      [w.ord[i], w.ord[j]] = [w.ord[j], w.ord[i]];
      const k = b.dataset.cv,
        sent = b.dataset.d;
      COLS.dlg();
      const nb = document.querySelector(`#dlg [data-cv="${CSS.escape(k)}"][data-d="${sent}"]`);
      if (nb) nb.focus({ preventScroll: true });
    }));
    const marcadas = () => w.ord.filter(k => w.on.includes(k) || defs.find(d => d.k === k).fixa);
    const fim = () => {
      $('#dlg').close();
      COLS.ed = null;
      COLS.repintar(lista);
    };
    $('#cl-ok').onclick = async () => {
      await COLS._gravar(lista, { chaves: marcadas() });
      fim();
    };
    $('#cl-rep').onclick = async () => {
      await COLS._gravar(lista, null);
      fim();
    };
    $('#cl-x').onclick = () => {
      $('#dlg').close();
      COLS.ed = null;
    };
    $('#cn-usar').onclick = async () => {
      const id = +$('#cn-sel').value;
      if (!id) return ($('#em').textContent = 'Escolha um cenário na lista.');
      await COLS._gravar(lista, { cenario: id });
      fim();
    };
    $('#cn-sel').onchange = () => (w.cen = +$('#cn-sel').value || 0);
    $('#cn-gravar').onclick = async () => {
      const nome = $('#cn-nome').value.trim();
      if (!nome) return ($('#em').textContent = 'Escreva um nome para o cenário.');
      try {
        const r = await jpost('/api/cenarios', 'POST', { lista, nome, chaves: marcadas() });
        COLS.cen[lista] = (await (await api('/api/cenarios?lista=' + lista)).json()).cenarios;
        w.cen = r.id;
        COLS.dlg();
        toast('Cenário «' + nome + '» guardado. Clique em «Usar» ou «Aplicar» para o ver na lista.', 'ok');
      } catch (x) {
        $('#em').textContent = x.message;
      }
    };
    $('#cn-del').onclick = async () => {
      const id = +$('#cn-sel').value;
      if (!id) return ($('#em').textContent = 'Escolha primeiro o cenário a apagar.');
      if (!(await confirmar('Apagar este cenário? Quem o estiver a usar volta às colunas padrão.', { ok: 'Apagar' }))) return COLS.dlg();
      try {
        await api('/api/cenarios/' + id, { method: 'DELETE' });
        COLS.cen[lista] = (await (await api('/api/cenarios?lista=' + lista)).json()).cenarios;
        if (w.cen === id) w.cen = 0;
        COLS.dlg();
      } catch (x) {
        $('#em').textContent = x.message;
      }
    };
  }
};
document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-cols]');
  if (b) COLS.abrir(b.dataset.cols);
  const x = ev.target.closest('[data-colx]');
  if (x) COLS.exportar(x.dataset.colx);
});
