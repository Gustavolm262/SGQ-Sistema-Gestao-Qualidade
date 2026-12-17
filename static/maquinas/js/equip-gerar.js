/* build:2 */
'use strict';
/* Máquinas › Relatórios: imprimir a seleção, gerar, pré-visualizar, exportar e leitor de códigos (câmara).
   (continuação de equip-designer.js, que ficou só com o desenhador; carrega logo a seguir a ele). */
/** Imprime só o que está selecionado numa lista: escolhe um relatório/etiqueta do módulo cujos dados sejam `pipe` e gera-o apenas com esses registos. */
async function rptImprimirSel(mod, pipe, ids, soTipo) {
  if (!ids.length) return toast('Selecione pelo menos um registo.', 'info');
  rptUsar(mod);
  if (RPT.lista === null) await rptCarregar(mod);
  rptUsar(mod);
  const L = (RPT.lista || []).filter(r => r.pipe === pipe && (!soTipo || r.tipo === soTipo));
  if (!L.length) return soTipo === 'etiqueta' ? false : toast('Ainda não há relatório nem etiqueta para estes dados. Crie um na aba Relatórios.', 'info');
  if (L.length === 1) {
    await rptGerar(L[0].id, ids);
    return true;
  }
  const d = document.createElement('dialog');
  d.className = 'cdlg';
  d.innerHTML = modelo('maquinas/imprimir-selecionados', { nSelecionados: ids.length, botoes: L.map(r => `<button type="button" class="s" data-id="${r.id}">${r.tipo === 'etiqueta' ? '🏷' : '📄'} ${e(r.nome)}</button>`).join('') });
  document.body.appendChild(d);
  d.addEventListener('close', () => d.remove());
  d.querySelectorAll('button').forEach(b => (b.onclick = () => {
    d.close();
    if (b.dataset.id) rptGerar(+b.dataset.id, ids);
  }));
  d.showModal();
  return true;
}
async function rptGerar(id, ids) {
  rlEstilo();
  try {
    const m = rlDoServidor(await api(rptU('relatorios/' + id)).then(r => r.json())),
      todas = (await jpost(rptU('reldados'), 'POST', { pipe: m.pipe })).linhas,
      linhas = Array.isArray(ids) ? todas.filter(l => ids.map(String).includes(String(l.id))) : todas; // só o que foi selecionado, se for o caso
    if (Array.isArray(ids)) {
      m.ff = ''; // imprimir o que foi selecionado: o filtro do modelo não esconde nenhum
      m.fv = '';
    }
    RG = { m, linhas, copias: 1, zoom: m.tipo === 'etiqueta' ? 2 : 1, sel: Array.isArray(ids) };
    rlGeracao();
  } catch (x) {
    toast(x.message, 'erro');
  }
}
function rlGeracao() {
  document.getElementById('rl-gen')?.remove();
  const m = RG.m,
    p = rlPipe(m.pipe),
    d = document.createElement('div');
  d.id = 'rl-gen';
  d.className = 'rl-gen';
  const fl = (p?.campos || []).map(c => [c.k, c.l]);
  d.innerHTML = modelo('maquinas/preview', { titulo: e(m.nome || 'Pré-visualização'), soSelecionados: RG.sel ? ' <span class="tag">só os selecionados</span>' : '', opcoesFiltro: rlOpts([['', '(sem filtro)'], ...fl], m.ff), opcoesOperador: rlOpts([['=', '='], ['~', 'contém'], ['>', '>'], ['<', '<']], m.fo), valorFiltro: e(m.fv), opcoesOrdem: rlOpts([['', '(sem ordem)'], ...fl], m.ord), rolo: m.tipo === 'etiqueta' ? `<label title="Rolo: uma etiqueta por página, no tamanho exato (${m.larg}×${m.alt} mm). Folha A4: várias etiquetas por folha A4.">Impressão <select id="rg-modo">${rlOpts([['rolo', `Rolo (${m.larg}×${m.alt} mm)`], ['folha', 'Folha A4']], m.et.modo)}</select></label>` : '', copias: m.tipo === 'etiqueta' ? '<label>Cópias por registo <input id="rg-cp" type="number" min="1" max="99" value="1" style="width:56px"></label>' : '', opcoesZoom: [0.5, 0.75, 1, 1.5, 2, 3].map(z => `<option value="${z}"${z === RG.zoom ? ' selected' : ''}>${z * 100}%</option>`).join(''), botaoExcel: m.tipo === 'etiqueta' ? '' : '<button id="rg-xls">⬇ Excel</button>' });
  document.body.appendChild(d);
  const pint = () => {
    const pv = d.querySelector('#rg-pv');
    pv.innerHTML = rlGerarHtml(m, RG.linhas, RG.copias);
    pv.style.zoom = RG.zoom;
    pv.style.width = m.tipo === 'etiqueta' ? (m.et.modo === 'folha' ? '210mm' : 'auto') : rlUW(m) + 'px';
    d.querySelector('#rg-n').textContent = `${rlDados(m, RG.linhas).length} registo(s)`;
  };
  pint();
  const liga = (id, fn) => d.querySelector(id)?.addEventListener('change', ev => (fn(ev.target.value), pint()));
  liga('#rg-ff', v => (m.ff = v));
  liga('#rg-fo', v => (m.fo = v));
  liga('#rg-ord', v => (m.ord = v));
  d.querySelector('#rg-fv').addEventListener('input', ev => {
    m.fv = ev.target.value;
    pint();
  });
  d.querySelector('#rg-cp')?.addEventListener('input', ev => {
    RG.copias = Math.max(1, Math.min(99, +ev.target.value || 1));
    pint();
  });
  liga('#rg-z', v => (RG.zoom = +v));
  liga('#rg-modo', v => (m.et.modo = v)); // só vale nesta impressão; o modelo guardado não muda
  d.querySelector('#rg-fc').onclick = () => d.remove();
  d.querySelector('#rg-imp').onclick = () => rlImprimir(m);
  d.querySelector('#rg-xls')?.addEventListener('click', () => rlExcel(m));
}
function rlImprimir(m) {
  let s = document.getElementById('rl-pg');
  if (!s) {
    s = document.createElement('style');
    s.id = 'rl-pg';
    document.head.appendChild(s);
  }
  s.textContent = m.tipo === 'etiqueta' ? (m.et.modo === 'folha' ? '@page{size:A4 portrait;margin:0}' : `@page{size:${m.larg}mm ${m.alt}mm;margin:0}`) : `@page{size:${m.larg}mm ${m.alt}mm;margin:10mm}`;
  if (m.tipo === 'etiqueta' && m.et.modo !== 'folha') s.textContent += `@media print{html,body{width:${m.larg}mm!important;height:auto!important;margin:0!important;padding:0!important}body.rl-print .rl-rolo{width:${m.larg}mm!important}body.rl-print .rl-rolo .rl-lab{width:${m.larg}mm!important;height:calc(${m.alt}mm - 0.7mm)!important;margin:0!important}}`;
  document.body.classList.add('rl-print');
  const fim = () => {
    document.body.classList.remove('rl-print');
    window.removeEventListener('afterprint', fim);
  };
  window.addEventListener('afterprint', fim);
  setTimeout(() => window.print(), 50);
}
function rlExcel(m) {
  const cols = m.it.filter(i => i.b === 'det' && i.t === 'field').sort((a, b) => a.x - b.x);
  if (!cols.length) return toast('Ponha campos na banda Detalhe para exportar.', 'info');
  const rows = rlDados(m, RG.linhas);
  baixarXlsx((m.nome || 'Relatorio').replace(/[\\/:*?"<>|]/g, '_') + '.xlsx', [
    { nome: 'Relatório', larguras: cols.map(c => Math.max(10, Math.round(c.w / 7))), linhas: [cols.map(c => rlCampo(m, c.k)?.l || c.k)].concat(rows.map(r => cols.map(c => r[c.k]))) }
  ]);
}

// ------------------------------------------------------------------ LER CÓDIGO (leitor USB/Bluetooth que escreve + Enter, ou câmara)
let RCAM = null;
function rptLer() {
  rlEstilo();
  eqDlg(modelo('maquinas/ler-codigo', { botaoCamera: 'BarcodeDetector' in window && navigator.mediaDevices ? '<button class="s" data-eq="rlcam">📷 Câmara</button>' : '' }));
  const d = $('#dlg');
  d.addEventListener('close', rptPararCam, { once: true });
  setTimeout(() => $('#rl-sc')?.focus(), 50);
}
function rptPararCam() {
  if (RCAM) {
    RCAM.parar = true;
    RCAM.stream.getTracks().forEach(t => t.stop());
    RCAM = null;
  }
  const c = $('#rl-cam');
  if (c) c.innerHTML = '';
}
async function rptCamara() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } }),
      v = document.createElement('video');
    v.srcObject = stream;
    v.setAttribute('playsinline', '');
    v.style.cssText = 'width:100%;max-height:260px;border-radius:8px;background:#000';
    $('#rl-cam').innerHTML = '';
    $('#rl-cam').appendChild(v);
    await v.play();
    RCAM = { stream, parar: false };
    const det = new BarcodeDetector({ formats: ['qr_code', 'code_128', 'code_39', 'ean_13', 'ean_8', 'upc_a'] }),
      cam = RCAM;
    const volta = async () => {
      if (cam.parar) return;
      try {
        const r = await det.detect(v);
        if (r.length) {
          rptPararCam();
          $('#rl-sc').value = r[0].rawValue;
          return rptProcurar(r[0].rawValue);
        }
      } catch (x) {}
      setTimeout(volta, 300);
    };
    volta();
  } catch (x) {
    $('#rl-cam').innerHTML = `<p class="bad">Não foi possível usar a câmara: ${e(x.message)}</p>`;
  }
}
async function rptProcurar(cod) {
  cod = (cod || '').trim();
  const out = $('#rl-scr');
  if (!cod || !out) return;
  try {
    const r = await api(rptU('codigo?c=' + encodeURIComponent(cod))).then(x => x.json());
    if (!r.achados.length) {
      out.innerHTML = `<p class="bad">Nenhum material ou equipamento com o código «${e(cod)}».</p>`;
      $('#rl-sc').select();
      return;
    }
    if (r.achados.length === 1) return rptAbrir(r.achados[0]);
    out.innerHTML = `<p class="note">Este código existe em mais de um sítio:</p>${r.achados.map((a, i) => `<div class="eqr"><button class="p" data-eq="rlabrir" data-x="${i}">${{ material: 'Material', equipamento: 'Equipamento', documento: 'Documento' }[a.tipo]}: ${e(a.nome)}</button></div>`).join('')}`;
    out._achados = r.achados;
  } catch (x) {
    out.innerHTML = `<p class="bad">${e(x.message)}</p>`;
  }
}
function rptAbrir(a) {
  rptPararCam();
  $('#dlg').close();
  if (a.tipo === 'documento') {
    const i = typeof S !== 'undefined' && S.docs ? S.docs.findIndex(d => d.id === a.id) : -1;
    if (i < 0) return toast('Documento não encontrado na lista carregada.', 'erro');
    secao = 'doc';
    tab = 'docs';
    render();
    editDoc(i);
  } else if (a.tipo === 'material') {
    secao = 'maq';
    tab = 'equ';
    EQS.sub = 'mat';
    render();
    eqMatForm(a.id);
  } else {
    secao = 'maq';
    tab = 'equ';
    EQS.sub = 'eq';
    render();
    eqAbrir(a.id);
  }
}

// ------------------------------------------------------------------ eventos da aba
document.addEventListener('click', async ev => {
  const t = ev.target.closest('[data-eq]');
  if (!t || t.matches('input,select,textarea')) return;
  const a = t.dataset.eq,
    id = +t.dataset.x || 0;
  if (!/^(rl|scan$)/.test(a)) return;
  try {
    if (a === 'scan') rptLer();
    else if (a === 'rlnovo') (t.dataset.t === 'etiqueta' ? rlEscolherModelo() : rptEditar(0, t.dataset.t));
    else if (a === 'rlmodelo') {
      $('#dlg').close();
      rptEditar(0, 'etiqueta', t.dataset.m);
    }
    else if (a === 'rled') rptEditar(id);
    else if (a === 'rlger') rptGerar(id);
    else if (a === 'rldup') {
      const r = rlDoServidor(await api(rptU('relatorios/' + id)).then(x => x.json()));
      r.nome = (r.nome + ' (cópia)').slice(0, 80);
      await jpost(rptU('relatorios'), 'POST', rlParaServidor(r));
      RPT.lista = null;
      await rptCarregar();
      toast('Relatório duplicado.', 'ok');
    } else if (a === 'rlapagar') {
      const r = RPT.lista.find(x => x.id === id);
      if (!(await confirmar(`Apagar o relatório «${r?.nome}»?`, { ok: 'Apagar' }))) return;
      await jpost(rptU('relatorios/' + id), 'DELETE');
      RPT.lista = null;
      await rptCarregar();
      toast('Relatório apagado.', 'ok');
    } else if (a === 'rlfechar') $('#dlg').close();
    else if (a === 'rlproc') rptProcurar($('#rl-sc')?.value);
    else if (a === 'rlcam') rptCamara();
    else if (a === 'rlabrir') rptAbrir($('#rl-scr')._achados[id]);
  } catch (x) {
    toast(x.message, 'erro');
  }
});
document.addEventListener('keydown', ev => {
  if (ev.key === 'Enter' && ev.target.id === 'rl-sc') {
    ev.preventDefault();
    rptProcurar(ev.target.value);
  }
});
