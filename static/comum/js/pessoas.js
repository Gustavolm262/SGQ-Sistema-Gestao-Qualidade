/* build:18 */
/* =====================================================================
   CONFIGURAÇÕES › PESSOAS — cadastro de pessoas e escolha de responsáveis nos formulários.
   ===================================================================== */

/** Lista de escolha de responsável a partir das Pessoas (começa em branco). */
/** Pessoas que podem ser escolhidas numa secção (doc, maq, rmm, sol, est, orc, aud): as ativas dos setores marcados como visíveis nela
 *  (sem setores cadastrados, todas as ativas). A pessoa já escolhida (manter) aparece sempre. */
function pessoasSecao(sec, manter) {
  const k = { doc: 'visDoc', maq: 'visMaq', rmm: 'visRmm', sol: 'visSol', est: 'visEst', orc: 'visOrc', aud: 'visAud' }[sec],
    ids = new Set(SETORES.filter(s => s.ativo && s[k]).map(s => s.id));
  return P.filter(p => p.id === manter || (p.ativo && (!SETORES.length || ids.has(p.setorId))));
}

function selResp(l, id, x, w) {
  const atual = x.respId ? 'p' + x.respId : x.resp ? 't' : '';
  const o = [['', '']].concat(
    pessoasSecao('doc', x.respId).map(p => [
      'p' + p.id,
      p.nome + (p.setor ? ' · ' + p.setor : '')
    ])
  );
  if (atual === 't') o.push(['t', x.resp + ' (texto antigo)']);
  return sel(l, id, atual, o, w);
}

/** Lê a pessoa escolhida em selResp e guarda-a no documento/tarefa. */
function lerResp(id, x) {
  const v = $('#' + id).value;
  if (v[0] === 'p') {
    const p = P.find(q => 'p' + q.id === v);
    x.respId = p.id;
    x.resp = p.nome;
  } else if (v === 't') {
    x.respId = null;
  } else {
    x.respId = null;
    x.resp = '';
  }
}

const chaves = () => [...new Set(P.flatMap(p => Object.keys(p.extra || {})))].sort();

/* ---------- edição em lote (as caixas de seleção são as da lista padrão: LP.est.pessoas.sel) ---------- */
const pessoasSel = () => [...LP.est.pessoas.sel].map(Number);
document.addEventListener('click', ev => {
  if (ev.target.closest('[data-lpx=plote]')) editarLotePessoas();
});
/** Janela da edição em lote: marca-se cada campo a alterar e o valor que fica em todas as pessoas selecionadas. */
function editarLotePessoas() {
  dlgMod = 'cfg:pessoas';
  const n = pessoasSel().length,
    linha = (k, rot, html) => `<div class="lote-it" data-k="${k}"><label class="chk"><input type="checkbox" class="lote-on"> ${rot}</label><div class="lote-val">${html}</div></div>`;
  $('#dlg').innerHTML = modelo('comum/editar-lote-pessoas', { nSelecionados: n, linha: linha('setorId', 'Setor', `<select data-v>${[['', '— sem setor —']].concat(SETORES.filter(s => s.ativo).map(s => [String(s.id), s.nome])).map(([v, l]) => `<option value="${e(v)}">${e(l)}</option>`).join('')}</select>`), linhaCargo: linha('cargo', 'Cargo', '<input data-v maxlength="80">'), linhaEstado: linha('ativo', 'Estado', '<select data-v><option value="1">Ativa</option><option value="0">Inativa</option></select>'), linhaObs: linha('obs', 'Observações (substitui o texto)', '<input data-v maxlength="1000">'), linhaExtra: linha('extra', 'Campo adicional', `<input data-v="k" list="dlk2" placeholder="Campo (ex.: Telefone)"><input data-v="v" placeholder="Valor (em branco remove o campo)"><datalist id="dlk2">${chaves().map(x => `<option value="${e(x)}">`).join('')}</datalist>`) });
  abrirDialogo();
  $('#lt-cx').onclick = () => $('#dlg').close();
  $('#lt-ok').onclick = async () => {
    const campos = {};
    document.querySelectorAll('#dlg .lote-it').forEach(r => {
      if (!r.querySelector('.lote-on').checked) return;
      const v = k => (r.querySelector(`[data-v="${k}"]`) || {}).value; // data-v sem valor = campo único
      const k = r.dataset.k;
      if (k === 'setorId') campos.setorId = v('') === '' ? null : +v('');
      else if (k === 'ativo') campos.ativo = v('') === '1';
      else if (k === 'extra') ((campos.extra_chave = v('k')), (campos.extra_valor = v('v')));
      else campos[k] = r.querySelector('[data-v]').value;
    });
    if (!Object.keys(campos).length) return ($('#em').textContent = 'Marque pelo menos um campo para alterar.');
    try {
      const r = await jpost('/api/pessoas/lote', 'POST', { ids: pessoasSel(), campos });
      const res = typeof r.json === 'function' ? await r.json() : r;
      $('#dlg').close();
      LP.est.pessoas.sel.clear();
      await load();
      toast(res.alterados + ' pessoa(s) atualizada(s)' + (res.erros && res.erros.length ? '. Não alteradas: ' + res.erros.join(' | ') : '.'), res.erros && res.erros.length ? 'erro' : 'ok');
    } catch (x) {
      $('#em').textContent = x.message;
    }
  };
}

/* ---------- lista de Pessoas: a lista padrão (LP) ---------- */
const falta = (v, t) => (v ? e(v) : `<span class="bad" title="${t}">falta</span>`);
/** Colunas da lista (as «Outros dados» variam com o que as pessoas têm preenchido). */
function pColunas() {
  const chaves = [...new Set(P.flatMap(p => Object.keys(p.extra || {})))].sort((a, b) => a.localeCompare(b, 'pt'));
  const c = {
    codigo: { rot: 'Código', v: p => p.codigo || '', cel: p => falta(p.codigo, 'Falta o código: abra a pessoa e preencha') },
    nome: { rot: 'Nome', v: p => p.nome, cel: p => `${e(p.nome)}${p.obs ? ` <span class="note" title="${e(p.obs)}">📝</span>` : ''}` },
    cargo: { rot: 'Cargo', v: p => p.cargo || '', cel: p => falta(p.cargo, 'Falta o cargo: abra a pessoa e preencha') },
    setor: { rot: 'Setor', v: p => p.setor || '', cel: p => (p.setor ? tagArea(p.setor) : '—') },
    numSoldador: { rot: 'Nº de soldador', v: p => p.numSoldador || '', cel: p => e(p.numSoldador) || '—' },
    email: { rot: 'E-mail', v: p => p.email || '', cel: p => e(p.email) || '—' },
    extra: { rot: 'Outros dados (todos)', cel: p => Object.entries(p.extra || {}).map(([k, v]) => `<span class="tag">${e(k)}: ${e(v)}</span>`).join('') || '—' },
    obs: { rot: 'Observações', v: p => p.obs || '', cel: p => e(p.obs) || '—' },
    utilizador: { rot: 'Utilizador', v: p => p.utilizador || '', cel: p => e(p.utilizador) || '—' },
    ultimo: { rot: 'Último acesso', v: p => ultimoAcessoDe(p) || '', cel: p => { const v = ultimoAcessoDe(p); return v === null ? '…' : v ? dt(v) : p.utilizador ? 'Nunca entrou' : '—'; } },
    ativo: { rot: 'Estado', v: p => (p.ativo ? 'Ativa' : 'Inativa'), cel: p => `<span class="${p.ativo ? 'ok' : 'note'}">${p.ativo ? 'Ativa' : 'Inativa'}</span>` }
  };
  chaves.forEach(k => (c['x:' + k] = { rot: 'Outro dado: ' + k, v: p => (p.extra || {})[k] || '', cel: p => e((p.extra || {})[k]) || '—' }));
  return c;
}
/* ordem: sem código primeiro (por nome), depois por código — os numéricos do menor para o maior, e os com letras a seguir */
const ordemPessoas = L =>
  L.sort((A, B) => {
    const ca = (A.codigo || '').trim(), cb = (B.codigo || '').trim();
    if (!ca || !cb) return ca === cb ? A.nome.localeCompare(B.nome, 'pt') : ca ? 1 : -1;
    const na = /^\d+$/.test(ca), nb = /^\d+$/.test(cb);
    if (na && nb) return +ca - +cb || ca.localeCompare(cb);
    if (na !== nb) return na ? -1 : 1;
    return ca.localeCompare(cb, 'pt', { numeric: true });
  });
LP.criar({
  id: 'pessoas',
  ensina: { titulo: 'Ainda não há pessoas', texto: 'As pessoas ativas aparecem nos campos de responsável de todo o programa. Crie a primeira ou importe a lista a partir de Excel.', novo: '#np' },
  pg: 'pes',
  nome: 'Pessoas',
  un: 'pessoas',
  un1: 'pessoa',
  busca: 'Pesquisar (código, nome, cargo, setor, e-mail…)',
  base: () => P,
  chave: p => p.id,
  pesq: p => [p.codigo, p.nome, p.cargo, p.setor, p.email, p.obs, p.utilizador, ...Object.values(p.extra || {})].join(' '),
  abrir: p => editPessoa(P.indexOf(p)),
  acoes: () => `${podeEditarCfg('pessoas') ? '<button class="p" id="np">Nova pessoa</button>' : ''}${botaoImportar('pessoas')}`,
  selExtra: () => (podeEditarCfg('pessoas') ? '<button class="p" data-lpx="plote">✎ Editar selecionadas</button>' : ''),
  vazio: f => (f || P.length ? 'Nenhuma pessoa encontrada.' : 'Ainda não há pessoas registadas.'),
  pilulas: [['', 'Todas', () => true], ['a', 'Ativas', p => p.ativo], ['i', 'Inativas', p => !p.ativo], ['u', 'Sem utilizador', p => !p.utilizador]],
  ordem: ordemPessoas,
  colunas: pColunas,
  defeito: () => ['codigo', 'nome', 'cargo', 'setor', 'email', 'extra', 'utilizador', 'ultimo', 'ativo'],
  fixa: 'nome'
});

/** Desenha a lista de Pessoas. */
function vPes() {
  return modelo('comum/v-pes', { resumo: `${P.length} pessoas, ${P.filter(p => p.ativo).length} ativas. As pessoas ativas aparecem nos campos de responsável.`, lista: LP.corpo('pessoas') });
}

/** Código sugerido para uma pessoa nova: o último código numérico em uso + 1. */
function proximoCodigoPessoa() {
  const n = P.map(x => x.codigo).filter(c => /^\d{1,9}$/.test(c || '')).map(Number);
  return String((n.length ? Math.max(...n) : 0) + 1);
}

/** Último acesso da pessoa (vem da lista de utilizadores; só quem pode ver utilizadores a carrega). null = a carregar, '' = sem dado. */
function ultimoAcessoDe(p) {
  if (!p.utilizador) return '';
  if (!(U.papel === 'admin' || (U.permissoes && U.permissoes.acessoUtilizadores))) return '';
  if (UL === null) {
    if (!ultimoAcessoDe.pedido) {
      ultimoAcessoDe.pedido = true;
      api('/api/utilizadores').then(r => r.json()).then(l => { UL = l; ultimoAcessoDe.pedido = false; if (emCfg('pes')) render(); }).catch(() => (ultimoAcessoDe.pedido = false));
    }
    return null;
  }
  const u = UL.find(x => x.username === p.utilizador);
  return u ? u.ultimoLogin || '' : '';
}

/** Formulário de criar/editar uma pessoa. */
/** True se o setor está marcado para a Soldadura (as pessoas desse setor têm «Nº de soldador»). */
const soldSetor = id => !!id && SETORES.some(s => s.id === id && s.visSol);
function editPessoa(i) {
  dlgMod = 'cfg:pessoas';
  const p = i < 0 ? { codigo: proximoCodigoPessoa(), cargo: '', obs: '', nome: '', setor: '', setorId: null, email: '', ativo: true, extra: {} } : P[i];
  let ex = Object.entries(p.extra || {});
  $('#dlg').innerHTML = modelo('comum/edit-pessoa-2', { titulo: i < 0 ? 'Nova pessoa' : e(p.nome), campoCodigo: fld('Código *', 'c5', p.codigo || ''), campoNome: fld('Nome *', 'c1', p.nome), campoCargo: fld('Cargo *', 'c6', p.cargo || ''), campoSoldador: `<div id="c9w" style="display:${soldSetor(p.setorId) ? 'contents' : 'none'}">${fld('Nº de soldador', 'c9', p.numSoldador || '')}</div>`, campoSetor: sel('Setor', 'c2', p.setorId ? String(p.setorId) : '', [['', '— sem setor —']].concat(SETORES.filter(s => s.ativo || s.id === p.setorId).map(s => [String(s.id), s.nome]))), campoEmail: fld('E-mail', 'c8', p.email || '', 'email'), campoEstado: sel('Estado', 'c3', p.ativo ? '1' : '0', [
   ['1', 'Ativa'],
   ['0', 'Inativa']
 ]), obs: e(p.obs || ''), dicaCodigo: i < 0 ? 'O código sugerido é o seguinte ao último em uso; pode alterá-lo.' : '', chaves: chaves()
   .map(x => `<option value="${e(x)}">`)
   .join(''), auditoria: i < 0 ? '' : `<p class="note">${aud(p)}</p>`, botaoApagar: i >= 0 && podeEditarCfg('pessoas') ? '<button class="s" id="dl">Apagar</button>' : '' });
  const lerEx = () => {
    ex = [...document.querySelectorAll('#ex .kv')].map(r => [r.children[0].value, r.children[1].value]);
  };
  const dx = () => {
    $('#ex').innerHTML = ex
      .map(
        ([k, v], n) =>
          modelo('comum/edit-pessoa', { campo: e(k), valor: e(v), indice: n })
      )
      .join('');
    $('#ex')
      .querySelectorAll('button')
      .forEach(
        b =>
          (b.onclick = () => {
            lerEx();
            ex.splice(+b.dataset.x, 1);
            dx();
          })
      );
  };
  dx();
  $('#ax').onclick = () => {
    lerEx();
    ex.push(['', '']);
    dx();
    const r = document.querySelectorAll('#ex .kv input');
    if (r.length > 1) r[r.length - 2].focus();
  };
  abrirDialogo();
  $('#c2').addEventListener('change', () => ($('#c9w').style.display = soldSetor(+$('#c2').value) ? 'contents' : 'none'));
  $('#cx').onclick = () => $('#dlg').close();
  $('#sv').onclick = async () => {
    lerEx();
    const nome = $('#c1').value.trim(),
      codigo = $('#c5').value.trim(),
      cargo = $('#c6').value.trim();
    if (!codigo || !nome || !cargo) {
      $('#em').textContent = !codigo ? 'Indique o código.' : !nome ? 'Indique o nome.' : 'Indique o cargo.';
      return;
    }
    const extra = {};
    for (const [k, v] of ex) {
      const kk = k.trim();
      if (kk && v.trim()) extra[kk] = v.trim();
    }
    try {
      await jpost(i < 0 ? '/api/pessoas' : '/api/pessoas/' + p.id, i < 0 ? 'POST' : 'PUT', {
        nome,
        codigo,
        cargo,
        email: $('#c8').value.trim(),
        obs: $('#c7').value.trim(),
        setorId: $('#c2').value ? +$('#c2').value : null,
        numSoldador: soldSetor(+$('#c2').value) ? $('#c9').value.trim() : '',
        ativo: $('#c3').value === '1',
        extra
      });
      $('#dlg').close();
      await load();
    } catch (x) {
      $('#em').textContent = x.message;
    }
  };
  if ($('#dl'))
    $('#dl').onclick = async () => {
      if (
        !(await confirmar(
          'Apagar esta pessoa? Os documentos e tarefas onde aparece ficam com o nome em texto. Se só quer deixar de a usar, ponha-a Inativa.', { ok: 'Apagar' }
        ))
      )
        return;
      try {
        await api('/api/pessoas/' + p.id, { method: 'DELETE' });
        $('#dlg').close();
        await load();
      } catch (x) {
        $('#em').textContent = x.message;
      }
    };
}

/** Configurações: pessoas, utilizadores e auditoria. Chamada por bind() depois de cada render(). */
function ligarConfiguracoes() {
  const q = s => $(s);
  if (q('#np')) q('#np').onclick = () => editPessoa(-1);
  if (q('#ns')) q('#ns').onclick = () => editSetor(-1);
  if (q('#nu')) q('#nu').onclick = () => editUser(-1);
  if (q('#nrel')) q('#nrel').onclick = () => acessosRelatorio();
}
