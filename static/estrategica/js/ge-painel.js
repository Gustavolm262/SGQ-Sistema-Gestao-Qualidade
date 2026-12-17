/* build:5 */
/* =====================================================================
   GESTÃO ESTRATÉGICA › Painel — eficácia do SGQ, indicadores por processo, objetivos, eficácia por ano e não conformidades por ano.
   Tudo vem calculado do servidor (geS.d); aqui só se desenha. Cores = as do painel da Soldadura (verde, âmbar e vermelho fortes).
   ===================================================================== */

/** Abre a aba Indicadores já filtrada (estado e/ou processo). */
function geIrInd(estado, processo) {
  const S = LP.est.ge_in;
  S.p = estado || 't';
  S.q = '';
  S.f = processo ? { pr: String(processo) } : {};
  tab = 'ge_in';
  render();
}
geA.irInd = d => geIrInd(d.e, d.p);
geA.irAba = d => {
  tab = d.t;
  render();
};

function gePainel() {
  const D = geS.d,
    k = D.kpis,
    ano = D.ano;
  const kpi = (cls, n, rot, e1) => `<button class="ge-k ${cls}" data-ge="irInd" data-e="${e1}"><b>${n}</b><span>${rot}</span></button>`,
    est = (cls, n, rot) => `<div class="ge-k ${cls}"><b>${n}</b><span>${rot}</span></div>`;
  const kpis =
    est(k.eficacia >= 70 ? 'v' : k.eficacia >= 50 ? 'a' : 'r', k.eficacia == null ? '–' : k.eficacia + '%', 'Eficácia do SGQ') +
    kpi('v', k.cumprem, 'Cumprem', 'c') +
    kpi('r', k.naoCumprem, 'Não cumprem', 'n') +
    kpi('a', k.semDados, 'Sem dados', 's') +
    (D.nc ? est('', D.nc.abertos, 'Registos abertos') + est(D.nc.atrasados ? 'r' : 'v', D.nc.atrasados, 'Em atraso') : '');
  // por processo
  const proc = D.processos
    .filter(p => p.ativo)
    .map(p => {
      const L = D.indicadores.filter(i => i.ativo && i.processoId === p.id),
        es = L.map(i => geSerie(i).e),
        n = c => es.filter(x => x === c).length;
      return L.length
        ? `<tr class="ge-lk" data-ge="irInd" data-p="${p.id}"><td><b>${e(p.nome)}</b></td><td class="ge-ok">${n('c')}</td><td class="${n('n') ? 'ge-ko' : ''}">${n('n')}</td><td><div class="ge-bar" title="${n('c')} de ${n('c') + n('n')} cumprem"><i style="width:${n('c') + n('n') ? Math.round((n('c') * 100) / (n('c') + n('n'))) : 0}%"></i></div></td></tr>`
        : '';
    })
    .join('');
  // tendência dos últimos resultados (semáforo)
  const ativos = D.indicadores.filter(i => i.ativo),
    sm = k.semaforo || { v: 0, a: 0, r: 0 },
    atencao = ativos.filter(i => ['a', 'r'].includes(geSerie(i).sm)).sort((a, b) => (geSerie(a).sm === 'r' ? 0 : 1) - (geSerie(b).sm === 'r' ? 0 : 1) || a.num - b.num);
  const tendencia =
    `<div class="ge-kpis ge-kpis6"><div class="ge-k v"><b>${sm.v}</b><span>Verde · cumprem e não pioram</span></div><div class="ge-k a"><b>${sm.a}</b><span>Amarelo · a vigiar ou a recuperar</span></div><div class="ge-k r"><b>${sm.r}</b><span>Vermelho · não cumprem e não melhoram</span></div></div>` +
    (atencao.length
      ? `<div class="ge-w"><table class="ge-tab"><thead><tr><th>Indicador</th><th>Meta</th><th>Resultado</th><th>Tendência</th><th>Semáforo</th></tr></thead><tbody>${atencao
          .map(i => `<tr class="ge-lk" data-ge="indAbrir" data-id="${i.id}"><td><b>${e(i.num)}</b> · ${e(i.nome)}<small>${e(i.processo)}</small></td><td>${e(geMeta(i))}</td><td>${e(geResAnual(i))}</td><td>${geTendMes(geSerie(i).t)}</td><td>${geSemaforo(geSerie(i).sm)}</td></tr>`)
          .join('')}</tbody></table></div>`
      : '<p class="ge-vazio">Nenhum indicador a exigir atenção.</p>');
  // objetivos
  const obj = D.objetivos
    .map(o => {
      const i = geInd(o.indId),
        s = i && geSerie(i);
      return `<tr class="ge-lk" data-ge="indAbrir" data-id="${o.indId}"><td>${e(o.texto)}<small>Indicador ${i ? e(i.num + ' · ' + i.nome) : '—'} · meta ${i ? e(geMeta(i)) : '—'}</small></td><td>${s && s.a != null ? geN(s.a) + ' ' + e(i.unidade) : '–'}</td><td>${s ? geChip(s.e) : ''}</td></tr>`;
    })
    .join('');
  // eficácia por ano
  const anos = D.anosEficacia
    ? ''
    : D.anos
        .map(a => {
          const es = D.indicadores.filter(i => i.ativo).map(i => i.serie[String(a)].e),
            c = es.filter(x => x === 'c').length,
            n = es.filter(x => x === 'n').length;
          return `<tr><td><b>${a}</b></td><td class="ge-ok">${c}</td><td class="${n ? 'ge-ko' : ''}">${n}</td><td>${c + n ? Math.round((c * 100) / (c + n)) + '%' : '–'}</td></tr>`;
        })
        .join('');
  // NC
  let nc;
  if (!D.nc) nc = '<p class="ge-vazio">Sem acesso ao módulo de Não Conformidades.</p>';
  else {
    nc = `<div class="ge-w"><table class="ge-tab"><thead><tr><th>Ano</th><th>Emitidas</th><th>Fechadas no prazo</th><th>Fechadas fora do prazo</th><th>Abertas / atrasadas</th></tr></thead><tbody>${D.nc.anos.map(a => `<tr><td><b>${a.ano}</b></td><td>${a.emitidas}</td><td class="ge-ok">${a.noPrazo}</td><td class="${a.foraPrazo ? 'ge-ko' : ''}">${a.foraPrazo}${a.emitidas ? ` (${Math.round((a.foraPrazo * 100) / a.emitidas)}%)` : ''}</td><td>${a.abertas}${a.atrasadas ? ` / <span class="ge-ko">${a.atrasadas}</span>` : ''}</td></tr>`).join('') || '<tr><td colspan="5" class="ge-vazio">Sem registos.</td></tr>'}</tbody></table></div>`;
  }
  // pessoal: dados de base em falta do utilizador
  const meus = D.dados.filter(x => x.meu && geFaltam(x));
  const pessoal = meus.length
    ? `<div class="ge-alerta"><span>Tem <b>${meus.length}</b> dado(s) de base por preencher em ${ano}: ${meus.slice(0, 3).map(x => e(x.descricao)).join('; ')}${meus.length > 3 ? '…' : ''}</span><button class="p" data-ge="irAba" data-t="ge_da">Preencher agora</button></div>`
    : '';
  return modelo('estrategica/painel', {
    cabecalho: geCab('Painel', `Indicadores da qualidade em ${ano}. Eficácia = cumprem ÷ (cumprem + não cumprem); ${k.aDefinir} sem meta definida ficam de fora.`, geSeletorAno() + '<button class="s" data-ge="pdfPainel">⬇ Descarregar PDF</button>'),
    pessoal: geAvisoFecho() + pessoal,
    tendencia,
    kpis,
    ano,
    processos: proc || '<tr><td colspan="5" class="ge-vazio">Sem processos.</td></tr>',
    objetivos: obj || '<tr><td colspan="3" class="ge-vazio">Sem objetivos definidos.</td></tr>',
    anos,
    nc
  });
}

geA.pdfPainel = () => {
  window.location.href = '/api/ge/painel.pdf?ano=' + geS.ano; // o servidor responde com «attachment»: descarrega sem sair da página
};
