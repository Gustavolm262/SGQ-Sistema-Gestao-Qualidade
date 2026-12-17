/* build:14 */
/* =====================================================================
   LISTA PADRÃO — o desenho único das listas com colunas (igual à lista de RMM):
   abas de filtro com contagem · pesquisa + seletores · «⚙ Colunas» (cenários) e «⬇ Exportar lista» · caixas de seleção ·
   ordenação por coluna (a célula inteira do título) · linha clicável · paginação sempre visível por baixo · rolagem só nas linhas.

   Uma lista nova é só uma configuração (cada módulo chama LP.criar uma vez):

     LP.criar({
       id: 'sol_pr',                      // chave única (também a chave das colunas à escolha)
       pg: 'solpr',                       // chave da paginação (omissão: id sem «_»)
       nome: 'Soldadura_prazos',          // nome do ficheiro de «Exportar lista»
       un: 'certificados', un1: 'certificado',   // «n de m certificados» / «Nenhum certificado com estes filtros»
       busca: 'Pesquisar…',
       base: () => [...],                 // todos os itens
       chave: x => x.id,                  // identifica o item (seleção)
       pesq: x => 'texto onde a pesquisa procura',
       colunas: { k: { rot, v: x => valor p/ ordenar (omitir = não ordena), cel: x => HTML da célula, acao: true só nas colunas de BOTÕES (Ver, Editar, Apagar…): ficam sempre visíveis, no fim, fora de ⚙ Colunas e da exportação } },   // ou uma função que devolve esse objeto (colunas que dependem dos dados)
       defeito: ['k1', 'k2'], fixa: 'k1', semExp: ['acoes'],    // colunas por omissão, obrigatória, fora da exportação
       pilulas: [['k', 'Rótulo', x => bool]],
       filtros: [{ k, todos: 'Todos…', opcoes: base => [[valor, texto]], teste: (x, v) => bool }],     // seletores
       extras: [{ k, rot: 'só sem PDF', teste: x => bool }],                                           // caixas «só …»
       ordem: L => L.sort(…),             // ordem normal (sem coluna escolhida)
       linha: x => 'data-sol="abrir" data-id="1"',   // atributos da <tr> clicável
       fraco: x => bool,                  // linha esmorecida
       classe: x => 'nova',               // classe extra da <tr> (opcional)
       periodo: { rot: 'Data', valor: x => 'AAAA-MM-DD' },   // «De … até …» (opcional), numa linha própria por baixo dos filtros
       semPeriodo: ['todas'],             // abas que mostram tudo, sem aplicar o período (e cuja contagem também o ignora)
       periodoAviso: 'texto de aviso junto às datas',
       periodoMes: true,                  // com «periodo»: começa sempre no mês atual (e «Limpar» volta a ele)
       abrir: x => fichaDe(x),            // clicar na linha (ou Enter com a linha em foco) abre a ficha — alternativa a «linha»
       acoes: () => '<button class="p">Novo</button>',   // botões à esquerda de «⚙ Colunas» (Novo, Importar…)
       selExtra: ids => '<button class="s">…</button>',  // botões que aparecem quando há linhas selecionadas (recebe as chaves)
       vazio: filtrado => 'texto quando não há linhas',   // mensagem da lista vazia (omissão: «Nenhum … com estes filtros»)
       detalhe: x => '<div>…</div>',      // clicar na linha (ou Enter) abre/fecha um detalhe por baixo dela (uma de cada vez); detClasse: classe da linha do detalhe
       pilulasFiltradas: true,            // a contagem de cada aba respeita a pesquisa e os seletores (omissão: conta tudo)
       aoPintar: () => {},                // chamado depois de redesenhar só as linhas (pesquisa): para voltar a ligar botões dentro das linhas
       aoLimpar: () => {},                // chamado por «Limpar» (para repor estados externos)
     })
     LP.corpo(id) → HTML da lista (para pôr na página)      LP.est[id].p = 'k'  → escolhe a aba de filtro
   ===================================================================== */
const LP = {
  def: {}, // id → configuração
  est: {}, // id → { p: aba, q: pesquisa, f: {seletores}, x: {caixas}, sel: Set de chaves (texto) }
  ord: {}, // id → { k, d } (d: 1 crescente, -1 decrescente)
  criar(c) {
    c.pg = c.pg || c.id.replace(/_/g, '');
    this.def[c.id] = c;
    this.est[c.id] = { p: c.pilulas[0][0], q: '', f: {}, x: {}, de: '', ate: '', ab: '', sel: new Set() };
    if (c.periodoMes) LP.aplicarMes(c.id, true);
    COLS.reg(c.id, () => Object.entries(LP.cs(c)).map(([k, d]) => ({ k, rot: d.rot, def: (typeof c.defeito === 'function' ? c.defeito() : c.defeito).includes(k) ? 1 : 0, fixa: k === c.fixa, acao: !!d.acao || d.rot === '', cel: d.cel, td: d.cel })), {
      nome: c.nome,
      exportar: () => {
        const cols = COLS.mostrar(c.id).filter(d => !d.acao && !(c.semExp || []).includes(d.k));
        return { cab: cols.map(d => d.rot), linhas: (COLS.itens[c.id] || []).map(x => cols.map(d => COLS._txt(String(d.cel(x))))) };
      }
    });
  },
  /** Primeiro e último dia do mês de hoje (AAAA-MM-DD), pela data local do computador. */
  mes() {
    const h = new Date(),
      p = n => String(n).padStart(2, '0'),
      u = new Date(h.getFullYear(), h.getMonth() + 1, 0).getDate();
    return [`${h.getFullYear()}-${p(h.getMonth() + 1)}-01`, `${h.getFullYear()}-${p(h.getMonth() + 1)}-${p(u)}`];
  },
  /** Listas com «periodoMes»: o período começa sempre no mês atual (e volta a ele em «Limpar»). Se o mês mudou com a página aberta e o período ainda era o do mês anterior, avança sozinho. */
  aplicarMes(id, forcar) {
    const S = LP.est[id],
      [de, ate] = LP.mes();
    if (forcar || (S.mDe && S.de === S.mDe && S.ate === S.mAte)) Object.assign(S, { de, ate, mDe: de, mAte: ate });
  },
  /** As colunas de uma lista (o objeto, ou o resultado da função). */
  cs: c => (typeof c.colunas === 'function' ? c.colunas() : c.colunas),
  /** Linhas que passam nos filtros, já ordenadas. */
  filtrada(id, semAba, semPer) {
    const c = LP.def[id],
      S = LP.est[id],
      q = LP.sa(S.q.trim()),
      fn = (c.pilulas.find(z => z[0] === S.p) || c.pilulas[0])[2];
    let L = c.base().filter(semAba ? () => true : fn);
    (c.filtros || []).forEach(f => S.f[f.k] && (L = L.filter(x => f.teste(x, S.f[f.k]))));
    (c.extras || []).forEach(f => S.x[f.k] && (L = L.filter(x => f.teste(x))));
    // abas em «semPeriodo» (ex.: «Todas») mostram tudo, sem olhar às datas
    if (c.periodo && (S.de || S.ate) && !(semPer || (!semAba && (c.semPeriodo || []).includes(S.p)))) L = L.filter(x => (!S.de || c.periodo.valor(x) >= S.de) && (!S.ate || c.periodo.valor(x) <= S.ate));
    if (q) L = L.filter(x => LP.sa(c.pesq(x)).includes(q));
    if (c.ordem) c.ordem(L);
    const o = LP.ord[id],
      col = o && LP.cs(c)[o.k];
    if (col && col.v) {
      const vazio = v => v == null || v === '' || v === 9e9;
      L.sort((a, b) => {
        const x = col.v(a),
          y = col.v(b);
        if (vazio(x) || vazio(y)) return vazio(x) && vazio(y) ? 0 : vazio(x) ? 1 : -1;
        return o.d * (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y), 'pt', { numeric: true, sensitivity: 'base' }));
      });
    }
    return L;
  },
  /** Há algum filtro, pesquisa ou aba (que não a primeira) ativo? */
  filtrado(id) {
    const S = LP.est[id],
      c = LP.def[id];
    return !!(S.q.trim() || S.p !== c.pilulas[0][0] || Object.values(S.f).some(Boolean) || Object.values(S.x).some(Boolean) || (c.periodoMes ? S.de !== S.mDe || S.ate !== S.mAte : S.de || S.ate));
  },
  sa: s => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase(),
  /** As linhas filtradas; guarda-as para «Exportar lista» (só as selecionadas, se houver seleção). */
  itens(id) {
    const L = LP.filtrada(id),
      sel = L.filter(x => LP.est[id].sel.has(String(LP.def[id].chave(x))));
    COLS.itens[id] = sel.length ? sel : L;
    return L;
  },
  linhas(id, L) {
    const c = LP.def[id],
      S = LP.est[id],
      cols = COLS.mostrar(id),
      P = pgFatia(c.pg, L, [S.p, S.q, JSON.stringify(S.f), JSON.stringify(S.x), S.de, S.ate, JSON.stringify(LP.ord[id] || '')].join('|'));
    return P.length
      ? P.map(
          x =>
            `<tr class="${c.abrir || c.detalhe || (c.linha && c.linha(x)) ? 'lp-lk' : ''} ${c.fraco && c.fraco(x) ? 'lp-fraco' : ''} ${c.classe ? c.classe(x) : ''}" ${c.abrir || c.detalhe ? `data-lpk="${e(c.chave(x))}" data-l="${id}" tabindex="0"${c.detalhe ? ` aria-expanded="${S.ab === String(c.chave(x))}"` : ''}` : c.linha ? c.linha(x) : ''}><td class="lp-cx"><input type="checkbox" data-lp="lsel" data-id="${e(c.chave(x))}" data-l="${id}" aria-label="Selecionar"${S.sel.has(String(c.chave(x))) ? ' checked' : ''}></td>${cols.map(d => `<td>${d.cel(x)}</td>`).join('')}</tr>${c.detalhe && S.ab === String(c.chave(x)) ? `<tr class="lp-det ${c.detClasse || ''}"><td colspan="${cols.length + 1}">${c.detalhe(x)}</td></tr>` : ''}`
        ).join('')
      : c.ensina && !c.base().length
        ? `<tr><td colspan="${cols.length + 1}" class="lp-n lp-ensina">${LP.ensina(c)}</td></tr>`
        : `<tr><td colspan="${cols.length + 1}" class="lp-n">${c.vazio ? c.vazio(LP.filtrado(id)) : `Nenhum ${c.un1 || 'item'} com estes filtros.`}</td></tr>`;
  },
  /** Estado vazio que ensina (opção `ensina: { titulo, texto, novo }` da lista): explica para que serve e oferece a 1.ª ação.
   *  `novo` é o seletor do botão «Novo…» da própria lista: o botão só aparece se esse botão existir (ou seja, se a pessoa pode criar) e faz o mesmo clique. */
  ensina(c) {
    const E = c.ensina;
    // a ação (botão «Novo…» ou o aviso de falta de acesso) é preenchida depois de a lista estar na página (LP.ensinaAcao):
    // na 1.ª pintura o botão «Novo…» da própria lista ainda não existe no documento e o texto sairia sempre «peça acesso».
    return `<div class="lp-ens"><span class="lp-ens-i" aria-hidden="true">○</span><b>${e(E.titulo)}</b><p>${e(E.texto)}</p>${E.novo ? `<div class="lp-ens-acao" data-novo="${e(E.novo)}"></div>` : ''}</div>`;
  },
  /** Preenche a ação de cada estado vazio: botão que faz o mesmo clique do «Novo…» da lista, ou o aviso se a pessoa não pode criar. */
  ensinaAcao() {
    document.querySelectorAll('.lp-ens-acao[data-novo]').forEach(el => {
      const sel = el.dataset.novo,
        b = document.querySelector(sel);
      el.innerHTML = b ? `<button class="p" data-lpens="${e(sel)}">${e(b.textContent.trim())}</button>` : '<p class="note">Para criar o primeiro, peça acesso de edição a este módulo ao administrador.</p>';
    });
  },

  /** Barra «A mostrar X de N · Carregar mais» das listas que o servidor entrega por partes (Reciclagem, Verificações do RMM…).
   *  `chave` identifica a lista no clique ([data-lpmais]); quem a usa trata esse clique (pede mais ao servidor e redesenha). */
  mais(chave, temMais, carregados, total) {
    if (!temMais) return '';
    return `<div class="bar lp-mais"><span class="note">A mostrar os ${carregados} mais recentes de ${total}. A pesquisa e os filtros valem só para os que estão carregados.</span><button class="s" data-lpmais="${e(chave)}">Carregar mais</button></div>`;
  },
  th(id, k, rot) {
    const o = LP.ord[id];
    return `<th aria-sort="${o && o.k === k ? (o.d > 0 ? 'ascending' : 'descending') : 'none'}"><button class="lp-ord" data-lp="ordenar" data-l="${id}" data-k="${k}" title="Ordenar por esta coluna">${rot}<i>${o && o.k === k ? (o.d > 0 ? '▲' : '▼') : '↕'}</i></button></th>`;
  },
  op: (L, v, todos) => `<option value="">${todos}</option>` + L.map(([k, t]) => `<option value="${e(k)}"${k === v ? ' selected' : ''}>${e(t)}</option>`).join(''),
  cont: (id, n, t) => `${n} de ${t} ${LP.def[id].un}`,
  selTexto: id => {
    const c = LP.def[id],
      n = LP.est[id].sel.size;
    return `${n} selecionado(s)${n && c.selExtra ? ' ' + c.selExtra([...LP.est[id].sel]) : ''}`;
  },
  corpo(id) {
    const c = LP.def[id],
      S = LP.est[id],
      base = c.base(),
      L = LP.itens(id),
      cols = COLS.mostrar(id);
    if (c.periodoMes) LP.aplicarMes(id);
    const filtros =
      (c.filtros || []).map(f => `<select data-lpc="filtro" data-l="${id}" data-k="${f.k}" aria-label="${e(f.todos)}">${LP.op(f.opcoes(base), S.f[f.k] || '', f.todos)}</select>`).join('') +
      (c.extras || []).map(f => `<label class="note"><input type="checkbox" data-lpc="extra" data-l="${id}" data-k="${f.k}"${S.x[f.k] ? ' checked' : ''}> ${e(f.rot)}</label>`).join('');
    return modelo('nucleo/lista', {
      id,
      pilulas: c.pilulas.map(([k, t, f]) => `<button role="tab" aria-selected="${S.p === k}" data-lp="pilula" data-l="${id}" data-k="${k}">${t}<small>${(c.pilulasFiltradas ? LP.filtrada(id, true, (c.semPeriodo || []).includes(k)) : base).filter(f).length}</small></button>`).join(''),
      q: e(S.q),
      ph: e(c.busca || 'Pesquisar…'),
      filtros,
      periodo: c.periodo ? `<div class="bar lp-f2 lp-per">${c.periodoMes ? `<button class="s" data-lp="mes" data-l="${id}" data-k="-1" title="Ir para o mês anterior">◀ Mês anterior</button>` : ''}<label class="note">De <input type="date" data-lpc="de" data-l="${id}" value="${e(S.de)}" aria-label="${e(c.periodo.rot)} desde"></label><label class="note">até <input type="date" data-lpc="ate" data-l="${id}" value="${e(S.ate)}" aria-label="${e(c.periodo.rot)} até"></label>${c.periodoMes ? `<button class="s" data-lp="mes" data-l="${id}" data-k="1" title="Ir para o mês seguinte">Mês seguinte ▶</button><button class="s" data-lp="mes" data-l="${id}" data-k="0" title="Voltar ao mês atual">Mês atual</button>` : ''}${c.periodoAviso ? '' : `<span class="note">${e(c.periodo.rot)}${c.periodoMes ? ' (por omissão, o mês atual; apague as datas para ver tudo)' : ''}</span>`}${c.periodoAviso ? `<span class="note lp-aviso"><b>Aviso:</b> ${e(c.periodoAviso)}</span>` : ''}</div>` : '',
      botoes: (c.acoes ? c.acoes() : '') + COLS.botao(id),
      todos: `<input type="checkbox" data-lp="lall" data-l="${id}" aria-label="Selecionar todos">`,
      colunas: cols.map(d => (LP.cs(c)[d.k].v ? LP.th(id, d.k, d.rot) : `<th>${e(d.rot)}</th>`)).join(''),
      linhas: LP.linhas(id, L),
      pagina: pgBarra(c.pg, L.length),
      n: LP.cont(id, L.length, base.length),
      sel: LP.selTexto(id)
    });
  },
  /** Redesenha só as linhas (ao escrever na pesquisa), para não perder o cursor. */
  repintar(id) {
    if (!$('#lp-tb')) return render();
    const c = LP.def[id],
      L = LP.itens(id);
    $('#lp-tb').innerHTML = LP.linhas(id, L);
    $('#lp-pg').innerHTML = pgBarra(c.pg, L.length);
    $('#lp-n').textContent = LP.cont(id, L.length, c.base().length);
    $('#lp-sel').innerHTML = LP.selTexto(id);
    if (c.aoPintar) c.aoPintar();
    LP.ensinaAcao();
    LP.ajustar();
  },
  /** Altura de cada lista com rolagem = o que sobra do ecrã (medido, sem números fixos): a página não rola, só as linhas. */
  SEL_ALTURA: '.lp-sc, .rm-tw, [data-ajusta]',
  ajustar() {
    const L = [...document.querySelectorAll(LP.SEL_ALTURA)];
    // 1.º tira a altura anterior de todas: medir com a altura antiga fazia a lista encolher 8 px a cada chamada (a cada tecla da pesquisa)
    L.forEach(el => (el.style.maxHeight = ''));
    if (innerWidth <= 760) return;
    // se a página não rola com as listas na altura natural, nada a limitar (medir aqui dava «altura − 8 px» e criava uma rolagem inútil)
    if (document.documentElement.scrollHeight <= innerHeight + 1) return;
    const w = scrollY;
    L.forEach(el => {
      const topo = el.getBoundingClientRect().top + w,
        abaixo = document.documentElement.scrollHeight - (topo + el.offsetHeight);
      el.style.maxHeight = Math.max(160, innerHeight - topo - abaixo - 8) + 'px';
    });
  }
};
window.addEventListener('resize', () => LP.ajustar());

// botão do estado vazio: repete o clique no botão «Novo…» da lista
document.addEventListener('click', ev => {
  const t = ev.target.closest('[data-lpens]');
  if (!t) return;
  const b = document.querySelector(t.dataset.lpens);
  if (b) b.click();
});

// fase de captura: clicar na caixa de seleção não deve abrir a ficha da linha (que é tratada pelo módulo, mais tarde)
document.addEventListener('click', ev => {
  if (ev.target.closest('.lp-cx')) ev.stopPropagation();
  const t = ev.target.closest('[data-lp]');
  if (!t) return;
  const d = t.dataset,
    S = LP.est[d.l];
  switch (d.lp) {
    case 'pilula':
      S.p = d.k;
      S.ab = '';
      return render();
    case 'ordenar': {
      const o = LP.ord[d.l];
      if (!o || o.k !== d.k) LP.ord[d.l] = { k: d.k, d: 1 };
      else if (o.d === 1) LP.ord[d.l] = { k: d.k, d: -1 };
      else delete LP.ord[d.l];
      return render();
    }
    case 'mes': {
      // ◀ / ▶ andam um mês a partir do «De» (ou do mês de hoje, se estiver vazio); «Mês atual» (k=0) volta a hoje
      const k = +d.k,
        base = /^\d{4}-\d{2}/.test(S.de) ? S.de : LP.mes()[0],
        h = k ? new Date(+base.slice(0, 4), +base.slice(5, 7) - 1 + k, 1) : null,
        p2 = n => String(n).padStart(2, '0');
      if (!h) Object.assign(S, { de: LP.mes()[0], ate: LP.mes()[1] });
      else
        Object.assign(S, {
          de: `${h.getFullYear()}-${p2(h.getMonth() + 1)}-01`,
          ate: `${h.getFullYear()}-${p2(h.getMonth() + 1)}-${p2(new Date(h.getFullYear(), h.getMonth() + 1, 0).getDate())}`
        });
      S.ab = '';
      return render();
    }
    case 'limpar': {
      const c = LP.def[d.l];
      Object.assign(S, { p: c.pilulas[0][0], q: '', f: {}, x: {}, de: '', ate: '', ab: '' });
      if (c.periodoMes) LP.aplicarMes(d.l, true);
      S.sel.clear();
      if (c.aoLimpar) c.aoLimpar();
      return render();
    }
    case 'lsel':
      t.checked ? S.sel.add(d.id) : S.sel.delete(d.id);
      LP.itens(d.l);
      $('#lp-sel').innerHTML = LP.selTexto(d.l);
      document.dispatchEvent(new CustomEvent('lp-sel', { detail: d.l }));
      return;
    case 'lall':
      LP.filtrada(d.l).forEach(x => (t.checked ? S.sel.add(String(LP.def[d.l].chave(x))) : S.sel.delete(String(LP.def[d.l].chave(x)))));
      LP.itens(d.l);
      document.querySelectorAll('#lp-tb [data-lp=lsel]').forEach(c => (c.checked = S.sel.has(c.dataset.id)));
      $('#lp-sel').innerHTML = LP.selTexto(d.l);
      document.dispatchEvent(new CustomEvent('lp-sel', { detail: d.l }));
  }
}, true);
/* clicar numa linha com «abrir» (fora de botões, ligações e campos) abre a ficha; com o teclado: Enter ou Espaço na linha em foco */
document.addEventListener('click', ev => {
  const tr = ev.target.closest('tr[data-lpk]');
  if (!tr || ev.target.closest('a, button, input, select, textarea, label, .lp-cx')) return;
  const c = LP.def[tr.dataset.l],
    x = c && c.base().find(z => String(c.chave(z)) === tr.dataset.lpk);
  if (!x) return;
  if (c.abrir) c.abrir(x);
  else if (c.detalhe) {
    const S = LP.est[c.id];
    S.ab = S.ab === String(c.chave(x)) ? '' : String(c.chave(x));
    render();
    // «aoAbrir» (opcional): ao abrir o detalhe, vai buscar dados que não vêm logo na lista (ex.: anexos de um
    // documento, só lidos quando são precisos). Pode devolver uma promessa; ao resolver, volta a desenhar.
    if (S.ab && c.aoAbrir) Promise.resolve(c.aoAbrir(x)).then(render);
  }
});
document.addEventListener('keydown', ev => {
  const tr = ev.target.closest && ev.target.closest('tr[data-lpk]');
  if (tr && ev.target === tr && (ev.key === 'Enter' || ev.key === ' ')) {
    ev.preventDefault();
    tr.click();
  }
});
document.addEventListener('input', ev => {
  const t = ev.target;
  if (t.dataset && t.dataset.lpi === 'q') {
    LP.est[t.dataset.l].q = t.value;
    LP.est[t.dataset.l].ab = '';
    LP.repintar(t.dataset.l);
  }
});
document.addEventListener('change', ev => {
  const t = ev.target;
  if (!t.dataset || !t.dataset.lpc) return;
  const S = LP.est[t.dataset.l];
  S.ab = '';
  if (t.dataset.lpc === 'filtro') S.f[t.dataset.k] = t.value;
  else if (t.dataset.lpc === 'de' || t.dataset.lpc === 'ate') S[t.dataset.lpc] = t.value;
  else S.x[t.dataset.k] = t.checked;
  render();
});
