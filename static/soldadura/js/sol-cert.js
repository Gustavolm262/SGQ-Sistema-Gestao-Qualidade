/* build:33 */
/* =====================================================================
   SOLDADURA › CERTIFICADOS — lista, ficha (ver / criar / editar), nova versão, histórico, apagar (Reciclagem) e PDF anexados.
   Regras: «Editar» corrige a versão em vigor (engano de escrita); «Nova versão» guarda uma renovação ou mudança e passa a anterior a histórico
   (só de consulta, com o motivo); «Apagar» envia o certificado para a Reciclagem (a versão anterior volta a vigorar).
   ===================================================================== */

const solSit = x => (x.s === 3 ? solChip(3, 0, 'e', x.substituto) : x.arq ? solChip(x.se, x.de, 'e') : solChip(x.s, Math.min(x.de ?? 9e9, x.di ?? 9e9), x.se <= x.si ? 'e' : 'i'));

/** Aba «Certificados»: três vistas na mesma aba (Prazos, Por soldador e a Lista completa). */
const SOL_CV = [['pr', 'Prazos'], ['so', 'Por soldador'], ['li', 'Lista completa']];
function solCertificados() {
  const d = solS.d,
    sub = {
      pr: `${d.certs.length} certificados · ${d.pessoas} soldadores · referência ${fmt(d.ref)}. Revalidação interna = última validação + 6 meses.`,
      so: 'Um soldador por linha, com a situação, o próximo prazo e as EPS em que está habilitado. Clique no soldador para abrir a ficha.',
      li: 'Todos os certificados com as suas versões e PDF. «Editar» corrige a versão em vigor; «Nova versão» regista uma renovação e guarda a anterior no histórico.'
    }[solS.cv];
  if (!SOL_CV.some(x => x[0] === solS.cv)) solS.cv = 'pr';
  return solPagina(
    'Certificados',
    e(sub),
    `<div class="subnav" role="tablist">${SOL_CV.map(([k, t]) => `<button role="tab" aria-selected="${solS.cv === k}" data-sol="cv" data-k="${k}">${t}</button>`).join('')}</div>` +
      (solS.cv === 'pr' ? solRefBarra() : '') +
      LP.corpo('sol_' + solS.cv),
    `<a class="s" href="/api/sol/exportar/certificados.csv" download>⬇ Exportar CSV</a>${solEd() && podeFlag('solCriar') ? '<button class="p" data-sol="novo">＋ Novo certificado</button>' : ''}`
  );
}
/** Data de referência dos prazos (por omissão, hoje): os estados e os dias calculam-se a essa data. */
const solRefBarra = () => `<div class="bar lp-f2"><label class="note">Data de referência <input type="date" data-solc="ref" value="${e(solS.d.ref)}"></label>${solS.ref ? '<button class="s" data-sol="refHoje">Hoje</button>' : ''}<span class="note">Os prazos e os estados calculam-se a esta data.</span></div>`;
solC.ref = async t => {
  solS.ref = t.value;
  await solRecarregar();
};
solA.refHoje = async () => {
  solS.ref = '';
  await solRecarregar();
};
solA.cv = d => {
  solS.cv = d.k;
  render();
};
// ---------------------------------------------------------------- ficha
const solChk = (rot, k, v, dis) => `<label class="ck"><input type="checkbox" data-f="${k}" ${v ? 'checked' : ''}${dis ? ' disabled' : ''}> ${rot}</label>`;
const solTam = n => (n >= 1048576 ? (n / 1048576).toFixed(1).replace('.', ',') + ' MB' : Math.max(1, Math.round(n / 1024)) + ' kB');

/** Escolha do soldador entre as pessoas do cadastro (setores marcados para a Soldadura, com nº de soldador). Ao escolher, o nome e o nº vêm da pessoa. */
function solCampoPessoa(v, dis) {
  const pes = pessoasSecao('sol', v.pessoaId).filter(p => p.numSoldador || p.id === v.pessoaId),
    dica = pes.length ? '' : '<small>Nenhuma pessoa disponível: marque «Soldadura» no setor dos soldadores (Configurações › Setores) e indique o nº de soldador em Configurações › Pessoas.</small>';
  return `<label class="w">Soldador (pessoa do cadastro)<select data-f="pessoa_id" data-solc="pessoa"${dis ? ' disabled' : ''}><option value="">— Sem ligação (escrever nome e nº) —</option>${pes
    .map(p => `<option value="${p.id}" data-n="${e(p.numSoldador)}" data-nome="${e(p.nome)}"${p.id === v.pessoaId ? ' selected' : ''}>${e(p.nome)} · Nº ${e(p.numSoldador)}</option>`)
    .join('')}</select>${dica}</label>`;
}
solC.pessoa = t => {
  const o = t.selectedOptions[0],
    n = $('#sol-ff [data-f=soldador_num]'),
    nome = $('#sol-ff [data-f=soldador_nome]');
  if (t.value) {
    n.value = o.dataset.n;
    nome.value = o.dataset.nome;
  }
  n.disabled = nome.disabled = !!t.value;
};
function solCamposFicha(x, modo, dis) {
  const v = x || {};
  return (
    (modo === 'versao' ? `<label class="w">Motivo da nova versão *<textarea data-f="notas_versao" rows="2" placeholder="Ex.: Revalidação de ${e(fmt(today))}"></textarea></label>` : '') +
    solCampoPessoa(v, dis) +
    solF('Nº do soldador', 'soldador_num', v.num, { ob: 1, dis: dis || !!v.pessoaId }) +
    solF('Nome do soldador', 'soldador_nome', v.nome, { ob: 1, dis: dis || !!v.pessoaId }) +
    solF('Nº do certificado', 'codigo', v.codigo, { ob: 1, dis, w: 1 }) +
    solF('Processo(s)', 'processo', v.processo, { dis, ph: 'Ex.: 135 + 138' }) +
    solF('Junta(s)', 'junta', v.junta, { dis, ph: 'Ex.: BW/FW' }) +
    solF('Posições', 'posicoes', v.posicoes, { dis, ph: 'Ex.: PA, PB, PF', w: 1 }) +
    solF('Data de execução do ensaio', 'execucao', v.execucao, { type: 'date', dis }) +
    solF('Vencimento (certificado externo)', 'vencimento', v.vencimento, { type: 'date', ob: 1, dis }) +
    // só de leitura: quem os preenche é o registo de validações (Soldadura › Validações); ficam no formulário para o valor atual não se perder ao gravar
    solF('Última validação (interna) · automático', 'ult_validacao', v.ult, { type: 'date', dis: true }) +
    solF('Próxima validação · automático', 'prox_validacao', v.prox, { type: 'date', dis: true }) +
    '<p class="note w">Estas duas datas atualizam-se sozinhas quando regista uma validação em «Validações» (ou na secção Validações desta ficha).' +
      ' Ao guardar com a data de execução do ensaio e o vencimento (e a «Última validação» vazia), a validação interna dessa data fica registada e as seguintes (de 6 em 6 meses até ao vencimento) ficam previstas, para confirmar na data. Se mudar a data de execução, são refeitas.' +
      '</p>' +
    solChk('Controlar a revalidação interna (desmarque para um certificado em arquivo)', 'em_prazos', x ? !!v.prazos : true, dis) +
    solChk('Manter válido mesmo que outro certificado (mais recente) cubra tudo o que este qualifica', 'manter_valido', !!v.manterValido, dis || !solManterValido()) +
    (v.manterValido ? '<p class="note w">Por ser um número de certificado próprio, este fica sempre em vigor: não entra no cálculo automático de «Substituído por».</p>' : '') +
    `<label class="w">Observações<textarea data-f="obs" rows="2"${dis ? ' disabled' : ''}>${e(v.obs || '')}</textarea></label>`
  );
}
let solFichaQual = {}; // qualificação guardada do certificado aberto: os campos que a ficha já não mostra mantêm-se ao gravar
/** EPS marcadas na ficha: as vinculadas à mão ou, nos certificados antigos, as que hoje se aplicam pelos dados da qualificação. */
function solEpsMarcadas(x) {
  const q = (x && x.qual) || {};
  if (q.lig) return new Set(q.eps || []);
  const l = x && solS.d && solS.d.certs.find(z => z.id === x.id);
  return new Set([...(q.eps || []), ...((l && l.eps_cor) || [])]);
}
let solEpsSel = new Set(); // EPS vinculadas ao certificado aberto (números)
const solEpsPorN = n => ((solS.d && solS.d.eps) || []).find(z => z.n === n);
const solEpsTxt = z => (z.t ? ' · ' + e(z.t.length > 60 ? z.t.slice(0, 58) + '…' : z.t) : '');
/** Etiquetas das EPS vinculadas (com × para retirar) e o contador. */
function solEpsDesenhar(dis) {
  const ch = $('#sol-ps-chips');
  if (!ch) return;
  const L = [...solEpsSel].sort((a, b) => a - b);
  ch.innerHTML = L.length
    ? L.map(n => `<span class="sol-ps-chip" title="${e((solEpsPorN(n) || {}).t || 'EPS não cadastrada')}">EPS ${n}${dis ? '' : `<button type="button" class="sol-ps-x" data-sol="epsDel" data-n="${n}" aria-label="Retirar a EPS ${n}">×</button>`}</span>`).join('')
    : '<span class="note">Nenhuma EPS vinculada.</span>';
  const ct = $('#sol-ps-ct');
  if (ct) ct.textContent = `(${L.length} vinculada${L.length === 1 ? '' : 's'})`;
}
/** Lista de sugestões: filtra pelo que se digita (número ou texto) e esconde as que já estão vinculadas. */
function solEpsMenu(abrir) {
  const m = $('#sol-ps-menu'),
    q = ($('#sol-epsq')?.value || '').trim().toLowerCase();
  if (!m) return;
  const L = [...((solS.d && solS.d.eps) || [])]
    .filter(z => !solEpsSel.has(z.n) && (!q || String(z.n).startsWith(q) || ('eps ' + z.n).includes(q) || (z.t || '').toLowerCase().includes(q)))
    .sort((a, b) => a.n - b.n);
  m.innerHTML = L.length ? L.map(z => `<button type="button" class="sol-ps-op" data-sol="epsAdd" data-n="${z.n}">EPS ${z.n}${solEpsTxt(z)}</button>`).join('') : `<div class="note sol-ps-vazio">${q ? 'Nenhuma EPS com «' + e(q) + '».' : 'Todas as EPS já estão vinculadas.'}</div>`;
  m.hidden = !abrir;
}
solI.epsq = () => solEpsMenu(true);
solA.epsAdd = d => {
  solEpsSel.add(+d.n);
  const q = $('#sol-epsq');
  if (q) (q.value = ''), q.focus();
  solEpsDesenhar(false);
  solEpsMenu(true);
};
solA.epsDel = d => {
  solEpsSel.delete(+d.n);
  solEpsDesenhar(false);
  solEpsMenu(false);
};
document.addEventListener('focusin', ev => {
  if (ev.target.id === 'sol-epsq') solEpsMenu(true);
});
document.addEventListener('click', ev => {
  document.querySelectorAll('.sol-ps-menu').forEach(m => {
    if (!m.closest('.sol-ps').contains(ev.target)) m.hidden = true;
  });
});
// campo de pesquisa das EPS e das imagens: Enter escolhe a primeira sugestão, Backspace (campo vazio) retira a última, Esc fecha só a lista
const SOL_CB = {
  'sol-epsq': { menu: '#sol-ps-menu', add: () => solA.epsAdd, sel: () => solEpsSel, draw: () => solEpsDesenhar(false) },
  'sol-imgq': { menu: '#sol-pi-menu', add: () => solA.imgAdd, sel: () => solImgSel, draw: () => solImgDesenhar(false) }
};
document.addEventListener(
  'keydown',
  ev => {
    const cb = SOL_CB[ev.target.id];
    if (!cb) return;
    const m = $(cb.menu);
    if (ev.key === 'Enter') {
      ev.preventDefault();
      const o = m.querySelector('.sol-ps-op');
      if (o) cb.add()(o.dataset);
    } else if (ev.key === 'Backspace' && !ev.target.value && cb.sel().size) {
      cb.sel().delete([...cb.sel()].sort((a, b) => a - b).pop());
      cb.draw();
    } else if (ev.key === 'Escape' && !m.hidden) {
      ev.stopPropagation();
      m.hidden = true;
    }
  },
  true
);
// ---- imagens do cadastro ligadas ao certificado
let solImgSel = new Set(); // números das imagens ligadas ao certificado aberto
const solImgPorId = id => ((solS.d && solS.d.imagens) || []).find(z => z.id === id);
function solImgDesenhar(dis) {
  const ch = $('#sol-pi-chips');
  if (!ch) return;
  const L = [...solImgSel].map(id => solImgPorId(id) || { id, nome: 'Imagem ' + id }).sort((a, b) => a.nome.localeCompare(b.nome, 'pt', { numeric: true }));
  ch.innerHTML = L.length
    ? L.map(z => `<span class="sol-ps-chip" title="${e(z.desc || z.nome)}"><img class="sol-ps-th" src="/api/sol/imagens/${z.id}?mini=1" alt="">${e(solImgNome(z.nome))}${dis ? '' : `<button type="button" class="sol-ps-x" data-sol="imgDel" data-n="${z.id}" aria-label="Retirar a imagem ${e(z.nome)}">×</button>`}</span>`).join('')
    : '<span class="note">Nenhuma imagem ligada.</span>';
  const ct = $('#sol-pi-ct');
  if (ct) ct.textContent = `(${L.length} ligada${L.length === 1 ? '' : 's'})`;
}
function solImgMenu(abrir) {
  const m = $('#sol-pi-menu'),
    q = ($('#sol-imgq')?.value || '').trim().toLowerCase();
  if (!m) return;
  const L = [...((solS.d && solS.d.imagens) || [])].filter(z => !solImgSel.has(z.id) && (!q || z.nome.toLowerCase().includes(q) || (z.desc || '').toLowerCase().includes(q)));
  m.innerHTML = L.length
    ? L.map(z => `<button type="button" class="sol-ps-op sol-ps-opi" data-sol="imgAdd" data-n="${z.id}"><img class="sol-ps-th" loading="lazy" src="/api/sol/imagens/${z.id}?mini=1" alt=""><span>${e(solImgNome(z.nome))}${z.desc ? '<small>' + e(z.desc) + '</small>' : ''}</span></button>`).join('')
    : `<div class="note sol-ps-vazio">${q ? 'Nenhuma imagem com «' + e(q) + '».' : 'Todas as imagens do cadastro já estão ligadas.'}</div>`;
  m.hidden = !abrir;
}
solI.imgq = () => solImgMenu(true);
solA.imgAdd = d => {
  solImgSel.add(+d.n);
  const q = $('#sol-imgq');
  if (q) (q.value = ''), q.focus();
  solImgDesenhar(false);
  solImgMenu(true);
};
solA.imgDel = d => {
  solImgSel.delete(+d.n);
  solImgDesenhar(false);
  solImgMenu(false);
};
document.addEventListener('focusin', ev => {
  if (ev.target.id === 'sol-imgq') solImgMenu(true);
});
function solQualFicha(x, dis) {
  const q = (x && x.qual) || {};
  solFichaQual = q;
  solEpsSel = solEpsMarcadas(x);
  solImgSel = new Set(((x && x.imagens) || []).map(z => z.id));
  const n = solEpsSel.size;
  setTimeout(() => (solEpsDesenhar(dis), solImgDesenhar(dis)), 0);
  return `<details class="sol-qual" open><summary><b>Qualificação: passes, EPS e imagens</b></summary><p class="note">Escreva o número ou o nome da EPS e escolha na lista: fica vinculada a este certificado e aparece logo em «EPS e habilitados». Sem nenhuma EPS o certificado conta nos prazos, mas não aparece nas habilitações.</p><div class="f" id="sol-fq">
    <label>Passes<select data-f="ml"${dis ? ' disabled' : ''}><option value=""${!q.ml ? ' selected' : ''}>—</option><option value="ml"${q.ml === 'ml' ? ' selected' : ''}>Multipasse (ml)</option><option value="sl"${q.ml === 'sl' ? ' selected' : ''}>Passe único (sl)</option></select></label>
    <div class="w sol-ps" id="sol-ps"><span class="sol-lbl">EPS do ensaio / habilitações <small class="note" id="sol-ps-ct">(${n} vinculada${n === 1 ? '' : 's'})</small></span>
    <div class="sol-ps-chips" id="sol-ps-chips"></div>
    ${dis ? '' : '<div class="sol-ps-cx"><input id="sol-epsq" data-soli="epsq" autocomplete="off" placeholder="Digite o nº ou o nome da EPS (ex.: 6, topo a topo…) e escolha"><div class="sol-ps-menu" id="sol-ps-menu" hidden></div></div>'}</div>
    <div class="w sol-ps" id="sol-pi"><span class="sol-lbl">Imagens da qualificação <small class="note" id="sol-pi-ct"></small></span>
    <div class="sol-ps-chips" id="sol-pi-chips"></div>
    ${dis ? '' : '<div class="sol-ps-cx"><input id="sol-imgq" data-soli="imgq" autocomplete="off" placeholder="Digite o nome da imagem (ex.: EPS06) e escolha do cadastro"><div class="sol-ps-menu" id="sol-pi-menu" hidden></div></div>'}</div></div></details>`;
}
function solFicheirosFicha(x, ed) {
  const L = (x.ficheiros || []).filter(f => f.certId === x.id && !f.outro), // cada versão tem os seus ficheiros; os das outras versões vêem-se em «Versões»

    ap = solApagar() && x.atual;
  return `<h4 id="sol-sec-fich">PDF, imagens e ficheiros</h4>${
    L.length
      ? L.map(f => `<div class="sol-fich">${solEImagem(f) ? `<a class="sol-fimg" href="/api/sol/ficheiros/${f.id}" target="_blank" rel="noopener" title="Abrir a imagem"><img loading="lazy" src="/api/sol/ficheiros/${f.id}?mini=1" alt="${e(f.nome)}"></a>` : ''}<a href="/api/sol/ficheiros/${f.id}" target="_blank" rel="noopener">${icoFicheiro(f.nome)} ${e(f.nome)}</a><span class="note">${f.valId ? solValRot(x, f.valId) + ' · ' : ''}${solTam(f.tamanho)} · ${e(f.por)} · ${e((f.em || '').slice(0, 10))}</span><span class="sp"></span>${ap ? `<button class="s perigo" data-sol="rmFich" data-id="${f.id}" data-nome="${e(f.nome)}">Remover</button>` : ''}</div>`).join('')
      : `<p class="note">Ainda não há PDF nem imagem anexados a esta versão${x.versao > 1 ? ' (o da versão anterior continua guardado nessa versão, em «Versões»)' : ''}.</p>`
  }${ed && x.atual ? `<div class="bar"><span class="sol-anexar-m"><input type="file" id="sol-up" accept="application/pdf,image/*" multiple hidden data-mini="Anexar PDF ou imagem" data-solc="anexar" data-g="${x.grupo}" data-cert="${x.id}" data-id="${x.id}"></span></div>` : ''}`;
}
/** Links dos ficheiros (PDF, imagens) de uma versão, para a tabela «Versões». */
function solFichVersao(x, v) {
  const L = (x.ficheiros || []).filter(f => f.certId === v.id && !f.outro);
  return L.length ? L.map(f => `<a href="/api/sol/ficheiros/${f.id}" target="_blank" rel="noopener" title="${e(f.nome)}">${solEImagem(f) ? '🖼' : '📄'} ${e(f.nome.length > 22 ? f.nome.slice(0, 20) + '…' : f.nome)}</a>`).join('<br>') : '<span class="note">—</span>';
}
/** «Histórico de alterações»: quem mudou o quê e quando (com o valor de antes e de depois). */
function solAlteracoesFicha(x) {
  const H = x.historico || [];
  if (!H.length) return '';
  const lin = H.map(h => `<tr><td>${e((h.em || '').slice(0, 16).replace('T', ' '))}</td><td>${e(h.por)}</td><td>${e(h.acao)}</td><td>${e(h.campo)}</td><td>${e(h.antes)}</td><td>${e(h.depois)}</td><td>${e(h.motivo)}</td></tr>`).join('');
  return `<h4 id="sol-sec-alt">Histórico de alterações</h4>${modelo('soldadura/alteracoes', { linhas: lin })}`;
}
function solHistoricoFicha(x) {
  const V = x.versoes || [];
  if (V.length < 2) return '';
  return `<h4 id="sol-sec-hist">Versões</h4>${modelo('soldadura/historico', {
    linhas: V.map(
      v => `<tr${v.atual ? '' : ' class="sol-fraco"'}><td>v${v.versao} ${v.atual ? `<span class="sol-c sol-s2">em vigor</span>${solApagar() ? ` <button class="s perigo" data-sol="apagar" data-id="${v.id}" title="Envia esta versão para a Reciclagem; a anterior volta a vigorar">Apagar</button>` : ''}` : `<button class="s" data-sol="abrir" data-id="${v.id}">Ver</button>${solEd() ? ` <button class="s" data-sol="restaurar" data-id="${v.id}" data-v="${v.versao}">Restaurar</button>` : ''}${solEd() && solNorm(v.codigo) !== solNorm(x.codigo) && x.atual ? ` <button class="s" data-sol="separar" data-id="${v.id}" title="Desfaz o «Juntar»: este certificado volta a ser um certificado próprio">Separar</button>` : ''}`}</td><td>${e(v.codigo)}</td><td>${fmt(v.vencimento)}</td><td>${fmt(v.ult)}</td><td>${e(v.notas || (v.versao === 1 ? 'Versão inicial' : ''))}</td><td>${e(v.por)}<small>${e((v.em || '').slice(0, 16))}</small></td><td>${solFichVersao(x, v)}</td></tr>`
    ).join('')
  })}`;
}
/** Mostra a ficha de um certificado. modo: «ver/editar» (consoante a permissão e a versão), «novo» ou «versao». */
let solFichaVersao = ''; // versão do registo quando a ficha foi aberta (o servidor recusa gravar se mudou entretanto)
function solFicha(x, modo, aviso, sec) {
  solFichaVersao = x && modo !== 'novo' ? x.versaoReg || '' : '';
  const ed = solEd(),
    atual = !x || x.atual,
    dis = !ed || !atual,
    titulo = modo === 'novo' ? 'Novo certificado' : modo === 'versao' ? 'Nova versão de ' + e(x.codigo) : 'Certificado ' + e(x.codigo) + ` <small class="note">· v${x.versao}${atual ? '' : ' (anterior)'}</small>`;
  const av = [];
  if (aviso) av.push(aviso);
  if (x && !atual) av.push('Esta é uma versão anterior, só de consulta. <button class="s" data-sol="abrirGrupo" data-g="' + x.grupo + '">Abrir a versão em vigor</button>');
  if (modo === 'versao') av.push('A versão em vigor passa a histórico (só de consulta). Altere os valores que mudaram e indique o motivo.');
  const botoes = [];
  if (modo === 'novo') botoes.push('<button class="p" data-sol="guardar" data-modo="novo">Criar certificado</button>');
  else if (modo === 'versao') botoes.push(`<button class="p" data-sol="guardar" data-modo="versao" data-id="${x.id}">Guardar nova versão</button>`);
  else if (ed && atual) botoes.push(`<button class="p" data-sol="guardar" data-modo="editar" data-id="${x.id}">Guardar alterações</button><button class="s" data-sol="versao" data-id="${x.id}">Nova versão…</button><button class="s" data-sol="juntar" data-id="${x.id}" title="Se este certificado foi substituído por outro que já existe, junta-o a esse como versão anterior">Juntar a outro certificado…</button>`);
  if (modo !== 'novo' && modo !== 'versao' && solApagar() && atual) botoes.push(`<button class="s perigo" data-sol="apagar" data-id="${x.id}">Apagar</button>`);
  if (modo !== 'novo' && modo !== 'versao' && x && x.num && podeFlag('solExportar')) botoes.push(`<a class="s" href="/api/sol/soldadores/${encodeURIComponent(x.num)}/ficha.pdf" target="_blank" rel="noopener" title="PDF com todos os certificados em vigor deste soldador, os prazos e as EPS em que está habilitado">📄 Ficha do soldador (PDF)</a>`);
  if (modo !== 'novo' && modo !== 'versao' && atual) botoes.push(emfBt('sol', '', '', x && x.num && podeFlag('solExportar') ? [`/api/sol/soldadores/${encodeURIComponent(x.num)}/ficha.pdf`, `ficha-soldador-${x.num}.pdf`] : null));
  botoes.push('<span class="sp"></span><button class="s" data-sol="fechar">Fechar</button>');
  const extra =
    solQualFicha(x, dis) +
    (x && modo !== 'versao' ? solFicheirosFicha(x, ed) + solOutrosAnexos(x, ed) + solValidacoesFicha(x, ed) + solHistoricoFicha(x) + solAlteracoesFicha(x) : '') +
    (modo === 'novo' ? '<h4>PDF e ficheiros</h4><label class="w">Anexar PDF ou imagem do certificado (opcional; segue ao clicar em «Criar certificado»)<input type="file" id="sol-novo-up" data-acumula accept="application/pdf,image/*" multiple></label>' : '') +
    (modo === 'versao' ? '<h4>PDF da nova versão</h4><label class="w">Anexar o novo certificado — PDF ou imagem (opcional)<input type="file" id="sol-novo-up" data-acumula accept="application/pdf,image/*" multiple></label><p class="note">O PDF da versão atual fica guardado nessa versão (em «Versões»): não precisa de o remover.</p>' : '');
  solDlg(modelo('soldadura/ficha', { titulo, aviso: av.map(a => `<div class="sol-aviso">${a}</div>`).join(''), campos: solCamposFicha(x, modo, dis), extra, botoes: botoes.join('') }));
  if (sec) setTimeout(() => $('#sol-sec-' + sec)?.scrollIntoView({ block: 'start' }), 50);
}
const solObter = id => solGet('/api/sol/certificados/' + id);
solA.abrir = async d => solFicha(await solObter(+d.id), 'ver', '', d.sec);
solA.abrirGrupo = async d => {
  const c = solS.d.certs.find(z => z.grupo === +d.g);
  if (c) solFicha(await solObter(c.id), 'ver');
};
/** Torna a versão escolhida a versão em vigor; as mais recentes vão para a Reciclagem (e podem ser recuperadas de lá). */
solA.restaurar = async d => {
  const id = +d.id,
    x = await solObter(id),
    n = (x.versoes || []).filter(v => v.versao > x.versao).length;
  const msg = `Restaurar a versão v${x.versao} de ${x.codigo}? Passa a ser a versão em vigor.` + (n ? ` ${n === 1 ? 'A versão mais recente vai' : 'As ' + n + ' versões mais recentes vão'} para a Reciclagem e pode${n === 1 ? '' : 'm'} ser recuperada${n === 1 ? '' : 's'} de lá.` : '');
  if (!(await confirmar(msg, { ok: 'Restaurar' }))) return;
  await solEnviar('POST', '/api/sol/certificados/' + id + '/restaurar', {});
  toast('Versão v' + x.versao + ' restaurada: é a versão em vigor.', 'ok');
  await solRecarregar();
  solFicha(await solObter(id), 'ver', '', 'hist');
};
solA.novo = () => solFicha(null, 'novo');
solA.versao = async d => solFicha(await solObter(+d.id), 'versao');

/** Lê os campos da ficha (certificado + qualificação). */
function solLerFicha() {
  const o = solLer('#sol-ff'),
    q = solLer('#sol-fq'),
    eps = [...solEpsSel].sort((a, b) => a - b);
  // os campos antigos da qualificação (processos, juntas, posições, espessuras…) já não se editam, mas não se perdem; «lig» passa a valer só a lista de EPS
  o.qual = { ...solFichaQual, ...q, eps, lig: true };
  o.imagens = [...solImgSel].sort((a, b) => a - b);
  if (solFichaVersao) o.versao = solFichaVersao;
  return o;
}
solA.guardar = async d => {
  try {
    await solGuardar(d);
  } catch (x) {
    if (/outra pessoa/.test(x.message || '') && d.id) {
      toast(x.message, 'erro');
      return solFicha(await solObter(+d.id), 'ver', 'O certificado foi recarregado com os valores atuais. Confirme o que queria alterar e grave de novo.');
    }
    throw x;
  }
};
async function solGuardar(d) {
  const o = solLerFicha();
  let r, msg;
  const ficheiros = d.modo === 'novo' || d.modo === 'versao' ? [...($('#sol-novo-up')?.files || [])] : [];
  ficheiros.forEach(f => {
    if (f.size > 25 * 1048576) throw new Error(f.name + ' é grande demais (máximo 25 MB).');
  });
  if (d.modo === 'novo') {
    r = await solEnviar('POST', '/api/sol/certificados', o);
    msg = ficheiros.length ? 'Certificado criado com ' + ficheiros.length + ' ficheiro(s) anexado(s).' : 'Certificado criado. Já pode anexar o PDF.';
    for (const f of ficheiros) await api('/api/sol/ficheiros?grupo=' + r.grupo + '&nome=' + encodeURIComponent(f.name) + '&tipo=' + encodeURIComponent(f.type || ''), { method: 'POST', body: f });
    r = await solObter(r.id);
  }
  else if (d.modo === 'versao') {
    r = await solEnviar('POST', '/api/sol/certificados/' + d.id + '/versao', o);
    msg = 'Nova versão guardada; a anterior ficou no histórico, com o seu PDF.';
    for (const f of ficheiros) await api('/api/sol/ficheiros?grupo=' + r.grupo + '&cert=' + r.id + '&nome=' + encodeURIComponent(f.name) + '&tipo=' + encodeURIComponent(f.type || ''), { method: 'POST', body: f });
    if (ficheiros.length) (msg += ' ' + ficheiros.length + ' ficheiro(s) anexado(s) à nova versão.'), (r = await solObter(r.id));
  }
  else (r = await solEnviar('PUT', '/api/sol/certificados/' + d.id, o)), (msg = 'Alterações guardadas.');
  toast(msg, 'ok');
  await solRecarregar();
  solFicha(r, 'ver');
}

/** «Outros anexos»: documentos de terceiros, só para consulta pela ficha. Nunca saem nos relatórios (PDF único, ZIP, CSV). */
function solOutrosAnexos(x, ed) {
  const L = (x.ficheiros || []).filter(f => f.certId === x.id && f.outro),
    ap = solApagar() && x.atual;
  return `<h4 id="sol-sec-outros">Outros anexos</h4><p class="note">Documentos de terceiros para consulta neste certificado. Não saem nos relatórios, no ZIP nem no PDF único.</p>${
    L.length
      ? L.map(f => `<div class="sol-fich">${solEImagem(f) ? `<a class="sol-fimg" href="/api/sol/ficheiros/${f.id}" target="_blank" rel="noopener" title="Abrir a imagem"><img loading="lazy" src="/api/sol/ficheiros/${f.id}?mini=1" alt="${e(f.nome)}"></a>` : ''}<a href="/api/sol/ficheiros/${f.id}" target="_blank" rel="noopener">${icoFicheiro(f.nome)} ${e(f.nome)}</a><span class="note">${solTam(f.tamanho)} · ${e(f.por)} · ${e((f.em || '').slice(0, 10))}</span><span class="sp"></span>${ap ? `<button class="s perigo" data-sol="rmFich" data-id="${f.id}" data-nome="${e(f.nome)}">Remover</button>` : ''}</div>`).join('')
      : '<p class="note">Nenhum outro anexo.</p>'
  }${ed && x.atual ? `<div class="bar"><span class="sol-anexar-m"><input type="file" id="sol-up-outro" multiple hidden data-mini="Anexar outro documento" data-solc="anexar" data-outro="1" data-g="${x.grupo}" data-cert="${x.id}" data-id="${x.id}"></span></div>` : ''}`;
}
// ---------------------------------------------------------------- PDF
solC.anexar = async t => {
  const L = [...t.files];
  if (!L.length) return;
  for (const f of L) {
    if (f.size > 25 * 1048576) throw new Error(f.name + ' é grande demais (máximo 25 MB).');
    await api('/api/sol/ficheiros?grupo=' + t.dataset.g + '&cert=' + (t.dataset.cert || '') + (t.dataset.outro ? '&outro=1' : '') + '&nome=' + encodeURIComponent(f.name) + '&tipo=' + encodeURIComponent(f.type || ''), { method: 'POST', body: f });
  }
  toast(L.length + ' ficheiro(s) anexado(s).', 'ok');
  await solRecarregar();
  solFicha(await solObter(+t.dataset.id), 'ver', '', t.dataset.outro ? 'outros' : 'fich');
};
solA.rmFich = async d => {
  if (!(await confirmar('Remover «' + d.nome + '» deste certificado? Vai para a Reciclagem e pode ser restaurado.', { ok: 'Remover' }))) return;
  const ficha = $('#dlg').querySelector('[data-sol=guardar]'),
    id = ficha ? +ficha.dataset.id : 0;
  await api('/api/sol/ficheiros/' + d.id, { method: 'DELETE' });
  toast('Ficheiro enviado para a Reciclagem.', 'ok');
  await solRecarregar();
  if (id) solFicha(await solObter(id), 'ver', '', 'fich');
};

// ---------------------------------------------------------------- apagar
solA.apagar = async d => {
  const im = await solGet('/api/sol/certificados/' + d.id + '/impacto');
  if (!im.atual) throw new Error(im.motivos[0] || 'Só se pode apagar a versão em vigor.');
  solDlg(
    modelo('soldadura/apagar', {
      titulo: 'Apagar o certificado ' + e(im.codigo),
      motivos: `<p>O certificado de <b>${e(im.nome)}</b> vai para a <b>Reciclagem</b> e pode ser restaurado durante o prazo definido.</p>${im.motivos.length ? `<ul>${im.motivos.map(m => `<li>${e(m)}</li>`).join('')}</ul>` : ''}`,
      campo: im.pedeReferencia ? `<div class="f" id="sol-fap"><label class="w">Para confirmar, escreva CONFIRMO *<input data-f="ref" autocomplete="off" placeholder="CONFIRMO"></label></div>` : '',
      botoes: `<button class="s" data-sol="abrir" data-id="${im.id}">Cancelar</button><span class="sp"></span><button class="p perigo" data-sol="apagarOk" data-id="${im.id}">Apagar</button>`
    })
  );
};
solA.apagarOk = async d => {
  const ref = $('#sol-fap') ? solLer('#sol-fap').ref : '';
  await api('/api/sol/certificados/' + d.id + '?confirmar=' + encodeURIComponent(ref || ''), { method: 'DELETE' });
  solFechar();
  toast('Certificado enviado para a Reciclagem.', 'ok');
  await solRecarregar();
};

// ---------------------------------------------------------------- juntar certificados
/** «Juntar»: o certificado escolhido (e as suas versões) passa a ser versão anterior de outro certificado do mesmo soldador. Serve para as
 *  substituições: um certificado pode ser substituído por outro que já existe, e vários podem ser substituídos pelo mesmo. */
const solNorm = t => String(t || '').toUpperCase().replace(/[^A-Z0-9]/g, '');
solA.juntar = async d => {
  const x = await solObter(+d.id),
    ops = await solGet('/api/sol/certificados/' + x.id + '/juntar-opcoes'),
    lista = solS.d.certs.find(z => z.id === x.id) || {},
    sug = ops.find(o => solNorm(o.codigo) === solNorm(lista.substituto));
  const volta = `<button class="s" data-sol="abrir" data-id="${x.id}">Cancelar</button>`;
  if (!ops.length) {
    solDlg(`<h2>Juntar a outro certificado</h2><p>Não há outro certificado em vigor do soldador <b>${e(x.nome)}</b> (nº ${e(x.num)}) a que se possa juntar o <b>${e(x.codigo)}</b>.</p><div class="bar sol-fim"><span class="sp"></span>${volta}</div>`);
    return;
  }
  solDlg(
    `<h2>Juntar a outro certificado</h2>
    <p>O certificado <b>${e(x.codigo)}</b> (${e(x.nome)}, nº ${e(x.num)}) deixa de aparecer na lista e passa a ser uma <b>versão anterior</b> do certificado que escolher. O número, as datas, o PDF e as validações dele ficam guardados nessa versão. Pode juntar vários certificados ao mesmo.</p>
    <div class="f" id="sol-fj"><label class="w">Juntar ao certificado *<select data-f="destinoId"><option value="">— escolha o certificado —</option>${ops.map(o => `<option value="${o.id}"${sug && sug.id === o.id ? ' selected' : ''}>${e(o.codigo)} · v${o.versao}${o.processo ? ' · ' + e(o.processo) : ''}${o.vencimento ? ' · vence ' + e(fmt(o.vencimento)) : ''}${sug && sug.id === o.id ? ' (sugerido: substitui este)' : ''}</option>`).join('')}</select></label>
    <label class="w">Motivo (opcional)<textarea data-f="motivo" rows="2" placeholder="Ex.: substituído pelo certificado emitido em 2026"></textarea></label></div>
    <p class="note">Só se juntam certificados do mesmo soldador. As versões do conjunto ficam numeradas por ordem de execução.</p>
    <div class="bar sol-fim"><button class="p" data-sol="juntarOk" data-id="${x.id}">Juntar</button><span class="sp"></span>${volta}</div>`
  );
};
solA.separar = async d => {
  const x = await solObter(+d.id);
  solDlg(`<h2>Separar esta versão</h2><p>O certificado <b>${e(x.codigo)}</b> volta a ser um <b>certificado próprio</b>, em vigor, com o seu PDF, as suas datas e as suas imagens, e deixa de ser versão anterior de outro certificado. As versões que ficam são renumeradas.</p>
    <p class="note">As validações já registadas ficam no certificado de onde sai; o separado recebe o histórico inicial a partir das datas que traz.</p>
    <div class="bar sol-fim"><button class="p" data-sol="separarOk" data-id="${x.id}">Separar</button><span class="sp"></span><button class="s" data-sol="abrir" data-id="${x.id}">Cancelar</button></div>`);
};
solA.separarOk = async d => {
  const r = await solEnviar('POST', '/api/sol/certificados/' + d.id + '/separar', {});
  toast('Versão separada: ' + r.codigo + ' voltou a ser um certificado próprio.', 'ok');
  await solRecarregar();
  solFicha(r, 'ver');
};
solA.juntarOk = async d => {
  const o = solLer('#sol-fj');
  if (!o.destinoId) throw new Error('Escolha o certificado a que vai juntar.');
  const r = await solEnviar('POST', '/api/sol/certificados/' + d.id + '/juntar', { destinoId: +o.destinoId, motivo: o.motivo });
  toast('Certificados juntados: o anterior ficou nas versões de ' + r.codigo + '.', 'ok');
  await solRecarregar();
  solFicha(r, 'ver', '', 'hist');
};
