/* build:10 */
/* =====================================================================
   MÁQUINAS › CADASTROS — Materiais habituais, Unidades e as AÇÕES (cliques) dos cadastros, incluindo a edição em lote.
   (continuação de equip-cadastros.js; carrega logo a seguir, na mesma ordem em que o código já estava)
   ===================================================================== */
// ------------------------------------------------------------------ MATERIAIS HABITUAIS (por intervenção preventiva ou por equipamento)
const eqHabDe = (k, id) => (EQ.habituais || []).filter(h => (k === 'eq' ? h.eq === id : h.tp === id));
const eqHabTxt = h => {
  const m = EQ.materiais.find(x => x.id === h.mid);
  return m ? `${e(m.nome)} — ${eqNum(h.q)} ${e(eqUnRot(h.uid))}` : '(material apagado)';
};
/** Secção «Materiais habituais»: lista + linha para acrescentar. Grava logo (cada ação). */
function eqHabHtml(k, id, ger) {
  const L = eqHabDe(k, id),
    ms = eqMatsAtivos().sort((a, b) => eqNat(a.nome, b.nome));
  return modelo('maquinas/habituais', { texto: k === 'tp' ? 'Materiais que costumam ser usados nesta intervenção preventiva.' : 'Materiais que costumam ser usados neste equipamento.', linhas: L.map((h, i) => `<div class="eqr"><span class="g">${eqHabTxt(h)}</span>${ger ? `<button class="s" type="button" data-eq="hdel" data-k="${k}" data-x="${id}" data-i="${i}" title="Retirar">✕</button>` : ''}</div>`).join('') || '<p class="note">Nenhum.</p>', acrescentar: ger && ms.length ? `<div class="eqr hab-add"><select class="hm" style="flex:1;min-width:180px"><option value="">— material —</option>${ms.map(m => `<option value="${m.id}">${e(m.nome)}</option>`).join('')}</select><input class="hq" type="number" step="any" min="0" placeholder="Qtd" style="width:84px"><select class="hu" hidden></select><button class="s" type="button" data-eq="hadd" data-k="${k}" data-x="${id}">Acrescentar</button></div>` : '' });
}
async function eqHabGravar(k, id, linhas) {
  await jpost('/api/equip/habituais', 'PUT', { [k === 'eq' ? 'equipamentoId' : 'tipoId']: id, linhas });
  await carregarEqu();
  if (k === 'eq') eqFicha();
  else eqTipoForm(id);
}
/** Sugestões para uma intervenção: habituais do equipamento + das intervenções preventivas marcadas, somando repetidos. */
function eqSugestoes(eid, tipoIds) {
  const por = new Map();
  [...eqHabDe('eq', eid), ...(tipoIds || []).flatMap(t => eqHabDe('tp', t))].forEach(h => {
    const k = h.mid + ':' + h.uid;
    por.set(k, por.has(k) ? { ...por.get(k), q: por.get(k).q + h.q } : { ...h });
  });
  return [...por.values()].filter(h => EQ.materiais.find(m => m.id === h.mid && m.ativo));
}

// ------------------------------------------------------------------ FORNECEDORES
/* Fornecedores: lista padrão (LP). Os materiais escolhem o fornecedor desta lista (e a ficha do material tem um atalho «＋» para cadastrar um). */
LP.criar({
  id: 'for',
  ensina: { titulo: 'Ainda não há fornecedores', texto: 'Cadastre aqui os fornecedores e ligue-os aos materiais (no material, escolha o fornecedor e use «＋» para criar um novo sem sair da ficha).', novo: '[data-eq="cfnovo"]' },
  pg: 'eqfor',
  nome: 'Fornecedores',
  un: 'fornecedores',
  un1: 'fornecedor',
  busca: 'Pesquisar fornecedores (nome, NIF, contacto, telefone, e-mail)…',
  base: () => EQ.fornecedores || [],
  chave: f => f.id,
  pesq: f => [f.nome, f.nif, f.contacto, f.telefone, f.email, f.morada, f.obs].join(' '),
  abrir: f => eqForForm(f.id),
  acoes: () => (podeEq('mat') ? '<button class="p" data-eq="cfnovo">Novo fornecedor</button>' : ''),
  vazio: f => (f ? 'Nenhum fornecedor com estes filtros.' : 'Ainda não há fornecedores.'),
  pilulas: [
    ['todos', 'Todos', () => true],
    ['ativos', 'Ativos', f => f.ativo],
    ['inativos', 'Inativos', f => !f.ativo]
  ],
  ordem: L => L.sort((a, b) => eqNat(a.nome, b.nome)),
  colunas: {
    nome: { rot: 'Fornecedor', v: f => f.nome, cel: f => `<b>${e(f.nome)}</b>` },
    nif: { rot: 'NIF', v: f => f.nif, cel: f => e(f.nif) || '—' },
    contacto: { rot: 'Contacto', v: f => f.contacto, cel: f => e(f.contacto) || '—' },
    telefone: { rot: 'Telefone', v: f => f.telefone, cel: f => e(f.telefone) || '—' },
    email: { rot: 'E-mail', v: f => f.email, cel: f => (f.email ? `<a href="mailto:${e(f.email)}">${e(f.email)}</a>` : '—') },
    morada: { rot: 'Morada', v: f => f.morada, cel: f => `<span class="note">${e(f.morada) || '—'}</span>` },
    uso: { rot: 'Materiais', v: f => f.uso, cel: f => (f.uso ? f.uso + ' material(is)' : '—') },
    ativo: { rot: 'Estado', v: f => (f.ativo ? 'Ativo' : 'Inativo'), cel: f => `<span class="${f.ativo ? 'ok' : 'note'}">${f.ativo ? 'Ativo' : 'Inativo'}</span>` }
  },
  defeito: ['nome', 'nif', 'contacto', 'telefone', 'email', 'uso', 'ativo'],
  fixa: 'nome'
});
function eqForV() {
  return modelo('maquinas/fornecedores', { lista: LP.corpo('for') });
}
function eqForForm(id) {
  const f = id ? (EQ.fornecedores || []).find(x => x.id === id) : { nome: '', nif: '', contacto: '', telefone: '', email: '', morada: '', obs: '', ativo: true, uso: 0 },
    ger = podeEq('mat'),
    d = ger ? '' : ' disabled';
  if (!f) return;
  eqDlg(modelo('maquinas/fornecedor-form', { titulo: id ? e(f.nome) : 'Novo fornecedor', nome: e(f.nome), nif: e(f.nif), contacto: e(f.contacto), telefone: e(f.telefone), email: e(f.email), morada: e(f.morada), obs: e(f.obs), desativar: d, campoEstado: sel('Estado', 'fo8', f.ativo ? '1' : '0', [['1', 'Ativo'], ['0', 'Inativo (deixa de poder ser escolhido nos materiais)']]), aviso: id ? `<p class="note">${f.uso ? 'Ligado a ' + f.uso + ' material(is). ' : 'Ainda não está ligado a nenhum material. '}Um fornecedor já ligado a materiais não se apaga: ponha-o Inativo. ${aud(f)}</p>` : '', botaoGuardar: ger ? `<button class="p" data-eq="cfsv" data-x="${id || ''}">Guardar</button>` : '', rotuloCancelar: ger ? 'Cancelar' : 'Fechar', botaoApagar: ger && id ? `<button class="s" data-eq="cfdel" data-x="${id}">Apagar</button>` : '' }));
  if (!ger) document.querySelectorAll('#dlg select, #dlg input, #dlg textarea').forEach(x => (x.disabled = true));
}

// ------------------------------------------------------------------ UNIDADES
/* Unidades de medida: lista padrão (LP). */
LP.criar({
  id: 'un',
  ensina: { titulo: 'Ainda não há unidades', texto: 'As unidades (un, l, kg, caixa…) medem o stock dos materiais. Crie as que usa para poder criar materiais.', novo: '[data-eq="cunovo"]' },
  pg: 'equn',
  nome: 'Unidades_de_medida',
  un: 'unidades',
  un1: 'unidade',
  busca: 'Pesquisar unidades…',
  base: () => EQ.unidades,
  chave: u => u.id,
  pesq: u => [u.nome, u.sigla].join(' '),
  abrir: u => eqUnForm(u.id),
  acoes: () => (podeEq('un') ? '<button class="p" data-eq="cunovo">Nova unidade</button>' : ''),
  vazio: f => (f ? 'Nenhuma unidade com estes filtros.' : 'Ainda não há unidades.'),
  pilulas: [
    ['todas', 'Todas', () => true],
    ['ativas', 'Ativas', u => u.ativo],
    ['inativas', 'Inativas', u => !u.ativo]
  ],
  ordem: L => L.sort((a, b) => eqNat(a.nome, b.nome)),
  colunas: {
    nome: { rot: 'Unidade', v: u => u.nome, cel: u => `<b>${e(u.nome)}</b>` },
    sigla: { rot: 'Abreviatura', v: u => u.sigla, cel: u => e(u.sigla) },
    uso: { rot: 'Em uso', v: u => u.uso, cel: u => (u.uso ? u.uso + ' material(is)/conversão(ões)' : '—') },
    ativo: { rot: 'Estado', v: u => (u.ativo ? 'Ativa' : 'Inativa'), cel: u => `<span class="${u.ativo ? 'ok' : 'note'}">${u.ativo ? 'Ativa' : 'Inativa'}</span>` }
  },
  defeito: ['nome', 'sigla', 'uso', 'ativo'],
  fixa: 'nome'
});
function eqUnV() {
  return modelo('maquinas/unidades', { lista: LP.corpo('un') });
}
function eqUnForm(id) {
  const u = id ? eqUn(id) : { nome: '', sigla: '', ativo: true, uso: 0 },
    ger = podeEq('un'),
    d = ger ? '' : ' disabled';
  eqDlg(modelo('maquinas/unidade-form', { titulo: id ? e(u.nome) : 'Nova unidade', nome: e(u.nome), desativar: d, sigla: e(u.sigla), campoEstado: sel('Estado', 'un3', u.ativo ? '1' : '0', [['1', 'Ativa'], ['0', 'Inativa']]), aviso: id ? `<p class="note">Em uso em ${u.uso} material(is)/conversão(ões). Se mudar o nome ou a abreviatura, os materiais acompanham.</p>` : '', botaoGuardar: ger ? `<button class="p" data-eq="cusv" data-x="${id || ''}">Guardar</button>` : '', rotuloCancelar: ger ? 'Cancelar' : 'Fechar', botaoApagar: ger && id ? `<button class="s" data-eq="cudel" data-x="${id}">Apagar</button>` : '' }));
  if (!ger) document.querySelectorAll('#dlg select, #dlg input').forEach(x => (x.disabled = true));
}

// ------------------------------------------------------------------ AÇÕES
document.addEventListener('click', async ev => {
  const t = ev.target.closest('[data-eq]');
  if (!t || !EQ || EQ.erro || t.matches('input,select,textarea')) return;
  const a = t.dataset.eq,
    id = +t.dataset.x || 0;
  if (!/^(cm|cu|cv|cf|cp|ct|h(add|del)|mv|co)/.test(a)) return;
  try {
    if (a === 'cmsec') {
      EQS.cms = t.dataset.x;
      eqRepintar();
    } else if (a === 'cmgfg') eqGfForm('g', 0, 0, t.dataset.c);
    else if (a === 'cmgfe') eqGfForm('g', id, 0, t.dataset.c);
    else if (a === 'cmgfn') eqGfForm('f', 0, id, t.dataset.c);
    else if (a === 'cmgff') eqGfForm('f', id, 0, t.dataset.c);
    else if (a === 'cmgfsv') {
      const g = EQS.gf,
        corpo = { nome: $('#gf1').value, ativo: $('#gf2').value === '1' };
      if (g.tipo === 'f') corpo.grupoId = g.grupoId;
      await jpost('/api/equip/' + EQ_GF[g.cat || 'm'].rota[g.tipo === 'g' ? 0 : 1] + (g.id ? '/' + g.id : ''), g.id ? 'PUT' : 'POST', corpo);
      $('#dlg').close();
      await eqAtualizar();
    } else if (a === 'cmgfx') {
      const g = EQS.gf;
      if (await confirmar(g.tipo === 'g' ? 'Apagar esta família?' : 'Apagar este grupo?', { ok: 'Apagar' })) {
        await api('/api/equip/' + EQ_GF[g.cat || 'm'].rota[g.tipo === 'g' ? 0 : 1] + '/' + g.id, { method: 'DELETE' });
        $('#dlg').close();
        await eqAtualizar();
      }
    } else if (a === 'cmxls') eqMatExportar();
    else if (a === 'coxls') eqConsExportar();
    else if (a === 'cment') eqMovForm(id, 'entrada');
    else if (a === 'cmajs') eqMovForm(id, 'ajuste');
    else if (a === 'cmmv') {
      const tipo = t.dataset.t,
        q = $('#mv1').value;
      if (q === '') return ($('#em').textContent = tipo === 'entrada' ? 'Indique a quantidade que entrou.' : 'Indique o stock contado.');
      const r = await jpost('/api/equip/materiais/' + id + '/movimento', 'POST', { tipo, q, uid: +$('#mv2').value, custo: tipo === 'entrada' ? $('#mv3').value : '', motivo: $('#mv4').value });
      await carregarEqu();
      toast((tipo === 'entrada' ? 'Entrada registada' : 'Stock ajustado') + '. Stock atual: ' + eqNum(r.saldo) + '.', 'info');
      eqMatForm(id);
      if (emEqu()) eqRepintar();
    } else if (a === 'mvver') eqMovDetalhe(id);
    else if (a === 'mvnovo') eqNovoMov(0);
    else if (a === 'mvsv') await eqNovoMovGuardar();
    else if (a === 'mvdet') eqMovDetalhe(id);
    else if (a === 'mvest') eqMovEstornar(id);
    else if (a === 'mvcanc') eqMovEstornar(id, 'cancelamento');
    else if (a === 'mvapg') eqMovApagar(id);
    else if (a === 'mvapggo') await eqMovApagarGo(id, t.dataset.c === '1');
    else if (a === 'mvestgo') await eqMovEstornarGo(id);
    else if (a === 'mvfdel') {
      if (await confirmar('Apagar este anexo? Vai para a Reciclagem.', { ok: 'Apagar' })) {
        await api('/api/equip/movfich/' + id, { method: 'DELETE' });
        await eqAtualizar();
        await eqMovCarregar();
        eqMovDetalhe(+t.dataset.m);
      }
    } else if (a === 'cpreco') eqPrecos(id);
    else if (a === 'ctapl') eqContAplicar();
    else if (a === 'ctgo') await eqContAplicarGo();
    else if (a === 'ctlimpar') {
      EQS.ct = { q: {}, obs: '' };
      eqRepintar();
    } else if (a === 'hadd') {
      const k = t.dataset.k,
        box = t.closest('.hab-add'),
        mid = +box.querySelector('.hm').value,
        q = +box.querySelector('.hq').value;
      if (!mid || !(q > 0)) return eqMsg('Escolha o material e uma quantidade maior que zero.');
      const L = eqHabDe(k, id).map(h => ({ mid: h.mid, q: h.q, uid: h.uid }));
      L.push({ mid, q, uid: +box.querySelector('.hu').value || EQ.materiais.find(m => m.id === mid).unId });
      await eqHabGravar(k, id, L);
    } else if (a === 'hdel') {
      const k = t.dataset.k;
      await eqHabGravar(
        k,
        id,
        eqHabDe(k, id)
          .filter((h, i) => i !== +t.dataset.i)
          .map(h => ({ mid: h.mid, q: h.q, uid: h.uid }))
      );
    } else if (a === 'cmnovo') eqMatForm(0);
    else if (a === 'cmed') {
      EQS.mvVolta = eqMovAbertoId(); // dentro do detalhe de um movimento: ao fechar o material, volta ao movimento
      eqMatForm(id);
    }
    else if (a === 'cfnovo') eqForForm(0);
    else if (a === 'cfed') {
      EQS.mvVolta = eqMovAbertoId();
      eqForForm(id);
    }
    else if (a === 'cfmini') {
      $('#mt-fn').hidden = false;
      $('#fn1').focus();
    } else if (a === 'cfmx') $('#mt-fn').hidden = true;
    else if (a === 'cfmsv') {
      // atalho no material: cadastra o fornecedor e deixa-o escolhido, sem fechar nem perder o que já foi escrito no material
      try {
        const r = await jpost('/api/equip/fornecedores', 'POST', { nome: $('#fn1').value, telefone: $('#fn2').value, email: $('#fn3').value, contacto: $('#fn4').value, ativo: true });
        await carregarEqu();
        $('#mt11').innerHTML = eqOptsFornecedor(r.id, '');
        $('#mt-fn').hidden = true;
        ['#fn1', '#fn2', '#fn3', '#fn4'].forEach(s => ($(s).value = ''));
        toast('Fornecedor cadastrado e escolhido.', 'info');
      } catch (z) {
        if (z.status !== 401) $('#fn-m').textContent = z.message;
      }
    } else if (a === 'cfsv') {
      await jpost(id ? '/api/equip/fornecedores/' + id : '/api/equip/fornecedores', id ? 'PUT' : 'POST', { nome: $('#fo1').value, nif: $('#fo2').value, contacto: $('#fo3').value, telefone: $('#fo4').value, email: $('#fo5').value, morada: $('#fo6').value, obs: $('#fo7').value, ativo: $('#fo8').value === '1' });
      $('#dlg').close();
      await eqAtualizar();
    } else if (a === 'cfdel') {
      if (await confirmar('Apagar este fornecedor? Vai para a Reciclagem.', { ok: 'Apagar' })) {
        await api('/api/equip/fornecedores/' + id, { method: 'DELETE' });
        $('#dlg').close();
        await eqAtualizar();
      }
    } else if (a === 'cunovo') eqUnForm(0);
    else if (a === 'cued') eqUnForm(id);
    else if (a === 'cvadd') {
      const b = +$('#mt2').value;
      $('#mt-cv').insertAdjacentHTML('beforeend', eqConvRow(b, null));
    } else if (a === 'cvx') t.closest('.cvr').remove();
    else if (a === 'cmsv') {
      const conv = [...document.querySelectorAll('#mt-cv .cvr')].map(r => ({ unId: +r.querySelector('.cvu').value, fator: +r.querySelector('.cvf').value }));
      const corpo = {
        nome: $('#mt1').value, unId: +$('#mt2').value, qtd: $('#mt3').value, ativo: $('#mt4').value === '1', obs: $('#mt5').value, conv,
        codigo: $('#mt6').value, grupo: $('#mt7').value, familia: $('#mt8').value, custo: $('#mt10').value, local: $('#mt12').value
      };
      const so = $('#mt11').selectedOptions[0];
      if (!(so && so.dataset.legado)) corpo.fornecedorId = $('#mt11').value || null; // «não cadastrado» (nome antigo em texto) fica como está até escolher um do cadastro
      await jpost(id ? '/api/equip/materiais/' + id : '/api/equip/materiais', id ? 'PUT' : 'POST', corpo);
      $('#dlg').close();
      await eqAtualizar();
    } else if (a === 'cmdel') {
      if (await confirmar('Apagar este material? O histórico das intervenções mantém o nome e as quantidades usadas.', { ok: 'Apagar' })) {
        await api('/api/equip/materiais/' + id, { method: 'DELETE' });
        $('#dlg').close();
        await eqAtualizar();
      }
    } else if (a === 'cusv') {
      await jpost(id ? '/api/equip/unidades/' + id : '/api/equip/unidades', id ? 'PUT' : 'POST', { nome: $('#un1').value, sigla: $('#un2').value, ativo: $('#un3').value === '1' });
      $('#dlg').close();
      await eqAtualizar();
    } else if (a === 'cudel') {
      if (await confirmar('Apagar esta unidade?', { ok: 'Apagar' })) {
        await api('/api/equip/unidades/' + id, { method: 'DELETE' });
        $('#dlg').close();
        await eqAtualizar();
      }
    }
  } catch (z) {
    if (z.status === 401) return;
    if ($('#em') && $('#dlg').open) $('#em').textContent = z.message;
    else toast(z.message, 'erro');
  }
});
document.addEventListener('input', ev => {
  const x = ev.target;
  if (!EQ) return;
  if (x.id === 'mn2' || x.id === 'mn5') return eqNovoMovAtualizar(false); // total da linha em tempo real
  if (x.dataset?.eq === 'ctq') eqCtEditar(+x.dataset.x, x.value);
  else if (x.id === 'mt7') {
    const dl = $('#mt-fl');
    if (dl) dl.innerHTML = eqFamilias(x.value.trim()).map(g => `<option value="${e(g)}">`).join('');
  }
});
document.addEventListener('change', async ev => {
  const x = ev.target;
  const a = x.dataset?.eq;
  if (!EQ) return;
  if (x.id === 'mt7') {
    $('#mt8').innerHTML = eqOptsFamilia(x.value, ''); // os grupos são os da família escolhida
  } else if (x.id === 'mn0' || x.id === 'mn1' || x.id === 'mn6') eqNovoMovAtualizar(x.id === 'mn1');
  else if (a === 'mvfin') {
    // anexar ficheiros a um movimento já registado
    const mid = +x.dataset.x;
    try {
      await eqMovAnexar(mid, x.files);
      await eqAtualizar();
      await eqMovCarregar();
      eqMovDetalhe(mid);
    } catch (z) {
      toast(z.message, 'erro');
    }
  } else if (/^co(d|a|ag|gr|fa|mt|eq)$/.test(a || '')) {
    const o = eqCoEst();
    o[{ cod: 'de', coa: 'ate', coag: 'agrupar', cogr: 'grupo', cofa: 'familia', comt: 'mat', coeq: 'eq' }[a]] = x.value;
    if (a === 'cogr') o.familia = '';
    eqConsCarregar();
  } else if (x.classList?.contains('hm')) {
    const m = EQ.materiais.find(y => y.id === +x.value),
      u = x.closest('.hab-add').querySelector('.hu');
    u.hidden = !m || !m.conv.length;
    u.innerHTML = m ? eqUnsMat(m).map(v => `<option value="${v.id}">${e(v.rot)}</option>`).join('') : '';
  } else if (x.id === 'mt2') document.querySelectorAll('#mt-cv .cvb').forEach(s => (s.textContent = eqUnRot(+x.value)));
});

/* ---------- edição em lote dos materiais selecionados ---------- */
function eqLoteMateriais() {
  const n = LP.est.mat.sel.size,
    it = (k, rot, html) => `<div class="lote-it" data-k="${k}"><label class="chk"><input type="checkbox" class="lote-on"> ${rot}</label><div class="lote-val">${html}</div></div>`;
  eqDlg(modelo('maquinas/materiais-lote', { nSelecionados: n, campoGrupo: it('grupo', 'Família e grupo', `<select data-v="grupo" id="lt-g">${eqOptsGrupo('')}</select><select data-v="familia" id="lt-f">${eqOptsFamilia('', '')}</select>`), campoFornecedor: it('fornecedorId', 'Fornecedor', `<select data-v>${eqOptsFornecedor(null, '').replace(/ selected/g, '')}</select>`), campoLocal: it('local', 'Localização', '<input data-v maxlength="100">'), campoEstado: it('ativo', 'Estado', '<select data-v><option value="1">Ativo</option><option value="0">Inativo</option></select>') }));
  $('#lt-g').onchange = ev => ($('#lt-f').innerHTML = eqOptsFamilia(ev.target.value, ''));
}
async function eqLoteAplicar() {
  const campos = {};
  document.querySelectorAll('#dlg .lote-it').forEach(r => {
    if (!r.querySelector('.lote-on').checked) return;
    const k = r.dataset.k;
    if (k === 'grupo') {
      campos.grupo = r.querySelector('[data-v=grupo]').value;
      campos.familia = r.querySelector('[data-v=familia]').value;
    } else if (k === 'ativo') campos.ativo = r.querySelector('[data-v]').value === '1';
    else campos[k] = r.querySelector('[data-v]').value;
  });
  if (!Object.keys(campos).length) return eqMsg('Marque pelo menos um campo para alterar.');
  try {
    const res = await jpost('/api/equip/materiais', 'POST', { lote: true, ids: [...LP.est.mat.sel].map(Number), campos });
    $('#dlg').close();
    LP.est.mat.sel.clear();
    await eqAtualizar();
    toast(res.alterados + ' material(is) atualizado(s)' + (res.erros.length ? '. Não alterados: ' + res.erros.join(' | ') : '.'), res.erros.length ? 'erro' : 'ok');
  } catch (x) {
    eqErro(x);
  }
}

// Enter numa linha de movimento (já com foco) abre os detalhes, como o clique
document.addEventListener('keydown', ev => {
  const t = ev.key === 'Enter' && ev.target.closest?.('tr[data-eq="mvver"]');
  if (t && EQ) eqMovDetalhe(+t.dataset.x);
});
