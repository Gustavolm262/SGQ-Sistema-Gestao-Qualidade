/* build:5 */
/* =====================================================================
   GESTÃO ESTRATÉGICA › Riscos e oportunidades (SWOT / MIAR) — probabilidade × severidade (0 a 5), mapas de calor e lista padrão.
   Pontos fortes não têm nível. Criar/apagar dependem das opções «geCriar»/«geApagar»; apagar envia para a Reciclagem.
   ===================================================================== */

const GE_Q = [['F', 'Ponto forte'], ['W', 'Ponto fraco'], ['O', 'Oportunidade'], ['T', 'Ameaça']];
/** Cor do nível: risco (W/T) em verde→vermelho; oportunidade (O) ao contrário na leitura (mais alto = melhor), em azul-esverdeado. */
const geCorNivel = (v, op) => {
  if (!v) return '#e5e7eb';
  if (op) return v >= 20 ? '#2563eb' : v >= 15 ? '#60a5fa' : v >= 8 ? '#bfdbfe' : '#e0f2fe';
  return v >= 20 ? '#dc2626' : v >= 15 ? '#f97316' : v >= 8 ? '#fcd34d' : '#86efac';
};
const geNivelChip = x => (x.q === 'F' ? '<span class="note">—</span>' : x.nivel ? `<span class="ge-nivel" style="background:${geCorNivel(x.nivel, x.q === 'O')}">${x.nivel}</span> <small>${e(x.classe)}</small>` : '<span class="ge-wa">Por avaliar</span>');

LP.criar({
  id: 'ge_ri', pg: 'geri', nome: 'Gestao_Estrategica_riscos_oportunidades', un: 'itens', un1: 'item', fixa: 'texto', busca: 'Pesquisar (descrição, medida ou responsável…)',
  chave: x => x.id,
  base: () => (geS.d ? geS.d.itens : []),
  pesq: x => [x.ref, x.texto, x.medida, x.resp, x.pessoa, x.indNome, x.processo].join(' '),
  linha: x => `data-ge="riAbrir" data-id="${x.id}"`,
  ordem: L => L.sort((a, b) => b.nivel - a.nivel || a.id - b.id),
  pilulas: [
    ['t', 'Todos', () => true],
    ['F', 'Pontos fortes', x => x.q === 'F'],
    ['W', 'Pontos fracos', x => x.q === 'W'],
    ['O', 'Oportunidades', x => x.q === 'O'],
    ['T', 'Ameaças', x => x.q === 'T'],
    ['a', 'Nível 15 ou mais', x => x.q !== 'F' && x.nivel >= 15],
    ['m', 'Sem medida', x => x.q !== 'F' && !x.medida],
    ['v', 'Por avaliar', x => x.q !== 'F' && !x.nivel],
    ['l', 'Ligados a indicador', x => !!x.indId]
  ],
  filtros: [
    { k: 'pr', todos: 'Todos os processos', opcoes: () => geProcOpc(), teste: (x, v) => String(x.processoId) === v },
    { k: 'in', todos: 'Todos os indicadores', opcoes: b => [...new Map(b.filter(x => x.indId).map(x => [String(x.indId), x.indNum + ' · ' + x.indNome])).entries()], teste: (x, v) => String(x.indId) === v },
    { k: 'rp', todos: 'Todos os responsáveis', opcoes: b => [...new Set(b.map(x => x.pessoa || x.resp).filter(Boolean))].sort().map(r => [r, r]), teste: (x, v) => (x.pessoa || x.resp) === v }
  ],
  colunas: {
    ref: { rot: 'Nº', v: x => +x.ref, cel: x => `<b>${e(x.ref)}</b>` },
    tipo: { rot: 'Tipo', v: x => x.tipo, cel: x => e(x.tipo) },
    texto: { rot: 'Descrição', v: x => x.texto, cel: x => e(x.texto) },
    p: { rot: 'Prob.', v: x => x.p, cel: x => (x.q === 'F' ? '' : x.p) },
    s: { rot: 'Sev.', v: x => x.s, cel: x => (x.q === 'F' ? '' : x.s) },
    nivel: { rot: 'Nível', v: x => x.nivel, cel: geNivelChip },
    resp: { rot: 'Responsável', v: x => x.pessoa || x.resp, cel: x => (x.pessoa ? e(x.pessoa) : e(x.resp) + (x.resp ? ' <small>sem pessoa ligada</small>' : '')) },
    proc: { rot: 'Processo', v: x => x.processo, cel: x => (x.processo ? e(x.processo) : '') },
    ind: { rot: 'Indicador ligado', v: x => x.indNum, cel: x => (x.indId ? `<span class="ge-lk" data-ge="indAbrir" data-id="${x.indId}">${e(x.indNum)} · ${e(x.indNome)}</span>` : '') },
    medida: { rot: 'Medida / ação', v: x => x.medida, cel: x => (x.medida ? e(x.medida) : x.q === 'F' ? '' : '<span class="ge-wa">sem medida</span>') },
    acoes: { rot: 'Ações', acao: true, cel: x => `<button class="s" data-ge="riAbrir" data-id="${x.id}">${geEd() ? 'Editar' : 'Ver'}</button>${geApagar() ? ` <button class="s perigo" data-ge="riApagar" data-id="${x.id}">Apagar</button>` : ''}` }
  },
  defeito: ['ref', 'tipo', 'texto', 'p', 's', 'nivel', 'resp', 'ind', 'medida', 'acoes'],
  acoes: () => (geCriar() ? '<button class="p" data-ge="riNovo">Novo item</button>' : '')
});

/** Mapa de calor 5×5: células com a contagem de itens por (probabilidade, severidade). */
function geMapa(L, op, titulo) {
  const n = (p, s) => L.filter(x => x.p === p && x.s === s).length;
  let h = `<table class="ge-mapa"><thead><tr><th>Prob.\\Sev.</th>${[1, 2, 3, 4, 5].map(s => `<th>${s}</th>`).join('')}</tr></thead><tbody>`;
  for (let p = 5; p >= 1; p--) h += `<tr><th>${p}</th>${[1, 2, 3, 4, 5].map(s => `<td style="background:${geCorNivel(p * s, op)}" title="Nível ${p * s}">${n(p, s) || ''}</td>`).join('')}</tr>`;
  return `<section class="ge-cartao"><h3>${titulo}</h3><div class="ge-w"><table class="ge-mapa">${h.replace('<table class="ge-mapa">', '')}</table></div></section>`;
}

/** Duas vistas: «Lista» (a lista padrão) e «Mapas de calor» (indicadores e mapas 5×5). */
const geVista = (k, atual, opcoes) => `<span class="ge-alt">${opcoes.map(([v, t]) => `<button class="${v === atual ? 'p' : 's'}" data-ge="vista" data-k="${k}" data-v="${v}">${t}</button>`).join('')}</span>`;
geA.vista = d => {
  geS[d.k] = d.v;
  render();
};
function geRiscos() {
  const I = geS.d.itens,
    R = I.filter(x => x.q === 'W' || x.q === 'T'),
    O = I.filter(x => x.q === 'O'),
    pri = R.filter(x => x.nivel >= 15).length,
    sem = I.filter(x => x.q !== 'F' && !x.medida).length,
    aval = I.filter(x => x.q !== 'F' && !x.nivel).length,
    mapa = geS.riVista === 'mapa';
  const k = (cls, n, rot, p) => `<button class="ge-k ${cls}" data-ge="riFiltro" data-p="${p}"><b>${n}</b><span>${rot}</span></button>`;
  const kpis = `<div class="ge-kpis">${k('', I.length, 'Itens no total', 't')}${k(pri ? 'r' : 'v', pri, 'Riscos com nível 15 ou mais', 'a')}${k(sem ? 'a' : 'v', sem, 'Sem medida definida', 'm')}${k(aval ? 'a' : 'v', aval, 'Por avaliar', 'v')}</div>`;
  return modelo('estrategica/pagina', {
    cabecalho: geCab('Riscos e oportunidades', 'Análise SWOT: pontos fortes e fracos, oportunidades e ameaças. Nível = probabilidade × severidade (0 a 5 cada).', geVista('riVista', geS.riVista || 'lista', [['lista', 'Lista'], ['mapa', 'Mapas de calor']])),
    corpo: mapa ? `${kpis}<div class="ge-duo">${geMapa(R, false, 'Riscos (pontos fracos e ameaças)')}${geMapa(O, true, 'Oportunidades')}</div>` : LP.corpo('ge_ri')
  });
}
geA.riFiltro = d => {
  LP.est.ge_ri.p = d.p;
  geS.riVista = 'lista';
  render();
};

function geRiForm(x) {
  const novo = !x,
    v = x || { q: 'W', texto: '', p: 0, s: 0, resp: '', pessoaId: '', medida: '', indId: '', processoId: '' },
    pode = novo ? geCriar() : geEd();
  const num = (k, val) => geSel(k === 'p' ? 'Probabilidade (0 a 5)' : 'Severidade / impacto (0 a 5)', k, [0, 1, 2, 3, 4, 5].map(n => [n, n ? n : '0 · por avaliar']), val, { dis: !pode });
  geDlg(
    `<h2>${novo ? 'Novo item' : 'Item ' + e(x.ref)}</h2>
    <div class="f" id="ge-fri">${geSel('Tipo', 'q', GE_Q, v.q, { ob: 1, dis: !pode || !novo && false })}
      <label class="w">Descrição *<textarea data-f="texto" rows="3"${pode ? '' : ' disabled'}>${e(v.texto)}</textarea></label>
      ${num('p', v.p)}${num('s', v.s)}
      ${geSel('Responsável (Pessoa)', 'pessoaId', gePessoasOpc(v.pessoaId), v.pessoaId || '', { dis: !pode })}
      ${geF('Função / texto do responsável', 'resp', v.resp, { dis: !pode })}
      ${geSel('Indicador ligado', 'indId', [['', '— sem indicador —'], ...geS.d.indicadores.filter(i => i.ativo || i.id === v.indId).map(i => [i.id, i.num + ' · ' + i.nome])], v.indId || '', { dis: !pode })}
      ${geSel('Processo', 'processoId', [['', '— o do indicador, se houver —'], ...geProcOpc()], v.processoId || '', { dis: !pode })}
      <label class="w">Medida / ação<textarea data-f="medida" rows="2"${pode ? '' : ' disabled'}>${e(v.medida)}</textarea></label></div>
    <p class="note">Pontos fortes não têm probabilidade nem severidade. Nível 15 ou mais é «não aceite»; a medida é obrigatória na revisão pela gestão.</p>
    <div class="bar ge-fim"><span class="sp"></span><button class="s" data-ge="fechar">Fechar</button>${x ? emfBt('ge') : ''}${pode ? `<button class="p" data-ge="riGravar" data-id="${x ? x.id : ''}">Guardar</button>` : ''}</div>`,
    'ge'
  );
}
geA.riNovo = () => geRiForm(null);
geA.riAbrir = d => geRiForm(geS.d.itens.find(x => x.id === +d.id));
geA.riGravar = async d => {
  const f = geLer('#ge-fri');
  if (!f.texto.trim()) return toast('Escreva a descrição.', 'erro');
  const corpo = { q: f.q, texto: f.texto, p: +f.p, s: +f.s, pessoaId: f.pessoaId ? +f.pessoaId : null, resp: f.resp, medida: f.medida, indId: f.indId ? +f.indId : null, processoId: f.processoId ? +f.processoId : null };
  if (d.id) await geEnviar('PUT', '/api/ge/itens/' + d.id, corpo);
  else await geEnviar('POST', '/api/ge/itens', corpo);
  toast('Guardado.');
  geFechar();
  await geCarregar();
};
geA.riApagar = async d => {
  const x = geS.d.itens.find(z => z.id === +d.id);
  if (!(await confirmar(`Apagar o item ${x.ref}? Vai para a Reciclagem e pode ser restaurado.`, { perigo: true, ok: 'Apagar' }))) return;
  await geEnviar('DELETE', '/api/ge/itens/' + d.id);
  toast('Enviado para a Reciclagem.');
  await geCarregar();
};
