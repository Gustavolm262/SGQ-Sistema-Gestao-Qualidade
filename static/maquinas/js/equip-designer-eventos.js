/* build:1 */
'use strict';
/* Máquinas › Relatórios › designer: operações dos itens, eventos do editor, teclado, gravar e fechar. Parte de equip-designer.js. */
function rlOp(op) {
  const it = rlIt(RSEL);
  if (!it) return;
  if (op === 'del') {
    RM.it = RM.it.filter(i => i !== it);
    RSEL = null;
  } else if (op === 'dup') {
    const c = { ...JSON.parse(JSON.stringify(it)), id: RM.nid++, x: it.x + 10, y: it.y + 10 };
    RM.it.push(c);
    RSEL = c.id;
  } else if (op === 'front') {
    RM.it = RM.it.filter(i => i !== it).concat(it);
  } else if (op === 'back') {
    RM.it = [it].concat(RM.it.filter(i => i !== it));
  } else if (op === 'cx') it.x = Math.round((rlUW(RM) - it.w) / 2);
  else if (op === 'cy') it.y = Math.max(0, Math.round((RM.h[it.b] - it.h) / 2));
  rlCommit();
  rlDesenhar();
}

// ---- eventos do designer
function rlLigar(d) {
  const folha = d.querySelector('#rl-folha');
  d.addEventListener('dragstart', ev => {
    const f = ev.target.closest?.('.rl-fld');
    if (f) ev.dataTransfer.setData('text/plain', f.dataset.k);
  });
  folha.addEventListener('dragover', ev => {
    const b = ev.target.closest('.rl-bb');
    if (b) {
      ev.preventDefault();
      folha.querySelectorAll('.rl-bb.over').forEach(x => x.classList.remove('over'));
      b.classList.add('over');
    }
  });
  folha.addEventListener('dragleave', () => folha.querySelectorAll('.rl-bb.over').forEach(x => x.classList.remove('over')));
  folha.addEventListener('drop', ev => {
    const b = ev.target.closest('.rl-bb');
    if (!b) return;
    ev.preventDefault();
    const k = ev.dataTransfer.getData('text/plain'),
      c = rlCampo(RM, k);
    if (!c) return;
    const r = b.getBoundingClientRect(),
      id = b.dataset.bb,
      Z = RM.z;
    RSELB = id;
    const base = { x: rlSnap((ev.clientX - r.left) / Z), y: rlSnap((ev.clientY - r.top) / Z - 2) };
    let it;
    if (k === 'cod_qr' || k === 'lig_qr') it = rlNovoIt({ ...base, t: 'qr', k, w: 80, h: 80 });
    else if (k === 'cod_barras') it = rlNovoIt({ ...base, t: 'barcode', k, w: 200, h: 60, txt: true });
    else if (c.t === 'i') it = rlNovoIt({ ...base, t: 'img', k, w: 100, h: 80, fit: 'contain' });
    else {
      it = rlNovoIt({ ...base, t: 'field', k, w: c.t === 'n' ? 90 : 170, h: 20, fs: 12, al: c.t === 'n' ? 'right' : 'left' });
      if (c.t === 'n') it.fmt = 'n2';
      if (['gf', 'res'].includes(id)) it.fn = 'sum';
    }
    rlCommit();
    rlDesenhar();
  });
  folha.addEventListener('pointerdown', ev => {
    const rz = ev.target.closest('.rl-rz'),
      el = ev.target.closest('.rl-it'),
      bl = ev.target.closest('[data-bl]');
    if (bl) {
      RSEL = null;
      RSELB = bl.dataset.bl;
      rlDesenhar();
      return;
    }
    if (!el) {
      const bb = ev.target.closest('.rl-bb');
      if (bb) {
        RSEL = null;
        RSELB = bb.dataset.bb;
        rlDesenhar();
      }
      return;
    }
    const it = rlIt(+el.dataset.id),
      Z = RM.z,
      x0 = ev.clientX,
      y0 = ev.clientY,
      o = { ...it };
    let mexeu = false;
    const mudou = RSEL !== it.id;
    RSEL = it.id;
    RSELB = it.b;
    folha.querySelectorAll('.rl-it.s').forEach(x => x.classList.remove('s'));
    el.classList.add('s');
    rlProps();
    const mv = e2 => {
      mexeu = true;
      const dx = (e2.clientX - x0) / Z,
        dy = (e2.clientY - y0) / Z;
      if (rz) {
        it.w = Math.max(4, rlSnap(o.w + dx));
        it.h = Math.max(4, rlSnap(o.h + dy));
      } else {
        it.x = Math.max(0, Math.min(rlUW(RM) - it.w, rlSnap(o.x + dx)));
        it.y = Math.max(0, Math.min(RM.h[it.b] - it.h, rlSnap(o.y + dy)));
      }
      el.style.cssText = rlCaixa(it, Z);
    };
    const up = () => {
      document.removeEventListener('pointermove', mv);
      document.removeEventListener('pointerup', up);
      if (mexeu) {
        rlCommit();
        rlDesenhar();
      } else if (mudou) rlDesenhar();
    };
    document.addEventListener('pointermove', mv);
    document.addEventListener('pointerup', up);
    ev.preventDefault();
  });
  const props = d.querySelector('#rl-props');
  props.addEventListener('input', ev => {
    const t = ev.target;
    if (t.dataset.b) {
      const b = RSELB;
      if (t.dataset.b === 'h') RM.h[b] = Math.max(8, Math.min(3000, +t.value || 8));
      else RM.bp[b][t.dataset.b] = t.type === 'checkbox' ? t.checked : t.value;
      rlDesenhar(true);
      return;
    }
    if (t.dataset.e) {
      RM.et[t.dataset.e] = t.tagName === 'SELECT' ? t.value : Math.max(0, +t.value || 0);
      if (t.tagName === 'SELECT') rlProps();
      return;
    }
    const it = rlIt(RSEL);
    if (!it) return;
    if (t.hasAttribute('data-esp')) {
      const v = Math.max(1, +t.value || 1);
      it.vert ? (it.w = v) : (it.h = v);
    } else if (t.dataset.p) {
      const p = t.dataset.p;
      it[p] = t.type === 'checkbox' ? t.checked : t.type === 'number' ? +t.value : t.value;
      if (p === 'leg' && t.value && !it.legfs) it.legfs = 12;
    } else return;
    rlDesenhar(true); // o painel só se redesenha ao confirmar (change), para não perder o cursor
  });
  props.addEventListener('change', ev => {
    rlCommit();
    if (ev.target.tagName === 'SELECT' || ev.target.type === 'checkbox') rlDesenhar();
  });
  props.addEventListener('click', ev => {
    const b = ev.target.closest('button');
    if (!b) return;
    if (b.dataset.op) rlOp(b.dataset.op);
    else if (b.dataset.lc) {
      const it = rlIt(RSEL);
      it[b.dataset.lc] = '';
      rlCommit();
      rlDesenhar();
    } else if (b.dataset.bl0) {
      RM.bp[RSELB][b.dataset.bl0] = '';
      rlCommit();
      rlDesenhar();
    } else if (b.hasAttribute('data-rimg')) rlEscolherImagem(RSEL);
  });
  d.addEventListener('click', ev => {
    const a = ev.target.closest('[data-add]');
    if (a) rlAdicionar(a.dataset.add);
  });
  const topo = (id, fn) => d.querySelector(id).addEventListener('change', ev => fn(ev.target.value, ev.target));
  d.querySelector('#rl-nome').addEventListener('input', ev => {
    RM.nome = ev.target.value;
    RSUJO = true;
  });
  topo('#rl-tipo', v => {
    if (v === RM.tipo) return;
    RM.tipo = v;
    const [w, h] = (v === 'etiqueta' ? '100x50' : '210x297').split('x').map(Number);
    RM.larg = w;
    RM.alt = h;
    if (v === 'etiqueta') RM.h.det = rlPx(h);
    else RM.h.det = RM.h.det > 200 ? 24 : RM.h.det;
    RM.z = v === 'etiqueta' ? 2 : 1;
    RSELB = 'det';
    RSEL = null;
    rlCommit();
    rlTopo();
    rlDesenhar();
  });
  topo('#rl-fmt', v => {
    if (v !== 'custom') {
      const [w, h] = v.split('x').map(Number);
      RM.larg = w;
      RM.alt = h;
      rlCommit();
      rlTopo();
      rlDesenhar();
    }
  });
  const dim = () => {
    RM.larg = Math.max(RM.tipo === 'a4' ? 50 : 10, Math.min(1000, +d.querySelector('#rl-w').value || 10));
    RM.alt = Math.max(10, Math.min(1500, +d.querySelector('#rl-h').value || 10));
    rlCommit();
    rlTopo();
    rlDesenhar();
  };
  d.querySelector('#rl-w').addEventListener('change', dim);
  d.querySelector('#rl-h').addEventListener('change', dim);
  topo('#rl-pipe', async v => {
    if (RM.it.length && !(await confirmar('Mudar os dados remove os campos já colocados na folha. Continuar?', { ok: 'Mudar' }))) return rlTopo();
    RM.pipe = v;
    RM.grp = RM.ord = RM.ff = '';
    RM.it = [];
    RSEL = null;
    rlCommit();
    rlTopo();
    rlCarregarLinhas();
  });
  topo('#rl-grp', v => {
    RM.grp = v;
    if (v && !RM.it.some(i => i.b === 'gh')) RM.it.push({ id: RM.nid++, b: 'gh', t: 'field', k: v, x: 0, y: 4, w: Math.min(400, rlUW(RM)), h: 22, fs: 14, bd: true, cor: '#1f5fbf' }); // título do grupo por omissão
    rlCommit();
    rlDesenhar();
  });
  topo('#rl-ord', v => {
    RM.ord = v;
    rlCommit();
  });
  topo('#rl-z', v => {
    RM.z = +v;
    rlDesenhar();
  });
  topo('#rl-gr', v => {
    RGRADE = +v;
    rlDesenhar();
  });
  d.querySelector('#rl-un').onclick = () => rlDesfazer(false);
  d.querySelector('#rl-re').onclick = () => rlDesfazer(true);
  d.querySelector('#rl-pv').onclick = () => rlPrever();
  d.querySelector('#rl-sv').onclick = () => rlGuardar();
  d.querySelector('#rl-fc').onclick = rlFechar;
  d.addEventListener('keydown', ev => rlTecla(ev));
  d.tabIndex = -1;
  d.focus();
}
function rlTecla(ev) {
  if (/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) return;
  const it = RSEL ? rlIt(RSEL) : null;
  if (ev.ctrlKey && /^[zy]$/i.test(ev.key)) {
    ev.preventDefault();
    return rlDesfazer(ev.key.toLowerCase() === 'y' || ev.shiftKey);
  }
  if (!it) return;
  if (ev.key === 'Delete' || ev.key === 'Backspace') return rlOp('del');
  if (ev.ctrlKey && ev.key.toLowerCase() === 'd') {
    ev.preventDefault();
    return rlOp('dup');
  }
  const p = ev.shiftKey ? 10 : RGRADE,
    mv = { ArrowLeft: [-p, 0], ArrowRight: [p, 0], ArrowUp: [0, -p], ArrowDown: [0, p] }[ev.key];
  if (mv) {
    ev.preventDefault();
    it.x = Math.max(0, Math.min(rlUW(RM) - it.w, it.x + mv[0]));
    it.y = Math.max(0, Math.min(RM.h[it.b] - it.h, it.y + mv[1]));
    rlCommit();
    rlDesenhar();
  }
}
async function rlGuardar() {
  if (!RM.nome.trim()) return toast('Dê um nome ao relatório.', 'erro');
  try {
    const r = await jpost(rptU('relatorios' + (RM.id ? '/' + RM.id : '')), RM.id ? 'PUT' : 'POST', rlParaServidor(RM));
    if (r.id) RM.id = r.id;
    RSUJO = false;
    RPT.lista = null;
    await rptCarregar();
    toast('Relatório guardado.', 'ok');
  } catch (x) {
    toast(x.message, 'erro');
  }
}
async function rlFechar() {
  if (RSUJO && !(await confirmar('Há alterações por guardar. Fechar mesmo assim?', { ok: 'Fechar sem guardar' }))) return;
  rlEd()?.remove();
  RM = null;
}
