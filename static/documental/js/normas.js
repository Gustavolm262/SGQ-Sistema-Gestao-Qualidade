/* build:4 */
/* =====================================================================
   ECRÃ «NORMAS E PRAZOS» — normas, requisitos e PDFs das normas.
   ===================================================================== */

let NORMAS_FILES = [];

let norDet = '';

/** True se o utilizador pode gerir normas. */
const podeNormas = () => !!U && (U.papel === 'admin' || !!U.permissoes?.gerirNormas);

/* A lista de normas usa a lista padrão (LP): abas, pesquisa, ⚙ Colunas, Exportar lista, caixas de seleção, ordenação e linha clicável
   (clicar na linha abre os requisitos; o botão de requisitos, os PDFs e o × continuam a funcionar sozinhos). */
const norPdfs = n => NORMAS_FILES.filter(f => f.norma === n.id);
LP.criar({
  id: 'nor',
  ensina: { titulo: 'Ainda não há normas', texto: 'Registe as normas que a empresa segue (ISO 9001, ISO 3834…) e os seus requisitos. Depois, cada documento indica que requisitos cumpre e a Matriz mostra o que falta.', novo: '#nn' },
  pg: 'nor',
  nome: 'Normas',
  un: 'normas',
  un1: 'norma',
  busca: 'Pesquisar (norma, edição, prazos, o que fazer)…',
  base: () => NORMAS,
  chave: n => n.id,
  pesq: n => [n.nome, n.id, n.edicao, n.prazos, n.acao].join(' '),
  abrir: n => {
    norDet = n.id;
    render();
    window.scrollTo(0, 0);
  },
  acoes: () => (podeNormas() ? '<button class="p" id="nn">Nova norma</button>' : ''),
  vazio: f => (f ? 'Nenhuma norma corresponde à pesquisa.' : 'Ainda não há normas registadas.' + (podeNormas() ? ' Use «Nova norma» para começar.' : '')),
  aoPintar: () => ligarNormas(),
  pilulas: [
    ['todas', 'Todas', () => true],
    ['semreq', 'Sem requisitos', n => !n.reqs.length],
    ['sempdf', 'Sem PDF', n => !norPdfs(n).length]
  ],
  ordem: L => L.sort((a, b) => String(a.nome).localeCompare(String(b.nome), 'pt', { numeric: true, sensitivity: 'base' })),
  colunas: () => ({
    nome: { rot: 'Norma', v: n => n.nome, cel: n => `<b>${e(n.nome)}</b>` },
    edicao: { rot: 'Edição em vigor', v: n => n.edicao || '', cel: n => e(n.edicao) || '—' },
    prazos: { rot: 'O que vem aí e prazos', v: n => n.prazos || '', cel: n => e(n.prazos) || '—' },
    acao: { rot: 'O que fazer', v: n => n.acao || '', cel: n => e(n.acao) || '—' },
    reqs: { rot: 'Requisitos', v: n => n.reqs.length, cel: n => `<button class="s" data-nd="${e(n.id)}">${n.reqs.length} · ${podeNormas() ? 'Gerir' : 'Ver'}</button>` },
    pdf: {
      rot: 'PDF da norma',
      v: n => norPdfs(n).length,
      cel: n => {
        const pn = podeNormas(),
          fs = norPdfs(n);
        return `<div class="norma-pdfs">${
          fs.map(f => `<div class="norma-pdf"><a href="${e(f.url)}" data-prev="1" data-nome="${e(f.nome)}" target="_blank" rel="noopener" title="${e(f.nome)}">${e(f.nome)}</a>${pn ? ` <button class="s norma-del" data-id="${f.id}" title="Remover PDF" style="padding:1px 6px">×</button>` : ''}</div>`).join('') || '<span class="note">Sem anexos.</span>'
        }${pn ? `<label class="norma-upload">Adicionar PDF<input type="file" accept="application/pdf,.pdf" data-norma="${e(n.id)}"></label>` : ''}</div>`;
      }
    },
    acoes: { rot: 'Ações', acao: true, cel: n => `<button class="s" data-ne="${e(n.id)}">Editar</button> <button class="s" data-nx="${e(n.id)}">Remover</button>` }
  }),
  defeito: () => ['nome', 'edicao', 'prazos', 'acao', 'reqs', 'pdf'].concat(podeNormas() ? ['acoes'] : []),
  semExp: ['acoes', 'pdf'],
  fixa: 'nome'
});

/** Desenha a aba Normas e prazos (lista de normas). */
function vNor() {
  if (norDet) {
    const n = NORMAS.find(x => x.id === norDet);
    if (n) return vNorDet(n);
    norDet = '';
  }
  const pn = podeNormas();
  // o corpo da página está em documental/html/normas.html
  return modelo('documental/normas', {
    contagem: `${NORMAS.length} normas, ${REQ.length} requisitos.`,
    lista: LP.corpo('nor'),
    rodape: pn ? '<p class="note">Tem permissão para gerir normas: pode adicionar, editar e remover normas, requisitos e PDFs.</p>' : '<p class="note">Pode consultar as normas, os requisitos e abrir os PDFs. Para os alterar é preciso a permissão «gerir normas».</p>'
  });
}

/** Desenha os requisitos de uma norma. */
function vNorDet(n) {
  const pn = podeNormas(),
    rs = n.reqs.slice().sort((p, q) => cmC(p.codigo, q.codigo));
  // o corpo da página está em documental/html/norma-detalhe.html
  return modelo('documental/norma-detalhe', {
    botoes: `<button class="s" id="nv">← Voltar às normas</button><span class="sp"></span>${pn ? `<button class="s" data-ne="${e(n.id)}">Editar norma</button> <button class="s" data-nx="${e(n.id)}">Remover norma</button>` : ''}`,
    nome: n.nome,
    edicao: n.edicao || '—',
    prazos: n.prazos || '—',
    acao: n.acao || '—',
    nReq: rs.length,
    novoReq: pn ? '<button class="p" id="nr">Novo requisito</button>' : '',
    colAcoes: pn ? '<th>Ações</th>' : '',
    linhas: rs.map(r => `<tr><td>${e(r.codigo)}</td><td>${e(r.titulo)}</td><td class="note">${e(r.nota) || '—'}</td><td>${r.docs || '—'}</td>${pn ? `<td class="acoes"><button class="s" data-re="${e(r.id)}">Editar</button> <button class="s" data-rx="${e(r.id)}">Remover</button></td>` : ''}</tr>`).join('') || `<tr><td colspan="${pn ? 5 : 4}" class="note">Esta norma ainda não tem requisitos.${pn ? ' Use «Novo requisito» para os acrescentar.' : ''}</td></tr>`,
    auditoria: aud(n)
  });
}

/** Carrega os PDFs anexados às normas. */
async function carregarAnexosNormas() {
  try {
    NORMAS_FILES = await api('/api/normas-anexos').then(r => r.json());
    if (tab === 'nor') {
      const y = window.scrollY;
      render();
      window.scrollTo(0, y);
    }
  } catch (x) {
    if (x.status !== 401) alert('Não foi possível carregar os PDFs das normas: ' + x.message);
  }
}

/** Depois de gravar uma norma/requisito: recarrega os dados. */
const depoisNormas = async () => {
  await load();
  await carregarAnexosNormas();
};

/** Formulário de criar/editar uma norma. */
function editNorma(id) {
  const n = id ? NORMAS.find(x => x.id === id) : { id: '', nome: '', edicao: '', prazos: '', acao: '' };
  if (!n) return;
  let tocado = !!id;
  // o corpo da janela está em documental/html/norma-form.html
  $('#dlg').innerHTML = modelo('documental/norma-form', {
    titulo: id ? 'Editar norma' : 'Nova norma',
    nome: fld('Nome (como aparece no sistema) *', 'n1', n.nome),
    id: n.id,
    idOff: id ? 'disabled' : '',
    edicao: n.edicao,
    prazos: n.prazos,
    acao: n.acao,
    aviso: id ? '' : '<p class="note">O identificador é curto (letras, números ou sublinhado, sem espaços nem hífen) e liga os requisitos e os documentos à norma. Depois de guardar, abra a norma para acrescentar os requisitos.</p>',
    auditoria: id ? `<p class="note">${aud(n)}</p>` : ''
  });
  abrirDialogo();
  $('#cx').onclick = () => $('#dlg').close();
  if (!id) {
    $('#n0').oninput = () => {
      tocado = true;
    };
    $('#n1').oninput = () => {
      if (!tocado)
        $('#n0').value = $('#n1')
          .value.replace(/^(EN|ISO|IEC|NP)[\s\/]*/i, '')
          .replace(/[^A-Za-z0-9_]/g, '')
          .slice(0, 20);
    };
  }
  $('#sv').onclick = async () => {
    const b = {
      nome: $('#n1').value.trim(),
      edicao: $('#n2').value.trim(),
      prazos: $('#n3').value.trim(),
      acao: $('#n4').value.trim()
    };
    if (!b.nome) {
      $('#em').textContent = 'Indique o nome da norma.';
      return;
    }
    try {
      if (id) await jpost('/api/normas/' + encodeURIComponent(id), 'PUT', b);
      else {
        b.id = $('#n0').value.trim();
        const r = await jpost('/api/normas', 'POST', b);
        norDet = r.id;
      }
      $('#dlg').close();
      await depoisNormas();
    } catch (x) {
      $('#em').textContent = x.message;
    }
  };
}

/** Apaga uma norma (com confirmação). */
async function apagarNorma(id) {
  const n = NORMAS.find(x => x.id === id);
  if (!n) return;
  const nl = n.reqs.reduce((a, r) => a + (r.docs || 0), 0),
    np = NORMAS_FILES.filter(f => f.norma === id).length;
  if (
    !(await confirmar(
      `Remover a norma "${n.nome}"?\n\nVai apagar ${n.reqs.length} requisito(s)${nl ? `, ${nl} ligação(ões) de documentos a esses requisitos` : ''}${np ? ` e ${np} PDF(s)` : ''}. Os documentos em si não são apagados. Esta ação não pode ser desfeita.`
      , { ok: 'Remover' }))
  )
    return;
  try {
    await api('/api/normas/' + encodeURIComponent(id), { method: 'DELETE' });
    if (norDet === id) norDet = '';
    await depoisNormas();
  } catch (x) {
    alert('Erro ao remover a norma: ' + x.message);
  }
}

/** Formulário de criar/editar um requisito. */
function editReq(nid, rid) {
  const n = NORMAS.find(x => x.id === nid);
  if (!n) return;
  const r = rid ? n.reqs.find(x => x.id === rid) : { codigo: '', titulo: '', nota: '', docs: 0 };
  if (!r) return;
  $('#dlg').innerHTML =
    `<h2 style="margin-top:0">${rid ? 'Editar requisito' : 'Novo requisito'} · ${e(n.nome)}</h2><div class="f">
 ${fld('Ponto / número (ex.: 7.5 ou 01) *', 'r1', r.codigo)}
 ${fld('Requisito (título) *', 'r2', r.titulo)}
 <label class="w">Novidade ou nota (opcional)<textarea id="r3" rows="3">${e(r.nota)}</textarea></label></div>
 ${rid && r.docs ? `<p class="note">Este requisito está ligado a ${r.docs} documento(s). Se mudar o ponto, as ligações acompanham.</p>` : ''}
 ${rid ? `<p class="note">${aud(r)}</p>` : ''}<p id="em" class="bad"></p>
 <div class="bar" style="margin:16px 0 0"><button class="p" id="sv">Guardar</button><button class="s" id="cx">Cancelar</button></div>`;
  abrirDialogo();
  $('#cx').onclick = () => $('#dlg').close();
  $('#sv').onclick = async () => {
    const b = { codigo: $('#r1').value.trim(), titulo: $('#r2').value.trim(), nota: $('#r3').value.trim() };
    if (!b.codigo || !b.titulo) {
      $('#em').textContent = 'Indique o ponto e o título do requisito.';
      return;
    }
    try {
      if (rid) await jpost('/api/requisitos/' + encodeURIComponent(rid), 'PUT', b);
      else await jpost('/api/normas/' + encodeURIComponent(nid) + '/requisitos', 'POST', b);
      $('#dlg').close();
      await depoisNormas();
    } catch (x) {
      $('#em').textContent = x.message;
    }
  };
}

/** Apaga um requisito (com confirmação). */
async function apagarReq(rid) {
  const r = REQ.find(x => x.id === rid);
  if (!r) return;
  if (
    !(await confirmar(
      `Remover o requisito ${r.c} – ${r.t}?${r.docs ? `\n\nEstá ligado a ${r.docs} documento(s): essas ligações também são removidas (os documentos não são apagados).` : ''}`
      , { ok: 'Remover' }))
  )
    return;
  try {
    await api('/api/requisitos/' + encodeURIComponent(rid), { method: 'DELETE' });
    await depoisNormas();
  } catch (x) {
    alert('Erro ao remover o requisito: ' + x.message);
  }
}

/** Normas e prazos: criar, editar, apagar e anexar PDFs. Chamada por bind() depois de cada render(). */
function ligarNormas() {
  const q = s => $(s);
  if (q('#nn')) q('#nn').onclick = () => editNorma(null);
  if (q('#nv'))
    q('#nv').onclick = () => {
      norDet = '';
      render();
    };
  if (q('#nr')) q('#nr').onclick = () => editReq(norDet, null);
  document.querySelectorAll('[data-nd]').forEach(
    b =>
      (b.onclick = () => {
        norDet = b.dataset.nd;
        render();
        window.scrollTo(0, 0);
      })
  );
  document.querySelectorAll('[data-ne]').forEach(b => (b.onclick = () => editNorma(b.dataset.ne)));
  document.querySelectorAll('[data-nx]').forEach(b => (b.onclick = () => apagarNorma(b.dataset.nx)));
  document.querySelectorAll('[data-re]').forEach(b => (b.onclick = () => editReq(norDet, b.dataset.re)));
  document.querySelectorAll('[data-rx]').forEach(b => (b.onclick = () => apagarReq(b.dataset.rx)));
  document.querySelectorAll('input[data-norma]').forEach(
    inp =>
      (inp.onchange = async () => {
        const f = inp.files && inp.files[0];
        if (!f) return;
        if (!f.name.toLowerCase().endsWith('.pdf')) {
          alert('Selecione um ficheiro PDF.');
          inp.value = '';
          return;
        }
        try {
          await api(
            '/api/normas-anexos?norma=' +
              encodeURIComponent(inp.dataset.norma) +
              '&nome=' +
              encodeURIComponent(f.name),
            { method: 'POST', body: f }
          );
          await carregarAnexosNormas();
        } catch (x) {
          alert('Erro ao anexar PDF: ' + x.message);
        } finally {
          inp.value = '';
        }
      })
  );
  document.querySelectorAll('button.norma-del').forEach(
    b =>
      (b.onclick = async () => {
        if (!(await confirmar('Remover este PDF da norma?', { ok: 'Remover' }))) return;
        try {
          await api('/api/normas-anexos/' + b.dataset.id, { method: 'DELETE' });
          await carregarAnexosNormas();
        } catch (x) {
          alert('Erro ao remover PDF: ' + x.message);
        }
      })
  );
}
