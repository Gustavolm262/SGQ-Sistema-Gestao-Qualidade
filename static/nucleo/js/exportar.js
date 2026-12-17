/* build:2 */
/* =====================================================================
   EXPORTAR — ficheiros Excel (.xlsx) e relatório para PDF (imprimir), feitos no próprio navegador.
   Não precisa de instalar nada: o .xlsx é montado aqui (um .xlsx é um .zip com ficheiros XML).
   Funções principais:
     baixarXlsx(nomeFicheiro, [{ nome, linhas: [[cabeçalho…], [linha…]…], larguras: [..] }])
     exportarTarefas(lista)        → Planeamento (Lista, Geral e Por setor)
     exportarRelatorioExcel()      → Matriz de conformidade (relatório para auditoria)
     imprimirRelatorio()           → Matriz de conformidade em PDF (janela de impressão)
   ===================================================================== */

/* ---------- gerador de .xlsx ---------- */

/** CRC-32 (exigido pelo formato zip). */
const CRC_TAB = (() => {
  const t = [];
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();
const crc32 = u8 => {
  let c = 0xffffffff;
  for (let i = 0; i < u8.length; i++) c = CRC_TAB[(c ^ u8[i]) & 255] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
};

/** Junta ficheiros [{nome, dados(Uint8Array)}] num .zip sem compressão. */
function criarZip(ficheiros) {
  const enc = new TextEncoder(),
    partes = [],
    central = [];
  let pos = 0;
  const u16 = n => [n & 255, (n >>> 8) & 255],
    u32 = n => [n & 255, (n >>> 8) & 255, (n >>> 16) & 255, (n >>> 24) & 255];
  ficheiros.forEach(f => {
    const nome = enc.encode(f.nome),
      crc = crc32(f.dados),
      tam = f.dados.length;
    const cab = Uint8Array.from([
      ...u32(0x04034b50), ...u16(20), ...u16(0x0800), ...u16(0), ...u16(0), ...u16(0x21),
      ...u32(crc), ...u32(tam), ...u32(tam), ...u16(nome.length), ...u16(0)
    ]);
    partes.push(cab, nome, f.dados);
    central.push(
      Uint8Array.from([
        ...u32(0x02014b50), ...u16(20), ...u16(20), ...u16(0x0800), ...u16(0), ...u16(0), ...u16(0x21),
        ...u32(crc), ...u32(tam), ...u32(tam), ...u16(nome.length), ...u16(0), ...u16(0), ...u16(0), ...u16(0),
        ...u32(0), ...u32(pos)
      ]),
      nome
    );
    pos += cab.length + nome.length + tam;
  });
  const tamCentral = central.reduce((s, x) => s + x.length, 0);
  const fim = Uint8Array.from([
    ...u32(0x06054b50), ...u16(0), ...u16(0), ...u16(ficheiros.length), ...u16(ficheiros.length),
    ...u32(tamCentral), ...u32(pos), ...u16(0)
  ]);
  return new Blob([...partes, ...central, fim], {
    type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
  });
}

const xmlEsc = s =>
  String(s == null ? '' : s)
    .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '')
    .replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

/** Letra da coluna do Excel (0 → A, 26 → AA). */
const colXlsx = n => {
  let s = '';
  for (n++; n > 0; n = Math.floor((n - 1) / 26)) s = String.fromCharCode(65 + ((n - 1) % 26)) + s;
  return s;
};

/** Nome de folha válido no Excel (máx. 31 caracteres, sem : \ / ? * [ ]). */
const nomeFolha = (s, k) => (String(s || 'Folha ' + (k + 1)).replace(/[:\\/?*[\]]/g, ' ').slice(0, 31) || 'Folha ' + (k + 1));

/** Cria e descarrega um ficheiro .xlsx. A 1.ª linha de cada folha é o cabeçalho (a negrito, com filtro e linha fixa). */
function baixarXlsx(nomeFicheiro, folhas) {
  if (!/^Rejeitadas_/.test(nomeFicheiro) && typeof podeExportar === 'function' && !podeExportar()) {
    toast('Não tem permissão para exportar. Peça ao administrador para ativar a opção «exportar» no seu perfil (Configurações › Utilizadores).', 'erro');
    return;
  }
  const enc = new TextEncoder();
  const f = (nome, txt) => ({ nome, dados: enc.encode(txt) });
  const ficheiros = [
    f(
      '[Content_Types].xml',
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>' +
        folhas.map((_, k) => `<Override PartName="/xl/worksheets/sheet${k + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>`).join('') +
        '</Types>'
    ),
    f(
      '_rels/.rels',
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'
    ),
    f(
      'xl/workbook.xml',
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>' +
        folhas.map((x, k) => `<sheet name="${xmlEsc(nomeFolha(x.nome, k))}" sheetId="${k + 1}" r:id="rId${k + 1}"/>`).join('') +
        '</sheets></workbook>'
    ),
    f(
      'xl/_rels/workbook.xml.rels',
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
        folhas.map((_, k) => `<Relationship Id="rId${k + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet${k + 1}.xml"/>`).join('') +
        `<Relationship Id="rId${folhas.length + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>`
    ),
    f(
      'xl/styles.xml',
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF2F5D73"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"><alignment vertical="center" wrapText="1"/></xf><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf></cellXfs></styleSheet>'
    )
  ];
  folhas.forEach((x, k) => {
    const L = x.linhas || [[]],
      nCols = Math.max(1, ...L.map(r => r.length)),
      larg = x.larguras || [];
    const cols =
      '<cols>' +
      Array.from({ length: nCols }, (_, c) => `<col min="${c + 1}" max="${c + 1}" width="${larg[c] || 18}" customWidth="1"/>`).join('') +
      '</cols>';
    const linhas = L.map((r, i) => {
      const cel = r
        .map((v, c) => {
          const ref = colXlsx(c) + (i + 1),
            est = i === 0 ? 1 : 2;
          if (typeof v === 'number' && isFinite(v)) return `<c r="${ref}" s="${est}"><v>${v}</v></c>`;
          return `<c r="${ref}" s="${est}" t="inlineStr"><is><t xml:space="preserve">${xmlEsc(v)}</t></is></c>`;
        })
        .join('');
      return `<row r="${i + 1}">${cel}</row>`;
    }).join('');
    const filtro = L.length > 1 ? `<autoFilter ref="A1:${colXlsx(nCols - 1)}${L.length}"/>` : '';
    ficheiros.push(
      f(
        `xl/worksheets/sheet${k + 1}.xml`,
        `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>${cols}<sheetData>${linhas}</sheetData>${filtro}</worksheet>`
      )
    );
  });
  const blob = criarZip(ficheiros);
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = nomeFicheiro;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => {
    URL.revokeObjectURL(a.href);
    a.remove();
  }, 1500);
  return blob;
}

/** Texto «AAAA-MM-DD» → «DD/MM/AAAA» (vazio se não houver data). */
const dataPT = s => (s ? fmt(s) : '');

/** Data de hoje para nomes de ficheiros (AAAA-MM-DD). */
const hojeNome = () => today;

/* ---------- Planeamento → Excel ---------- */

/** Linhas de tarefas (com cabeçalho) prontas para uma folha de Excel. */
function linhasTarefas(lista) {
  const cab = ['Tarefa', 'Tipo', 'Setor', 'Documentos', 'Responsável', 'Prazo', 'Estado', 'Em atraso', 'Repetição', 'Anexos'];
  return [cab].concat(
    lista.map(t => [
      t.tit || '',
      t.tipo || '',
      t.area || '',
      docsDe(t).join('; '),
      t.resp || '',
      dataPT(t.prazo),
      t.est || '',
      emAtraso(t) ? 'Sim' : '',
      origemT(t),
      (t.files || []).map(f => f.name).join('; ')
    ])
  );
}

/** Descarrega as tarefas indicadas num ficheiro Excel. */
function exportarTarefas(lista, nomeBase) {
  if (!lista.length) {
    alert('Não há tarefas para exportar com os filtros atuais.');
    return;
  }
  baixarXlsx((nomeBase || 'planeamento') + '-' + hojeNome() + '.xlsx', [
    { nome: 'Tarefas', linhas: linhasTarefas(lista), larguras: [48, 22, 18, 26, 22, 12, 14, 10, 22, 30] }
  ]);
}

/* ---------- Relatório de conformidade (auditoria) ---------- */

/** Dados do relatório: por norma, os requisitos e os documentos que respondem a cada um. */
function dadosRelatorio() {
  const descDoc = d => `${d.cod} – ${d.tit}${d.ver ? ' (v' + d.ver + ')' : ''}`;
  return NK().map(n => {
    const rs = REQ.filter(r => r.n === n).map(r => {
      const c = cov(r.id),
        p = pla(r.id);
      return {
        ponto: r.c,
        req: r.t,
        cobertos: c,
        planeados: p,
        nota: CH[r.id] || '',
        situacao: c.length ? 'Coberto' : p.length ? 'A criar' : 'Lacuna',
        docs: c.map(descDoc).concat(p.map(d => descDoc(d) + ' (a criar)'))
      };
    });
    const ok = rs.filter(r => r.situacao === 'Coberto').length,
      criar = rs.filter(r => r.situacao === 'A criar').length;
    return { n, nome: N[n], reqs: rs, total: rs.length, ok, criar, lacunas: rs.length - ok - criar, pct: rs.length ? Math.round((100 * ok) / rs.length) : 0 };
  });
}

/** Relatório de conformidade em Excel: resumo por norma, matriz requisito × documentos e lista de documentos. */
function exportarRelatorioExcel() {
  const D = dadosRelatorio();
  const resumo = [['Norma', 'Requisitos', 'Com documento', 'Documento a criar', 'Lacunas', 'Cobertura (%)']].concat(
    D.map(x => [x.nome, x.total, x.ok, x.criar, x.lacunas, x.pct])
  );
  const matriz = [['Norma', 'Ponto', 'Requisito', 'Situação', 'Documentos que respondem', 'Nota']];
  D.forEach(x => x.reqs.forEach(r => matriz.push([x.nome, r.ponto, r.req, r.situacao, r.docs.join('\n'), r.nota])));
  const docs = [['Código', 'Título', 'Tipo', 'Versão', 'Estado', 'Aprovação', 'Responsável', 'Normas e pontos']].concat(
    S.docs
      .filter(d => d.est !== 'Obsoleto')
      .map(d => [
        d.cod,
        d.tit,
        d.tipo || '',
        d.ver || '',
        d.est || '',
        dataPT(d.apr),
        d.resp || '',
        NK()
          .filter(n => d.reqs.some(r => r.startsWith(n + '-')))
          .map(n => N[n] + ': ' + d.reqs.filter(r => r.startsWith(n + '-')).map(r => r.slice(n.length + 1)).join(', '))
          .join('\n')
      ])
  );
  baixarXlsx('relatorio-conformidade-' + hojeNome() + '.xlsx', [
    { nome: 'Resumo por norma', linhas: resumo, larguras: [34, 12, 15, 17, 10, 14] },
    { nome: 'Matriz', linhas: matriz, larguras: [26, 10, 60, 12, 60, 40] },
    { nome: 'Documentos', linhas: docs, larguras: [16, 46, 18, 8, 14, 12, 22, 50] }
  ]);
}

/** HTML do relatório de conformidade, pronto para imprimir (A4). */
function htmlRelatorio() {
  const D = dadosRelatorio(),
    cor = { Coberto: '#2f7d4f', 'A criar': '#9a6212', Lacuna: '#b04a3a' };
  return modelo('nucleo/relatorio-conformidade', { linhasNormas: D.map(x => `<tr><td>${e(x.nome)}</td><td class="n">${x.total}</td><td class="n">${x.ok}</td><td class="n">${x.criar}</td><td class="n">${x.lacunas}</td><td><span class="b"><i style="width:${x.pct}%"></i></span> ${x.pct}%</td></tr>`).join(''), detalheNormas: D.map(
   x => `<h2>${e(x.nome)}</h2>
 <table><tr><th style="width:8%">Ponto</th><th style="width:34%">Requisito</th><th style="width:10%">Situação</th><th>Documentos que respondem</th></tr>
 ${x.reqs.map(r => `<tr><td>${e(r.ponto)}</td><td>${e(r.req)}</td><td class="s" style="color:${cor[r.situacao]}">${r.situacao}</td><td>${r.docs.map(e).join('<br>') || '—'}${r.nota ? `<div style="color:#5b6b75">${e(r.nota)}</div>` : ''}</td></tr>`).join('')}</table>`
 ).join('') });
}

/** Abre o relatório de conformidade na janela de impressão (escolha «Guardar como PDF»). */
function imprimirRelatorio() {
  imprimirPagina({ titulo: 'Relatório de conformidade', subtitulo: 'Matriz de conformidade com as normas', corpo: htmlRelatorio() });
}
