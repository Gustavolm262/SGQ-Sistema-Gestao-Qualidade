/* build:1 */
'use strict';
/* Máquinas › Relatórios › designer: imagens dos modelos (biblioteca, escolher, trocar, ler do computador). Parte de equip-designer.js. */
let RIMG = { trocar: null, gerir: false, lista: [] };
/** Insere (ou troca) a imagem do item: vinda da biblioteca ou do computador. */
async function rlUsarImagem(src, trocarId) {
  if (trocarId) rlIt(trocarId).src = src;
  else {
    const im = await new Promise((ok, no) => {
      const x = new Image();
      x.onload = () => ok(x);
      x.onerror = () => no(new Error('Imagem inválida.'));
      x.src = src;
    });
    const w = Math.min(160, im.width),
      h = Math.round((w * im.height) / im.width);
    rlNovoIt({ t: 'img', src, w, h, fit: 'contain' });
  }
  rlCommit();
  rlDesenhar();
}
/** Janela «Imagem»: biblioteca partilhada + escolher do computador (com opção de a guardar na biblioteca). */
async function rlEscolherImagem(trocarId) {
  let lib = { gerir: false, lista: [] };
  try {
    lib = await (await api('/api/imagens')).json();
  } catch (_) {}
  RIMG = { trocar: trocarId, gerir: lib.gerir, lista: lib.lista };
  rlImgDlg();
}
function rlImgDlg() {
  const L = RIMG.lista;
  eqDlg(modelo('maquinas/imagem', { guardarBiblioteca: RIMG.gerir ? '<label class="chk"><input type="checkbox" id="rl-imgg" checked> Guardar também na biblioteca</label>' : '', biblioteca: L.length ? `<div class="rl-lib">${L.map(i => `<div class="rl-lib-i"><button type="button" class="rl-lib-b" data-rli="${i.id}" title="Usar esta imagem (${e(i.por)})"><img src="/api/imagens/${i.id}" alt=""><span>${e(i.nome)}</span></button>${RIMG.gerir ? `<button type="button" class="s rl-lib-x" data-rlx="${i.id}" title="Apagar da biblioteca" aria-label="Apagar">✕</button>` : ''}</div>`).join('')}</div>` : '<p class="note">A biblioteca ainda está vazia. Escolha uma imagem do computador e guarde-a na biblioteca para a reutilizar noutras etiquetas e relatórios.</p>' }));
  const d = $('#dlg');
  $('#rl-imgf').onchange = async ev => {
    const f = ev.target.files[0];
    if (!f) return;
    try {
      const src = await rlLerImagem(f);
      if ($('#rl-imgg') && $('#rl-imgg').checked) {
        const nome = (f.name || 'Imagem').replace(/\.[^.]+$/, '').slice(0, 80) || 'Imagem';
        try {
          await jpost('/api/imagens', 'POST', { nome, src });
          toast('Imagem guardada na biblioteca.', 'ok');
        } catch (x) {
          toast('A imagem foi usada, mas não ficou na biblioteca: ' + x.message, 'erro');
        }
      }
      d.close();
      await rlUsarImagem(src, RIMG.trocar);
    } catch (x) {
      $('#em').textContent = x.message;
    }
  };
  d.querySelectorAll('[data-rli]').forEach(b => (b.onclick = async () => {
    try {
      const blob = await (await api('/api/imagens/' + b.dataset.rli)).blob(),
        src = await new Promise((ok, no) => {
          const r = new FileReader();
          r.onload = () => ok(r.result);
          r.onerror = () => no(new Error('Não foi possível ler a imagem.'));
          r.readAsDataURL(blob);
        });
      d.close();
      await rlUsarImagem(src, RIMG.trocar);
    } catch (x) {
      $('#em').textContent = x.message;
    }
  }));
  d.querySelectorAll('[data-rlx]').forEach(b => (b.onclick = async () => {
    if (!(await confirmar('Apagar esta imagem da biblioteca? As etiquetas que já a usam não mudam.', { ok: 'Apagar' }))) return rlImgDlg();
    try {
      await api('/api/imagens/' + b.dataset.rlx, { method: 'DELETE' });
      RIMG.lista = RIMG.lista.filter(i => i.id !== +b.dataset.rlx);
    } catch (x) {
      toast(x.message, 'erro');
    }
    rlImgDlg();
  }));
}
/** Reduz a imagem (máx. 900 px) para não pesar no relatório. */
function rlLerImagem(f) {
  return new Promise((ok, no) => {
    const r = new FileReader();
    r.onerror = () => no(new Error('Não foi possível ler a imagem.'));
    r.onload = () => {
      const im = new Image();
      im.onerror = () => no(new Error('Imagem inválida.'));
      im.onload = () => {
        const k = Math.min(1, 900 / Math.max(im.width, im.height)),
          c = document.createElement('canvas');
        c.width = Math.max(1, Math.round(im.width * k));
        c.height = Math.max(1, Math.round(im.height * k));
        c.getContext('2d').drawImage(im, 0, 0, c.width, c.height);
        const png = /png|gif|webp/.test(f.type),
          out = c.toDataURL(png ? 'image/png' : 'image/jpeg', 0.88);
        out.length > 1900000 ? no(new Error('A imagem é demasiado grande.')) : ok(out);
      };
      im.src = r.result;
    };
    r.readAsDataURL(f);
  });
}
