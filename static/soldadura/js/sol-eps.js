/* build:3 */
/* =====================================================================
   SOLDADURA — EPS e habilitados (a lista, o anexo da EPS, criar/editar/apagar EPS).
   (continuação de sol-base.js; carrega logo a seguir, na mesma ordem em que o código já estava)
   ===================================================================== */
// ---------------------------------------------------------------- EPS E HABILITADOS
const SOL_HAB = ['Não habilitado', 'Atenção', 'Habilitado'];
const solThn = (e_, q) => ((q.tm || 0) > e_.tm ? 'só ≥ ' + solN(q.tm) + ' mm' : q.tx && (!e_.tx || e_.tx > q.tx) ? 'só até ' + solN(q.tx) + ' mm' : '');
/** Os certificados que cobrem a EPS escolhida (um item por certificado). */
const solEpsLinhas = ep => ep.hab.map(([cid, q]) => ({ c: solCert(cid), q })).filter(o => o.c);
const solEpsAtual = () => (solS.d.eps.find(z => z.n === solS.eps) || solS.d.eps[0]);
/** Os detalhes da EPS (processo, junta, posição…, critério e anexo) podem ficar escondidos: a lista de soldadores ganha espaço. Fica lembrado neste navegador. */
const solEpsOculto = () => {
  try {
    return localStorage.getItem('sgq-sol-eps-det') === '0';
  } catch (x) {
    return !!solS.epsDet0;
  }
};
solA.epsDet = () => {
  const novo = !solEpsOculto();
  solS.epsDet0 = novo;
  try {
    localStorage.setItem('sgq-sol-eps-det', novo ? '0' : '1');
  } catch (x) {}
  render();
};
function solEps() {
  const d = solS.d,
    E = d.eps,
    nova = solEd() ? '<button class="p" data-sol="epsEd" data-n="novo">＋ Nova EPS</button>' : '';
  if (!E.some(z => z.n === solS.epsAberta)) solS.epsAberta = null;
  // sem EPS aberta: a lista padrão de todas as EPS (clicar numa linha abre a EPS com os soldadores habilitados)
  if (!solS.epsAberta) return solPagina('EPS e habilitados', 'Clique numa EPS para ver os soldadores cujo certificado a cobre (processo, junta, posição, passes e espessura).', LP.corpo('sol_epsl'), nova);
  solS.eps = solS.epsAberta;
  const ep = E.find(z => z.n === solS.eps);
  const rows = solEpsLinhas(ep);
  const detalhe = `<div class="sol-eh${solEpsOculto() ? ' sol-eh0' : ''}"><div><div class="sol-eht"><h3>EPS ${ep.n} · ${e(ep.t)}</h3><button class="s" data-sol="epsDet" aria-expanded="${!solEpsOculto()}" title="Mostra ou esconde os detalhes da EPS, para a lista de soldadores ter mais espaço">${solEpsOculto() ? '▾ Mostrar detalhes' : '▴ Ocultar detalhes'}</button>${solEd() ? `<div class="bar"><button class="s" data-sol="epsEd" data-n="${ep.n}">✎ Editar EPS</button>${solApagar() ? `<button class="s perigo" data-sol="epsApagar" data-n="${ep.n}">Apagar EPS</button>` : ''}</div>` : ''}</div><dl class="sol-dl"><dt>Processo</dt><dd>${e(ep.pr.join(' + '))}</dd><dt>Junta</dt><dd>${e(ep.j === 'STUD' ? 'Conectores (stud)' : ep.j)}</dd><dt>Posição</dt><dd>${ep.p === 'all' ? 'Todas, exceto PG e J-L045' : e(ep.p)}</dd><dt>Espessuras</dt><dd>${e(ep.th)} mm</dd><dt>RQPS</dt><dd>${e(ep.q || '—')}</dd><dt>Versão</dt><dd>${e(ep.v)}</dd></dl><p class="note">Critério: gama de qualificação de cada certificado (processo, junta, posição, passes e espessura mínima). Confirmar espessura máxima e diâmetro no certificado.</p></div>${solEpsAnexo(ep)}</div>
    <h3>Soldadores com certificado aplicável (${rows.length})</h3>${LP.corpo('sol_eps')}`;
  return solPagina(
    'EPS e habilitados',
    'Para cada EPS, os soldadores cujo certificado cobre processo, junta, posição, passes e espessura.',
    modelo('soldadura/eps', {
      pilulas: '<button class="s" data-sol="epsLista">← Todas as EPS</button>',
      detalhe
    }),
    solEd() ? '<button class="p" data-sol="epsEd" data-n="novo">＋ Nova EPS</button>' : ''
  );
}
/** Anexo da EPS (PDF ou imagem da folha): miniatura pequena, com «Abrir» e (quem edita) «Trocar anexo». */
function solEpsAnexo(ep) {
  const url = `/api/sol/eps/${ep.n}/imagem`,
    pdf = ep.mime === 'application/pdf',
    vista = !ep.img
      ? '<div class="sol-th sol-th0">Sem anexo</div>'
      : pdf
        ? `<a class="sol-th sol-th0" href="${url}" target="_blank" rel="noopener" title="Abrir o PDF">📄<span>PDF</span></a>`
        : `<a href="${url}" target="_blank" rel="noopener" title="Abrir em tamanho real"><img class="sol-th" alt="EPS ${ep.n}" src="${url}" loading="lazy"></a>`;
  return `<div class="sol-anx">${vista}<small>${e(ep.img ? ep.arq || 'EPS ' + ep.n : '')}</small><div class="bar">${ep.img ? `<button class="s" data-sol="epsAbrir" data-n="${ep.n}">Abrir</button>` : ''}${solEd() ? `<button class="s" data-sol="epsPick" data-n="${ep.n}">${ep.img ? 'Trocar anexo' : 'Anexar'}</button>` : ''}</div></div>`;
}
async function solEpsEnviar(n, f) {
  if (f.size > 25 * 1048576) throw new Error(f.name + ' é grande demais (máximo 25 MB).');
  await api('/api/sol/eps/' + n + '/imagem?nome=' + encodeURIComponent(f.name) + '&tipo=' + encodeURIComponent(f.type || ''), { method: 'POST', body: f });
}
solA.epsAbrir = d => window.open('/api/sol/eps/' + d.n + '/imagem', '_blank', 'noopener');
/** Escolhe o ficheiro com um seletor criado na hora (fora da página) e envia-o como novo anexo da EPS. */
solA.epsPick = d => {
  const i = document.createElement('input');
  i.type = 'file';
  i.accept = 'application/pdf,image/*';
  i.onchange = async () => {
    const f = i.files[0];
    if (!f) return;
    try {
      await solEpsEnviar(+d.n, f);
      toast('Anexo da EPS ' + d.n + ' atualizado.', 'ok');
      await solRecarregar();
    } catch (x) {
      toast(x.message || String(x), 'erro');
    }
  };
  i.click();
};
const SOL_ESP = [['', 'Normal'], ['tub', 'Tubos'], ['chs', 'Perfis tubulares (CHS)'], ['car', 'Carrinho'], ['rob', 'Robot'], ['rep', 'Reparações (multiprocesso)'], ['saw', 'Arco submerso (SAW)']];
const solSel = (rot, k, v, L) => `<label>${rot}<select data-f="${k}">${L.map(([a, t]) => `<option value="${e(a)}"${a === v ? ' selected' : ''}>${e(t)}</option>`).join('')}</select></label>`;
/** Janela para criar ou editar uma EPS (dados e anexo). O nº não se muda depois de criada: é por ele que os certificados se ligam à EPS. */
solA.epsEd = d => {
  const novo = d.n === 'novo',
    ep = novo ? { n: Math.max(0, ...solS.d.eps.map(z => z.n)) + 1, t: '', pr: [], j: 'BW', p: 'all', th: '', q: '', m: false, sp: '', v: '', tm: '', tx: null, img: false } : solS.d.eps.find(z => z.n === +d.n);
  if (!ep) return;
  const campos =
    solF('Nº da EPS', 'n', ep.n, { type: 'number', ob: 1, dis: !novo }) +
    solF('Nome da EPS', 't', ep.t, { w: 1, ob: 1 }) +
    solF('Processos (separados por vírgula)', 'pr', ep.pr.join(', '), { ob: 1, ph: 'ex.: 135, 138' }) +
    solSel('Junta *', 'j', ep.j, [['BW', 'Topo a topo (BW)'], ['FW', 'Canto (FW)'], ['STUD', 'Conectores (stud)']]) +
    solF('Posição', 'p', ep.p, { ob: 1, ph: 'all = todas, ou PA, PB…' }) +
    solSel('Tipo especial', 'sp', ep.sp, SOL_ESP) +
    solF('Espessuras (texto)', 'th', ep.th, { ph: 'ex.: 3 a 24' }) +
    solF('Espessura mínima (mm)', 'tm', solN(ep.tm), { ob: 1 }) +
    solF('Espessura máxima (mm)', 'tx', solN(ep.tx)) +
    solF('RQPS', 'q', ep.q) +
    solF('Versão', 'v', ep.v) +
    `<label class="ck"><input type="checkbox" data-f="m" ${ep.m ? 'checked' : ''}> Multipasse</label>`;
  solDlg(
    modelo('soldadura/eps-ficha', {
      titulo: novo ? 'Nova EPS' : 'Editar a EPS ' + ep.n,
      campos,
      anexo: `<label class="w">Anexo da EPS (PDF ou imagem)${novo ? '' : ' — escolha um ficheiro para trocar o atual'}<input type="file" id="sol-epsf" accept="application/pdf,image/*"></label>${ep.img ? `<small class="note">Atual: ${e(ep.arq || 'EPS ' + ep.n)}</small>` : ''}`,
      botoes: `<button class="p" data-sol="epsGuardar" data-modo="${novo ? 'novo' : 'editar'}" data-n="${ep.n}">Guardar</button><span class="sp"></span><button class="s" data-sol="fechar">Cancelar</button>`
    })
  );
};
solA.epsGuardar = async d => {
  const o = solLer('#sol-fe'),
    f = $('#sol-epsf')?.files[0];
  let n = +d.n;
  if (d.modo === 'novo') n = (await solEnviar('POST', '/api/sol/eps', o)).n;
  else await solEnviar('PUT', '/api/sol/eps/' + n, o);
  if (f) await solEpsEnviar(n, f);
  solFechar();
  solS.eps = n;
  toast('EPS ' + n + ' guardada.', 'ok');
  await solRecarregar();
};
/** Apaga a EPS: vai para a Reciclagem (com o anexo) e pode ser restaurada de lá. */
solA.epsApagar = async d => {
  const ep = solS.d.eps.find(z => z.n === +d.n);
  if (!ep) return;
  const n = ep.hab.length;
  if (!(await confirmar(`Apagar a EPS ${ep.n} (${ep.t})? ${n ? 'Há ' + n + ' certificado(s) que a cobrem; deixam de a ver nas habilitações.' : ''} Vai para a Reciclagem e pode ser restaurada de lá.`, { ok: 'Apagar' }))) return;
  await solEnviar('DELETE', '/api/sol/eps/' + ep.n);
  solS.eps = null;
  toast('EPS ' + ep.n + ' enviada para a Reciclagem.', 'ok');
  await solRecarregar();
};
solA.eps = d => {
  solS.eps = solS.epsAberta = +d.n;
  render();
};
solA.epsLista = () => {
  solS.epsAberta = null;
  render();
};
