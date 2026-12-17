/* build:12 */
/* =====================================================================
   RMM › ADMINISTRAÇÃO — alertas e prazos e ligação aos cadastros de Pessoas. A auditoria do RMM está em Configurações › Auditoria (secção RMM). As permissões ficam em Configurações › Utilizadores.
   ===================================================================== */

/** Sub-abas da Administração. A Reciclagem usa a mesma permissão da Reciclagem de Configurações (só aparece a quem a pode ver). */
const rmAdAbas = () => [['alertas', 'Alertas e prazos'], ['pessoas', 'Pessoas e detentores'], ...(podeVerCfg('lixeira') ? [['lixeira', 'Reciclagem']] : [])];
const rmAd = { cfg: null, porLigar: null }; // dados de cada separador, carregados quando se abre

function rmAdmV() {
  const abas = rmAdAbas(),
    sub = abas.some(x => x[0] === rmS.adSub) ? rmS.adSub : 'alertas';
  return modelo('rmm/admin', { cabecalho: rmCab('Administração', 'Alertas e prazos, ligação às Pessoas e Reciclagem. Quem tem acesso ao RMM define-se em Configurações › Utilizadores.'), abas: abas.map(([k, t]) => `<button role="tab" aria-selected="${sub === k}" data-rm="adSub" data-k="${k}">${t}</button>`).join(''), corpo: { alertas: rmAdAlertas, pessoas: rmAdPessoas, lixeira: vLix }[sub]() });
}
rmA.adSub = d => {
  rmS.adSub = d.k;
  Object.assign(rmAd, { cfg: null, porLigar: null });
  LIX = null; // a Reciclagem volta a pedir os dados ao servidor
  render();
};
const rmAdCarga = (chave, url, depois) => {
  if (rmAd[chave] !== null) return false;
  rmAd[chave] = 'a';
  rmGet(url).then(r => {
    rmAd[chave] = r;
    if (tab === 'rm_ad' || emCfg('ale')) render(); // (os alertas do RMM também aparecem em Configurações › Alertas)
  }).catch(x => toast(x.message, 'erro'));
  return true;
};
const rmAdAguarde = '<div class="rm-vazio">A carregar…</div>';

// ---------------------------------------------------------------- alertas e prazos
function rmAdAlertas() {
  if (rmAdCarga('cfg', '/api/rmm/config') || rmAd.cfg === 'a') return rmAdAguarde;
  const c = rmAd.cfg,
    ed = rmEdAd(),
    dis = ed ? '' : ' disabled';
  return modelo('rmm/alertas', { campoAviso: rmF('Avisar quando faltarem (dias)', 'avisoDias', c.avisoDias, { type: 'number', dis: !ed }), campoUrgente: rmF('«Urgente» quando faltarem (dias)', 'urgenteDias', c.urgenteDias, { type: 'number', dis: !ed }), campoRever: rmF('Rever os critérios de (meses em meses)', 'reverMeses', c.reverMeses, { type: 'number', dis: !ed }), alertasAtivos: c.alertasAtivos ? 'checked' : '', desativar: dis, ultimoAlerta: c.ultimoAlerta ? 'Último aviso automático: ' + fmt(c.ultimoAlerta) + '.' : 'Ainda não houve avisos automáticos.', botoesGuardar: ed ? '<div class="bar"><button class="p" data-rm="adCfgOk">Guardar</button><button class="s" data-rm="adAvisosJa">Criar os avisos agora</button><button class="s" data-rm="adPrev">Ver o que seria avisado</button></div>' : '<div class="bar"><button class="s" data-rm="adPrev">Ver o que seria avisado</button></div>' });
}
rmA.adCfgOk = async () => {
  const o = rmLer('#rm-fcfg');
  await rmEnviar('PUT', '/api/rmm/config', { avisoDias: o.avisoDias, urgenteDias: o.urgenteDias, reverMeses: o.reverMeses, alertasAtivos: o.alertasAtivos });
  toast('Configuração guardada.', 'ok');
  rmAd.cfg = null;
  await rmRecarregar();
};
rmA.adAvisosJa = async () => {
  const r = await rmEnviar('POST', '/api/rmm/alertas/enviar', {});
  toast(r.criadas + ' aviso(s) criado(s) nas Notificações.', 'ok');
};
rmA.adPrev = async () => {
  const r = await rmGet('/api/rmm/alertas/previsao');
  rmDlg(modelo('rmm/resumo-dia', { nRmm: r.n, plural: r.n === 1 ? '' : 's', destinatarios: r.destinatarios.length ? e(r.destinatarios.join(', ')) : '<b>ninguém ainda</b> (é preciso uma conta ligada a uma pessoa, com acesso de edição ao RMM)', texto: e(r.texto || 'Sem alertas.') }), true);
};

// ---------------------------------------------------------------- pessoas e detentores
function rmAdPessoas() {
  if (rmAdCarga('porLigar', '/api/rmm/por-ligar') || rmAd.porLigar === 'a') return rmAdAguarde;
  const l = rmAd.porLigar,
    ed = rmEdAd();
  if (!l.length) return '<div class="rm-ok rm-ok-g">✔ Todos os detentores e executantes estão ligados a pessoas do cadastro.</div><p class="note">Os detentores escolhem-se nas fichas dos RMMs, a partir de Configurações › Pessoas.</p>';
  return modelo('rmm/pessoas', { botoes: ed ? '<div class="bar"><button class="s" data-rm="adLigarAuto">Ligar automaticamente (mesmo nome ou código)</button><button class="p" data-rm="adLigarSel">Ligar os escolhidos</button></div>' : '', linhas: l.map(o => `<tr><td><b>${e(o.nome)}</b></td><td>${o.equipamentos}</td><td>${o.calibracoes}</td><td><select data-nome="${e(o.nome)}"${ed ? '' : ' disabled'} aria-label="Pessoa para ${e(o.nome)}">${rmOpts(pessoasSecao('rmm').map(p => [p.id, p.nome + (p.setor ? ' · ' + p.setor : '') + (p.codigo ? ' (' + p.codigo + ')' : '')]), '', '— escolher —')}</select></td></tr>`).join('') });
}
const rmLigou = r => {
  toast(r.ligados + ' registo(s) ligado(s) às pessoas.' + (r.semPessoa.length ? ' Faltam ' + r.semPessoa.length + ' nome(s).' : ''), 'ok');
  rmAd.porLigar = null;
  return rmRecarregar();
};
rmA.adLigarAuto = async () => rmLigou(await rmEnviar('POST', '/api/rmm/ligar-pessoas', {}));
rmA.adLigarSel = async () => {
  const mapa = {};
  document.querySelectorAll('#rm-lig select').forEach(s => {
    if (s.value) mapa[s.dataset.nome] = +s.value;
  });
  if (!Object.keys(mapa).length) return toast('Escolha pelo menos uma pessoa.', 'info');
  await rmLigou(await rmEnviar('POST', '/api/rmm/ligar-pessoas', { mapa }));
};

