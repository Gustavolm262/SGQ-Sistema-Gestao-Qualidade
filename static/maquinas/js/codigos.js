/* build:1 */
'use strict';
/* Gerador de códigos QR e de barras (Code 128), sem bibliotecas externas: usado nos relatórios e etiquetas de Máquinas. */

// ------------------------------------------------------------------ QR (modo bytes, versões 1–40, níveis L/M/Q/H)
const QR_ECC = { L: [1, 0], M: [0, 1], Q: [3, 2], H: [2, 3] }; // [bits do formato, índice nas tabelas]
const QR_ECC_BLOCO = [
  [-1, 7, 10, 15, 20, 26, 18, 20, 24, 30, 18, 20, 24, 26, 30, 22, 24, 28, 30, 28, 28, 28, 28, 30, 30, 26, 28, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30],
  [-1, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26, 30, 22, 22, 24, 24, 28, 28, 26, 26, 26, 26, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28],
  [-1, 13, 22, 18, 26, 18, 24, 18, 22, 20, 24, 28, 26, 24, 20, 30, 24, 28, 28, 26, 30, 28, 30, 30, 30, 30, 28, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30],
  [-1, 17, 28, 22, 16, 22, 28, 26, 26, 24, 28, 24, 28, 22, 24, 24, 30, 28, 28, 26, 28, 30, 24, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30]
];
const QR_NBLOCOS = [
  [-1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6, 6, 6, 6, 7, 8, 8, 9, 9, 10, 12, 12, 12, 13, 14, 15, 16, 17, 18, 19, 19, 20, 21, 22, 24, 25],
  [-1, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5, 5, 8, 9, 9, 10, 10, 11, 13, 14, 16, 17, 17, 18, 20, 21, 23, 25, 26, 28, 29, 31, 33, 35, 37, 38, 40, 43, 45, 47, 49],
  [-1, 1, 1, 2, 2, 4, 4, 6, 6, 8, 8, 8, 10, 12, 16, 12, 17, 16, 18, 21, 20, 23, 23, 25, 27, 29, 34, 34, 35, 38, 40, 43, 45, 48, 51, 53, 56, 59, 62, 65, 68],
  [-1, 1, 1, 2, 4, 4, 4, 5, 6, 8, 8, 11, 11, 16, 16, 18, 16, 19, 21, 25, 25, 25, 34, 30, 32, 35, 37, 40, 42, 45, 48, 51, 54, 57, 60, 63, 66, 70, 74, 77, 81]
];
const qrModulosDados = v => {
  let r = (16 * v + 128) * v + 64;
  if (v >= 2) {
    const n = Math.floor(v / 7) + 2;
    r -= (25 * n - 10) * n - 55;
    if (v >= 7) r -= 36;
  }
  return r;
};
const qrGfMul = (x, y) => {
  let z = 0;
  for (let i = 7; i >= 0; i--) {
    z = (z << 1) ^ ((z >>> 7) * 0x11d);
    z ^= ((y >>> i) & 1) * x;
  }
  return z;
};
function qrRsResto(dados, d) {
  const div = new Array(d).fill(0);
  div[d - 1] = 1;
  let raiz = 1;
  for (let i = 0; i < d; i++) {
    for (let j = 0; j < d; j++) {
      div[j] = qrGfMul(div[j], raiz);
      if (j + 1 < d) div[j] ^= div[j + 1];
    }
    raiz = qrGfMul(raiz, 2);
  }
  const r = new Array(d).fill(0);
  for (const b of dados) {
    const f = b ^ r.shift();
    r.push(0);
    for (let i = 0; i < d; i++) r[i] ^= qrGfMul(div[i], f);
  }
  return r;
}
/** Matriz do QR (array de linhas, true = módulo escuro). Texto em UTF-8. */
function qrMatriz(texto, nivel = 'M') {
  const [fmtBits, ei] = QR_ECC[nivel] || QR_ECC.M;
  const bytes = Array.from(new TextEncoder().encode(String(texto)));
  let ver = 1,
    capBits;
  for (; ; ver++) {
    if (ver > 40) throw new Error('Texto demasiado longo para o código QR.');
    capBits = Math.floor(qrModulosDados(ver) / 8) * 8 - QR_ECC_BLOCO[ei][ver] * QR_NBLOCOS[ei][ver] * 8;
    if (4 + (ver <= 9 ? 8 : 16) + bytes.length * 8 <= capBits) break;
  }
  const bits = [];
  const put = (v, n) => {
    for (let i = n - 1; i >= 0; i--) bits.push((v >>> i) & 1);
  };
  put(4, 4);
  put(bytes.length, ver <= 9 ? 8 : 16);
  bytes.forEach(b => put(b, 8));
  put(0, Math.min(4, capBits - bits.length));
  put(0, (8 - (bits.length % 8)) % 8);
  for (let p = 0xec; bits.length < capBits; p ^= 0xec ^ 0x11) put(p, 8);
  const dados = [];
  for (let i = 0; i < bits.length; i += 8) dados.push(parseInt(bits.slice(i, i + 8).join(''), 2));
  // blocos + correção de erros + entrelaçamento
  const nb = QR_NBLOCOS[ei][ver],
    eccLen = QR_ECC_BLOCO[ei][ver],
    bruto = Math.floor(qrModulosDados(ver) / 8),
    curtos = nb - (bruto % nb),
    lenCurto = Math.floor(bruto / nb),
    blocos = [];
  for (let i = 0, k = 0; i < nb; i++) {
    const dat = dados.slice(k, k + lenCurto - eccLen + (i < curtos ? 0 : 1));
    k += dat.length;
    const ecc = qrRsResto(dat, eccLen);
    if (i < curtos) dat.push(0);
    blocos.push(dat.concat(ecc));
  }
  const final = [];
  for (let i = 0; i < blocos[0].length; i++) blocos.forEach((b, j) => (i !== lenCurto - eccLen || j >= curtos) && final.push(b[i]));
  // desenho
  const n = ver * 4 + 17,
    m = Array.from({ length: n }, () => new Array(n).fill(false)),
    f = Array.from({ length: n }, () => new Array(n).fill(false)),
    set = (x, y, v) => {
      m[y][x] = v;
      f[y][x] = true;
    };
  for (let i = 0; i < n; i++) {
    set(6, i, i % 2 === 0);
    set(i, 6, i % 2 === 0);
  }
  for (const [cx, cy] of [[3, 3], [n - 4, 3], [3, n - 4]])
    for (let dy = -4; dy <= 4; dy++)
      for (let dx = -4; dx <= 4; dx++) {
        const d = Math.max(Math.abs(dx), Math.abs(dy)),
          x = cx + dx,
          y = cy + dy;
        if (x >= 0 && x < n && y >= 0 && y < n) set(x, y, d !== 2 && d !== 4);
      }
  const na = ver === 1 ? 0 : Math.floor(ver / 7) + 2,
    pos = [];
  if (na) {
    const passo = ver === 32 ? 26 : Math.ceil((ver * 4 + 4) / (na * 2 - 2)) * 2;
    pos.push(6);
    for (let p = n - 7; pos.length < na; p -= passo) pos.splice(1, 0, p);
  }
  pos.forEach((px, i) =>
    pos.forEach((py, j) => {
      if ((i === 0 && j === 0) || (i === 0 && j === na - 1) || (i === na - 1 && j === 0)) return;
      for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) set(px + dx, py + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
    })
  );
  const formato = mask => {
    const d = (fmtBits << 3) | mask;
    let r = d;
    for (let i = 0; i < 10; i++) r = (r << 1) ^ ((r >>> 9) * 0x537);
    const b = ((d << 10) | r) ^ 0x5412,
      bit = i => ((b >>> i) & 1) !== 0;
    for (let i = 0; i <= 5; i++) set(8, i, bit(i));
    set(8, 7, bit(6));
    set(8, 8, bit(7));
    set(7, 8, bit(8));
    for (let i = 9; i < 15; i++) set(14 - i, 8, bit(i));
    for (let i = 0; i < 8; i++) set(n - 1 - i, 8, bit(i));
    for (let i = 8; i < 15; i++) set(8, n - 15 + i, bit(i));
    set(8, n - 8, true);
  };
  formato(0);
  if (ver >= 7) {
    let r = ver;
    for (let i = 0; i < 12; i++) r = (r << 1) ^ ((r >>> 11) * 0x1f25);
    const b = (ver << 12) | r;
    for (let i = 0; i < 18; i++) {
      const bit = ((b >>> i) & 1) !== 0,
        a = n - 11 + (i % 3),
        c = Math.floor(i / 3);
      set(a, c, bit);
      set(c, a, bit);
    }
  }
  let k = 0;
  for (let dir = n - 1; dir >= 1; dir -= 2) {
    if (dir === 6) dir = 5;
    for (let v = 0; v < n; v++)
      for (let j = 0; j < 2; j++) {
        const x = dir - j,
          y = ((dir + 1) & 2) === 0 ? n - 1 - v : v;
        if (!f[y][x] && k < final.length * 8) {
          m[y][x] = ((final[k >>> 3] >>> (7 - (k & 7))) & 1) !== 0;
          k++;
        }
      }
  }
  const mascara = (mk, x, y) =>
    [(x + y) % 2 === 0, y % 2 === 0, x % 3 === 0, (x + y) % 3 === 0, (Math.floor(x / 3) + Math.floor(y / 2)) % 2 === 0, ((x * y) % 2) + ((x * y) % 3) === 0, (((x * y) % 2) + ((x * y) % 3)) % 2 === 0, (((x + y) % 2) + ((x * y) % 3)) % 2 === 0][mk];
  const aplicar = mk => {
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (!f[y][x] && mascara(mk, x, y)) m[y][x] = !m[y][x];
  };
  const penal = () => {
    let p = 0;
    for (let a = 0; a < n; a++)
      for (const h of [true, false]) {
        let run = 1;
        for (let b = 1; b < n; b++) {
          const igual = (h ? m[a][b] === m[a][b - 1] : m[b][a] === m[b - 1][a]);
          run = igual ? run + 1 : 1;
          if (run === 5) p += 3;
          else if (run > 5) p++;
        }
      }
    for (let y = 0; y < n - 1; y++) for (let x = 0; x < n - 1; x++) if (m[y][x] === m[y][x + 1] && m[y][x] === m[y + 1][x] && m[y][x] === m[y + 1][x + 1]) p += 3;
    const escuros = m.flat().filter(Boolean).length;
    return p + Math.floor(Math.abs(escuros * 20 - n * n * 10) / (n * n)) * 10;
  };
  let melhor = 0,
    pior = Infinity;
  for (let mk = 0; mk < 8; mk++) {
    aplicar(mk);
    formato(mk);
    const p = penal();
    if (p < pior) {
      pior = p;
      melhor = mk;
    }
    aplicar(mk);
  }
  aplicar(melhor);
  formato(melhor);
  return m;
}
const cssPx = v => (typeof v === 'number' ? v + 'px' : v);
/** SVG do QR a preencher a caixa (w × h px), com margem de 2 módulos. */
function qrSvg(texto, w, h, nivel = 'M') {
  let m;
  try {
    m = qrMatriz(texto, nivel);
  } catch (x) {
    return `<span style="font-size:10px;color:#b3261e">${String(x.message)}</span>`;
  }
  const n = m.length,
    q = 2;
  let d = '';
  m.forEach((l, y) =>
    l.forEach((v, x) => {
      if (v) d += `M${x + q} ${y + q}h1v1h-1z`;
    })
  );
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${n + 2 * q} ${n + 2 * q}" width="${w}" height="${h}" style="display:block;width:${cssPx(w)};height:${cssPx(h)}" shape-rendering="crispEdges" preserveAspectRatio="xMidYMid meet"><rect width="100%" height="100%" fill="#fff"/><path d="${d}" fill="#000"/></svg>`;
}

// ------------------------------------------------------------------ CÓDIGO DE BARRAS (Code 128, subconjuntos B e C)
const C128 = '212222 222122 222221 121223 121322 131222 122213 122312 132212 221213 221312 231212 112232 122132 122231 113222 123122 123221 223211 221132 221231 213212 223112 312131 311222 321122 321221 312212 322112 322211 212123 212321 232121 111323 131123 131321 112313 132113 132311 211313 231113 231311 112133 112331 132131 113123 113321 133121 313121 211331 231131 213113 213311 213131 311123 311321 331121 312113 312311 332111 314111 221411 431111 111224 111422 121124 121421 141122 141221 112214 112412 122114 122411 142112 142211 241211 221114 413111 241112 134111 111242 121142 121241 114212 124112 124211 411212 421112 421211 212141 214121 412121 111143 111341 131141 114113 114311 411113 411311 113141 114131 311141 411131 211412 211214 211232 2331112'.split(' ');
/** Larguras alternadas (barra, espaço, …) do Code 128 para o texto. */
function c128Larguras(texto) {
  const s = String(texto).replace(/[^\x20-\x7e]/g, '?');
  const cod = [];
  if (/^\d{4,}$/.test(s) && s.length % 2 === 0) {
    cod.push(105);
    for (let i = 0; i < s.length; i += 2) cod.push(+s.slice(i, i + 2));
  } else {
    cod.push(104);
    for (const ch of s) cod.push(ch.charCodeAt(0) - 32);
  }
  let soma = cod[0];
  for (let i = 1; i < cod.length; i++) soma += cod[i] * i;
  cod.push(soma % 103, 106);
  return cod.map(v => C128[v]).join('').split('').map(Number);
}
/** Barras (e o texto por baixo, se pedido) a preencher a caixa w × h: as barras esticam à largura, o texto não se deforma. */
function barrasSvg(texto, w, h, comTexto = true) {
  const L = c128Larguras(texto),
    q = 10,
    tot = L.reduce((a, b) => a + b, 0) + 2 * q;
  let x = q,
    d = '';
  L.forEach((l, i) => {
    if (i % 2 === 0) d += `M${x} 0h${l}v100h-${l}z`;
    x += l;
  });
  const alt = comTexto ? 78 : 100,
    esc = String(texto).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]),
    pos = 'position:absolute;left:0;width:100%;display:block;';
  return `<div style="position:relative;background:#fff;width:${cssPx(w)};height:${cssPx(h)}"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${tot} 100" preserveAspectRatio="none" style="${pos}top:0;height:${alt}%"><path d="${d}" fill="#000"/></svg>${
    comTexto ? `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${tot} 22" preserveAspectRatio="xMidYMid meet" style="${pos}bottom:0;height:22%"><text x="${tot / 2}" y="17" font-size="18" text-anchor="middle" font-family="Arial,sans-serif" fill="#000">${esc}</text></svg>` : ''
  }</div>`;
}
