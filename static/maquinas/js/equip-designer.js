/* build:7 */
'use strict';
/* Máquinas › Relatórios: designer dos modelos — estado, desfazer/refazer, janela do editor, painel de propriedades e operações no modelo.
   (continuação de equip-relatorios.js; as imagens estão em equip-designer-imagens.js e os eventos/gravar em equip-designer-eventos.js, que carregam a seguir) */
// ------------------------------------------------------------------ DESIGNER
let RM = null, // modelo em edição
  RSEL = null, // elemento selecionado (id)
  RSELB = null, // banda selecionada
  RLINHAS = [], // dados de exemplo (pipeline atual)
  RUNDO = [],
  RREDO = [],
  RLAST = '',
  RSUJO = false,
  RGRADE = 5;
const rlSnap = v => Math.round(v / RGRADE) * RGRADE;
const rlEd = () => document.getElementById('rl-ed');
const rlIt = id => RM.it.find(i => i.id === id);

async function rlCarregarLinhas() {
  try {
    RLINHAS = (await jpost(rptU('reldados'), 'POST', { pipe: RM.pipe })).linhas.slice(0, 500);
  } catch (x) {
    RLINHAS = [];
  }
  rlDesenhar();
}
function rlSnapshot() {
  return JSON.stringify(RM);
}
function rlCommit() {
  const s = rlSnapshot();
  if (s === RLAST) return;
  RUNDO.push(RLAST);
  if (RUNDO.length > 40) RUNDO.shift();
  RLAST = s;
  RREDO = [];
  RSUJO = true;
  rlBarraEstado();
}
function rlRestaurar(s) {
  RM = JSON.parse(s);
  RLAST = s;
  if (RSEL && !rlIt(RSEL)) RSEL = null;
  rlTopo();
  rlDesenhar();
}
function rlDesfazer(refazer) {
  const de = refazer ? RREDO : RUNDO,
    para = refazer ? RUNDO : RREDO;
  if (!de.length) return;
  para.push(RLAST);
  rlRestaurar(de.pop());
  RSUJO = true;
  rlBarraEstado();
}
const rlBarraEstado = () => {
  const d = rlEd();
  if (!d) return;
  d.querySelector('#rl-un').disabled = !RUNDO.length;
  d.querySelector('#rl-re').disabled = !RREDO.length;
};

async function rptEditar(id, tipoNovo, modeloId) {
  rlEstilo();
  try {
    RM = id ? rlDoServidor(await api(rptU('relatorios/' + id)).then(r => r.json())) : rlModeloNovo(tipoNovo, modeloId);
  } catch (x) {
    return toast(x.message, 'erro');
  }
  if (!rlPipe(RM.pipe)) RM.pipe = RPT.pipes[0]?.id;
  RSEL = null;
  RSELB = 'det';
  RUNDO = [];
  RREDO = [];
  RLAST = rlSnapshot();
  RSUJO = !id;
  RLINHAS = [];
  document.getElementById('rl-ed')?.remove();
  const d = document.createElement('div');
  d.id = 'rl-ed';
  d.className = 'rl-ov';
  d.innerHTML = modelo('maquinas/editor', { opcoesZoom: [0.5, 0.75, 1, 1.5, 2, 3, 4].map(z => `<option value="${z}">${z * 100}%</option>`).join(''), opcoesGrelha: [1, 2, 5, 10].map(g => `<option value="${g}">${g} px</option>`).join('') });
  document.body.appendChild(d);
  rlLigar(d);
  rlTopo();
  rlDesenhar();
  rlBarraEstado();
  rlCarregarLinhas();
}
const rlOpts = (a, v) => a.map(([k, l]) => `<option value="${e(k)}"${String(k) === String(v) ? ' selected' : ''}>${e(l)}</option>`).join('');
function rlTopo() {
  const d = rlEd(),
    p = rlPipe(RM.pipe),
    fl = (p?.campos || []).map(c => [c.k, c.l]);
  d.querySelector('#rl-nome').value = RM.nome;
  d.querySelector('#rl-tipo').value = RM.tipo;
  const key = `${RM.larg}x${RM.alt}`,
    lista = RL_FORMATOS[RM.tipo];
  d.querySelector('#rl-fmt').innerHTML = rlOpts([...lista, ['custom', 'Personalizado']], lista.some(x => x[0] === key) ? key : 'custom');
  d.querySelector('#rl-w').value = RM.larg;
  d.querySelector('#rl-h').value = RM.alt;
  d.querySelector('#rl-pipe').innerHTML = rlOpts((RPT.pipes || []).map(x => [x.id, x.n]), RM.pipe);
  d.querySelector('#rl-grp').innerHTML = rlOpts([['', '(sem agrupamento)'], ...(p?.campos || []).filter(c => c.t === 't').map(c => [c.k, c.l])], RM.grp);
  d.querySelector('#rl-ord').innerHTML = rlOpts([['', '(sem ordem)'], ...fl], RM.ord);
  d.querySelector('#rl-z').value = RM.z;
  d.querySelector('#rl-gr').value = RGRADE;
  d.querySelector('#rl-lg').style.display = RM.tipo === 'etiqueta' ? 'none' : '';
  d.querySelector('#rl-h-col').style.display = d.querySelector('#rl-col').style.display = RM.tipo === 'etiqueta' ? 'none' : '';
  d.querySelector('#rl-colf').innerHTML = rlOpts((p?.campos || []).filter(c => c.t !== 'i' && !/^cod_/.test(c.k)).map(c => [c.k, c.l]), '');
  d.querySelector('#rl-flds').innerHTML = (p?.campos || []).map(c => `<div class="rl-fld" draggable="true" data-k="${c.k}">${e(c.l)}<small>${{ t: 'abc', n: '123', d: '📅', i: '🖼' }[c.t]}</small></div>`).join('');
}
function rlDesenhar(semProps) {
  const d = rlEd();
  if (!d) return;
  const Z = RM.z,
    uw = rlUW(RM),
    mg = rlPx(rlMargem(RM)) * Z,
    ctx = { m: RM, all: RLINHAS, rows: RLINHAS, row: RLINHAS[0], des: true };
  const pg = d.querySelector('#rl-pgw');
  pg.style.padding = `${mg}px`;
  const f = d.querySelector('#rl-folha');
  f.style.width = uw * Z + 'px';
  if (RM.tipo === 'etiqueta') RM.h.det = rlPx(RM.alt);
  f.innerHTML = rlBandasDe(RM)
    .map(([id, nm]) => {
      const bp = RM.bp[id] || {};
      return `<div class="rl-bandw ${RSELB === id && !RSEL ? 'sel' : ''}"><div class="rl-bl" data-bl="${id}"><span>${nm}</span><span>${RM.h[id]}px</span></div>
<div class="rl-bb" data-bb="${id}" style="height:${RM.h[id] * Z}px;${rlCor(bp.fundo) ? `background-color:${bp.fundo};` : ''}background-image:linear-gradient(#0000 ${RGRADE * Z - 1}px,#0000000d ${RGRADE * Z}px),linear-gradient(90deg,#0000 ${RGRADE * Z - 1}px,#0000000d ${RGRADE * Z}px);background-size:${RGRADE * Z}px ${RGRADE * Z}px">${RM.it
        .filter(i => i.b === id)
        .map(i => {
          const c = rlCampo(RM, i.k);
          return `<div class="rl-it ${i.t === 'field' || ((i.t === 'qr' || i.t === 'barcode' || i.t === 'img') && i.k) ? 'rl-f' : ''} ${RSEL === i.id ? 's' : ''}" data-id="${i.id}" style="${rlCaixa(i, Z)}">${rlInterior(i, ctx)}<i class="rl-rz"></i></div>`;
        })
        .join('')}</div></div>`;
    })
    .join('');
  if (!semProps) rlProps();
}
function rlProps() {
  const el = rlEd().querySelector('#rl-props'),
    it = RSEL ? rlIt(RSEL) : null,
    campos = rlPipe(RM.pipe)?.campos || [];
  const num = (l, k, st = 1) => `<div class="rl-row"><span>${l}</span><input type="number" data-p="${k}" value="${it[k] ?? ''}" step="${st}"></div>`;
  const sel = (l, k, ops) => `<div class="rl-row"><span>${l}</span><select data-p="${k}">${rlOpts(ops, it[k] ?? '')}</select></div>`;
  const cor = (l, k, v) => `<div class="rl-row"><span>${l}</span><span style="display:flex;gap:4px"><input type="color" data-p="${k}" value="${rlCor(it[k]) || v}"><button type="button" data-lc="${k}" title="Sem cor">∅</button></span></div>`;
  if (!it) {
    const b = RSELB && RM.h[RSELB] != null && rlBandasDe(RM).some(x => x[0] === RSELB) ? RSELB : null,
      bp = b ? RM.bp[b] : null;
    el.innerHTML = `${
      b
        ? `<h3>Banda: ${e(RL_BANDAS.find(x => x[0] === b)[1])}</h3>
<div class="rl-row"><span>Altura (px)</span><input type="number" min="8" max="3000" step="2" data-b="h" value="${RM.h[b]}"${RM.tipo === 'etiqueta' ? ' disabled' : ''}></div>
<div class="rl-row"><span>Fundo</span><span style="display:flex;gap:4px"><input type="color" data-b="fundo" value="${rlCor(bp.fundo) || '#ffffff'}"><button type="button" data-bl0="fundo">∅</button></span></div>
<div class="rl-row"><span>Linha abaixo</span><input type="checkbox" data-b="linha" ${bp.linha ? 'checked' : ''} style="width:auto"></div>
${b === 'det' && RM.tipo !== 'etiqueta' ? `<div class="rl-row"><span>Linhas alternadas</span><input type="checkbox" data-b="zebra" ${bp.zebra ? 'checked' : ''} style="width:auto"></div>` : ''}`
        : '<div class="rl-hint">Clique num elemento ou no nome de uma banda para editar as propriedades.</div>'
    }
<h3>Página</h3><div class="rl-hint">${
      RM.tipo === 'etiqueta'
        ? `Cada registo gera uma etiqueta de ${RM.larg} × ${RM.alt} mm.</div>
<div class="rl-row"><span>Impressão</span><select data-e="modo">${rlOpts([['rolo', 'Rolo (1 etiqueta por página)'], ['folha', 'Folha A4 com várias etiquetas']], RM.et.modo)}</select></div>
${RM.et.modo === 'folha' ? `<div class="rl-row"><span>Colunas</span><input type="number" min="1" max="12" data-e="cols" value="${RM.et.cols}"></div><div class="rl-row"><span>Espaço H (mm)</span><input type="number" min="0" max="100" data-e="gx" value="${RM.et.gx}"></div><div class="rl-row"><span>Espaço V (mm)</span><input type="number" min="0" max="100" data-e="gy" value="${RM.et.gy}"></div><div class="rl-row"><span>Margem (mm)</span><input type="number" min="0" max="60" data-e="mg" value="${RM.et.mg}"></div>` : ''}`
        : `Folha ${RM.larg} × ${RM.alt} mm, com margem de 10 mm. Largura útil: ${rlUW(RM)} px.</div>`
    }`;
    return;
  }
  const tipoN = { text: 'Texto', field: 'Campo', img: 'Imagem', line: 'Linha', rect: 'Retângulo', qr: 'Código QR', barcode: 'Código de barras', sys: 'Sistema' }[it.t];
  const ehTxt = ['text', 'field', 'sys'].includes(it.t);
  let h = `<h3>${tipoN}${it.k && rlCampo(RM, it.k) ? ': ' + e(rlCampo(RM, it.k).l) : ''}</h3>`;
  if (it.t === 'text') h += `<div class="rl-row"><span>Texto</span><textarea data-p="text" rows="2" style="width:100%">${e(it.text || '')}</textarea></div>`;
  if (['qr', 'barcode', 'img'].includes(it.t)) {
    const ops = [['', it.t === 'img' ? '(imagem fixa)' : '(texto fixo)'], ...campos.filter(c => (it.t === 'img' ? c.t === 'i' : true)).map(c => [c.k, c.l])];
    h += sel(it.t === 'img' ? 'Origem' : 'Valor do campo', 'k', ops);
    if (it.t !== 'img' && !it.k) h += `<div class="rl-row"><span>Texto fixo</span><input data-p="text" value="${e(it.text || '')}"></div>`;
    h += sel('Texto por baixo', 'leg', [['', 'Nenhum'], ['valor', 'O valor do código'], ['pers', 'Texto personalizado']]);
    if (it.leg === 'pers') h += `<div class="rl-row"><span>Texto</span><input data-p="legt" value="${e(it.legt || '')}" placeholder="ex.: {codigo} · {designacao}"></div><div class="rl-hint" style="margin:2px 0">Use {campo} para inserir dados: ${campos.filter(c => c.t !== 'i').slice(0, 14).map(c => `<code>{${e(c.k)}}</code>`).join(' ')}</div>`;
    if (it.leg) h += num('Fonte do texto', 'legfs') + sel('Alinhar texto', 'legal', [['center', 'Centro'], ['left', 'Esquerda'], ['right', 'Direita']]) + `<div class="rl-row"><span>Negrito</span><input type="checkbox" data-p="legbd" ${it.legbd ? 'checked' : ''} style="width:auto"></div>` + cor('Cor do texto', 'legcor', '#000000');
    if (it.t === 'barcode') h += `<div class="rl-row"><span>Mostrar texto</span><input type="checkbox" data-p="txt" ${it.txt ? 'checked' : ''} style="width:auto"></div>`;
    if (it.t === 'img') {
      if (!it.k) h += `<div class="rl-row"><span>Ficheiro</span><button type="button" data-rimg>Trocar imagem…</button></div>`;
      h += sel('Ajuste', 'fit', [['contain', 'Caber inteira'], ['cover', 'Preencher']]);
    }
    if (it.t !== 'img') h += '<div class="rl-hint" style="margin:4px 0">O QR guarda «SGQ:M:código» (material) ou «SGQ:E:código» (equipamento); o código de barras guarda o código simples. O sistema reconhece ambos ao ler.</div>';
  }
  if (it.t === 'field' && ['gf', 'res'].includes(it.b)) h += sel('Cálculo', 'fn', Object.entries(RL_FN));
  if (it.t === 'field') h += sel('Formato', 'fmt', [['', 'Automático'], ['n0', 'Número 0 casas'], ['n2', 'Número 2 casas'], ['eur', 'Moeda (€)'], ['d', 'Data']]);
  if (it.t === 'sys') h += sel('Mostrar', 's', [['data', 'Data de emissão'], ['cont', 'Nº de registos'], ['nome', 'Nome do relatório'], ['usr', 'Utilizador']]);
  h += num('X', 'x') + num('Y', 'y');
  if (it.t === 'line') {
    h += num('Comprimento', it.vert ? 'h' : 'w') + `<div class="rl-row"><span>Espessura</span><input type="number" min="1" max="30" data-esp value="${it.vert ? it.w : it.h}"></div>` + cor('Cor', 'cor', '#000000');
  } else {
    h += num('Largura', 'w') + num('Altura', 'h');
    if (ehTxt) {
      h += num('Fonte', 'fs') + sel('Alinhar', 'al', [['left', 'Esquerda'], ['center', 'Centro'], ['right', 'Direita']]);
      h += `<div class="rl-row"><span>Estilo</span><span style="display:flex;gap:10px"><label><input type="checkbox" data-p="bd" ${it.bd ? 'checked' : ''} style="width:auto"> B</label><label><input type="checkbox" data-p="it" ${it.it ? 'checked' : ''} style="width:auto"> I</label><label><input type="checkbox" data-p="ql" ${it.ql ? 'checked' : ''} style="width:auto"> Quebrar</label></span></div>`;
      h += cor('Cor do texto', 'cor', '#111111') + cor('Fundo', 'fundo', '#ffffff') + cor('Borda', 'borda', '#000000');
    }
    if (it.t === 'rect') h += num('Espessura', 'esp') + num('Arredondar', 'raio') + cor('Borda', 'borda', '#000000') + cor('Fundo', 'fundo', '#ffffff');
    if (it.t === 'img' || it.t === 'qr' || it.t === 'barcode') h += cor('Fundo', 'fundo', '#ffffff');
  }
  h += `<div class="rl-tools" style="margin-top:8px"><button type="button" data-op="cx" title="Centrar na horizontal">↔ Centrar</button><button type="button" data-op="cy" title="Centrar na vertical">↕ Centrar</button><button type="button" data-op="front">Trazer à frente</button><button type="button" data-op="back">Enviar para trás</button><button type="button" data-op="dup">Duplicar</button><button type="button" data-op="del" class="rl-del">Remover</button></div>`;
  el.innerHTML = h;
}

// ---- operações no modelo
function rlNovoIt(o) {
  const b = RSELB && rlBandasDe(RM).some(x => x[0] === RSELB) ? RSELB : 'det';
  const it = { id: RM.nid++, b, x: 6, y: 4, w: 120, h: 20, fs: 12, ...o };
  it.x = Math.max(0, Math.min(it.x, rlUW(RM) - it.w));
  it.y = Math.max(0, Math.min(it.y, RM.h[b] - it.h));
  RM.it.push(it);
  RSEL = it.id;
  RSELB = it.b;
  return it;
}
function rlAdicionar(a) {
  if (a === 'text') rlNovoIt({ t: 'text', text: 'Texto', w: 160 });
  else if (a === 'img') return rlEscolherImagem(null);
  else if (a === 'lineh') rlNovoIt({ t: 'line', w: 160, h: 2, cor: '#000000' });
  else if (a === 'linev') rlNovoIt({ t: 'line', w: 2, h: 60, vert: true, cor: '#000000' });
  else if (a === 'rect') rlNovoIt({ t: 'rect', w: 120, h: 60, esp: 1, borda: '#000000' });
  else if (a === 'qr') rlNovoIt({ t: 'qr', k: rlCampo(RM, 'cod_qr') ? 'cod_qr' : '', text: 'SGQ', w: 80, h: 80 });
  else if (a === 'barcode') rlNovoIt({ t: 'barcode', k: rlCampo(RM, 'cod_barras') ? 'cod_barras' : '', text: '123456', w: 200, h: 60, txt: true });
  else if (a.startsWith('sys:')) rlNovoIt({ t: 'sys', s: a.slice(4), w: 160, fs: 11 });
  else if (a === 'coluna') return rlColuna(rlEd().querySelector('#rl-colf').value);
  else if (a === 'ajustar') return rlAjustarColunas();
  rlCommit();
  rlDesenhar();
}
/** Coluna de tabela: campo na banda Detalhe + título na banda Cabeçalho, à direita da última coluna. */
function rlColuna(k) {
  const c = rlCampo(RM, k);
  if (!c) return;
  const uw = rlUW(RM),
    cols = RM.it.filter(i => i.b === 'det' && i.t === 'field'),
    x = cols.length ? Math.max(...cols.map(i => i.x + i.w)) + 4 : 0,
    w = c.t === 'n' ? 80 : c.t === 'd' ? 80 : 150;
  const xx = Math.min(x, Math.max(0, uw - w));
  RM.it.push({ id: RM.nid++, b: 'cab', t: 'text', text: c.l, x: xx, y: 3, w, h: 20, fs: 12, bd: true, al: c.t === 'n' ? 'right' : 'left' });
  const it = { id: RM.nid++, b: 'det', t: 'field', k, x: xx, y: 2, w, h: 20, fs: 12, al: c.t === 'n' ? 'right' : 'left', fmt: c.t === 'n' ? 'n2' : '' };
  RM.it.push(it);
  RSEL = it.id;
  RSELB = 'det';
  if (xx + w > uw) toast('A coluna não cabe inteira: use «Ajustar à largura».', 'info');
  rlCommit();
  rlDesenhar();
}
function rlAjustarColunas() {
  const cols = RM.it.filter(i => i.b === 'det' && i.t === 'field').sort((a, b) => a.x - b.x);
  if (!cols.length) return toast('Ainda não há colunas no detalhe.', 'info');
  const uw = rlUW(RM),
    gap = 4,
    soma = cols.reduce((s, i) => s + i.w, 0),
    util = uw - gap * (cols.length - 1);
  let x = 0;
  cols.forEach(c => {
    const w = Math.max(10, Math.floor((c.w / soma) * util)),
      antigoX = c.x;
    RM.it.filter(i => i.b !== 'det' && i.b !== 'tit' && i.t !== 'line' && Math.abs(i.x - antigoX) < 3 && Math.abs(i.w - c.w) < 3).forEach(o => {
      o.x = x;
      o.w = w;
    });
    c.x = x;
    c.w = w;
    x += w + gap;
  });
  rlCommit();
  rlDesenhar();
}

// ------------------------------------------------------------------ GERAR / PRÉ-VISUALIZAR / IMPRIMIR / EXCEL
let RG = null; // {m, linhas, copias, zoom}
function rlPrever() {
  RG = { m: JSON.parse(JSON.stringify(RM)), linhas: RLINHAS, copias: 1, zoom: RM.tipo === 'etiqueta' ? 2 : 1, previa: true };
  rlGeracao();
}
