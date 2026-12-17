/* build:17 */
/* =====================================================================
   SOLDADURA — Dados a corrigir, Administração (alertas e Reciclagem) e ligação de soldadores a pessoas.
   (continuação de sol-base.js; carrega logo a seguir, na mesma ordem em que o código já estava)
   ===================================================================== */
// ---------------------------------------------------------------- DADOS A CORRIGIR
function solCorrigir() {
  return solPagina('Dados a corrigir', 'Diferenças encontradas ao cruzar os registos de validação com os certificados. Corrija no certificado (Editar) quando for engano de escrita, ou crie uma Nova versão numa renovação.', LP.corpo('sol_corr'));
}

// ---------------------------------------------------------------- ADMINISTRAÇÃO (alertas e Reciclagem)
const solAdAbas = () => [['alertas', 'Alertas e prazos'], ['pessoas', 'Soldadores e pessoas'], ['imagens', 'Cadastro de imagens'], ...(podeVerCfg('lixeira') ? [['lixeira', 'Reciclagem']] : [])];
function solAdmin() {
  const abas = solAdAbas(),
    sub = abas.some(x => x[0] === solS.adSub) ? solS.adSub : 'alertas';
  return modelo('soldadura/admin', {
    cabecalho:
      sub === 'imagens'
        ? solCab('Administração', 'Cada imagem existe uma só vez e liga-se aos certificados na ficha.', solEd() ? '<button class="p" data-sol="imNova">＋ Adicionar imagem</button>' : '')
        : solCab('Administração', 'Alertas e prazos, ligação dos soldadores às Pessoas, cadastro de imagens e Reciclagem. Quem tem acesso à Soldadura define-se em Configurações › Utilizadores.'),
    abas: abas.map(([k, t]) => `<button role="tab" aria-selected="${sub === k}" data-sol="adSub" data-k="${k}">${t}</button>`).join(''),
    corpo: { alertas: solAdAlertas, pessoas: solAdPessoas, imagens: solAdImagens, lixeira: vLix }[sub]()
  });
}
solA.adSub = d => {
  solS.adSub = d.k;
  solS.cfg = null;
  solS.lig = null;
  LIX = null;
  render();
};
function solAdAlertas() {
  if (solS.cfg === null) {
    solS.cfg = 'a';
    solGet('/api/sol/config')
      .then(r => {
        solS.cfg = r;
        if (tab === 'sol_ad') render();
      })
      .catch(x => toast(x.message, 'erro'));
  }
  if (solS.cfg === 'a') return '<div class="sol-vazio">A carregar…</div>';
  const c = solS.cfg,
    ed = solEdAd();
  mnDestIniciar(c.destinatariosIds, c.pessoas, ed); // etiquetas + busca, como nos outros módulos
  return modelo('soldadura/alertas', {
    campoExterno: solF('Validação externa: avisar quando faltarem (dias)', 'avisoExterno', c.avisoExterno, { type: 'number', dis: !ed }),
    campoInterno: solF('Validação interna: avisar quando faltarem (dias)', 'avisoInterno', c.avisoInterno, { type: 'number', dis: !ed }),
    tipos: [['avisarVencidas', 'Vencidas (externas vencidas e revalidações internas em atraso)'], ['avisarPorVencer', 'A vencer (dentro dos dias indicados acima)'], ['avisarEmDia', 'Em dia (só o total, no resumo)']]
      .map(([k, t]) => `<label class="ck"><input type="checkbox" data-f="${k}"${c[k] ? ' checked' : ''}${ed ? '' : ' disabled'}> ${t}</label>`)
      .join(''),
    destinatarios: mnDestHtml(),
    alertasAtivos: c.alertasAtivos ? 'checked' : '',
    desativar: ed ? '' : ' disabled',
    ultimoAlerta: c.ultimoAlerta ? 'Último resumo criado em ' + e(fmt(c.ultimoAlerta)) + '.' : 'Ainda não foi criado nenhum resumo.',
    botoes: ed ? '<div class="bar"><button class="p" data-sol="cfgOk">Guardar</button><button class="s" data-sol="avisosJa">Criar os avisos agora</button><button class="s" data-sol="prev">Ver o resumo de hoje</button></div>' : '<div class="bar"><button class="s" data-sol="prev">Ver o resumo de hoje</button></div>'
  });
}
solA.cfgOk = async () => {
  const o = solLer('#sol-fcfg');
  await solEnviar('PUT', '/api/sol/config', { avisoExterno: o.avisoExterno, avisoInterno: o.avisoInterno, alertasAtivos: o.alertasAtivos, avisarVencidas: o.avisarVencidas, avisarPorVencer: o.avisarPorVencer, avisarEmDia: o.avisarEmDia, destinatariosIds: MN_DEST.ids });
  toast('Configuração guardada.', 'ok');
  solS.cfg = null;
  solS.le = solS.li = '';
  await solRecarregar();
};
solA.avisosJa = async () => {
  let r = await solEnviar('POST', '/api/sol/alertas/enviar', {});
  if (r.jaHoje) {
    if (!(await confirmar('Os avisos de hoje já foram criados. Criar de novo? As pessoas recebem outra notificação.', { ok: 'Criar de novo' }))) return;
    r = await solEnviar('POST', '/api/sol/alertas/enviar', { repetir: true });
  }
  toast(r.criadas + ' aviso(s) criado(s) nas Notificações.', 'ok');
};
solA.prev = async () => {
  const r = await solGet('/api/sol/alertas/previsao');
  solDlg(modelo('soldadura/resumo-dia', { n: r.n, plural: r.n === 1 ? '' : 's', destinatarios: r.destinatarios.length ? e(r.destinatarios.join(', ')) : '<b>ninguém ainda</b> (é preciso uma conta ligada a uma pessoa, com acesso de edição à Soldadura)', texto: e(r.texto || 'Sem alertas.') }));
};

// ---------------------------------------------------------------- soldadores e pessoas
/** Os certificados trazidos do ficheiro antigo só têm o nº e o nome em texto: aqui escolhe-se a pessoa do cadastro de cada soldador. */
function solAdPessoas() {
  if (solS.lig == null) {
    solS.lig = 'a';
    solGet('/api/sol/por-ligar')
      .then(r => {
        solS.lig = r;
        if (tab === 'sol_ad') render();
      })
      .catch(x => toast(x.message, 'erro'));
  }
  if (solS.lig === 'a') return '<div class="sol-vazio">A carregar…</div>';
  const L = solS.lig,
    ed = solEd();
  if (!L.soldadores.length) return '<div class="sol-cartao"><b>✔ Todos os soldadores estão ligados a pessoas do cadastro.</b><p class="note">Novos certificados escolhem a pessoa na própria ficha. O nome e o nº de soldador acompanham o cadastro de Pessoas.</p></div>';
  const op = sug => '<option value="">— escolher —</option>' + L.pessoas.map(p => `<option value="${p.id}"${p.id === sug ? ' selected' : ''}>${e(p.nome)}${p.numSoldador ? ' · Nº ' + e(p.numSoldador) : ' · (sem nº)'}</option>`).join('');
  return modelo('soldadura/ligar', {
    aviso: e(L.pessoas.length ? 'Estes soldadores ainda estão só em texto. Ligue cada um à pessoa do cadastro: o nome e o nº de soldador passam a acompanhar o cadastro de Pessoas. Se a pessoa ainda não tem nº de soldador, fica com o do certificado.' : 'Ainda não há pessoas de um setor da Soldadura. Em Configurações › Setores marque «Soldadura» no(s) setor(es) dos soldadores e, em Configurações › Pessoas, indique o nº de soldador de cada um.'),
    botoes: ed ? '<div class="bar"><button class="s" data-sol="ligAuto">Ligar automaticamente (mesmo nº ou nome)</button><button class="s" data-sol="ligCriar" title="Cria no cadastro de Pessoas quem ainda lá não está (com o nome e o nº do certificado) e liga-os">Criar as pessoas em falta</button><button class="p" data-sol="ligSel">Ligar os escolhidos</button></div>' : '',
    linhas: L.soldadores.map(s => `<tr><td>${e(s.num)}</td><td><b>${e(s.nome)}</b></td><td>${s.certificados}</td><td><select data-num="${e(s.num)}"${ed ? '' : ' disabled'} aria-label="Pessoa">${op(s.sugerida)}</select></td></tr>`).join('')
  });
}
const solLigou = r => {
  toast(r.ligados + ' soldador(es) ligado(s) às pessoas.' + (r.conflitos.length ? ' Atenção: ' + r.conflitos.join(' | ') : ''), r.conflitos.length ? 'erro' : 'ok');
  solS.lig = null;
  return solRecarregar();
};
solA.ligCriar = async () => {
  if (!(await confirmar('Criar no cadastro de Pessoas os soldadores que ainda lá não estão? Ficam com o nome e o nº de soldador do certificado, no setor da Soldadura, e os certificados são ligados a eles.', { ok: 'Criar e ligar' }))) return;
  const r = await solEnviar('POST', '/api/sol/criar-pessoas', {});
  toast(r.criados + ' pessoa(s) criada(s) e ' + r.ligados + ' soldador(es) ligado(s).' + (r.conflitos.length ? ' Atenção: ' + r.conflitos.join(' | ') : ''), r.conflitos.length ? 'erro' : 'ok');
  solS.lig = null;
  await solRecarregar();
};
solA.ligAuto = async () => solLigou(await solEnviar('POST', '/api/sol/ligar-pessoas', {}));
solA.ligSel = async () => {
  const mapa = {};
  document.querySelectorAll('#sol-lig select').forEach(s => {
    if (s.value) mapa[s.dataset.num] = +s.value;
  });
  if (!Object.keys(mapa).length) return toast('Escolha pelo menos uma pessoa.', 'info');
  await solLigou(await solEnviar('POST', '/api/sol/ligar-pessoas', { mapa }));
};

// ---------------------------------------------------------------- RELATÓRIO POR PERÍODO (aba Relatórios)
// Período (de/até) + soldador (opcional): lista os certificados e as validações que caem no período; permite baixar CSV e um ZIP com os PDFs anexados.
const solRpQuery = r => '?' + ['de', 'ate', 'soldador'].map(k => k + '=' + encodeURIComponent(r[k] || '')).join('&');
const solRpEstado = t => `<span class="sol-c sol-s${t.startsWith('Vencido') ? 0 : t === 'A vencer' ? 1 : t === 'Em dia' ? 2 : 3}">${e(t)}</span>`;
function solRelPeriodo() {
  const ano = new Date().getFullYear(),
    r = (solS.rp = solS.rp || { de: ano + '-01-01', ate: ano + '-12-31', soldador: '', dados: null, estado: '', aberto: false, sols: null });
  if (!r.sols && r.estado !== 's') {
    // só a lista de soldadores (período vazio → resposta pequena); o relatório só é pedido ao clicar em «Gerar relatório»
    r.estado = 's';
    solGet('/api/sol/relatorio-periodo?de=1900-01-01&ate=1900-01-02')
      .then(d => {
        r.sols = d.soldadores;
        if (r.estado === 's') r.estado = '';
        if (tab === 'sol_rel') render();
      })
      .catch(() => (r.sols = []));
  }
  const d = r.dados,
    sols = r.sols || [],
    nome = (sols.find(x => x.num === r.soldador) || {}).nome,
    resumo = `${fmt(r.de)} a ${fmt(r.ate)} · ${r.soldador ? e(nome || 'Nº ' + r.soldador) : 'Todos os soldadores'}`,
    nVal = d ? d.vals.length : 0,
    nFich = d ? d.certs.reduce((s, x) => s + x.ficheiros, 0) + d.vals.reduce((s, x) => s + x.ficheiros, 0) : 0,
    sig = [r.de, r.ate, r.soldador].join('|'),
    cert = d
      ? pgFatia('solrpc', d.certs, sig).map(
          x =>
            `<tr><td><b>${e(x.nome)}</b><br><small class="note">Nº ${e(x.num)}</small></td><td>${e(x.codigo)} <small class="note">v${x.versao}${x.atual ? '' : ' · substituído'}</small></td><td>${fmt(x.execucao)}</td><td>${fmt(x.vencimento)}</td><td>${solRpEstado(x.estado)}</td><td>${x.ficheiros || '—'}</td><td><button class="s" data-sol="abrir" data-id="${x.id}">Abrir</button></td></tr>`
        ).join('')
      : '',
    vals = d
      ? pgFatia('solrpv', d.vals, sig).map(
          v =>
            `<tr><td><b>${e(v.nome)}</b><br><small class="note">Nº ${e(v.num)}</small></td><td>${e(v.codigo)}</td><td>${v.tipo === 'int' ? 'Interna' : 'Externa'}</td><td>${fmt(v.data)}${v.prevista ? ' <span class="pill sol-s1">Prevista</span>' : ''}</td><td>${fmt(v.ate)}</td><td>${e(v.por || '—')}</td><td>${v.ficheiros || '—'}</td><td><button class="s" data-sol="abrir" data-id="${v.certId}">Abrir</button></td></tr>`
        ).join('')
      : '',
    q = solRpQuery(r);
  return `<section class="sol-cartao" id="sol-rp" style="max-width:none"><div class="sol-filtros" style="margin:0;align-items:center">
      <h3 style="margin:0">Relatório por período</h3>
      <button class="${d ? 'p' : 's'}" data-sol="rpFiltro" aria-expanded="${r.aberto}">⚲ ${d ? 'Alterar filtro / gerar outro' : 'Filtro'}</button>${d ? `<span class="note">${resumo}</span>` : ''}
      ${d ? `<button class="s" data-sol="rpBaixar" data-ext="csv">⬇ CSV</button><button class="s" data-sol="rpBaixar" data-ext="pdf" title="Um só PDF: por soldador, o resumo do período seguido dos PDFs anexados (com marcadores)">⬇ PDF único</button><button class="s" data-sol="rpBaixar" data-ext="zip" ${nFich ? 'title="Todos os PDFs e imagens anexados nesse período"' : 'disabled title="Não há PDFs nem imagens anexados nos certificados e validações deste período"'}>⬇ ZIP com os PDFs${nFich ? ' (' + nFich + ')' : ' (sem PDFs)'}</button>` : ''}
    </div>
    ${
      r.aberto
        ? `<div class="sol-filtros" style="margin:10px 0 0;padding:10px;border:1px solid var(--line);border-radius:8px">
      <label>De<input type="date" data-f="de" value="${e(r.de)}"></label>
      <label>Até<input type="date" data-f="ate" value="${e(r.ate)}"></label>
      <label>Soldador<select data-f="soldador"><option value="">Todos os soldadores</option>${sols.map(s => `<option value="${e(s.num)}"${r.soldador === s.num ? ' selected' : ''}>${e(s.nome)} (Nº ${e(s.num)})</option>`).join('')}</select></label>
      <button class="p" data-sol="rpGerar">Gerar relatório</button>
      <p class="note" style="flex-basis:100%;margin:0">Certificados: execução do ensaio ou vencimento dentro do período. Validações: data dentro do período. Sem soldador, vêm todos. O ZIP leva os PDFs e imagens anexados.</p>
    </div>`
        : !d && r.estado !== 'a'
          ? '<p class="note" style="margin:6px 0 0">Clique em «Filtro» para escolher o período e o soldador e gerar o relatório.</p>'
          : ''
    }
    ${r.estado === 'a' ? '<div class="sol-vazio">A gerar…</div>' : r.estado === 'erro' ? '<div class="sol-vazio">Não foi possível gerar o relatório.</div>' : ''}
    ${
      d
        ? `<p class="note"><b>${d.certs.length}</b> certificado(s) e <b>${nVal}</b> validação(ões) no período.</p>
    <div class="subnav" role="tablist">
      <button role="tab" aria-selected="${r.aba !== 'v'}" data-sol="rpAba" data-k="c">Certificados (${d.certs.length})</button>
      <button role="tab" aria-selected="${r.aba === 'v'}" data-sol="rpAba" data-k="v">Validações (${nVal})</button>
    </div>
    ${
      r.aba === 'v'
        ? `<div class="sol-w"><table class="sol-tab" style="min-width:0;width:100%"><thead><tr><th>Soldador</th><th>Certificado</th><th>Tipo</th><th>Data</th><th>Válida até</th><th>Confirmado por / entidade</th><th>Ficheiros</th><th></th></tr></thead><tbody>${vals || '<tr><td colspan="8" class="note">Nenhuma validação no período.</td></tr>'}</tbody></table></div>${pgBarra('solrpv', nVal)}`
        : `<div class="sol-w"><table class="sol-tab" style="min-width:0;width:100%"><thead><tr><th>Soldador</th><th>Certificado</th><th>Execução do ensaio</th><th>Vencimento</th><th>Estado</th><th>Ficheiros</th><th></th></tr></thead><tbody>${cert || '<tr><td colspan="7" class="note">Nenhum certificado no período.</td></tr>'}</tbody></table></div>${pgBarra('solrpc', d.certs.length)}`
    }`
        : ''
    }</section>`;
}
solA.rpFiltro = () => {
  const r = solS.rp;
  if (r.aberto) Object.assign(r, { de: solLer('#sol-rp').de || '', ate: solLer('#sol-rp').ate || '', soldador: solLer('#sol-rp').soldador || '' });
  r.aberto = !r.aberto;
  render();
};
solA.rpGerar = () => {
  const r = solS.rp,
    f = solLer('#sol-rp');
  r.de = f.de || '';
  r.ate = f.ate || '';
  r.soldador = f.soldador || '';
  if (r.de && r.ate && r.de > r.ate) return toast('A data «De» tem de ser anterior à data «Até».', 'erro');
  r.aberto = false;
  r.dados = null;
  r.estado = 'a';
  render();
  solGet('/api/sol/relatorio-periodo' + solRpQuery(r))
    .then(d => {
      r.dados = d;
      r.estado = '';
      if (tab === 'sol_rel') render();
    })
    .catch(() => {
      r.estado = 'erro';
      if (tab === 'sol_rel') render();
    });
};
solA.rpAba = d => {
  solS.rp.aba = d.k;
  render();
};
solA.rpBaixar = async d => {
  const r = solS.rp,
    resp = await fetch('/api/sol/relatorio-periodo.' + d.ext + solRpQuery(r), { credentials: 'same-origin' });
  if (!resp.ok) return toast((await resp.text()) || 'Não foi possível gerar o ficheiro.', 'erro');
  const a = document.createElement('a');
  a.href = URL.createObjectURL(await resp.blob());
  a.download = d.ext === 'pdf' ? `soldadura-relatorio-${r.de || 'inicio'}_${r.ate || 'fim'}.pdf` : d.ext === 'zip' ? `soldadura-pdfs-${r.de || 'inicio'}_${r.ate || 'fim'}.zip` : 'soldadura-relatorio-periodo.csv';
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
};
