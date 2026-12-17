/* build:2 */
'use strict';
/* =====================================================================
   Telemóvel e tablet: as tabelas passam a cartões (sem rolar para o lado).
   Em ecrãs estreitos (≤ 820 px) cada linha vira um cartão em que cada célula mostra o nome da sua coluna. Aqui só se acrescenta a
   cada célula o nome da coluna (atributo data-l) e a classe t-cartoes à tabela; quem desenha os cartões é o CSS (base.css, «Telemóvel e
   tablet»), por isso no computador nada muda. Fica de fora (data-nomv, ou nestas classes) o que é uma grelha e não uma lista.
   COMO RETIRAR: apagar este ficheiro e a sua linha <script> em index.html (as tabelas voltam a rolar para o lado).
   ===================================================================== */
const MV_FORA = '.permt, .ar, .eqpl, .lx, table[data-nomv], .rl-tab, .mx, .mxt';
const mvEstreito = () => window.matchMedia && matchMedia('(max-width: 820px)').matches;
function tabelasMoveis(raiz) {
  if (!mvEstreito()) return;
  (raiz || document).querySelectorAll('table').forEach(t => {
    if (t.matches(MV_FORA) || t.closest('.rl-gen, #rl-gen, .rl-pv, #rg-pv')) return;
    const cab = [...t.rows].find(r => r.querySelector('th') && !r.querySelector('td'));
    if (!cab || [...cab.cells].some(c => c.colSpan > 1)) return; // sem cabeçalho simples: fica como está
    const nomes = [...cab.cells].map(c => c.textContent.replace(/[↕↑↓▲▼⇅⇕]/g, '').replace(/\s+/g, ' ').trim());
    t.classList.add('t-cartoes');
    barraOrdenar(t, cab, nomes);
    [...t.rows].forEach(r => {
      if (r === cab || r.querySelector('th')) return;
      [...r.cells].forEach((c, i) => {
        if (c.dataset.l === undefined) c.dataset.l = c.colSpan === 1 && nomes[i] ? nomes[i] : '';
      });
    });
  });
}
/* ---- «Ordenar por»: nos cartões o cabeçalho das colunas fica escondido, por isso as listas ordenáveis ganham uma barra com um seletor.
   Não mexe na ordenação das listas: aciona o próprio cabeçalho (o mesmo clique de sempre: crescente → decrescente → ordem normal), por isso
   funciona com a lista padrão (.lp-ord), a da Soldadura (.sol-ord) e os cabeçalhos do RMM (th[data-rm=ord]). A barra só aparece em ≤ 820 px. */
const mvCtrl = c => c.querySelector('.lp-ord, .sol-ord') || (c.matches('th[data-rm=ord]') ? c : null);
/** Seletor CSS que volta a achar o controlo de uma coluna depois de a lista ser redesenhada. */
function mvSel(ctrl) {
  const d = ctrl.dataset, base = ctrl.matches('th') ? 'th[data-rm=ord]' : ctrl.classList.contains('sol-ord') ? '.sol-ord' : '.lp-ord';
  return base + (d.l !== undefined ? `[data-l="${d.l}"]` : '') + (d.tb !== undefined ? `[data-tb="${d.tb}"]` : '') + `[data-k="${d.k}"]`;
}
/** Estado atual da ordenação de uma tabela: {k, d} ou null (ordem normal). */
function mvEstado(cab) {
  for (const c of cab.cells) {
    const a = c.getAttribute('aria-sort'), ct = mvCtrl(c);
    if (ct && (a === 'ascending' || a === 'descending')) return { k: ct.dataset.k, d: a === 'ascending' ? 1 : -1 };
  }
  return null;
}
function barraOrdenar(t, cab, nomes) {
  const cols = [...cab.cells].map((c, i) => ({ ct: mvCtrl(c), nome: nomes[i] })).filter(x => x.ct && x.nome);
  if (!cols.length) return;
  const ancora = t.closest('.tw') || t;
  let b = ancora.previousElementSibling;
  if (!b || !b.classList.contains('mv-ord')) {
    b = document.createElement('div');
    b.className = 'mv-ord';
    ancora.parentNode.insertBefore(b, ancora);
  }
  const est = mvEstado(cab), chave = cols.map(x => mvSel(x.ct)).join('|') + '#' + (est ? est.k + est.d : '');
  if (b.dataset.chave === chave) return; // nada mudou: não mexe (evita ciclos com o observador)
  b.dataset.chave = chave;
  b.dataset.sels = JSON.stringify(cols.map(x => [mvSel(x.ct), x.ct.dataset.k]));
  b.innerHTML = `<label>Ordenar por <select class="mv-ord-c" aria-label="Ordenar por"><option value="">Ordem normal</option>${cols.map(x => `<option value="${x.ct.dataset.k.replace(/"/g, '&quot;')}"${est && est.k === x.ct.dataset.k ? ' selected' : ''}>${x.nome.replace(/</g, '&lt;')}</option>`).join('')}</select></label>` +
    `<button type="button" class="s mv-ord-d"${est ? '' : ' disabled'} title="Trocar o sentido da ordenação">${est && est.d < 0 ? '▼ Decrescente' : '▲ Crescente'}</button>`;
}
const mvEspera = ms => new Promise(r => setTimeout(r, ms));
/** Leva a lista ao estado pedido ({k, d} ou null) clicando nos cabeçalhos; volta a procurar o cabeçalho a cada passo, porque a lista é redesenhada. */
async function ordenarMovel(barra, pedido) {
  const sels = JSON.parse(barra.dataset.sels || '[]'), porK = k => { const x = sels.find(s => s[1] === k); return x ? document.querySelector(x[0]) : null; };
  for (let i = 0; i < 5; i++) {
    const cab = (sels.length && porK(sels[0][1])) ? porK(sels[0][1]).closest('tr') : null;
    if (!cab) return;
    const est = mvEstado(cab);
    if ((!pedido && !est) || (pedido && est && est.k === pedido.k && est.d === pedido.d)) return;
    const alvo = pedido && (!est || est.k !== pedido.k) ? porK(pedido.k) : est ? porK(est.k) : null;
    if (!alvo) return;
    alvo.click();
    await mvEspera(80);
  }
}
document.addEventListener('change', ev => {
  const sel = ev.target.closest && ev.target.closest('.mv-ord-c');
  if (sel) ordenarMovel(sel.closest('.mv-ord'), sel.value ? { k: sel.value, d: 1 } : null);
});
document.addEventListener('click', ev => {
  const bt = ev.target.closest && ev.target.closest('.mv-ord-d');
  if (!bt || bt.disabled) return;
  const b = bt.closest('.mv-ord'), sel = b.querySelector('.mv-ord-c');
  ordenarMovel(b, { k: sel.value, d: /Decrescente/.test(bt.textContent) ? 1 : -1 });
});

let mvAgendado = false;
new MutationObserver(() => {
  if (mvAgendado) return;
  mvAgendado = true;
  requestAnimationFrame(() => {
    mvAgendado = false;
    tabelasMoveis();
  });
}).observe(document.body, { childList: true, subtree: true });
window.addEventListener('resize', () => tabelasMoveis());
