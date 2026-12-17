/* build:1 */
/* =====================================================================
   ANEXOS — pré-visualização de PDF e imagens dentro do sistema (sem sair da página).
   Qualquer ligação <a data-prev data-nome="ficheiro.pdf" href="..."> abre aqui; outros tipos descarregam como sempre.
   ===================================================================== */

const IMG_EXT = /\.(png|jpe?g|gif|webp|bmp)$/i;
const previsivel = nome => /\.pdf$/i.test(nome || '') || IMG_EXT.test(nome || '');

let PV = { lista: [], i: 0 };

/** Abre o visualizador na posição i da lista [{url, nome}]. */
function verAnexo(lista, i) {
  PV = { lista, i: Math.max(0, Math.min(i, lista.length - 1)) };
  let d = document.getElementById('prev');
  if (!d) {
    d = document.createElement('dialog');
    d.id = 'prev';
    d.className = 'prev';
    document.body.appendChild(d);
    d.addEventListener('keydown', ev => {
      if (ev.key === 'ArrowLeft') irAnexo(-1);
      else if (ev.key === 'ArrowRight') irAnexo(1);
    });
    d.addEventListener('click', ev => {
      if (ev.target === d) d.close(); // clicar fora fecha
    });
    d.addEventListener('close', () => (d.innerHTML = '')); // pára de carregar/mostrar o ficheiro
  }
  desenharAnexo();
  if (!d.open) d.showModal();
}

function irAnexo(passo) {
  if (PV.lista.length < 2) return;
  PV.i = (PV.i + passo + PV.lista.length) % PV.lista.length;
  desenharAnexo();
}

function desenharAnexo() {
  const d = document.getElementById('prev'),
    f = PV.lista[PV.i],
    n = PV.lista.length;
  d.innerHTML = modelo('nucleo/desenhar-anexo', { nome: e(f.nome), navegacao: n > 1 ? `<span class="note">${PV.i + 1} de ${n}</span><button type="button" class="s" id="pv-ant" title="Anterior (←)">‹</button><button type="button" class="s" id="pv-seg" title="Seguinte (→)">›</button>` : '', url: e(f.url), test: IMG_EXT.test(f.nome) ? `<img src="${e(f.url)}" alt="${e(f.nome)}">` : `<iframe src="${e(f.url)}#toolbar=1&navpanes=0" title="${e(f.nome)}"></iframe>` });
  document.getElementById('pv-x').onclick = () => d.close();
  (document.getElementById('pv-seg') || document.getElementById('pv-x')).focus(); // as setas ← → funcionam logo (o foco não fica preso no PDF)
  if (n > 1) {
    document.getElementById('pv-ant').onclick = () => irAnexo(-1);
    document.getElementById('pv-seg').onclick = () => irAnexo(1);
  }
}

// um só ouvinte para todas as ligações de anexos (as listas são redesenhadas muitas vezes)
document.addEventListener('click', ev => {
  const a = ev.target.closest && ev.target.closest('a[data-prev]');
  if (!a || ev.button || ev.ctrlKey || ev.metaKey || ev.shiftKey || !previsivel(a.dataset.nome)) return;
  ev.preventDefault();
  const raiz = a.closest('dialog') || a.closest('td') || a.closest('.norma-pdfs') || document.body;
  const todos = [...raiz.querySelectorAll('a[data-prev]')].filter(x => previsivel(x.dataset.nome));
  verAnexo(
    todos.map(x => ({ url: x.getAttribute('href'), nome: x.dataset.nome })),
    todos.indexOf(a)
  );
});
