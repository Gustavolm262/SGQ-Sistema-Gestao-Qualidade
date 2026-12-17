/* build:3 */
/* =====================================================================
   DOSSIERS › o índice trilingue (capítulos e itens) e os documentos de cada item.
   O mesmo índice serve a ficha de um dossier (ctx «f», com documentos, grava logo no servidor) e o modelo da Administração (ctx «m», só grava ao clicar em «Guardar o modelo»).
   Numeração: capítulo n · item n.a · subitem n.a.b (só contam os ativos). Os códigos dos capítulos e itens (c1, i1…) nunca se reutilizam: os documentos ligam-se ao código do item.
   ===================================================================== */

function dosCtx(c) {
  if (c === 'm') return { est: dosS.modelo, ed: dosAdEd(), fich: null, mudar: (fn, estr) => (fn(dosS.modelo), estr && render()) };
  return { est: dosS.o.estrutura, ed: dosEd(), fich: dosS.o.ficheiros, mudar: (fn, estr) => dosMudar(o => fn(o.estrutura), estr) };
}
function dosNumeros(est) {
  const m = {};
  let c = 0;
  for (const ch of est) {
    if (!ch.on) continue;
    c++;
    m[ch.id] = String(c);
    let a = 0,
      b = 0;
    for (const it of ch.items) {
      if (!it.on) continue;
      if (it.lvl === 1) {
        a++;
        b = 0;
        m[it.id] = c + '.' + a;
      } else {
        b++;
        m[it.id] = c + '.' + Math.max(a, 1) + '.' + b;
      }
    }
  }
  return m;
}
/** Próximo código livre: o maior número já usado em qualquer capítulo ou item (c12, i7…) + 1. */
const dosProximo = est => 1 + Math.max(0, ...est.flatMap(c => [c, ...c.items]).map(x => +String(x.id).replace(/\D/g, '') || 0));
const dosTam = n => (n > 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB');

function dosFicheirosHtml(ctx, ct, it) {
  const L = ct.fich[it.id] || [];
  const itens = L
    .map(
      (f, k) =>
        `<div class="dos-fich"><span><a href="/api/dos/ficheiros/${f.id}" target="_blank" rel="noopener">📄 ${e(f.nome)}</a> <span class="note">${dosTam(f.tamanho)}</span></span><span>${
          ct.ed ? `<button class="dos-mini" data-dos="fUp" data-id="${f.id}" title="Subir"${k ? '' : ' disabled'}>↑</button><button class="dos-mini" data-dos="fDown" data-id="${f.id}" title="Descer"${k < L.length - 1 ? '' : ' disabled'}>↓</button>${dosApagar() ? `<button class="dos-mini" data-dos="fDel" data-id="${f.id}" title="Remover (vai para a Reciclagem)">✕</button>` : ''}` : ''
        }</span></div>`
    )
    .join('');
  return `<div class="dos-docs" data-dos-zona="${e(it.id)}">${itens}${ct.ed ? `<label><input type="file" multiple accept="application/pdf,image/jpeg,image/png" data-dosc="up" data-i="${e(it.id)}" hidden><span class="note dos-clique">${L.length ? 'Arraste mais ficheiros ou clique para adicionar' : 'Arraste os documentos (PDF/JPG/PNG) ou clique para carregar'}</span></label>` : L.length ? '' : '<span class="note">Sem documentos.</span>'}</div>`;
}
function dosCapitulosHtml(c) {
  const ct = dosCtx(c),
    N = dosNumeros(ct.est),
    dis = ct.ed ? '' : ' disabled',
    at = (x, i) => `data-ctx="${c}" data-c="${e(x.id)}"${i ? ` data-i="${e(i.id)}"` : ''}`,
    txt = (x, k, ph, it) => `<input type="text" data-dosc="txt" data-ctx="${c}" data-c="${e(x.id)}"${it ? ` data-i="${e(it.id)}"` : ''} data-k="${k}" value="${e((it || x)[k])}" placeholder="${ph}"${dis}>`;
  return ct.est
    .map((ch, ci) => {
      const itens = ch.items
        .map(
          (it, ii) => `<div class="dos-it${it.lvl === 2 ? ' l2' : ''}${it.on ? '' : ' off'}">
        <div class="dos-lin"><input type="checkbox" data-dosc="on" ${at(ch, it)}${it.on ? ' checked' : ''}${dis} title="Ligar ou desligar o item"><span class="dos-n">${N[it.id] || '–'}</span>${txt(ch, 'pt', 'Item', it)}
          ${ct.ed ? `<button class="dos-mini" data-dos="lvl" ${at(ch, it)} title="${it.lvl === 1 ? 'Passar a subitem' : 'Passar a item'}">${it.lvl === 1 ? '→' : '←'}</button><button class="dos-mini" data-dos="itUp" ${at(ch, it)}${ii ? '' : ' disabled'}>↑</button><button class="dos-mini" data-dos="itDown" ${at(ch, it)}${ii < ch.items.length - 1 ? '' : ' disabled'}>↓</button><button class="dos-mini" data-dos="itDel" ${at(ch, it)} title="Apagar o item">✕</button>` : ''}</div>
        <div class="dos-sub">${txt(ch, 'en', 'English', it)}${txt(ch, 'fr', 'Français', it)}</div>
        ${ct.fich && it.on ? dosFicheirosHtml(c, ct, it) : ''}</div>`
        )
        .join('');
      return `<div class="dos-cap${ch.on ? '' : ' off'}"><div class="dos-lin"><input type="checkbox" data-dosc="on" ${at(ch)}${ch.on ? ' checked' : ''}${dis} title="Ligar ou desligar o capítulo"><span class="dos-n">${N[ch.id] || '–'}</span>${txt(ch, 'pt', 'Capítulo')}
        ${ct.ed ? `<button class="dos-mini" data-dos="capUp" ${at(ch)}${ci ? '' : ' disabled'}>↑</button><button class="dos-mini" data-dos="capDown" ${at(ch)}${ci < ct.est.length - 1 ? '' : ' disabled'}>↓</button><button class="dos-mini" data-dos="capDel" ${at(ch)} title="Apagar o capítulo">✕</button>` : ''}</div>
        <div class="dos-sub">${txt(ch, 'en', 'English')}${txt(ch, 'fr', 'Français')}</div>${itens}
        ${ct.ed ? `<div class="dos-lin" style="margin-top:8px"><button class="s" data-dos="itNovo" ${at(ch)}>+ Item</button></div>` : ''}</div>`;
    })
    .join('');
}
function dosIndiceHtml(c) {
  const ct = dosCtx(c);
  return modelo('dossiers/indice', {
    titulo: 'Índice e documentos',
    nota: ct.ed ? 'Ligue ou desligue capítulos e itens, mude os nomes (português, inglês, francês), a ordem e o nível, e carregue os documentos de cada item (PDF, JPG e PNG; Word e Excel têm de ser exportados para PDF). Os documentos entram no PDF pela ordem em que estão aqui.' : 'Só consulta.',
    topo: '',
    capitulos: dosCapitulosHtml(c),
    rodape: ct.ed ? `<button class="s" data-dos="capNovo" data-ctx="${c}">+ Capítulo</button>` : ''
  });
}
const dosAch = (ct, d) => {
  const ch = ct.est.find(x => x.id === d.c);
  return [ch, ch && d.i ? ch.items.find(x => x.id === d.i) : null];
};
dosC.txt = t => {
  const ct = dosCtx(t.dataset.ctx),
    [ch, it] = dosAch(ct, t.dataset);
  const alvo = it || ch;
  if (t.dataset.k === 'pt' && !t.value.trim()) {
    toast('O nome em português é obrigatório.', 'erro');
    t.value = alvo.pt;
    return;
  }
  return ct.mudar(() => (alvo[t.dataset.k] = t.value.trim()), false);
};
dosC.on = t => {
  const ct = dosCtx(t.dataset.ctx),
    [ch, it] = dosAch(ct, t.dataset);
  return ct.mudar(() => ((it || ch).on = t.checked), true);
};
const dosMover = (lista, id, d) => {
  const i = lista.findIndex(x => x.id === id),
    j = i + d;
  if (i < 0 || j < 0 || j >= lista.length) return;
  [lista[i], lista[j]] = [lista[j], lista[i]];
};
dosA.capUp = d => dosCtx(d.ctx).mudar(est => dosMover(est, d.c, -1), true);
dosA.capDown = d => dosCtx(d.ctx).mudar(est => dosMover(est, d.c, 1), true);
dosA.itUp = d => dosCtx(d.ctx).mudar(est => dosMover(est.find(x => x.id === d.c).items, d.i, -1), true);
dosA.itDown = d => dosCtx(d.ctx).mudar(est => dosMover(est.find(x => x.id === d.c).items, d.i, 1), true);
dosA.lvl = d =>
  dosCtx(d.ctx).mudar(est => {
    const it = est.find(x => x.id === d.c).items.find(x => x.id === d.i);
    it.lvl = it.lvl === 1 ? 2 : 1;
  }, true);
/** Depois de acrescentar um capítulo ou um item (vão para o fim, muitas vezes fora do ecrã): desce até ele, põe o cursor no nome e avisa. */
async function dosFoco(ctx, id, aviso) {
  await dosS.fila;
  await new Promise(r => setTimeout(r, 60));
  const campo = document.querySelector(`input[data-dosc="txt"][data-k="pt"][data-ctx="${ctx}"][${/^c/.test(id) ? 'data-c' : 'data-i'}="${id}"]`);
  if (!campo) return;
  const caixa = campo.closest('.dos-cap') || campo.closest('.dos-it') || campo;
  caixa.scrollIntoView({ block: 'center', behavior: 'smooth' });
  campo.focus();
  campo.select();
  caixa.classList.add('dos-novo');
  setTimeout(() => caixa.classList.remove('dos-novo'), 2500);
  toast(aviso);
}
dosA.capNovo = d => {
  const ct = dosCtx(d.ctx);
  let id = '';
  const r = ct.mudar(est => est.push({ id: (id = 'c' + dosProximo(est)), pt: 'Novo capítulo', en: '', fr: '', on: true, items: [] }), true);
  dosFoco(d.ctx, id, 'Capítulo acrescentado no fim da lista. Escreva o nome nos três idiomas' + (d.ctx === 'm' ? ' e clique em «Guardar o modelo».' : '.'));
  return r;
};
dosA.itNovo = d => {
  const ct = dosCtx(d.ctx);
  let id = '';
  const r = ct.mudar(est => est.find(x => x.id === d.c).items.push({ id: (id = 'i' + dosProximo(est)), pt: 'Novo item', en: '', fr: '', lvl: 1, on: true }), true);
  dosFoco(d.ctx, id, 'Item acrescentado no fim do capítulo.' + (d.ctx === 'm' ? ' Não se esqueça de «Guardar o modelo».' : ''));
  return r;
};
dosA.capDel = async d => {
  const ct = dosCtx(d.ctx),
    ch = ct.est.find(x => x.id === d.c),
    n = ct.fich ? ch.items.reduce((a, i) => a + (ct.fich[i.id] || []).length, 0) : 0;
  if (!(await confirmar(`Apagar o capítulo «${ch.pt}» e os seus ${ch.items.length} itens?${n ? ` Os ${n} documentos carregados vão para a Reciclagem.` : ''}`, { perigo: true, ok: 'Apagar' }))) return;
  return ct.mudar(est => est.splice(est.indexOf(ch), 1), true)?.then?.(() => dosRecarregarFicha(d.ctx));
};
dosA.itDel = async d => {
  const ct = dosCtx(d.ctx),
    ch = ct.est.find(x => x.id === d.c),
    it = ch.items.find(x => x.id === d.i),
    n = ct.fich ? (ct.fich[it.id] || []).length : 0;
  if (!(await confirmar(`Apagar o item «${it.pt}»?${n ? ` Os ${n} documentos carregados vão para a Reciclagem.` : ''}`, { perigo: true, ok: 'Apagar' }))) return;
  return ct.mudar(est => ch.items.splice(ch.items.indexOf(it), 1), true)?.then?.(() => dosRecarregarFicha(d.ctx));
};
async function dosRecarregarFicha(c) {
  if (c !== 'f') return;
  await dosS.fila;
  const f = (await mnGet('/api/dos/dossiers/' + dosS.o.id)).ficheiros;
  dosS.o.ficheiros = f;
  render();
}

// ---------------------------------------------------------------- documentos
async function dosCarregarFicheiros(item, ficheiros) {
  const o = dosS.o;
  await dosS.fila; // o item tem de estar gravado no servidor
  const ok = [...ficheiros].filter(f => /pdf|jpe?g|png/i.test(f.type) || /\.(pdf|jpe?g|png)$/i.test(f.name));
  if (!ok.length) return toast('Só se aceitam PDF, JPG e PNG. Word e Excel têm de ser exportados para PDF.', 'erro');
  for (const f of ok) {
    $('#dos-msg') && ($('#dos-msg').textContent = 'A carregar ' + f.name + '…');
    await api(`/api/dos/ficheiros?dossier=${o.id}&item=${encodeURIComponent(item)}&nome=${encodeURIComponent(f.name)}&tipo=${encodeURIComponent(f.type || '')}`, { method: 'POST', body: f });
  }
  const r = await mnGet('/api/dos/dossiers/' + o.id);
  o.ficheiros = r.ficheiros;
  o.versao = r.versao;
  render();
  toast(ok.length === 1 ? 'Documento carregado.' : ok.length + ' documentos carregados.');
}
dosC.up = async t => {
  await dosCarregarFicheiros(t.dataset.i, t.files);
};
dosA.fDel = async d => {
  await mnEnviar('DELETE', '/api/dos/ficheiros/' + d.id);
  toast('Enviado para a Reciclagem.');
  const r = await mnGet('/api/dos/dossiers/' + dosS.o.id);
  dosS.o.ficheiros = r.ficheiros;
  dosS.o.versao = r.versao;
  render();
};
const dosMoverF = async (d, dir) => {
  await mnEnviar('POST', `/api/dos/ficheiros/${d.id}/mover`, { dir });
  const r = await mnGet('/api/dos/dossiers/' + dosS.o.id);
  dosS.o.ficheiros = r.ficheiros;
  dosS.o.versao = r.versao;
  render();
};
dosA.fUp = d => dosMoverF(d, -1);
dosA.fDown = d => dosMoverF(d, 1);
// arrastar e largar ficheiros para a zona de cada item
document.addEventListener('dragover', ev => {
  const z = ev.target.closest && ev.target.closest('[data-dos-zona]');
  if (z) {
    ev.preventDefault();
    z.classList.add('hov');
  }
});
document.addEventListener('dragleave', ev => {
  const z = ev.target.closest && ev.target.closest('[data-dos-zona]');
  if (z && !z.contains(ev.relatedTarget)) z.classList.remove('hov');
});
document.addEventListener('drop', ev => {
  const z = ev.target.closest && ev.target.closest('[data-dos-zona]');
  if (!z) return;
  ev.preventDefault();
  z.classList.remove('hov');
  if (dosEd() && ev.dataTransfer.files.length) dosCarregarFicheiros(z.dataset.dosZona, ev.dataTransfer.files).catch(x => toast(x.message || String(x), 'erro'));
});
