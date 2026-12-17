/* build:1 */
/* =====================================================================
   MÓDULOS NOVOS (Orçamentação, Auditorias e Dossiers) — ajudas partilhadas: pedidos ao servidor, números, formulários, janelas, cabeçalho de página,
   botões de vista (Lista | …), cartões, e a lista de destinatários dos avisos (etiquetas + busca).
   Convenção: tudo o que é partilhado começa por «mn». Cada módulo regista os seus botões com mnRegistar('orc') → [A, C]: os botões levam data-orc="nome" e
   as listas/caixas data-orcc="nome". Nunca usar nomes data-* genéricos (data-ld, data-lv… já são da Reciclagem): use sempre o prefixo do módulo.
   ===================================================================== */

const mnGet = url => api(url).then(r => r.json());
const mnEnviar = (m, url, b) => jpost(url, m, b);
const MN_MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
/** Número com vírgula decimal (2 casas por defeito). Vazio = «–». */
const mnN = (v, dec = 2) => (v == null || v === '' || isNaN(v) ? '–' : Number(v).toLocaleString('pt-PT', { minimumFractionDigits: dec, maximumFractionDigits: dec }));
const mnEur = v => (v == null || v === '' || isNaN(v) ? '–' : mnN(v, 2) + ' €');
const mnData = s => (s ? s.split('-').reverse().join('/') : '');
/** Lê «12,5» ou «12.5» → número; vazio = null; texto que não é número = NaN. */
const mnNum = v => {
  v = String(v == null ? '' : v).trim().replace(/\s/g, '').replace(',', '.');
  return v === '' ? null : Number(v);
};
const mnSem = s => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
const mnLer = sel => {
  const o = {};
  document.querySelectorAll(sel + ' [data-f]').forEach(t => (o[t.dataset.f] = t.type === 'checkbox' ? t.checked : t.value));
  return o;
};
/** Campo de texto/número/data de um formulário. Opções: w (largura toda), ob (obrigatório: mostra *), type, dis, ph, extra. */
const mnF = (rot, k, v, o = {}) =>
  `<label${o.w ? ' class="w"' : ''}>${rot}${o.ob ? ' *' : ''}<input data-f="${k}" type="${o.type || 'text'}" value="${e(v == null ? '' : v)}"${o.dis ? ' disabled' : ''}${o.ph ? ` placeholder="${e(o.ph)}"` : ''}${o.extra || ''}></label>`;
const mnSel = (rot, k, opcoes, sel, o = {}) =>
  `<label${o.w ? ' class="w"' : ''}>${rot}${o.ob ? ' *' : ''}<select data-f="${k}"${o.dis ? ' disabled' : ''}>${opcoes.map(([v, t]) => `<option value="${e(v)}"${String(v) === String(sel) ? ' selected' : ''}>${e(t)}</option>`).join('')}</select></label>`;
const mnTa = (rot, k, v, o = {}) => `<label${o.w === false ? '' : ' class="w"'}>${rot}${o.ob ? ' *' : ''}<textarea data-f="${k}" rows="${o.rows || 3}"${o.dis ? ' disabled' : ''}>${e(v == null ? '' : v)}</textarea></label>`;
const mnCk = (rot, k, v, dis) => `<label class="ck"><input type="checkbox" data-f="${k}"${v ? ' checked' : ''}${dis ? ' disabled' : ''}> ${rot}</label>`;

/** Regista os botões [data-<pre>] e as escolhas [data-<pre>c]. Devolve [A, C]: objetos onde cada módulo põe as suas ações. */
function mnRegistar(pre) {
  const A = {},
    C = {};
  document.addEventListener('click', ev => {
    const t = ev.target.closest('[data-' + pre + ']');
    if (!t || !A[t.dataset[pre]]) return;
    if (t.tagName === 'A' && !t.hasAttribute('download')) ev.preventDefault();
    Promise.resolve(A[t.dataset[pre]](t.dataset, t, ev)).catch(x => toast(x.message || String(x), 'erro'));
  });
  document.addEventListener('change', ev => {
    const t = ev.target,
      k = t.dataset && t.dataset[pre + 'c'];
    if (k && C[k]) Promise.resolve(C[k](t)).catch(x => toast(x.message || String(x), 'erro'));
  });
  return [A, C];
}
const [mnA] = mnRegistar('mn');

/** Janela (usa o diálogo comum do programa). «mod» = módulo cujo acesso decide se a janela é só de consulta. */
function mnDlg(html, mod) {
  const d = $('#dlg');
  d.classList.remove('ro');
  d.classList.add('mndlg');
  if (d.open) {
    d.innerHTML = '<button type="button" class="dlg-close" aria-label="Fechar" title="Fechar">×</button>' + html;
    d.querySelector('.dlg-close').onclick = () => d.close();
    d.scrollTo({ top: 0, behavior: 'smooth' });
  } else {
    d.innerHTML = html;
    d.addEventListener('close', () => d.classList.remove('mndlg'), { once: true });
    dlgMod = mod;
    abrirDialogo();
  }
  return d;
}
const mnFechar = () => {
  const d = $('#dlg');
  if (d.open) d.close();
};
mnA.fechar = () => mnFechar();

const mnCab = (titulo, sub, botoes) => `<div class="mn-cab"><div><h2>${titulo}</h2>${sub ? `<p class="note">${sub}</p>` : ''}</div><div class="mn-cab-bt">${botoes || ''}</div></div>`;
/** Botões «Lista | Mapas» (a vista escolhida fica a cheio). Cada botão leva data-<pre>="vista" data-k data-v. */
const mnVista = (pre, k, atual, opcoes) => `<span class="mn-alt">${opcoes.map(([v, t]) => `<button class="${v === atual ? 'p' : 's'}" data-${pre}="vista" data-k="${k}" data-v="${v}">${t}</button>`).join('')}</span>`;
/** Cartão de número: classe '' (neutro), 'v' (verde), 'a' (âmbar), 'r' (vermelho). Com «acao» é um botão; sem ela, um bloco. */
const mnK = (cls, n, rot, pre, acao, extra = '') =>
  acao ? `<button class="mn-k ${cls}" data-${pre}="${acao}" ${extra}><b>${n}</b><span>${rot}</span></button>` : `<div class="mn-k ${cls}"><b>${n}</b><span>${rot}</span></div>`;
const mnEstadoChip = (cls, txt) => `<span class="mn-c ${cls}">${e(txt)}</span>`;

// ---------------------------------------------------------------- destinatários dos avisos (etiquetas + busca)
const MN_DEST = { ids: [], pessoas: [], ed: false };
const mnDestIniciar = (ids, pessoas, ed) => Object.assign(MN_DEST, { ids: [...(ids || [])], pessoas: pessoas || [], ed });
function mnDestHtml() {
  const nome = id => (MN_DEST.pessoas.find(p => p.id === id) || {}).nome || '#' + id;
  const chips = MN_DEST.ids
    .map(id => `<span class="mn-chip">${e(nome(id))}${MN_DEST.ed ? `<button type="button" class="mn-chip-x" data-mn="destX" data-id="${id}" title="Retirar" aria-label="Retirar ${e(nome(id))}">×</button>` : ''}</span>`)
    .join('');
  return `<div class="mn-chips" id="mn-dest-chips">${chips || '<span class="note">Ninguém escolhido: recebem as contas que editam ou administram o módulo.</span>'}</div>${
    MN_DEST.ed ? '<input type="search" id="mn-destq" placeholder="Escreva para procurar uma pessoa e clique para adicionar…" autocomplete="off"><div class="mn-sug" id="mn-dest-sug" hidden></div>' : ''
  }`;
}
function mnDestSug() {
  const q = mnSem(($('#mn-destq') || {}).value || '').trim(),
    box = $('#mn-dest-sug');
  if (!box) return;
  const L = MN_DEST.pessoas.filter(p => !MN_DEST.ids.includes(p.id) && (!q || mnSem(p.nome + ' ' + (p.cargo || '')).includes(q))).slice(0, 12);
  box.hidden = !L.length || document.activeElement !== $('#mn-destq');
  box.innerHTML = L.map(p => `<button type="button" class="mn-sug-op" data-mn="destAdd" data-id="${p.id}">${e(p.nome)}${p.cargo ? `<small>${e(p.cargo)}</small>` : ''}</button>`).join('');
}
const mnDestRepintar = () => {
  const c = $('#mn-dest-chips');
  if (c) c.outerHTML = mnDestHtml().split('\n')[0].replace(/<input[\s\S]*$/, '');
  mnDestSug();
};
document.addEventListener('input', ev => ev.target.id === 'mn-destq' && mnDestSug());
document.addEventListener('focusin', ev => ev.target.id === 'mn-destq' && mnDestSug());
document.addEventListener('mousedown', ev => {
  const b = $('#mn-dest-sug');
  if (b && !ev.target.closest('#mn-dest-sug') && ev.target.id !== 'mn-destq') b.hidden = true;
});
document.addEventListener('keydown', ev => {
  if (ev.target.id !== 'mn-destq') return;
  if (ev.key === 'Enter') {
    ev.preventDefault();
    const o = document.querySelector('#mn-dest-sug .mn-sug-op');
    if (o) mnA.destAdd({ id: o.dataset.id });
  } else if (ev.key === 'Escape') $('#mn-dest-sug').hidden = true;
});
mnA.destAdd = d => {
  if (!MN_DEST.ids.includes(+d.id)) MN_DEST.ids.push(+d.id);
  $('#mn-destq').value = '';
  mnDestRepintar();
  $('#mn-destq').focus();
};
mnA.destX = d => {
  MN_DEST.ids = MN_DEST.ids.filter(x => x !== +d.id);
  mnDestRepintar();
};
