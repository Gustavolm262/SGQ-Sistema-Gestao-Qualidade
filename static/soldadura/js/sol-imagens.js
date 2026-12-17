/* build:2 */
'use strict';
/* =====================================================================
   SOLDADURA › ADMINISTRAÇÃO › IMAGENS DOS CERTIFICADOS
   Liga em bloco as imagens da qualificação (o desenho da posição e do tipo de soldadura) aos certificados, a partir de um ficheiro .zip com as
   imagens e de um .csv que diz qual imagem vai para qual certificado (colunas: imagem; certificado; soldador… separadas por «;»).
   Tudo se faz no navegador: lê o zip, cruza com os certificados já carregados, mostra o resultado ANTES de gravar e só depois anexa cada imagem
   pelo mesmo caminho dos anexos de sempre (/api/sol/ficheiros). Por isso aparecem na ficha («PDF, imagens e ficheiros») e na coluna «Imagem».
   Nada se apaga e nada se repete: uma imagem que o certificado já tem (mesmo nome) é saltada.
   ===================================================================== */

const SOL_IM_VAZIO = /^(none|null|nan|n\/a|-|—|–)?$/i;
const solImNorm = t =>
  String(t ?? '')
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/\s+/g, ' ')
    .trim()
    .toUpperCase();
const solImTipo = nome => ({ png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', gif: 'image/gif', webp: 'image/webp', bmp: 'image/bmp' })[(nome.split('.').pop() || '').toLowerCase()] || 'application/octet-stream';

/** Lê o índice de um .zip (diretório central) sem o descomprimir. Devolve { buf, itens: Map(nome em minúsculas → entrada) }. */
async function solZipLer(file) {
  const buf = await file.arrayBuffer(),
    v = new DataView(buf);
  let i = buf.byteLength - 22;
  for (; i >= Math.max(0, buf.byteLength - 65557); i--) if (v.getUint32(i, true) === 0x06054b50) break;
  if (i < 0 || v.getUint32(i, true) !== 0x06054b50) throw new Error('«' + file.name + '» não parece ser um ficheiro .zip válido.');
  const n = v.getUint16(i + 10, true),
    itens = new Map(),
    dec = new TextDecoder('utf-8');
  let p = v.getUint32(i + 16, true);
  for (let k = 0; k < n; k++) {
    if (v.getUint32(p, true) !== 0x02014b50) break;
    const met = v.getUint16(p + 10, true),
      cs = v.getUint32(p + 20, true),
      us = v.getUint32(p + 24, true),
      nl = v.getUint16(p + 28, true),
      el = v.getUint16(p + 30, true),
      cl = v.getUint16(p + 32, true),
      off = v.getUint32(p + 42, true),
      nome = dec.decode(new Uint8Array(buf, p + 46, nl));
    p += 46 + nl + el + cl;
    if (nome.endsWith('/')) continue;
    const base = nome.split('/').pop();
    if (base && !base.startsWith('.') && !itens.has(base.toLowerCase())) itens.set(base.toLowerCase(), { nome: base, met, cs, us, off });
  }
  return { buf, itens };
}
/** Conteúdo de um ficheiro do zip (armazenado ou comprimido com deflate). */
async function solZipBytes(z, it) {
  const v = new DataView(z.buf),
    ini = it.off + 30 + v.getUint16(it.off + 26, true) + v.getUint16(it.off + 28, true),
    dados = new Uint8Array(z.buf, ini, it.cs);
  if (it.met === 0) return dados;
  if (it.met !== 8) throw new Error('«' + it.nome + '»: este tipo de compressão do zip não é suportado.');
  if (typeof DecompressionStream === 'undefined') throw new Error('Este navegador não consegue abrir o zip. Use uma versão recente do Chrome, Edge, Firefox ou Safari.');
  return new Uint8Array(await new Response(new Blob([dados]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());
}
/** Lê o .csv (separador «;» ou «,», aspas, UTF-8 com ou sem BOM; se vier em Windows-1252 também o entende). Devolve linhas com os nomes das colunas em minúsculas e sem acentos. */
async function solCsvLer(file) {
  const bytes = new Uint8Array(await file.arrayBuffer());
  let txt = new TextDecoder('utf-8').decode(bytes);
  if (txt.includes('�')) txt = new TextDecoder('windows-1252').decode(bytes);
  txt = txt.replace(/^﻿/, '');
  const sep = (txt.split('\n')[0].match(/;/g) || []).length >= (txt.split('\n')[0].match(/,/g) || []).length ? ';' : ',',
    L = [];
  let linha = [],
    cel = '',
    asp = false;
  for (let i = 0; i < txt.length; i++) {
    const c = txt[i];
    if (asp) {
      if (c === '"' && txt[i + 1] === '"') {
        cel += '"';
        i++;
      } else if (c === '"') asp = false;
      else cel += c;
    } else if (c === '"') asp = true;
    else if (c === sep) {
      linha.push(cel);
      cel = '';
    } else if (c === '\n' || c === '\r') {
      if (c === '\r' && txt[i + 1] === '\n') i++;
      linha.push(cel);
      cel = '';
      if (linha.some(x => x.trim() !== '')) L.push(linha);
      linha = [];
    } else cel += c;
  }
  if (cel !== '' || linha.length) {
    linha.push(cel);
    if (linha.some(x => x.trim() !== '')) L.push(linha);
  }
  if (L.length < 2) throw new Error('O ficheiro CSV está vazio ou só tem o cabeçalho.');
  const cab = L[0].map(h => solImNorm(h).toLowerCase());
  const col = k => cab.indexOf(k);
  if (col('imagem') < 0 || col('certificado') < 0) throw new Error('O CSV precisa das colunas «imagem» e «certificado» (na primeira linha).');
  return L.slice(1).map(r => ({
    imagem: (r[col('imagem')] || '').trim(),
    certificado: (r[col('certificado')] || '').trim(),
    soldador: col('soldador') >= 0 ? (r[col('soldador')] || '').trim() : '',
    eps: col('eps') >= 0 ? (r[col('eps')] || '').trim() : ''
  }));
}

solS.im = { zip: null, zipNome: '', csvNome: '', linhas: [], plano: null, ocupado: false };

/** Cruza o CSV com o zip e com os certificados do programa; não grava nada. */
function solImPlano(linhas, z) {
  const certs = new Map((solS.d.certs || []).map(c => [solImNorm(c.codigo), c])),
    visto = new Set();
  const out = linhas.map((r, i) => {
    const o = { n: i + 2, r, estado: '', aviso: '' };
    if (SOL_IM_VAZIO.test(r.certificado)) return Object.assign(o, { estado: 'semcert' });
    const c = certs.get(solImNorm(r.certificado));
    if (!c) return Object.assign(o, { estado: 'nocert' });
    o.c = c;
    if (r.soldador && solImNorm(r.soldador) !== solImNorm(c.nome)) o.aviso = 'o certificado é de ' + c.nome + ', não de ' + r.soldador;
    const it = z.itens.get(r.imagem.toLowerCase());
    if (!it) return Object.assign(o, { estado: 'noimg' });
    o.it = it;
    const k = c.grupo + '|' + it.nome.toLowerCase();
    if (visto.has(k) || (c.imgs || []).some(f => f.nome.toLowerCase() === it.nome.toLowerCase())) return Object.assign(o, { estado: 'ja' });
    visto.add(k);
    return Object.assign(o, { estado: 'ligar' });
  });
  const cont = e => out.filter(x => x.estado === e).length;
  return { linhas: out, ligar: cont('ligar'), ja: cont('ja'), semcert: cont('semcert'), nocert: cont('nocert'), noimg: cont('noimg'), avisos: out.filter(x => x.aviso).length, usadas: new Set(out.filter(x => x.it).map(x => x.it.nome.toLowerCase())).size, naoUsadas: [...z.itens.values()].filter(it => !out.some(x => x.it === it)).map(it => it.nome) };
}
const SOL_IM_TXT = {
  ligar: ['sol-s2', 'a ligar'],
  ja: ['', 'já ligada (não repete)'],
  semcert: ['sol-s1', 'sem número de certificado no CSV'],
  nocert: ['sol-s0', 'certificado não existe no programa'],
  noimg: ['sol-s0', 'a imagem não está no zip']
};
function solImResumo() {
  const P = solS.im.plano;
  if (!P) return '<p class="note">Escolha o zip e o CSV: o resultado aparece aqui antes de gravar.</p>';
  const dif = P.linhas.filter(x => x.estado !== 'ligar' || x.aviso);
  return `<div class="sol-cartao"><b>${P.linhas.length} linha(s) no CSV · ${P.ligar} imagem(ns) a ligar</b>
    <p class="note">Zip: ${e(solS.im.zipNome)} · CSV: ${e(solS.im.csvNome)}</p>
    <p class="note">${P.ja} já ligada(s) · ${P.semcert} sem certificado · ${P.nocert} com certificado inexistente · ${P.noimg} sem imagem no zip${P.avisos ? ' · ' + P.avisos + ' com nome de soldador diferente' : ''}.${P.naoUsadas.length ? ' Imagens do zip que o CSV não usa: ' + P.naoUsadas.map(e).join(', ') + '.' : ''}</p></div>${
    dif.length
      ? `<div class="tw sem-rolar-y"><table data-nomv class="sol-tab"><tr><th>Linha</th><th>Certificado</th><th>Soldador</th><th>Imagem</th><th>Situação</th></tr>${dif
          .map(x => `<tr><td>${x.n}</td><td>${e(x.r.certificado || '—')}</td><td>${e(x.r.soldador)}</td><td>${e(x.r.imagem)}</td><td><span class="sol-c ${(SOL_IM_TXT[x.estado] || [])[0] || ''}">${e((SOL_IM_TXT[x.estado] || ['', ''])[1])}</span>${x.aviso ? `<br><small>${e(x.aviso)}</small>` : ''}</td></tr>`)
          .join('')}</table></div>`
      : ''
  }`;
}
function solImDesenhar() {
  const R = $('#sol-im-res'),
    B = $('#sol-im-ligar');
  if (R) R.innerHTML = solImResumo();
  if (B) {
    const P = solS.im.plano;
    B.disabled = !P || !P.ligar || solS.im.ocupado || !solEd();
    B.textContent = P && P.ligar ? `Ligar ${P.ligar} imagem(ns)` : 'Ligar imagens';
  }
}
function solAdImagens() {
  return `<div class="sol-cartao"><b>Ligar imagens aos certificados</b>
    <p class="note">Escolha o <b>.zip</b> com as imagens e o <b>.csv</b> que diz a que certificado pertence cada uma (colunas «imagem» e «certificado»; «soldador» ajuda a conferir). O programa mostra o resultado antes de gravar. As imagens ficam anexadas ao certificado (aparecem na ficha, com pré-visualização, e na coluna «Imagem» da lista) e podem ser removidas como qualquer anexo.</p>
    <div class="f"><label>Ficheiro .zip com as imagens<input type="file" accept=".zip,application/zip" data-solc="imZip"></label>
    <label>Ficheiro .csv (imagem; certificado; soldador…)<input type="file" accept=".csv,text/csv" data-solc="imCsv"></label></div>
    <div class="bar"><button class="p" id="sol-im-ligar" data-sol="imLigar"${solS.im.plano && solS.im.plano.ligar && solEd() ? '' : ' disabled'}>Ligar imagens</button><span id="sol-im-prog" class="note"></span></div></div>
    <div id="sol-im-res">${solImResumo()}</div>`;
}
async function solImPreparar() {
  const S = solS.im;
  if (!solS.d) await solCarregar(true); // a aba da Administração pode abrir antes de os certificados estarem carregados
  if (!S.zip || !S.linhas.length) return solImDesenhar();
  S.plano = solImPlano(S.linhas, S.zip);
  solImDesenhar();
}
solC.imZip = async t => {
  const f = t.files[0];
  solS.im.zip = null;
  solS.im.plano = null;
  if (!f) return solImDesenhar();
  solS.im.zip = await solZipLer(f);
  solS.im.zipNome = f.name;
  await solImPreparar();
};
solC.imCsv = async t => {
  const f = t.files[0];
  solS.im.linhas = [];
  solS.im.plano = null;
  if (!f) return solImDesenhar();
  solS.im.linhas = await solCsvLer(f);
  solS.im.csvNome = f.name;
  await solImPreparar();
};
solA.imLigar = async () => {
  const S = solS.im,
    P = S.plano;
  if (!P || !P.ligar || S.ocupado) return;
  if (!solEd()) throw new Error('Não tem permissão para anexar ficheiros aos certificados.');
  S.ocupado = true;
  solImDesenhar();
  const prog = $('#sol-im-prog'),
    L = P.linhas.filter(x => x.estado === 'ligar');
  let feitas = 0,
    falhas = [];
  for (const x of L) {
    if (prog) prog.textContent = `A ligar ${feitas + 1} de ${L.length}: ${x.it.nome}…`;
    try {
      const dados = await solZipBytes(S.zip, x.it);
      await api('/api/sol/ficheiros?grupo=' + x.c.grupo + '&nome=' + encodeURIComponent(x.it.nome) + '&tipo=' + encodeURIComponent(solImTipo(x.it.nome)), { method: 'POST', body: new File([dados], x.it.nome, { type: solImTipo(x.it.nome) }) });
      feitas++;
    } catch (err) {
      falhas.push(x.it.nome + ' → ' + x.r.certificado + ': ' + (err.message || err));
    }
  }
  S.ocupado = false;
  await solRecarregar();
  S.plano = S.zip ? solImPlano(S.linhas, S.zip) : null;
  if (prog) prog.textContent = '';
  solImDesenhar();
  toast(`${feitas} imagem(ns) ligada(s) aos certificados.` + (falhas.length ? ' Falharam ' + falhas.length + ': ' + falhas.slice(0, 2).join(' | ') : ''), falhas.length ? 'erro' : 'ok');
};
