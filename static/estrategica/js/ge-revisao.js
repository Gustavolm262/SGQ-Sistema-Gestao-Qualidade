/* build:2 */
/* =====================================================================
   GESTÃO ESTRATÉGICA › Revisão pela gestão — os pontos 1 a 5 saem sozinhos dos dados do programa; os restantes escrevem-se aqui e guardam-se por ano.
   O PDF (8 secções) é gerado no servidor (GET /api/ge/revisao.pdf). Permissão própria: módulo «gerev».
   ===================================================================== */

const GE_PLURAL = { F: 'Pontos fortes', W: 'Pontos fracos', O: 'Oportunidades', T: 'Ameaças' };

function geRevisao() {
  const D = geS.d,
    pode = geRevEd() && !geBloq(),
    R = D.revisao || {};
  const lista = (L, vazio) => (L.length ? `<ul>${L.join('')}</ul>` : `<p class="note">${vazio}</p>`);
  const sw = q => D.itens.filter(x => x.q === q);
  const contexto = lista(
    GE_Q.map(([q, t]) => `<li><b>${GE_PLURAL[q]}:</b> ${sw(q).length} ${q === 'F' ? '' : `(${sw(q).filter(x => x.nivel >= 15).length} com nível 15 ou mais)`}</li>`),
    ''
  );
  const prio = D.itens.filter(x => x.q !== 'F' && x.nivel >= 15).sort((a, b) => b.nivel - a.nivel);
  const riscos = lista(
    prio.map(x => `<li><b>${e(x.tipo)} ${e(x.ref)} · nível ${x.nivel}</b> — ${e(x.texto)}${x.medida ? `<br><small>Medida: ${e(x.medida)}</small>` : '<br><span class="ge-falta">sem medida definida</span>'}</li>`),
    'Nenhum item com nível 15 ou mais.'
  );
  const objetivos = lista(
    D.objetivos.map(o => {
      const i = geInd(o.indId),
        s = i && geSerie(i);
      return `<li>${e(o.texto)} — <b>${s && s.a != null ? geN(s.a) + ' ' + e(i.unidade) : 'sem dados'}</b> (meta ${i ? e(geMeta(i)) : '—'}) ${s ? geChip(s.e) : ''}</li>`;
    }),
    'Sem objetivos definidos.'
  );
  const k = D.kpis;
  const nCump = D.indicadores.filter(i => i.ativo && geSerie(i).e === 'n');
  const indicadores =
    `<p>Eficácia do SGQ em ${D.ano}: <b>${k.eficacia == null ? '–' : k.eficacia + '%'}</b> — ${k.cumprem} cumprem, ${k.naoCumprem} não cumprem, ${k.semDados} sem dados e ${k.aDefinir} com meta a definir.</p>` +
    lista(nCump.map(i => `<li><b>${e(i.num)}</b> ${e(i.nome)} — ${e(geResAnual(i))} (meta ${e(geMeta(i))})</li>`), 'Nenhum indicador fora da meta.');
  const nc = D.nc
    ? (() => {
        const a = D.nc.anos.find(x => x.ano === D.ano) || { emitidas: 0, noPrazo: 0, foraPrazo: 0, abertas: 0, atrasadas: 0 };
        return `<p>Em ${D.ano}: ${a.emitidas} não conformidades emitidas, ${a.noPrazo} fechadas no prazo, ${a.foraPrazo} fora do prazo, ${a.abertas} abertas (${a.atrasadas} atrasadas). Neste momento: ${D.nc.abertos} abertas, ${D.nc.atrasados} atrasadas e ${D.nc.acoesAtrasadas} ações atrasadas.</p>`;
      })()
    : '<p class="note">Sem acesso ao módulo de Não Conformidades.</p>';
  const ta = (c, rot, linhas) => `<label>${e(rot)}<textarea data-f="${c}" rows="${linhas || 3}"${pode ? '' : ' disabled'}>${e(R[c] || '')}</textarea></label>`;
  const pontos = D.revCampos.map(([c, rot]) => ta(c, rot)).join('');
  const fin = Object.fromEntries(D.revFinais);
  const conclusoes = ta('concl', fin.concl, 6);
  const aprov =
    `<label>${e(fin.pres)}<input type="text" data-f="pres" value="${e(R.pres || '')}"${pode ? '' : ' disabled'}></label>` +
    `<label>${e(fin.elab)}<input type="text" data-f="elab" value="${e(R.elab || '')}"${pode ? '' : ' disabled'}></label>` +
    `<label>${e(fin.dte)}<input type="date" data-f="dte" value="${e(R.dte || '')}"${pode ? '' : ' disabled'}></label>` +
    `<label>${e(fin.apr)}<input type="text" data-f="apr" value="${e(R.apr || '')}"${pode ? '' : ' disabled'}></label>` +
    `<label>${e(fin.dta)}<input type="date" data-f="dta" value="${e(R.dta || '')}"${pode ? '' : ' disabled'}></label>`;
  const botoes =
    geSeletorAno() +
    '<button class="s" data-ge="pdfRevisao">⬇ Descarregar PDF</button>' +
    (pode ? '<button class="p" data-ge="revGravar">Guardar</button>' : '');
  return modelo('estrategica/revisao', {
    cabecalho: geCab('Revisão pela gestão', `Ano de referência: ${D.ano}.${D.dataRevisao ? ' Próxima revisão: ' + e(D.dataRevisao) + '.' : ''}`, botoes) + geAvisoFecho(),
    contexto, riscos, objetivos, indicadores, nc, pontos, conclusoes, aprovacao: aprov
  });
}
geA.revGravar = async () => {
  const campos = {};
  document.querySelectorAll('.ge-rev [data-f]').forEach(t => {
    if (t.disabled) return;
    if ((geS.d.revisao[t.dataset.f] || '') !== t.value) campos[t.dataset.f] = t.value;
  });
  if (!Object.keys(campos).length) return toast('Nada para guardar.');
  await geEnviar('PUT', '/api/ge/revisao', { ano: geS.ano, campos });
  toast('Revisão guardada.');
  await geCarregar();
};
geA.pdfRevisao = () => {
  window.location.href = '/api/ge/revisao.pdf?ano=' + geS.ano; // o servidor responde com «attachment»: descarrega sem sair da página
};
