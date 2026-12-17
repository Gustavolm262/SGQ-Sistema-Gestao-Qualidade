/* build:15 */
/* =====================================================================
   ECRÃ «DOCUMENTOS» — lista com ordenação/filtros/pesquisa e formulário de documento.
   ===================================================================== */

/* A lista de documentos usa a lista padrão (LP): abas por estado com contagem, pesquisa + seletores, ⚙ Colunas, Exportar lista,
   caixas de seleção (que também servem para «Alterar campos…» em massa), ordenação por coluna e linha clicável. */
const normasDoc = d => [...new Set((d.reqs || []).map(r => r.split('-')[0]))];
LP.criar({
  id: 'docs',
  ensina: { titulo: 'Ainda não há documentos', texto: 'Aqui ficam os documentos do sistema de gestão (procedimentos, instruções, impressos…), cada um com versão, responsável e normas que cumpre. Crie o primeiro ou importe uma folha de Excel.', novo: '#nd' },
  pg: 'docs',
  nome: 'Documentos',
  un: 'documentos',
  un1: 'documento',
  busca: 'Pesquisar (código, título, norma…)',
  base: () => S.docs,
  chave: d => d.id,
  pesq: d => [d.cod, d.tit, d.tipo, d.resp, d.ver, d.est, normasDoc(d).map(n => N[n] || n).join(' ')].join(' '),
  abrir: d => editDoc(S.docs.indexOf(d)),
  acoes: () => `${podeEditar('docs') && podeFlag('docCriar') ? '<button class="p" id="nd">Novo documento</button>' : ''}${typeof botaoImportar === 'function' ? botaoImportar('documentos') : ''}`,
  selExtra: () => (podeEditar('docs') ? '<button class="s" data-massa="docs">✎ Alterar campos…</button>' : ''),
  vazio: f => (f ? 'Nenhum documento corresponde à pesquisa ou aos filtros.' : 'Ainda não há documentos.'),
  pilulas: [['', 'Todos', () => true]].concat(ESTADOS_DOC.map(x => [x, x, d => d.est === x])),
  filtros: [
    { k: 'tipo', todos: 'Todos os tipos', opcoes: b => docDistintos(b, 'tipo'), teste: (d, v) => d.tipo === v },
    { k: 'resp', todos: 'Todos os responsáveis', opcoes: b => docDistintos(b, 'resp'), teste: (d, v) => d.resp === v },
    { k: 'ver', todos: 'Todas as versões', opcoes: b => docDistintos(b, 'ver'), teste: (d, v) => d.ver === v },
    { k: 'norma', todos: 'Todas as normas', opcoes: () => NK().map(n => [n, N[n]]), teste: (d, v) => (d.reqs || []).some(r => r.startsWith(v + '-')) }
  ],
  ordem: L => L.sort((a, b) => String(a.cod || '').localeCompare(String(b.cod || ''), 'pt', { numeric: true, sensitivity: 'base' })),
  colunas: {
    cod: { rot: 'Código', v: d => d.cod || '', cel: d => `<span style="white-space:nowrap"${d.nFich ? ` title="${d.nFich} anexo${d.nFich > 1 ? 's' : ''} (abra o documento para ver)"` : ''}>${e(d.cod)}${d.nFich ? ' 📎' + d.nFich : ''}</span>` },
    tit: { rot: 'Título', v: d => d.tit || '', cel: d => e(d.tit) },
    tipo: { rot: 'Tipo', v: d => d.tipo || '', cel: d => e(d.tipo) },
    resp: { rot: 'Responsável', v: d => d.resp || '', cel: d => e(d.resp) || '<span class="vz">—</span>' },
    ver: { rot: 'Versão', v: d => d.ver || '', cel: d => e(d.ver) || '<span class="vz">—</span>' },
    est: { rot: 'Estado', v: d => d.est || '', cel: d => e(d.est) },
    normas: {
      rot: 'Normas cobertas',
      v: d => normasDoc(d).map(n => N[n] || n).join(', '),
      cel: d => normasDoc(d).map(n => tagNorma(n, `${N[n]} · ${d.reqs.filter(r => r.startsWith(n + '-')).length}`)).join('') || '<span class="vz">—</span>'
    },
    rev: { rot: 'Data de revisão', v: d => d.rev || '', cel: d => (d.rev ? fmt(d.rev) : '—') },
    apr: { rot: 'Aprovação', v: d => d.apr || '', cel: d => e(d.apr) || '—' },
    loc: { rot: 'Localização', v: d => d.loc || '', cel: d => e(d.loc) || '—' }
  },
  defeito: ['cod', 'tit', 'tipo', 'resp', 'ver', 'est', 'normas'],
  fixa: 'cod'
});
const docDistintos = (b, k) => [...new Set(b.map(d => d[k]).filter(x => x !== '' && x != null))].sort((x, y) => String(x).localeCompare(String(y), 'pt', { numeric: true, sensitivity: 'base' })).map(v => [v, v]);
/** Abre a lista de documentos já filtrada por estado (usado pelos números dos Indicadores). */
function docFiltrar(estado) {
  Object.assign(LP.est.docs, { p: estado || '', q: '', f: {}, x: {}, de: '', ate: '' });
  LP.est.docs.sel.clear();
}
/** Desenha a aba Documentos. */
function vDocs() {
  return modelo('documental/documentos', { lista: LP.corpo('docs') });
}

let fV = 'req';

/** Lê os anexos de UM documento e guarda-os em d.files (uma só vez), só quando são mesmo precisos: ao abrir a
 * ficha, ao abrir o detalhe na Matriz de conformidade, ou ao mostrar os documentos ligados a uma tarefa.
 * Não vêm já na lista de documentos (só a contagem, em «nFich»), para não pesar o carregamento do módulo. */
async function carregarFichDoc(d, avisar) {
  if (!d || d._fichCarregados) return;
  try {
    d.files = (await (await api('/api/docver/ficheiros?id=' + encodeURIComponent(d.id))).json()).ficheiros;
    d._fichCarregados = true;
  } catch (z) {
    if (avisar) alert('Erro ao carregar os anexos: ' + z.message);
    else console.error('Erro ao carregar os anexos de ' + d.id, z);
  }
}

/** Formulário de criar/editar um documento (campos obrigatórios: código, título, tipo, responsável e versão). */
async function editDoc(i) {
  if (i < 0 && !podeEditar('docs')) return;
  dlgMod = 'docs';
  const d =
    i < 0
      ? {
          id: 'D' + Date.now(),
          cod: '',
          tit: '',
          tipo: '',
          resp: '',
          respId: null,
          ver: '1',
          apr: '',
          rev: '',
          est: 'Rascunho',
          loc: '',
          reqs: [],
          files: []
        }
      : S.docs[i];
  // Os anexos só se leem aqui, ao abrir a ficha — não vêm já na lista (ver «nFich»), para não pesar o carregamento
  // do módulo quando há muitos documentos/anexos no sistema.
  if (i >= 0) await carregarFichDoc(d, true);
  d.files = d.files || [];
  // o corpo da janela está em documental/html/documento-form.html
  $('#dlg').innerHTML = modelo('documental/documento-form', {
    titulo: i < 0 ? 'Novo documento' : d.cod,
    campos: `${fld('Código *', 'a1', d.cod)}${fld('Título *', 'a2', d.tit)}
 ${sel('Tipo *', 'a3', d.tipo || '', [['', '']].concat(so(TIPOS_DOC.concat(d.tipo && !TIPOS_DOC.includes(d.tipo) ? [d.tipo] : []))))}
 ${selResp('Responsável *', 'a8', d)}
 ${fld('Versão *', 'a5', d.ver)}
 ${sel('Estado', 'a6', d.est, so(ESTADOS_DOC))}
 ${fld('Data de aprovação', 'a7', d.apr, 'date')}
 ${fld('Próxima revisão', 'a9', d.rev, 'date')}`,
    requisitos: NK()
      .map(n => {
        const rs = REQ.filter(r => r.n === n);
        return `<details><summary>${N[n]} (${rs.filter(r => d.reqs.includes(r.id)).length} selecionados)</summary>${rs.map(r => `<label><input type="checkbox" class="rq" value="${r.id}"${d.reqs.includes(r.id) ? ' checked' : ''}> ${e(r.c)} – ${e(r.t)}</label>`).join('')}</details>`;
      })
      .join(''),
    versoes: docVerSecao(d, i),
    auditoria: i < 0 ? '' : `<p class="note">${aud(d)}</p>`,
    apagar: (i < 0 ? '' : emfBt('doc')) + (i < 0 || !(U.papel === 'admin' || U.permissoes?.docApagar) ? '' : '<button class="s" id="dl">Apagar</button>')
  });
  abrirDialogo();
  docVerLigar(d, i);
  $('#cx').onclick = () => $('#dlg').close();
  if ($('#dl'))
    $('#dl').onclick = async () => {
      const dd = S.docs[i];
      if (!(await confirmar('Apagar o documento «' + (dd.cod ? dd.cod + ' – ' : '') + (dd.tit || '') + '»? Vai para a Reciclagem (Administração › Reciclagem), de onde se pode restaurar.', { ok: 'Apagar' }))) return;
      S.docs.splice(i, 1);
      save();
      $('#dlg').close();
      render();
    };
  // requisitos: ao abrir uma norma, as outras recolhem (as marcações dos painéis fechados mantêm-se)
  const painéis = [...$('#dlg').querySelectorAll('details')];
  painéis.forEach(x =>
    x.addEventListener('toggle', () => {
      if (x.open)
        painéis.forEach(y => {
          if (y !== x) y.open = false;
        });
    })
  );
  $('#rqf').oninput = () => {
    const q = normT($('#rqf').value).trim();
    document.querySelectorAll('#dlg details').forEach(det => {
      let n = 0;
      det.querySelectorAll('label').forEach(l => {
        const ok = !q || normT(l.textContent).includes(q);
        l.hidden = !ok;
        if (ok) n++;
      });
      det.hidden = !!q && !n;
      if (q && n) det.open = true;
    });
  };
  const cur = [...d.files],
    pend = [],
    rm = [];
  let vNovo = -1, // ficheiro com o painel «Nova versão» aberto
    vHist = -1, // ficheiro com o histórico aberto
    vLista = [];
  const enc = encodeURIComponent;
  const podeExcluir = () => U.papel === 'admin' || U.permissoes?.excluirAnexos;
  const enviarVersao = async (f, file, nota) => {
    try {
      const r = await api(
        '/api/ficheiros/' + f.id + '/versao?nome=' + enc(file.name) + '&tipo=' + enc(file.type || '') + '&nota=' + enc(nota),
        { method: 'POST', body: file }
      );
      Object.assign(f, await r.json());
      vNovo = -1;
      if (vHist >= 0) await abrirHist(vHist);
      else fl();
    } catch (z) {
      alert('Erro ao enviar a nova versão: ' + z.message);
    }
  };
  const abrirHist = async k => {
    try {
      vLista = await (await api('/api/ficheiros/' + cur[k].id + '/versoes')).json();
      vHist = k;
    } catch (z) {
      alert('Erro ao ler o histórico: ' + z.message);
    }
    fl();
  };
  const painelHist = f =>
    `<div class="vhist">${
      vLista.length
        ? vLista
            .map(
              v =>
                `<div class="vrow"><span class="tag">v${v.num}</span> <a href="${e(v.url)}" data-prev="1" data-nome="${e(v.name)}" target="_blank" rel="noopener">${e(v.name)}</a> <span class="note">${e(v.por || '')} · ${dt(v.em)}${v.nota ? ' · ' + e(v.nota) : ''}</span> <button class="s" data-rest="${v.id}" style="padding:2px 8px">Restaurar</button>${podeExcluir() ? ` <button class="s" data-vdel="${v.id}" style="padding:2px 8px">Remover</button>` : ''}</div>`
            )
            .join('')
        : '<span class="note">Sem versões anteriores.</span>'
    }</div>`;
  const fl = () => {
    $('#fl').innerHTML =
      cur
        .map(
          (f, k) =>
            `<div class="fv"><span class="fic">${icoFicheiro(f.name)}</span> <a href="${e(f.url)}" data-prev="1" data-nome="${e(f.name)}" target="_blank" rel="noopener">${e(f.name)}</a> <span class="tag">v${f.num || 1}</span> <span class="tag ok">Em vigor</span> <span class="note">${f.por ? e(f.por) + ' · ' + dt(f.em) : ''}</span>${f.nota ? `<div class="note">“${e(f.nota)}”</div>` : ''}<div class="vbtns"><button class="s" data-nv="${k}" style="padding:2px 8px">Nova versão</button>${f.nv ? ` <button class="s" data-hist="${k}" style="padding:2px 8px">Histórico (${f.nv})</button>` : ''}${podeExcluir() ? ` <button class="s" data-k="${k}" style="padding:2px 8px">Remover</button>` : ''}</div>${
              vNovo === k
                ? `<div class="vnew"><input type="text" id="vn" maxlength="500" placeholder="O que mudou nesta versão? (opcional)"> <input type="file" id="vf"></div>`
                : ''
            }${vHist === k ? painelHist(f) : ''}</div>`
        )
        .join('') +
        pend
          .map(
            (f, k) =>
              `<div>${e(f.name)} <span class="note">(será anexado ao guardar)</span> <button class="s" data-p="${k}" style="padding:2px 8px">Remover</button></div>`
          )
          .join('') || '<span class="note">Sem ficheiros.</span>';
    const fb = $('#fl');
    fb.querySelectorAll('button[data-p]').forEach(b => (b.onclick = () => (pend.splice(+b.dataset.p, 1), fl())));
    fb.querySelectorAll('button[data-k]').forEach(
      b =>
        (b.onclick = async () => {
          const k = +b.dataset.k;
          if (cur[k].nv) {
            // Tem versões anteriores: remove só a em vigor e a anterior passa a ser a em vigor.
            if (!(await confirmar('Remover a versão em vigor (v' + (cur[k].num || 1) + ')? A versão anterior passa a ser a em vigor e as restantes ficam no histórico.', { ok: 'Remover' }))) return;
            try {
              const r = await (await api('/api/ficheiros/' + cur[k].id, { method: 'DELETE' })).json();
              if (r.promovida) Object.assign(cur[k], r.promovida);
              vNovo = -1;
              if (vHist >= 0) await abrirHist(vHist);
              else fl();
            } catch (z) {
              alert('Erro ao remover: ' + z.message);
            }
            return;
          }
          rm.push(cur.splice(k, 1)[0].id);
          vNovo = vHist = -1;
          fl();
        })
    );
    fb.querySelectorAll('button[data-nv]').forEach(
      b =>
        (b.onclick = () => {
          vNovo = vNovo === +b.dataset.nv ? -1 : +b.dataset.nv;
          fl();
        })
    );
    fb.querySelectorAll('button[data-hist]').forEach(
      b =>
        (b.onclick = () => {
          if (vHist === +b.dataset.hist) {
            vHist = -1;
            fl();
          } else abrirHist(+b.dataset.hist);
        })
    );
    fb.querySelectorAll('button[data-rest]').forEach(
      b =>
        (b.onclick = async () => {
          if (!(await confirmar('Restaurar esta versão? Passa a ser a versão em vigor e a atual fica no histórico.', { ok: 'Restaurar', perigo: false }))) return;
          try {
            Object.assign(cur[vHist], await (await api('/api/ficheiro-versoes/' + b.dataset.rest + '/restaurar', { method: 'POST' })).json());
            await abrirHist(vHist);
          } catch (z) {
            alert('Erro ao restaurar: ' + z.message);
          }
        })
    );
    fb.querySelectorAll('button[data-vdel]').forEach(
      b =>
        (b.onclick = async () => {
          if (!(await confirmar('Remover definitivamente esta versão anterior?', { ok: 'Remover' }))) return;
          try {
            await api('/api/ficheiro-versoes/' + b.dataset.vdel, { method: 'DELETE' });
            cur[vHist].nv = Math.max(0, (cur[vHist].nv || 1) - 1);
            await abrirHist(vHist);
          } catch (z) {
            alert('Erro ao remover: ' + z.message);
          }
        })
    );
    melhorarFicheiros(fb);
    // com o painel «Nova versão» aberto só fica uma área de anexo (a da versão); a de «anexar ficheiros» volta ao fechar
    const gz = $('#fu') && $('#fu').nextElementSibling;
    if (gz && gz.classList.contains('drop')) gz.style.display = vNovo >= 0 ? 'none' : '';
    const vf = $('#vf');
    if (vf && vf.nextElementSibling && vf.nextElementSibling.querySelector('b')) vf.nextElementSibling.querySelector('b').textContent = 'Arraste a nova versão aqui';
    if (vf)
      vf.onchange = () => {
        if (vf.files[0]) enviarVersao(cur[vNovo], vf.files[0], $('#vn').value.trim());
      };
  };
  fl();
  $('#fu').onchange = x => {
    [...x.target.files].forEach(f => pend.push(f));
    x.target.value = '';
    fl();
  };
  $('#sv').onclick = () => {
    const v = k => $('#' + k).value.trim();
    if (!v('a1') || !v('a2')) {
      alert('Indique o código e o título.');
      return;
    }
    if (!v('a3')) {
      alert('Escolha o Tipo do documento.');
      $('#a3').focus();
      return;
    }
    if (!v('a8')) {
      alert('Escolha o Responsável do documento.');
      $('#a8').focus();
      return;
    }
    if (!v('a5')) {
      alert('Indique a Versão do documento.');
      $('#a5').focus();
      return;
    }
    lerResp('a8', d);
    Object.assign(d, {
      cod: v('a1'),
      tit: v('a2'),
      tipo: v('a3'),
      ver: v('a5'),
      est: v('a6'),
      apr: v('a7'),
      rev: v('a9'),
      lei: $('#alei') ? $('#alei').checked : !!d.lei,
      reqs: [...document.querySelectorAll('.rq:checked')].map(x => x.value)
    });
    d.files = cur;
    if (i < 0) S.docs.push(d);
    save().then(async ok => {
      if (!ok) return;
      try {
        for (const id of rm) await api('/api/ficheiros/' + id, { method: 'DELETE' });
        for (const f of pend)
          await api(
            '/api/ficheiros?doc=' +
              encodeURIComponent(d.id) +
              '&nome=' +
              encodeURIComponent(f.name) +
              '&tipo=' +
              encodeURIComponent(f.type || ''),
            { method: 'POST', body: f }
          );
      } catch (z) {
        alert('Erro nos ficheiros: ' + z.message);
      }
      await load();
    });
    $('#dlg').close();
  };
}

/** Lista de documentos: só falta ligar o botão «Novo documento» (o resto é da lista padrão). Chamada por bind() depois de cada render(). */
function ligarDocumentos() {
  if ($('#nd')) $('#nd').onclick = () => editDoc(-1);
}
