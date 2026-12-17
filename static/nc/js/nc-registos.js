/* build:10 */
/* =====================================================================
   NC — listas: Registos, Ações e Arquivo/histórico.
   Filtros, colunas à escolha (⚙ Colunas, com cenários), paginação, ordenação, exportação para Excel e atalhos para a ficha.
   ===================================================================== */

// ---------------------------------------------------------------- REGISTOS
const ncCats = [
  ['', 'Todos', null],
  ['nc', 'Não conformidades', ['nc']],
  ['rec', 'Reclamações', ['rc', 'rf']],
  ['melhoria', 'Ações de melhoria', ['melhoria']],
  ['alteracao', 'Alterações de obra', ['alteracao']]
];
const ncEstados = ['Aberta', 'Atrasada', 'Fechada', 'Fechada fora do prazo', 'Histórico'];
const ncSN = v => (v ? 'Sim' : '—');
const ncT = v => e(v || '—');

/* As listas de Registos e de Ações usam a lista padrão (LP): abas com contagem, pesquisa + seletores, ⚙ Colunas (com cenários), Exportar lista,
   caixas de seleção («Exportar lista» leva só as selecionadas), ordenação por coluna e linha clicável (abre a ficha). */
const ncChaveAc = a => a.ref + '|' + a.i;
const ncCol = (rot, cel, v) => ({ rot, cel, ...(v ? { v } : {}) });
const ncRegCols = {
  ref: { rot: 'Ref.', v: n => n.ref, cel: n => `<b>${e(n.ref)}</b>${n.arquivada ? '<div class="note">arquivado</div>' : ''}` },
  tipo: ncCol('Tipo', n => ncT(n.tipo), n => n.tipo),
  obra: ncCol('Obra', n => ncT(n.obra), n => n.obra),
  dataAbertura: ncCol('Abertura', n => (n.dataAbertura ? fmt(n.dataAbertura) : '—'), n => n.dataAbertura),
  descricao: ncCol('Descrição', n => `${e((n.descricao || '—').slice(0, 140))}${(n.descricao || '').length > 140 ? '…' : ''}`, n => n.descricao),
  departamento: ncCol('Departamento', n => ncT(n.departamento.join(', ')), n => n.departamento.join(', ')),
  estado: ncCol('Estado', n => `${ncBadge(n.c.e)}${n.c.pronto && !n.dataFecho ? '<div class="note ok">pronta a fechar</div>' : ''}${n.c.atraso && !n.dataFecho ? `<div class="note bad">${n.c.atraso} dia${n.c.atraso > 1 ? 's' : ''} de atraso</div>` : ''}`, n => n.c.e),
  acoes: ncCol('Ações', n => (n.legado ? '—' : `${n.acoes.length - n.c.pend}/${n.acoes.length} concluídas`), n => n.acoes.length),
  proximo: ncCol('Próximo prazo', n => { const a = ncProxAcao(n); return a ? `${fmt(a.prazo)}<div class="note ${a.atraso ? 'bad' : ''}">${e(ncPrazoTxt(-ncDias(today, a.prazo)))}</div>` : '—'; }, n => (ncProxAcao(n) || {}).prazo || ''),
  identificadoPor: ncCol('Identificado por', n => ncT(n.identificadoPor), n => n.identificadoPor),
  entidade: ncCol('Entidade envolvida', n => ncT(n.entidade), n => n.entidade),
  reclAssoc: ncCol('Reclamação associada', n => ncT(n.reclAssoc), n => n.reclAssoc),
  ncSimilares: ncCol('NC similares', n => ncT(n.ncSimilares), n => n.ncSimilares),
  categoria: ncCol('Categoria', n => ncT((ncCfg().categorias || {})[n.categoria]), n => (ncCfg().categorias || {})[n.categoria] || n.categoria),
  causas: ncCol('Causas (6M)', n => ncT([...new Set(n.causas.map(c => c.m).filter(Boolean))].join(', ')), n => n.causas.map(c => c.m).filter(Boolean).join(', ')),
  corrDesc: ncCol('Correção', n => ncT((n.corrDesc || '').slice(0, 120)), n => n.corrDesc),
  corrResp: ncCol('Responsável pela correção', n => ncT(n.corrResp), n => n.corrResp),
  corrData: ncCol('Data da correção', n => (n.corrData ? fmt(n.corrData) : '—'), n => n.corrData),
  eficPrazo: ncCol('Prazo da eficácia', n => (n.eficPrazo ? `${fmt(n.eficPrazo)}${n.c.vOver ? '<div class="note bad">verificação em atraso</div>' : ''}` : '—'), n => n.eficPrazo),
  eficDecisao: ncCol('Decisão da eficácia', n => ncT(n.eficDecisao), n => n.eficDecisao),
  respData: ncCol('Data da resposta', n => (n.respData ? fmt(n.respData) : '—'), n => n.respData),
  dataFecho: ncCol('Data de fecho', n => (n.dataFecho ? fmt(n.dataFecho) : '—'), n => n.dataFecho),
  dias: ncCol('Dias de duração', n => (n.c.dias == null ? '—' : n.c.dias), n => (n.c.dias == null ? '' : n.c.dias)),
  custo: ncCol('Custo total', n => ncEuro(n.c.custo), n => n.c.custo || 0),
  origem: ncCol('Origem do registo', n => ncT(n.origem), n => n.origem),
  alteradoEm: ncCol('Última alteração', n => `${n.alteradoEm ? fmt(n.alteradoEm.slice(0, 10)) : '—'}${n.alteradoPor ? `<div class="note">${e(n.alteradoPor)}</div>` : ''}`, n => n.alteradoEm)
};
const ncAnoOpcoes = () => ncAnos().map(x => [x, x]);
const ncRegArq = () => !!LP.est.nc_reg.x.arq;
LP.criar({
  id: 'nc_reg',
  ensina: { titulo: 'Ainda não há registos de não conformidade', texto: 'Um registo acompanha um problema desde a ocorrência até ao fecho: causas, ações e verificação de eficácia. Crie o primeiro quando algo falhar.', novo: '[data-nc="novo"]' },
  pg: 'ncreg',
  nome: 'NC_registos',
  un: 'registos',
  un1: 'registo',
  busca: 'Pesquisar (referência, descrição, obra, ações…)',
  base: () => (ncS.d ? ncS.d.registos.filter(n => (ncRegArq() ? n.arquivada : !n.arquivada)) : []),
  chave: n => n.ref,
  pesq: n => [n.ref, n.tipo, n.obra, n.descricao, n.departamento.join(' '), n.identificadoPor, n.entidade, n.corrDesc, n.causas.map(c => c.desc).join(' '), n.acoes.map(a => a.desc + ' ' + a.resp).join(' ')].join(' '),
  abrir: n => ncFichaAbrir(n.ref),
  acoes: () => (ncEd() && podeFlag('ncCriar') ? '<button class="p" data-nc="novo">＋ Novo registo</button>' : ''),
  vazio: () => 'Nenhum registo com estes filtros.',
  pilulas: ncCats.map(([k, t, l]) => [k, t, n => !l || l.includes(n.categoria)]),
  filtros: [
    { k: 'ano', todos: 'Todos os anos', opcoes: () => ncAnoOpcoes(), teste: (n, v) => ncAno(n) === v },
    { k: 'tipo', todos: 'Todos os tipos', opcoes: () => ncCfg().tipos.map(t => [t.nome, t.nome]), teste: (n, v) => n.tipo === v },
    {
      k: 'est',
      todos: 'Todos os estados',
      opcoes: () => [['ficha', 'Com ficha completa (sem histórico)'], ['abertas', 'Em aberto (abertas e atrasadas)'], ['pronta', 'Prontas a fechar'], ...ncEstados.map(x => [x, x])],
      teste: (n, v) => (v === 'ficha' ? !n.legado : v === 'abertas' ? !n.dataFecho && !n.legado : v === 'pronta' ? n.c.pronto && !n.dataFecho : n.c.e === v)
    },
    { k: 'dep', todos: 'Todos os departamentos', opcoes: () => [...new Set(ncS.d.registos.flatMap(n => n.departamento))].sort(ncCmp).map(x => [x, x]), teste: (n, v) => n.departamento.includes(v) }
  ],
  extras: [{ k: 'arq', rot: 'só arquivados', teste: () => true }], // o efeito está em «base» (só arquivados ou só os não arquivados)
  ordem: L => L.sort((a, b) => ncCmp(b.ref, a.ref)),
  colunas: ncRegCols,
  defeito: ['ref', 'tipo', 'obra', 'dataAbertura', 'descricao', 'departamento', 'estado', 'acoes', 'proximo'],
  fixa: 'ref'
});
function ncRegV() {
  // o corpo da página está em nc/html/registos.html
  return modelo('nc/registos', {
    cab: ncCab('Registos', 'Todas as não conformidades, reclamações, ações de melhoria e alterações de obra. Clique numa linha (ou prima Enter) para abrir a ficha.', ''),
    lista: LP.corpo('nc_reg')
  });
}
/** Leva à lista de Registos com filtros já aplicados: f = { est, dep, ano, tipo }. */
function ncFiltrarReg(f) {
  const F = {};
  ['ano', 'tipo', 'est', 'dep'].forEach(k => f && f[k] && (F[k] = f[k]));
  Object.assign(LP.est.nc_reg, { p: '', q: '', f: F, x: { arq: false }, ab: '' });
  LP.est.nc_reg.sel.clear();
}
ncA.novo = () => ncFichaNova();
ncA.abrir = d => ncFichaAbrir(d.ref, d.sec);


// ---------------------------------------------------------------- AÇÕES (todas as ações de todos os registos)
const ncEstAc = ['Aberta', 'Atrasada', 'Concluída no prazo', 'Concluída fora do prazo'];
function ncAcoesTodas() {
  const out = [];
  if (!ncS.d) return out;
  ncS.d.registos
    .filter(n => !n.arquivada && !n.legado)
    .forEach(n => n.acoes.forEach((a, i) => out.push({ ...a, i, ref: n.ref, tipoReg: n.tipo, obra: n.obra, regAberto: !n.dataFecho })));
  return out;
}
LP.criar({
  id: 'nc_ac',
  ensina: { titulo: 'Ainda não há ações', texto: 'As ações nascem dentro de um registo de NC (corretivas, preventivas, de contenção), cada uma com responsável e prazo. Abra um registo e acrescente a primeira na secção das causas e ações.' },
  pg: 'ncac',
  nome: 'NC_acoes',
  un: 'ações',
  un1: 'ação',
  busca: 'Pesquisar (referência, descrição, causa, obra…)',
  base: ncAcoesTodas,
  chave: ncChaveAc,
  pesq: a => [a.ref, a.desc, a.causa, a.obra, a.obs].join(' '),
  abrir: a => ncFichaAbrir(a.ref, 'Ações'),
  vazio: () => 'Nenhuma ação com estes filtros.',
  pilulas: [
    ['', 'Todas', () => true],
    ['pend', 'Por concluir', a => !a.conc],
    ['Atrasada', 'Atrasadas', a => a.e === 'Atrasada'],
    ['Concluída no prazo', 'Concluídas no prazo', a => a.e === 'Concluída no prazo'],
    ['Concluída fora do prazo', 'Concluídas fora do prazo', a => a.e === 'Concluída fora do prazo']
  ],
  filtros: [
    { k: 'tipo', todos: 'Todos os tipos de ação', opcoes: b => [...new Set(b.map(a => a.tipo).filter(Boolean))].sort(ncCmp).map(x => [x, x]), teste: (a, v) => a.tipo === v },
    { k: 'resp', todos: 'Todos os responsáveis', opcoes: b => [...new Set(b.map(a => a.resp).filter(Boolean))].sort(ncCmp).map(x => [x, x]), teste: (a, v) => a.resp === v }
  ],
  ordem: L => L.sort((a, b) => (a.prazo || '9999') < (b.prazo || '9999') ? -1 : (a.prazo || '9999') > (b.prazo || '9999') ? 1 : 0),
  semExp: ['acao'],
  colunas: {
    ref: { rot: 'Ref.', v: a => a.ref, cel: a => `<b>${e(a.ref)}</b>` },
    tipoReg: ncCol('Tipo de registo', a => ncT(a.tipoReg), a => a.tipoReg),
    obra: ncCol('Obra', a => ncT(a.obra), a => a.obra),
    causa: ncCol('Causa', a => ncT(a.causa), a => a.causa),
    tipo: ncCol('Tipo de ação', a => ncT(a.tipo), a => a.tipo),
    desc: ncCol('Descrição da ação', a => ncT(a.desc), a => a.desc),
    resp: ncCol('Responsável', a => ncT(a.resp), a => a.resp),
    prazo: ncCol('Prazo', a => (a.prazo ? `${fmt(a.prazo)}${a.atraso && !a.conc ? `<div class="note bad">${a.atraso} dia${a.atraso > 1 ? 's' : ''} de atraso</div>` : ''}` : '—'), a => a.prazo),
    conc: ncCol('Conclusão', a => (a.conc ? fmt(a.conc) : '—'), a => a.conc),
    e: ncCol('Estado', a => ncBadge(a.e), a => a.e),
    custo: ncCol('Custo', a => ncEuro(a.custo), a => a.custo || 0),
    obs: ncCol('Observações', a => ncT(a.obs), a => a.obs),
    acao: { rot: '', acao: true, cel: a => (!a.conc && ncEd() ? `<button class="s" data-nc="concluir" data-ref="${e(a.ref)}" data-i="${a.i}" title="Marcar a ação como concluída hoje">✔ Concluir hoje</button>` : '') }
  },
  defeito: ['ref', 'causa', 'tipo', 'desc', 'resp', 'prazo', 'conc', 'e', 'custo', 'acao'],
  fixa: 'ref'
});
function ncAcV() {
  // o corpo da página está em nc/html/acoes.html
  return modelo('nc/acoes', {
    cab: ncCab('Ações', 'Todas as ações corretivas, preventivas e de melhoria dos registos. Clique numa linha (ou prima Enter) para abrir a ficha na fase «Ações».', ''),
    lista: LP.corpo('nc_ac')
  });
}
/** Leva à lista de Ações com a aba do estado já escolhida. */
function ncFiltrarAc(est) {
  Object.assign(LP.est.nc_ac, { p: est || '', q: '', f: {}, x: {}, ab: '' });
  LP.est.nc_ac.sel.clear();
}
ncA.concluir = async d => {
  if (!(await confirmar(`Marcar a ação como concluída hoje (${fmt(today)})?`, { ok: 'Concluir', perigo: false }))) return;
  const n = await ncEnviar('POST', `/api/nc/registos/${encodeURIComponent(d.ref)}/acoes/${d.i}/concluir`, {});
  ncGuardarLocal(n);
  toast('Ação concluída.', 'ok');
  render();
};
/** Ligações específicas dos ecrãs de lista (chamado por ligarNc): nada a ligar, a lista padrão trata de tudo. */
function ncLigarRegistos() {}
