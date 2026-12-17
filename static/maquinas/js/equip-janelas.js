/* build:16 */
/* Máquinas › Equipamentos: janelas, eventos e atualização automática.
   (continuação de equipamentos.js, separada para os ficheiros não ficarem enormes; carrega logo a seguir a ele). */
// ------------------------------------------------------------------ JANELAS
/** Mostra HTML numa janela (se já estiver aberta, só troca o conteúdo e mantém a posição). */
function eqDlg(html) {
  const d = $('#dlg'),
    pos = d.scrollTop;
  d.classList.add('eqw'); // janela larga (o plano e o histórico têm várias colunas)
  if (!d.dataset.eqw) {
    d.dataset.eqw = '1';
    d.addEventListener('close', () => {
      d.classList.remove('eqw');
      const v = EQS.mvVolta; // veio do detalhe de um movimento («Abrir material/fornecedor»): ao fechar, volta a esse movimento
      EQS.mvVolta = 0;
      if (v) setTimeout(() => eqMovDetalhe(v), 0);
    });
  }
  dlgMod = ''; // o modo «só consulta» do sistema esconderia o Relatório e os filtros: aqui os controlos de edição já só aparecem a quem pode
  d.innerHTML = html;
  if (d.open) {
    dlgMod = '';
    d.insertAdjacentHTML('afterbegin', '<button type="button" class="dlg-close" aria-label="Fechar" title="Fechar">×</button>');
    d.querySelector('.dlg-close').onclick = () => d.close();
    melhorarFicheiros(d);
    d.scrollTop = pos;
  } else abrirDialogo();
}
/** Reduz uma foto para no máximo 800 px (JPEG) antes de a enviar. */
async function eqRedim(f, max = 800) {
  const bm = await createImageBitmap(f),
    k = Math.min(1, max / Math.max(bm.width, bm.height)),
    cv = document.createElement('canvas');
  cv.width = Math.round(bm.width * k);
  cv.height = Math.round(bm.height * k);
  cv.getContext('2d').drawImage(bm, 0, 0, cv.width, cv.height);
  return new Promise(r => cv.toBlob(r, 'image/jpeg', 0.8));
}
const eqMsg = t => ($('#em') ? ($('#em').textContent = t) : toast(t, 'erro'));
const eqErro = x => eqMsg(x.message);

// --- equipamento: ficha, plano, folha de manutenção
function eqAbrir(id) {
  const m = eqEq(id);
  if (!m) return;
  EQS.ed = { id, L: m.plano.map(l => ({ ...l })), q: '' };
  eqFicha();
}
function eqFicha() {
  const w = EQS.ed,
    m = eqEq(w.id);
  if (!m) return $('#dlg').close();
  const ger = podeEq('equip'),
    usados = new Set(w.L.map(l => l.tipoId)),
    livres = EQ.tipos.filter(t => t.ativo && !usados.has(t.id)).sort((a, b) => eqNat(a.t, b.t)),
    outros = EQ.equipamentos.filter(x => x.id !== m.id && x.plano.length).sort((a, b) => eqNat(a.cod, b.cod));
  const hist = EQ.intervencoes.filter(i => i.eq === m.id && i.t1).sort((a, b) => eqMs(b.t0) - eqMs(a.t0)),
    anos = [...new Set(hist.map(i => i.dia.slice(0, 4)))],
    r = EQS.yr ? hist.filter(i => i.dia.startsWith(EQS.yr)) : hist,
    abertas = EQ.intervencoes.filter(i => i.eq === m.id && !i.t1),
    cor = EQ.intervencoes.filter(i => i.eq === m.id && i.x).sort((a, b) => eqMs(b.t0) - eqMs(a.t0));
  eqDlg(modelo('maquinas/equipamento-ficha', { referencia: e(eqRef(m)), tagInativo: m.ativo ? '' : '<span class="tag">Inativo</span>', avisoConsulta: podeEqu() ? '' : '<p class="ro-aviso">🔒 Só tem acesso de consulta: pode ver, mas não alterar.</p>', resumo: [m.marca, m.serie && 'N.º de série ' + m.serie, m.local].filter(Boolean).map(e).join(' · ') || 'Sem mais dados', areaTag: tagArea(m.area), responsavel: m.resp ? `<span class="tag">Responsável: ${e(m.resp)}</span>` : '', observacoes: m.obs ? `<p class="note">${e(m.obs)}</p>` : '', botoesDados: ger ? `<button class="s" data-eq="eddados" data-x="${m.id}">Editar dados</button><button class="s" data-eq="dupeq" data-x="${m.id}" title="Cria outro equipamento com estes dados e o mesmo plano de intervenções preventivas">⧉ Duplicar</button><label class="s eqlbl">📷 ${m.foto ? 'Trocar' : 'Adicionar'} foto<input type="file" accept="image/*" data-eq="foto" data-dz="1" hidden></label><label class="s eqlbl so-toque">📸 Tirar foto<input type="file" accept="image/*" capture="environment" data-eq="foto" data-dz="1" hidden></label>${m.foto ? '<button class="s" data-eq="fotox">Remover foto</button>' : ''}` : '', botoesExtra: podeEqu() && m.ativo ? `<button class="s" data-eq="xm" data-x="${m.id}">＋ Intervenção Corretiva</button>${m.plano.length ? `<button class="p" data-eq="run" data-x="${m.id}">Registar intervenção</button>` : ''}` : '', id: m.id, foto: m.foto ? `<a class="eqmini" href="${eqFoto(m)}" data-prev="1" data-nome="${e((m.cod || 'equipamento').replace(/[^\w.-]+/g, '_'))}.jpg" title="Clique para ampliar ou descarregar"><img src="${eqFoto(m)}" alt="Foto de ${e(m.cod)}"></a>` : '', emCurso: abertas.length ? `<p class="note">⏱ ${abertas.length} intervenção(ões) em curso neste equipamento.</p>` : '', thAcoes: ger ? '<th></th>' : '', linhasPlano: w.L.map((l, i) => {
   const st = eqSt(l);
   return ger
     ? `<tr><td class="eqpl-t">${e(eqTx(l.tipoId))}</td><td class="eqnum" data-l="Periodicidade"><input type="number" min="1" max="999" style="width:64px" data-eq="le" data-i="${i}" data-k="n" value="${l.n}"> <select data-eq="le" data-i="${i}" data-k="u">${Object.entries(EQ_UN).map(([k, t]) => `<option value="${k}"${l.u === k ? ' selected' : ''}>${t}</option>`).join('')}</select></td><td data-l="Última"><input type="date" data-eq="le" data-i="${i}" data-k="d" value="${e(l.d || '')}"></td><td class="nx" data-l="Próxima">${st.nx ? eqBd(st.s, fmt(st.nx)) : '—'}</td><td class="eqpl-x"><button class="s" data-eq="del" data-i="${i}" title="Retirar do plano">✕</button></td></tr>`
     : `<tr><td class="eqpl-t">${e(eqTx(l.tipoId))}</td><td data-l="Periodicidade">cada ${l.n} ${EQ_UN[l.u]}</td><td data-l="Última">${l.d ? fmt(l.d) : '—'}</td><td data-l="Próxima">${st.nx ? eqBd(st.s, fmt(st.nx)) : '—'}</td></tr>`;
 }).join('') || `<tr><td colspan="${ger ? 5 : 4}" class="note">Sem intervenções preventivas no plano.</td></tr>`, acrescentar: ger ? `<div class="bar" style="margin-top:8px"><select id="eq-av"><option value="">Acrescentar intervenção preventiva…</option>${livres.map(t => `<option value="${t.id}">${e(t.t)}</option>`).join('')}</select><button class="s" data-eq="adl">Acrescentar</button><span class="sp"></span>${outros.length ? `<select id="eq-cp"><option value="">Copiar plano de…</option>${outros.map(x => `<option value="${x.id}">${e(eqRef(x))}</option>`).join('')}</select><button class="s" data-eq="cpp" title="Acrescenta as intervenções preventivas do outro equipamento que faltam aqui (sem datas)">Copiar</button>` : ''}</div>
 <p class="note">As alterações ao plano só ficam guardadas com «Guardar plano».</p>` : '', habilitacoes: eqHabHtml('eq', m.id, ger), historico: m.hist && m.hist.length ? `<div class="tw"><table><tr><th>Intervenção preventiva</th><th>Data registada</th><th>Substituída por</th><th>Origem</th><th>Alterado por</th></tr>${m.hist.map(h => `<tr><td>${e(h.t)}</td><td>${fmt(h.d)}</td><td>${h.nova ? fmt(h.nova) : '—'}</td><td>${h.o === 'intervenção' ? 'Intervenção concluída' : 'Alteração no plano'}</td><td>${e(h.por)} <span class="note">· ${dt(h.em)}</span></td></tr>`).join('')}</table></div><p class="note">Sempre que a data da última intervenção preventiva muda, a anterior fica guardada aqui.</p>` : '<p class="note">Ainda sem alterações: quando a data da última intervenção preventiva mudar, a anterior fica guardada aqui.</p>', ficheiros: m.files.map(f => `<div class="eqr"><a href="${e(f.url)}" data-prev data-nome="${e(f.name)}" target="_blank" rel="noopener">${icoFicheiro(f.name)} ${e(f.name)}</a><span class="note">${e(f.por)} · ${dt(f.em)}</span>${ger ? `<button class="s" data-eq="anxx" data-x="${f.id}" title="Apagar ficheiro">✕</button>` : ''}</div>`).join('') || '<span class="note">Sem ficheiros.</span>', upload: podeEqu() ? '<input type="file" data-eq="anx" multiple>' : '', folha: hist.length ? `<div class="bar"><select data-eq="yr"><option value="">Todos os anos</option>${anos.map(y => `<option${EQS.yr === y ? ' selected' : ''}>${y}</option>`).join('')}</select><span class="note">${r.length} intervenções · ${eqFm(r.reduce((s, i) => s + i.secs, 0))}</span></div><div class="tw"><table><tr><th>Data</th><th>Quem</th><th>Intervenção</th><th>Tempo</th></tr>${r.map(i => `<tr><td>${fmt(i.ed)}</td><td>${e(i.quem)}</td><td>${eqIt(i)}${i.obs ? `<div class="note">${e(i.obs)}</div>` : ''}</td><td>${eqFm(i.secs)}</td></tr>`).join('')}</table></div>` : '<div class="note">Ainda sem intervenções registadas.</div>', historicoCorretivo: cor.length
      ? `<div class="note">${cor.length} intervenção(ões) corretiva(s) · ${eqFm(cor.reduce((s, i) => s + (i.t1 ? i.secs : 0), 0))} de tempo concluído</div><div class="tw"><table><tr><th>Data</th><th>Tipo</th><th>O que aconteceu / o que foi feito</th><th>Quem</th><th>Tempo</th><th></th></tr>${cor.map(i => `<tr><td>${fmt(i.ed)}</td><td>${e(i.tp || 'Corretiva')}</td><td>${e(i.desc)}${i.obs ? `<div class="note">${e(i.obs)}</div>` : ''}</td><td>${e(i.quem) || '—'}</td><td>${i.t1 ? eqFm(i.secs) : '⏱ em curso'}</td><td><button class="s" data-eq="idet" data-x="${i.id}">Ver</button></td></tr>`).join('')}</table></div><p class="note">Avarias, reparações e outras intervenções corretivas deste equipamento, da mais recente para a mais antiga.</p>`
      : '<p class="note">Ainda sem intervenções corretivas neste equipamento.</p>',
    historicoIntervencoes: eqHistSecao('equipamento', m.id), auditoria: aud(m), botaoGuardar: ger ? '<button class="p" data-eq="svp">Guardar plano</button>' : '' }));
}

function eqForm(id, dup) {
  // dup = id de um equipamento a duplicar: abre o formulário «novo» já preenchido (sem código, n.º de série nem foto); o plano é copiado ao guardar, sem datas
  const orig = dup ? eqEq(dup) : null;
  EQS.dup = orig ? { plano: orig.plano.map(l => ({ tipoId: l.tipoId, n: l.n, u: l.u, d: null })) } : null;
  const m = id
    ? eqEq(id)
    : orig
      ? { ...orig, cod: '', desc: (orig.desc || '') + ' (cópia)', serie: '', foto: '', ativo: true }
      : { cod: '', desc: '', marca: '', serie: '', local: '', obs: '', areaId: null, respId: null, ativo: true, foto: '' };
  EQS.nf = { blob: null, url: '', rem: false }; // foto escolhida neste formulário (só é enviada ao guardar)
  const pessoas = pessoasSecao('maq', m.respId);
  eqDlg(
    modelo('maquinas/equipamento-form', { titulo: id ? e(eqRef(m)) : orig ? 'Duplicar equipamento' : 'Novo equipamento', aviso: orig ? `<p class="note">Copia os dados e o plano de intervenções preventivas (sem datas) de ${e(eqRef(orig))}. Indique o novo código.</p>` : '', campoCodigo: fld('Código *', 'qe1', m.cod), campoNome: fld('Nome (descrição) *', 'qe2', m.desc, 'text', 'w'), campoMarca: fld('Marca', 'qe3', m.marca), campoSerie: fld('N.º de série', 'qe4', m.serie), campoLocal: fld('Localização', 'qe5', m.local), opcoesSetor: areasParaEscolha(m.area, 'maq').map(n => `<option value="${e(AREAS.find(a => a.nome === n).id)}"${m.areaId === AREAS.find(a => a.nome === n).id ? ' selected' : ''}>${e(n)}</option>`).join(''), opcoesResp: pessoas.map(p => `<option value="${p.id}"${m.respId === p.id ? ' selected' : ''}>${e(p.nome)}</option>`).join(''), campoEstado: sel('Estado', 'qe8', m.ativo ? '1' : '0', [['1', 'Ativo'], ['0', 'Inativo (deixa de gerar avisos e de aceitar intervenções)']]), obs: e(m.obs), foto: m.foto ? `<img class="eqph" src="${eqFoto(m)}" alt="">` : '<span class="eqph sem">Sem foto</span>', rotuloFoto: m.foto ? 'Trocar foto' : 'Escolher foto', ocultarRemover: m.foto ? '' : ' hidden', idx: id || '', acaoCancelar: id ? 'ed' : 'fechar', botaoApagar: id ? `<button class="s" data-eq="apagareq" data-x="${id}">Apagar</button>` : '' })
  );
}

// --- materiais
/** Linha de material: escolhe-se do cadastro (com a unidade ou uma conversão, ex.: caixa) ou «Outro» em texto livre (sem stock). */
const eqMatsAtivos = () => (EQ.materiais || []).filter(m => m.ativo);
const eqUnsMat = m => [{ id: m.unId, rot: eqUnRot(m.unId), f: 1 }].concat(m.conv.map(c => ({ id: c.unId, rot: eqUnRot(c.unId), f: c.fator })));
const eqMrow = () => {
  const L = eqMatsAtivos(),
    livre = `<input class="mn" list="eq-ml" placeholder="Material (ex.: Óleo hidráulico)" style="flex:1;min-width:150px"><select class="mu2">${['un', 'l', 'ml', 'kg', 'g', 'm'].map(u => `<option>${u}</option>`).join('')}</select>`;
  if (!L.length) return `<div class="eqr eqmr">${livre.replace('<select', '<input class="mq" type="number" step="any" min="0" placeholder="Qtd" style="width:84px"><select')}<button class="s" data-eq="rm" title="Retirar">✕</button></div>`;
  return `<div class="eqr eqmr"><select class="mm" style="flex:1;min-width:190px"><option value="">— escolha o material —</option>${L.map(m => `<option value="${m.id}">${e(m.nome)}</option>`).join('')}</select>
 <span class="mlv" hidden>${livre}</span><input class="mq" type="number" step="any" min="0" placeholder="Qtd" style="width:84px"><select class="mcu" hidden></select><span class="note mst"></span><button class="s" data-eq="rm" title="Retirar">✕</button></div>`;
};
/** Materiais habituais (do equipamento e das intervenções preventivas): um clique acrescenta a linha já preenchida. */
const eqSugHtml = sug =>
  sug && sug.length
    ? `<div class="eqr eqsug" style="flex-wrap:wrap;margin:6px 0"><span class="note">Habituais:</span>${sug.map(h => `<button class="s" type="button" data-eq="sug" data-m="${h.mid}" data-u="${h.uid}" data-q="${h.q}">＋ ${eqHabTxt(h)}</button>`).join('')}${sug.length > 1 ? '<button class="s" type="button" data-eq="sugall">Adicionar todos</button>' : ''}</div>`
    : '';
function eqSugAdd(btn) {
  const cont = $('#eq-mt'),
    vazias = [...cont.querySelectorAll('.eqmr')].filter(r => !(r.querySelector('.mm')?.value || r.querySelector('.mn')?.value));
  let r = vazias[0];
  if (!r) {
    cont.insertAdjacentHTML('beforeend', eqMrow());
    r = cont.lastElementChild;
  }
  const sm = r.querySelector('.mm');
  if (!sm) return;
  sm.value = btn.dataset.m;
  sm.dispatchEvent(new Event('change', { bubbles: true }));
  r.querySelector('.mcu').value = btn.dataset.u;
  r.querySelector('.mq').value = btn.dataset.q;
  $('#eq-nm').checked = false;
}
const eqMatUI = sug =>
  `<div class="eqcd" style="margin-top:10px"><b>Materiais utilizados *</b>${eqSugHtml(sug)}<datalist id="eq-ml">${[...new Set(EQ.intervencoes.flatMap(i => (i.mt || []).map(x => x.n)))].map(n => `<option value="${e(n)}">`).join('')}</datalist><div id="eq-mt">${eqMrow()}</div><div id="eq-mnx"></div><div class="eqr"><button class="s" data-eq="am">＋ Material</button>${podeEq('mat') ? '<button class="s" data-eq="mnx" title="Cadastrar um material novo sem sair desta janela">＋ Novo material (cadastro)</button>' : ''}<label class="ck"><input type="checkbox" id="eq-nm"> Não foi utilizado material</label></div></div>`;
document.addEventListener('change', ev => {
  const s = ev.target;
  if (!s.classList?.contains('mm')) return;
  const r = s.closest('.eqmr'),
    cu = r.querySelector('.mcu'),
    lv = r.querySelector('.mlv'),
    m = EQ.materiais.find(x => x.id === +s.value);
  lv.hidden = s.value !== 'x';
  cu.hidden = !m;
  r.querySelector('.mst').textContent = m ? 'Stock: ' + eqNum(m.qtd) + ' ' + eqUnRot(m.unId) : '';
  if (m) cu.innerHTML = eqUnsMat(m).map(u => `<option value="${u.id}">${e(u.rot)}${u.f !== 1 ? ' (= ' + eqNum(u.f) + ' ' + e(eqUnRot(m.unId)) + ')' : ''}</option>`).join('');
});
function eqLerMat() {
  if ($('#eq-nm').checked) return { semMateriais: true };
  const mt = [...document.querySelectorAll('#eq-mt .eqmr')]
    .map(r => {
      const sm = r.querySelector('.mm'),
        q = +r.querySelector('.mq').value;
      if (sm && sm.value && sm.value !== 'x') return { mid: +sm.value, uid: +r.querySelector('.mcu').value, q, n: 'x' };
      return { n: r.querySelector('.mn').value.trim(), q, u: r.querySelector('.mu2').value };
    })
    .filter(x => (x.mid ? true : x.n || x.q));
  if (!mt.length || mt.some(x => !x.n || !(x.q > 0))) {
    eqMsg('Registe os materiais utilizados (material e quantidade) ou marque «Não foi utilizado material».');
    return null;
  }
  return { materiais: mt };
}

// --- registar intervenção do plano
/** «Quem executa»: só pessoas cadastradas (ativas, de setores visíveis em Máquinas — Configurações › Setores). Por omissão, quem está a usar o sistema, se for uma delas. */
function eqQuemSel() {
  const l = EQ.executantes || [],
    meu = l.find(n => n.toLowerCase() === (EQ.nome || '').toLowerCase());
  if (!l.length) return '<label>Quem executa *<select id="eq-quem" disabled><option value="">— sem pessoas disponíveis —</option></select><span class="note">Cadastre pessoas e marque o setor delas como visível em Máquinas.</span></label>';
  return sel('Quem executa *', 'eq-quem', meu || '', [['', '— escolha —']].concat(l.map(n => [n, n])));
}
function eqRun(id) {
  const m = eqEq(id),
    L = eqLinhas(m);
  eqDlg(modelo('maquinas/verificacao-registar', { referencia: e(eqRef(m)), verificacoes: L.map(y => `<label class="eqr" style="margin:4px 0"><input type="checkbox" class="eq-ck" value="${y.l.tipoId}"><span class="g">${e(y.t)}</span>${eqBd(y.s, y.s === 'sd' ? EQ_ST.sd : ['at', 'hj', 'br'].includes(y.s) ? eqDd(y.dd) : fmt(y.nx))}</label>`).join('') || '<p class="note">Este equipamento não tem plano. Use «Intervenção Corretiva».</p>', quem: eqQuemSel(), hoje: eqHoje(), id }));
}
async function eqGo(id) {
  const tipos = [...document.querySelectorAll('.eq-ck:checked')].map(i => +i.value);
  if (!tipos.length) return eqMsg('Escolha pelo menos uma intervenção preventiva.');
  try {
    await jpost('/api/equip/intervencoes', 'POST', { equipamentoId: id, tipos, quem: $('#eq-quem').value.trim(), dataExec: $('#eq-ed').value });
    $('#dlg').close();
    await eqAtualizar();
    toast('Intervenção iniciada. Quando acabar, clique em «Terminar».', 'info');
  } catch (x) {
    eqErro(x);
  }
}

/** Envia; se o servidor avisa que o stock não chega («[stock]…»), pergunta e repete a pedir para continuar mesmo assim. */
async function eqEnviarStock(enviar, corpo, verbo = 'Concluir') {
  try {
    return await enviar();
  } catch (x) {
    if (x.status === 409 && /^\[stock\]/.test(x.message || '')) {
      if (!(await confirmar(x.message.replace('[stock]', '') + `\n\n${verbo} mesmo assim? O stock ficará negativo.`, { ok: verbo + ' mesmo assim' }))) throw Object.assign(new Error('Não guardado: confirme as quantidades ou registe a entrada de stock.'), { status: 0 });
      corpo.forcarStock = true;
      return enviar();
    }
    throw x;
  }
}

// --- terminar
function eqFin(iid) {
  const i = EQ.intervencoes.find(x => x.id === iid);
  if (!i) return;
  const m = eqEq(i.eq);
  eqDlg(modelo('maquinas/folha-manutencao', { referencia: e(eqRef(m)), quem: e(i.quem) || '—', conteudo: i.x ? `<p><b>${e(i.tp || 'Intervenção Corretiva')}:</b> ${e(i.desc)}</p>` : i.it.map(v => `<div class="eqr" style="margin:6px 0"><label class="eqr g"><input type="checkbox" class="eq-dk" value="${v.t}"> ${e(v.x)}</label><input class="eq-nt" data-v="${v.t}" placeholder="Nota" style="width:34%"></div>`).join(''), materiais: eqMatUI(eqSugestoes(i.eq, (i.it || []).map(v => v.t))), tempo: podeEditarTempo() ? `<div class="f" style="margin-top:8px">${eqDurCampos('eq-dur', eqTrab(i), 'Tempo da intervenção')}</div><p class="note">O tempo conta-se sozinho${i.ps || i.pz ? ' (já sem as pausas)' : ''}. Pode corrigi-lo acima em horas e minutos; se não mexer, fica o tempo contado até clicar em «Concluir».</p>` : `<p class="note" style="margin-top:8px">Tempo registado: <b>${eqFm(eqTrab(i))}</b>${i.ps || i.pz ? ' (já sem as pausas)' : ''}. O tempo conta-se sozinho e não pode ser alterado; se precisar de parar, use «Pausar» e retome depois.</p>`, id: iid }));
}
async function eqDone(iid) {
  const i = EQ.intervencoes.find(x => x.id === iid),
    feitos = [...document.querySelectorAll('.eq-dk:checked')].map(x => +x.value),
    notas = {};
  document.querySelectorAll('.eq-nt').forEach(x => {
    if (x.value.trim()) notas[x.dataset.v] = x.value.trim();
  });
  if (!i.x && !feitos.length && !(await confirmar('Nenhuma intervenção preventiva marcada como feita. Concluir mesmo assim?', { ok: 'Concluir', perigo: false }))) return;
  const mt = eqLerMat();
  if (!mt) return;
  try {
    const corpo = Object.assign({ feitos, notas, obs: $('#eq-obs').value.trim() }, mt, eqLerDur('eq-dur', true));
    await eqEnviarStock(() => jpost('/api/equip/intervencoes/' + iid + '/concluir', 'PUT', corpo), corpo);
    $('#dlg').close();
    await eqAtualizar();
    toast('Intervenção concluída.', 'info');
  } catch (x) {
    eqErro(x);
  }
}


// --- período do Intervenções
function eqPeriodo(p) {
  const h = new Date(),
    seg = new Date(h.getFullYear(), h.getMonth(), h.getDate() - ((h.getDay() + 6) % 7)); // segunda-feira desta semana
  let de = h,
    ate = h;
  if (p === '7') de = new Date(h.getFullYear(), h.getMonth(), h.getDate() - 6);
  else if (p === 'sem') {
    de = seg;
    ate = new Date(seg.getFullYear(), seg.getMonth(), seg.getDate() + 6);
  } else if (p === 'ant') {
    de = new Date(seg.getFullYear(), seg.getMonth(), seg.getDate() - 7);
    ate = new Date(seg.getFullYear(), seg.getMonth(), seg.getDate() - 1);
  }
  EQS.day = eqIso(de);
  EQS.day2 = eqIso(ate);
  eqRepintar();
}

// --- detalhe e edição de uma intervenção concluída
const eqPodeEditar = i => !!i.t1 && (podeEq('int') || (i.por || '').toLowerCase() === U.username.toLowerCase());
function eqDet(id) {
  const i = EQ.intervencoes.find(x => x.id === id);
  if (!i) return;
  const m = eqEq(i.eq),
    eds = i.eds || [],
    podeFoto = eqPodeEditar(i) || (i.util || '').toLowerCase() === U.username.toLowerCase();
  eqDlg(modelo('maquinas/intervencao-detalhe', { referencia: e(eqRef(m)), dia: fmt(i.ed), inicio: dt(i.t0), fim: i.t1 ? dt(i.t1) : 'em curso', duracao: eqFm(i.secs), quem: e(i.quem) || '—', registadoPor: e(i.por) || '—', tipo: i.x ? e(i.tp || 'Intervenção Corretiva') : 'Intervenções preventivas', itens: eqIt(Object.assign({}, i, { mt: [], nm: false })) || '—', materiais: eqMat(i) ? eqMat(i) : '—', obs: e(i.obs) || '—', fotos: (i.fotos || []).map(f => `<div class="eqft"><a href="/api/equip/intfoto/${f.id}" data-prev="1" data-nome="${e(f.nome)}" target="_blank" rel="noopener" title="${e(f.nome)} — ${e(f.por)}, ${dt(f.em)}"><img loading="lazy" src="/api/equip/intfoto/${f.id}" alt="${e(f.nome)}"></a>${podeFoto ? `<button type="button" class="s eqftx" data-eq="ifotox" data-x="${id}" data-f="${f.id}" title="Retirar foto" aria-label="Retirar foto">×</button>` : ''}</div>`).join('') || '<span class="note">Sem fotos.</span>', addFoto: podeFoto ? `<p><label class="s eqlbl">📷 Adicionar foto<input type="file" accept="image/*" multiple data-eq="ifoto" data-x="${id}" hidden></label> <label class="s eqlbl so-toque">📸 Tirar foto<input type="file" accept="image/*" capture="environment" data-eq="ifoto" data-x="${id}" hidden></label> <span class="note">No telemóvel/tablet abre a câmara ou a galeria. As fotos são reduzidas automaticamente.</span></p>` : '', edicoes: eds.length
     ? eds
         .slice()
         .reverse()
         .map(d => `<div class="eqcd" style="margin:6px 0"><b>✎ Editada em ${dt(d.em)}</b> por ${e(d.por)}<ul style="margin:4px 0 0 18px">${d.m.map(x => `<li>${e(x)}</li>`).join('')}</ul></div>`)
         .join('')
     : '<p class="note">Esta intervenção nunca foi editada.</p>', botaoEditar: eqPodeEditar(i) ? `<button class="p" data-eq="ied" data-x="${id}">Editar</button>` : '' }));
}
function eqIEd(id) {
  const i = EQ.intervencoes.find(x => x.id === id);
  if (!i) return;
  const m = eqEq(i.eq),
    nomes = [...new Set([...(EQ.executantes || []), i.quem].filter(Boolean))];
  eqDlg(modelo('maquinas/intervencao-editar', { referencia: e(eqRef(m)), dia: fmt(i.ed), quem: sel('Quem executou', 'eq-quem', i.quem, nomes.map(n => [n, n])), conteudo: i.x ? `<p><b>${e(i.tp || 'Intervenção Corretiva')}:</b> ${e(i.desc)}</p>` : (i.it || []).map(v => `<div class="eqr" style="margin:6px 0"><span class="g">${v.f ? '✓' : '✗'} ${e(v.x)}</span><input class="eq-nt" data-v="${v.t}" value="${e(v.n || '')}" placeholder="Nota"></div>`).join(''), materiais: eqMatUI([]), obs: e(i.obs), duracaoCampo: podeEditarTempo() ? eqDurCampos('eq-dur', i.secs, 'Duração') : `<label>Duração<input value="${eqFm(i.secs)}" style="width:100px" disabled title="Medida pelo cronómetro (com as pausas); só quem tem a permissão «editar o tempo» a pode alterar"></label>`, id }));
  const cont = $('#eq-mt');
  cont.innerHTML = '';
  if (i.nm) $('#eq-nm').checked = true;
  (i.mt || []).forEach(x => {
    cont.insertAdjacentHTML('beforeend', eqMrow());
    const r = cont.lastElementChild,
      sm = r.querySelector('.mm'),
      mat = x.mid ? EQ.materiais.find(z => z.id === x.mid) : null;
    if (sm && mat) {
      if (!sm.querySelector(`option[value="${mat.id}"]`)) sm.insertBefore(new Option(mat.nome, mat.id), sm.querySelector('option[value="x"]'));
      sm.value = mat.id;
      sm.dispatchEvent(new Event('change', { bubbles: true }));
      const un = eqUnsMat(mat).find(u => eqUnRot(u.id) === x.u) || eqUnsMat(mat)[0];
      r.querySelector('.mcu').value = un.id;
    } else if (sm) {
      sm.add(new Option('Outro (não cadastrado, sem stock)', 'x')); // só para linhas antigas, registadas em texto livre
      sm.value = 'x';
      sm.dispatchEvent(new Event('change', { bubbles: true }));
    }
    if (!(sm && mat)) {
      r.querySelector('.mn').value = x.n;
      const u2 = r.querySelector('.mu2');
      if (u2) u2.value = x.u;
    }
    r.querySelector('.mq').value = x.q;
  });
  if (!cont.children.length) cont.insertAdjacentHTML('beforeend', eqMrow());
}
async function eqIEdSv(id) {
  const notas = {};
  document.querySelectorAll('.eq-nt').forEach(x => {
    if (x.value.trim()) notas[x.dataset.v] = x.value.trim();
  });
  const mt = eqLerMat();
  if (!mt) return;
  try {
    const corpo = Object.assign({ quem: $('#eq-quem').value, notas, obs: $('#eq-obs').value.trim() }, mt, eqLerDur('eq-dur', true));
    await eqEnviarStock(() => jpost('/api/equip/intervencoes/' + id, 'PUT', corpo), corpo, 'Guardar');
    await eqAtualizar();
    toast('Intervenção editada.', 'info');
    eqDet(id);
  } catch (x) {
    eqErro(x);
  }
}

// --- cadastrar um material novo sem sair da folha de manutenção
function eqMnxAbrir() {
  const un = EQ.unidades.filter(u => u.ativo);
  $('#eq-mnx').innerHTML = modelo('maquinas/material-novo', { unidades: un.map(u => `<option value="${u.id}">${e(u.nome)} (${e(u.sigla)})</option>`).join('') });
  $('#mnx1').focus();
}
async function eqMnxGravar() {
  const nome = $('#mnx1').value.trim();
  if (!nome) return eqMsg('Indique o nome do material.');
  try {
    const r = await jpost('/api/equip/materiais', 'POST', { nome, codigo: $('#mnx2').value, unId: +$('#mnx3').value, qtd: $('#mnx4').value || 0, ativo: true, obs: '', conv: [], grupo: '', familia: '', custo: '', local: '' });
    await carregarEqu(); // atualiza o cadastro sem fechar esta janela
    const cont = $('#eq-mt');
    cont.querySelectorAll('.eqmr').forEach(r0 => {
      if (!r0.querySelector('.mm') && !r0.querySelector('.mn').value.trim() && !r0.querySelector('.mq').value) r0.remove(); // linhas vazias «só texto»: passam a ter lista
    });
    cont.querySelectorAll('.mm').forEach(s => {
      if (!s.querySelector(`option[value="${r.id}"]`)) s.insertBefore(new Option(nome, r.id), s.querySelector('option[value="x"]'));
    });
    let lin = [...cont.querySelectorAll('.eqmr')].find(r0 => r0.querySelector('.mm') && !r0.querySelector('.mm').value);
    if (!lin) {
      cont.insertAdjacentHTML('beforeend', eqMrow());
      lin = cont.lastElementChild;
    }
    const sm = lin.querySelector('.mm');
    sm.value = r.id;
    sm.dispatchEvent(new Event('change', { bubbles: true }));
    $('#eq-nm').checked = false;
    $('#eq-mnx').innerHTML = '';
    lin.querySelector('.mq').focus();
    toast('Material «' + nome + '» criado e escolhido. Indique a quantidade usada.', 'info');
  } catch (x) {
    eqErro(x);
  }
}

// --- intervenção corretiva (avaria, reparação…)
function eqExtra(id) {
  eqDlg(modelo('maquinas/intervencao-extra', { equipamentos: eqOptsEq(id), tipo: sel('Tipo', 'xt', 'Avaria', EQ_EXTRA.map(t => [t, t])), quem: eqQuemSel(), duracao: podeEditarTempo() ? eqDurCampos('xt2', null, 'Duração (se já está feita)') : '', notaTempo: podeEditarTempo() ? 'Se já está feita (duração preenchida), os materiais são obrigatórios agora. Se deixar a duração vazia, o cronómetro arranca e os materiais são pedidos ao terminar.' : 'O cronómetro arranca ao registar e conta o tempo sozinho; os materiais são pedidos ao terminar.', materiais: eqMatUI(id ? eqSugestoes(id, []) : []) }));
}
async function eqExtraGo() {
  const desc = $('#xd').value.trim();
  if (!desc) return eqMsg('Descreva a intervenção.');
  const dur = eqLerDur('xt2'),
    corpo = { equipamentoId: +$('#xc').value, extra: true, tipoExtra: $('#xt').value, descricao: desc, quem: $('#eq-quem').value.trim() };
  if (dur) {
    const mt = eqLerMat();
    if (!mt) return;
    Object.assign(corpo, mt, dur);
  }
  try {
    await eqEnviarStock(() => jpost('/api/equip/intervencoes', 'POST', corpo), corpo);
    $('#dlg').close();
    await eqAtualizar();
    toast(dur ? 'Intervenção registada.' : 'Intervenção iniciada. Quando acabar, clique em «Terminar».', 'info');
  } catch (x) {
    eqErro(x);
  }
}

// --- relatório (imprimir / PDF / descarregar)
function eqRelHtml(m, y) {
  const L = eqLinhas(m),
    a = EQ.intervencoes.filter(i => i.eq === m.id && i.t1 && (!y || i.dia.startsWith(y))).sort((p, q) => eqMs(q.t0) - eqMs(p.t0)),
    tt = a.reduce((s, i) => s + i.secs, 0),
    prev = a.filter(i => !i.x),
    corr = a.filter(i => i.x),
    soma = L2 => L2.reduce((s, i) => s + i.secs, 0),
    tipos = {},
    ag = {};
  corr.forEach(i => (tipos[i.tp || 'Intervenção Corretiva'] = (tipos[i.tp || 'Intervenção Corretiva'] || 0) + 1));
  a.forEach(i => (i.mt || []).forEach(x => (ag[x.n + '|' + x.u] = (ag[x.n + '|' + x.u] || 0) + x.q)));
  const ph = eqFoto(m);
  return `<div class="rp"><h2 style="margin:0">Relatório de manutenção</h2><div class="note">${e(eqRef(m))}${m.marca ? ' · ' + e(m.marca) : ''}${m.serie ? ' · N.º série ' + e(m.serie) : ''}${m.local ? ' · ' + e(m.local) : ''}${m.resp ? ' · Responsável: ' + e(m.resp) : ''}</div>${ph ? `<img class="eqph" src="${ph}" alt="" style="margin-top:8px">` : ''}
 <h3>Plano de intervenções preventivas</h3><table><tr><th>Intervenção preventiva</th><th>Periodicidade</th><th>Última</th><th>Próxima</th></tr>${L.map(x => `<tr><td>${e(x.t)}</td><td>${x.l.n} ${EQ_UN[x.l.u]}</td><td>${fmt(x.l.d)}</td><td>${fmt(x.nx)}</td></tr>`).join('') || '<tr><td colspan="4">Sem intervenções preventivas definidas.</td></tr>'}</table>
 <h3>Intervenções preventivas${y ? ' em ' + y : ''} (${prev.length} · ${eqFm(soma(prev))})</h3>${prev.length ? `<table><tr><th>Data</th><th>Quem</th><th>Intervenção</th><th>Tempo</th></tr>${prev.map(i => `<tr><td>${fmt(i.ed)}</td><td>${e(i.quem)}</td><td>${eqIt(i)}${i.obs ? `<div class="note">${e(i.obs)}</div>` : ''}</td><td>${eqFm(i.secs)}</td></tr>`).join('')}</table>` : '<p class="note">Sem intervenções preventivas registadas.</p>'}
 <h3>Histórico de manutenção corretiva${y ? ' em ' + y : ''} (${corr.length} · ${eqFm(soma(corr))})</h3>${corr.length ? `<table><tr><th>Data</th><th>Tipo</th><th>Quem</th><th>O que foi feito</th><th>Materiais</th><th>Tempo</th></tr>${corr.map(i => `<tr><td>${fmt(i.ed)}</td><td><span class="bad"><b>${e(i.tp || 'Intervenção Corretiva')}</b></span></td><td>${e(i.quem)}</td><td>${e(i.desc)}${i.obs ? `<div class="note">${e(i.obs)}</div>` : ''}</td><td class="note">${eqMat(i) || '—'}</td><td>${eqFm(i.secs)}</td></tr>`).join('')}</table>${Object.keys(tipos).length > 1 || corr.length > 1 ? `<p class="note">Por tipo: ${Object.entries(tipos).map(([k, v]) => e(k) + ' ' + v).join(' · ')}</p>` : ''}` : '<p class="note">Sem intervenções corretivas registadas.</p>'}
 ${eqRelMateriais(m, y, ag, tt, a.length)}<p class="note">Gerado em ${fmt(eqHoje())}</p></div>`;
}
/** Custos de materiais do equipamento (saídas de stock menos estornos), por ano ou de sempre: vêm do relatório de consumo, com o custo unitário de cada momento.
 *  Guardados em EQS.rcc só para o equipamento e o ano que estão no relatório aberto. */
async function eqRelCustos(id, y) {
  EQS.rcc = null;
  try {
    const p = new URLSearchParams({ agrupar: 'material', eq: String(id), de: y ? y + '-01-01' : '', ate: y ? y + '-12-31' : '' }),
      r = await (await api('/api/equip/consumo?' + p)).json();
    if (r && !r.erro && r.linhas) EQS.rcc = { id, y: y || '', ...r };
  } catch (x) {} // sem acesso aos relatórios de consumo: o relatório fica só com as quantidades
}
/** Bloco «Materiais e custos» do relatório: quantidades e custo por material, total, e o resumo do ano (tempo, intervenções, custo). */
function eqRelMateriais(m, y, ag, tt, n) {
  const c = EQS.rcc && EQS.rcc.id === m.id && EQS.rcc.y === (y || '') ? EQS.rcc : null;
  if (!c) return Object.keys(ag).length ? `<h3>Materiais consumidos</h3><table>${Object.entries(ag).map(([k, q]) => `<tr><td>${e(k.split('|')[0])}</td><td>${Math.round(q * 1000) / 1000} ${e(k.split('|')[1])}</td></tr>`).join('')}</table>` : '';
  const resumo = `<h3>Resumo${y ? ' de ' + y : ''}</h3><table><tr><th>Intervenções</th><th>Tempo de intervenção</th><th>Custo dos materiais</th></tr><tr><td>${n}</td><td>${eqFm(tt)}</td><td><b>${eqMoeda(c.custoTotal)}</b></td></tr></table>`;
  if (!c.linhas.length) return resumo + '<p class="note">Sem materiais consumidos neste período.</p>';
  return `${resumo}<h3>Materiais consumidos e custo</h3><table><tr><th>Material</th><th>Quantidade</th><th>Custo</th></tr>${c.linhas.map(l => `<tr><td>${e(l.nome)}</td><td>${Math.round(l.q * 1000) / 1000} ${e(l.un || '')}</td><td>${l.custo ? eqMoeda(l.custo) : '—'}</td></tr>`).join('')}<tr><td colspan="2"><b>Total</b></td><td><b>${eqMoeda(c.custoTotal)}</b></td></tr></table><p class="note">Custo unitário do momento de cada saída de stock; os estornos já estão descontados.</p>`;
}
async function eqRelatorio(id) {
  const m = eqEq(id);
  EQS.rc = id;
  await eqRelCustos(id, EQS.rcy);
  const ys = [...new Set(EQ.intervencoes.filter(i => i.eq === id && i.t1).map(i => i.dia.slice(0, 4)))].sort().reverse();
  eqDlg(modelo('maquinas/relatorio-equip', { anos: ys.map(y => `<option${EQS.rcy === y ? ' selected' : ''}>${y}</option>`).join(''), id, relatorio: eqRelHtml(m, EQS.rcy) }));
}
const EQ_CSS = 'body{font:14px system-ui,sans-serif;max-width:820px;margin:20px auto;padding:0 14px;color:#111}table{border-collapse:collapse;width:100%;margin-bottom:10px}td,th{border-bottom:1px solid #ccc;padding:5px;text-align:left;vertical-align:top}th{font-size:12px;color:#555}.note{color:#555;font-size:13px}.eqph{max-width:100%;max-height:260px}.bad{color:#b04a3a}h3{margin:16px 0 6px}';
function eqImprimir() {
  const m = eqEq(EQS.rc);
  imprimirPagina({ titulo: 'Relatório de manutenção', subtitulo: eqRef(m), corpo: eqRelHtml(m, EQS.rcy).replace(/<h2 style="margin:0">Relatório de manutenção<\/h2>/, ''), css: EQ_CSS.replace(/^body\{[^}]*\}/, '') });
}
async function eqDescarregar() {
  const m = eqEq(EQS.rc);
  let h = eqRelHtml(m, EQS.rcy);
  try {
    if (m.foto) {
      const b = await (await fetch(eqFoto(m))).blob(),
        u = await new Promise(r => {
          const f = new FileReader();
          f.onload = () => r(f.result);
          f.readAsDataURL(b);
        });
      h = h.split(eqFoto(m)).join(u);
    }
  } catch (x) {}
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([`<!doctype html><meta charset="utf-8"><title>Relatório ${e(m.cod)}</title><style>${EQ_CSS}</style>${h}`], { type: 'text/html' }));
  a.download = `relatorio-${m.cod.replace(/\s/g, '_')}${EQS.rcy ? '-' + EQS.rcy : ''}.html`;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => {
    URL.revokeObjectURL(a.href);
    a.remove();
  }, 2000);
}

// --- Excel
function eqExportar() {
  const eqs = [...EQ.equipamentos].sort((a, b) => eqNat(a.cod, b.cod));
  baixarXlsx('Equipamentos_' + eqHoje() + '.xlsx', [
    { nome: 'Equipamentos', larguras: [14, 36, 18, 16, 18, 18, 22, 10], linhas: [['Código', 'Descrição', 'Marca', 'N.º de série', 'Localização', 'Setor', 'Responsável', 'Estado']].concat(eqs.map(m => [m.cod, m.desc, m.marca, m.serie, m.local, m.area, m.resp, m.ativo ? 'Ativo' : 'Inativo'])) },
    {
      nome: 'Plano', larguras: [14, 36, 60, 12, 12, 14, 14, 12],
      linhas: [['Código', 'Descrição', 'Intervenção preventiva', 'Cada', 'Unidade', 'Última', 'Próxima', 'Situação']].concat(eqs.flatMap(m => eqLinhas(m).map(y => [m.cod, m.desc, y.t, y.l.n, EQ_UN[y.l.u], y.l.d ? fmt(y.l.d) : '', y.nx ? fmt(y.nx) : '', EQ_ST[y.s]])))
    },
    {
      nome: 'Intervenções', larguras: [12, 8, 14, 30, 12, 16, 70, 36, 30, 10],
      linhas: [['Data', 'Hora', 'Código', 'Descrição', 'Quem', 'Tipo', 'Intervenção', 'Materiais', 'Observações', 'Duração (min)']].concat(
        [...EQ.intervencoes].filter(i => i.t1).sort((a, b) => eqMs(b.t0) - eqMs(a.t0)).map(i => {
          const m = eqEq(i.eq) || {};
          return [fmt(i.ed), eqHora(i.t0), m.cod || '', m.desc || '', i.quem, i.x ? i.tp : 'Intervenções preventivas', i.x ? i.desc : (i.it || []).map(v => (v.f ? '✓ ' : '✗ ') + v.x + (v.n ? ' — ' + v.n : '')).join('\n'), (i.mt || []).map(x => `${x.n} ${x.q} ${x.u}`).join('; ') || (i.nm ? 'sem materiais' : ''), i.obs, Math.round(i.secs / 60)];
        })
      )
    }
  ]);
}
