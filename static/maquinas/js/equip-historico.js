/* build:1 */
/* =====================================================================
   MÁQUINAS › HISTÓRICO de um material ou de um equipamento
   Linha do tempo única: alterações do cadastro (quem mudou o quê, de quê para quê), movimentos de stock (materiais) e
   intervenções (equipamentos). Aparece no fim da ficha, ao clicar em «Ver histórico».
   ===================================================================== */

const HIST = { dados: {}, filtro: {} };

/** Secção «Histórico» para o fim da ficha (tipo: 'material' | 'equipamento'). */
const eqHistSecao = (tipo, id) =>
  `<h3>Histórico <button class="s" type="button" data-eqh="abrir" data-t="${tipo}" data-x="${id}">Ver histórico completo</button></h3><div id="hist-box" class="note">Alterações${tipo === 'material' ? ', entradas, ajustes e saídas de stock' : ' do cadastro e intervenções'} numa só linha do tempo.</div>`;

const HIST_TIPOS = { alt: 'Alterações', mov: 'Movimentos', int: 'Intervenções' };

function eqHistPintar() {
  const box = $('#hist-box');
  if (!box) return;
  const ch = box.dataset.k,
    ev = HIST.dados[ch] || [],
    f = HIST.filtro[ch] || '',
    tipos = [...new Set(ev.map(x => x.k))],
    lista = f ? ev.filter(x => x.k === f) : ev;
  box.className = '';
  box.innerHTML = ev.length
    ? `<div class="bar">${tipos.length > 1 ? `<button type="button" class="s" data-eqh="f" data-f=""${f ? '' : ' aria-pressed="true"'}>Tudo (${ev.length})</button>${tipos.map(k => `<button type="button" class="s" data-eqh="f" data-f="${k}"${f === k ? ' aria-pressed="true"' : ''}>${HIST_TIPOS[k]} (${ev.filter(x => x.k === k).length})</button>`).join('')}` : ''}</div>
<ol class="hist-tl" style="list-style:none;margin:6px 0 0;padding:0;max-height:340px;overflow:auto">${lista
        .map(
          x => `<li style="border-left:3px solid var(--bd,#b8c7cf);padding:2px 0 8px 10px;margin-left:4px"><div><b>${e(x.t)}</b> <span class="note">· ${dt(x.q)}${x.por ? ' · ' + e(x.por) : ''}</span></div>${
            x.difs.length ? `<table class="eqtf" style="margin:3px 0 0"><tr><th>Campo</th><th>Antes</th><th>Depois</th></tr>${x.difs.map(d => `<tr><td>${e(d[0])}</td><td>${e(d[1]) || '—'}</td><td>${e(d[2]) || '—'}</td></tr>`).join('')}</table>` : ''
          }${x.txt ? `<div class="note">${e(x.txt)}</div>` : ''}</li>`
        )
        .join('')}</ol>${ev.length >= 300 ? '<p class="note">Mostram-se os 300 registos mais recentes.</p>' : ''}`
    : '<p class="note">Ainda sem histórico.</p>';
}

async function eqHistAbrir(tipo, id) {
  const box = $('#hist-box');
  if (!box) return;
  const ch = tipo + ':' + id;
  box.dataset.k = ch;
  box.className = 'note';
  box.textContent = 'A carregar…';
  try {
    HIST.dados[ch] = (await (await api('/api/equip/historico?t=' + tipo + '&id=' + id)).json()).eventos;
    eqHistPintar();
  } catch (x) {
    box.className = 'bad';
    box.textContent = x.message;
  }
}

document.addEventListener('click', ev => {
  const t = ev.target.closest && ev.target.closest('[data-eqh]');
  if (!t) return;
  if (t.dataset.eqh === 'abrir') eqHistAbrir(t.dataset.t, +t.dataset.x);
  else if (t.dataset.eqh === 'f') {
    const ch = $('#hist-box').dataset.k;
    HIST.filtro[ch] = t.dataset.f;
    eqHistPintar();
  }
});
