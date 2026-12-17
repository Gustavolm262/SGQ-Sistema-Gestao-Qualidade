/* build:5 */
/* =====================================================================
   AUDITORIAS › as listas (lista padrão) e as abas: Internas, Externas, Clientes e fornecedores, Eficácia, Documentos, Lacunas, Roteiro e Requisitos.
   Cada lista tem as colunas dos campos da entidade (vêm do servidor) e as ações Ver/Editar e Apagar na coluna de ações.
   ===================================================================== */

const autCel = (c, x) => {
  const v = x[c.k];
  if (v == null || v === '') return '';
  if (c.t === 'dl') return mnData(v);
  if (c.t === 'ta' || String(v).length > 90) return `<span class="aut-txt" title="${e(v)}">${e(String(v).length > 160 ? String(v).slice(0, 160) + '…' : v)}</span>`;
  return e(v);
};
/** Cria uma lista para uma entidade. «o» junta: id, pg, nome, un, un1, base, pilulas, filtros, defeito, cel (células especiais), extra (colunas calculadas) e acoesTopo. */
function autLista(ent, o) {
  const campos = () => autS.d.campos[ent];
  const cols = () => {
    const C = {};
    campos().forEach(c => {
      // Pessoa e ligações guardam-se pelo número mas mostram-se pelo nome / código
      const nome = c.t === 'p' ? x => x.pessoa : c.t === 'r' ? x => x[c.ref === 'prog' ? 'prog' : 'cons'] : null;
      C[c.k] = nome
        ? { rot: c.rot.replace(' (Pessoa)', ''), v: x => nome(x) || '', cel: x => e(nome(x) || '') }
        : { rot: c.rot.replace(/ \(só vale[^)]*\)/, ''), v: x => (c.t === 'i' ? x[c.k] : String(x[c.k] ?? '')), cel: x => (o.cel && o.cel[c.k] ? o.cel[c.k](x) : autCel(c, x)) };
    });
    C.respNome = { rot: 'Responsável', v: x => x.respNome || '', cel: x => e(x.respNome || '') };
    C.anexos = { rot: 'Anexos', v: x => x.anexos || 0, cel: x => (x.anexos ? `📎 ${x.anexos}` : '') };
    Object.entries(o.extra || {}).forEach(([k, v]) => (C[k] = v));
    C.acoes = {
      rot: 'Ações',
      acao: true,
      cel: x => `<div class="aut-ac"><button class="s" data-aut="abrir" data-ent="${ent}" data-id="${x.id}">${autEd() ? 'Editar' : 'Ver'}</button>${autApagar() ? `<button class="s perigo" data-aut="apagar" data-ent="${ent}" data-id="${x.id}">Apagar</button>` : ''}</div>`
    };
    return C;
  };
  LP.criar({
    id: o.id,
    pg: o.pg,
    nome: o.nome,
    un: o.un,
    un1: o.un1,
    fixa: o.fixa,
    busca: 'Pesquisar…',
    chave: x => x.id,
    base: () => (autS.d ? o.base(autS.d[ent]) : []),
    pesq: x => Object.values(x).filter(v => typeof v !== 'object').join(' '),
    linha: x => `data-aut="abrir" data-ent="${ent}" data-id="${x.id}"`,
    ordem: o.ordem,
    pilulas: o.pilulas,
    filtros: o.filtros,
    colunas: {},
    defeito: o.defeito,
    acoes: () => (autCriar() ? `<button class="p" data-aut="novo" data-ent="${ent}"${o.classe ? ` data-classe="${o.classe}"` : ''}>${o.novo || 'Novo registo'}</button>` : '')
  });
  const def = LP.def[o.id],
    fim = () => {
      const c = cols();
      return c;
    };
  def.colunas = fim;
}
const AUT_CLASSES = { in: ['Interna'], ex: ['Externa'], cf: ['Cliente', 'Fornecedor'] };
const autAnos = L => [...new Set(L.map(x => x.ano).filter(Boolean))].sort().reverse().map(a => [a, a]);
const autDistintos = (L, k) => [...new Set(L.map(x => x[k]).filter(Boolean))].sort((a, b) => String(a).localeCompare(String(b), 'pt')).map(a => [a, a]);

// programa e constatações, por classe: internas, externas e clientes/fornecedores
for (const [k, classes] of Object.entries(AUT_CLASSES)) {
  autLista('prog', {
    id: `aut_${k}_pr`, pg: `aut${k}pr`, nome: 'Auditorias_programa_' + k, un: 'auditorias', un1: 'auditoria', fixa: 'cod',
    base: L => L.filter(x => classes.includes(x.classe)),
    ordem: L => L.sort((a, b) => (a.planeada || 'z').localeCompare(b.planeada || 'z') || a.cod.localeCompare(b.cod)),
    pilulas: [['t', 'Todas', () => true], ['r', 'Realizadas', x => x.estadoCalc === 'Realizada'], ['p', 'Planeadas', x => x.estadoCalc === 'Planeada'], ['a', 'Sem evidência / atraso', x => x.estadoCalc.startsWith('Sem evid')], ['d', 'A definir', x => x.estadoCalc === 'A definir']],
    filtros: [{ k: 'ano', todos: 'Todos os anos', opcoes: autAnos, teste: (x, v) => String(x.ano) === String(v) }, { k: 'tipo', todos: 'Todos os tipos', opcoes: b => autDistintos(b, 'tipo'), teste: (x, v) => x.tipo === v }],
    cel: { cod: x => `<b>${e(x.cod)}</b>` },
    extra: { estadoCalc: { rot: 'Estado', v: x => x.estadoCalc, cel: x => autChip(x.estadoCalc) } },
    defeito: ['cod', 'ano', ...(k === 'cf' ? ['classe'] : []), 'tipo', 'ref', 'entidade', 'respNome', 'planeada', 'realizada', 'estadoCalc', 'nc_pac', 'om_obs', 'acoes'],
    novo: k === 'cf' ? 'Nova auditoria' : 'Nova auditoria',
    classe: classes[0]
  });
  autLista('cons', {
    id: `aut_${k}_co`, pg: `aut${k}co`, nome: 'Auditorias_constatacoes_' + k, un: 'constatações', un1: 'constatação', fixa: 'cod',
    base: L => L.filter(x => classes.includes(x.classe)),
    ordem: L => L.sort((a, b) => a.cod.localeCompare(b.cod, 'pt', { numeric: true })),
    pilulas: [['t', 'Todas', () => true], ['f', 'Por fechar', x => x.aberta], ['n', 'NC / PAC', x => /NC|PAC/.test(x.tipo)], ['o', 'OM / OBS', x => /OM|OBS/.test(x.tipo)], ['c', 'A confirmar', x => x.estado === 'A confirmar'], ['r', 'Com recorrência', x => ['Sim', 'Parcial'].includes(x.recorrencia)]],
    filtros: [{ k: 'or', todos: 'Todas as auditorias', opcoes: b => autDistintos(b, 'prog'), teste: (x, v) => x.prog === v }, { k: 'ti', todos: 'Todos os tipos', opcoes: b => autDistintos(b, 'tipo'), teste: (x, v) => x.tipo === v }],
    cel: { cod: x => `<b>${e(x.cod)}</b>` },
    defeito: ['cod', ...(k === 'cf' ? ['classe'] : []), 'prog_id', 'data', 'tipo', 'clausula', 'descr', 'tema', 'recorrencia', 'respNome', 'estado', 'anexos', 'acoes'],
    novo: 'Nova constatação',
    classe: classes[0]
  });
}
autLista('efic', {
  id: 'aut_ef', pg: 'autef', nome: 'Auditorias_eficacia', un: 'itens', un1: 'item', fixa: 'ocorr',
  base: L => L,
  ordem: L => L.sort((a, b) => a.ocorr.localeCompare(b.ocorr, 'pt', { numeric: true })),
  pilulas: [['t', 'Todos', () => true], ['a', 'Em atraso', x => x.estadoCalc === 'Em atraso'], ['s', 'Sem prazo definido', x => x.estadoCalc === 'Sem prazo definido'], ['n', 'No prazo', x => x.estadoCalc === 'No prazo'], ['c', 'Concluídos', x => x.estadoCalc === 'Concluída']],
  filtros: [{ k: 'oc', todos: 'Todas as ocorrências', opcoes: b => autDistintos(b, 'ocorr'), teste: (x, v) => x.ocorr === v }],
  cel: { ocorr: x => `<b>${e(x.ocorr)}</b>` },
  extra: { estadoCalc: { rot: 'Estado', v: x => x.estadoCalc, cel: x => autChip(x.estadoCalc) } },
  defeito: ['ocorr', 'cons_id', 'origem', 'tipo', 'descr', 'respNome', 'prazo', 'executada', 'eficaz', 'estadoCalc', 'anexos', 'acoes'],
  novo: 'Novo item'
});
autLista('docs', {
  id: 'aut_dc', pg: 'autdc', nome: 'Auditorias_documentos', un: 'ficheiros', un1: 'ficheiro', fixa: 'ficheiro',
  base: L => L,
  ordem: L => L.sort((a, b) => a.cod.localeCompare(b.cod, 'pt', { numeric: true })),
  pilulas: [['t', 'Todos', () => true], ['e', 'Auditorias externas', x => /^01/.test(x.pasta)], ['i', 'Auditorias internas', x => /^02/.test(x.pasta)], ['o', 'Outras pastas', x => !/^0[12]/.test(x.pasta)]],
  filtros: [{ k: 'pa', todos: 'Todas as pastas', opcoes: b => [...new Set(b.map(x => (x.pasta || '').split('/')[0]).filter(Boolean))].sort().map(a => [a, a]), teste: (x, v) => (x.pasta || '').split('/')[0] === v }, { k: 'ano', todos: 'Todos os anos', opcoes: autAnos, teste: (x, v) => String(x.ano) === String(v) }, { k: 'ti', todos: 'Todos os tipos', opcoes: b => autDistintos(b, 'tipo'), teste: (x, v) => x.tipo === v }],
  cel: { ficheiro: x => `<b>${e(x.ficheiro)}</b>` },
  defeito: ['cod', 'pasta', 'ficheiro', 'titulo', 'tipo', 'ano', 'pags', 'obs', 'acoes'],
  novo: 'Novo ficheiro'
});
autLista('lac', {
  id: 'aut_lc', pg: 'autlc', nome: 'Auditorias_lacunas', un: 'lacunas', un1: 'lacuna', fixa: 'lacuna',
  base: L => L,
  ordem: L => L.sort((a, b) => (a.num || 999) - (b.num || 999)),
  pilulas: [['t', 'Todas', () => true], ['p', 'Por fechar', x => x.estado === 'Por fechar'], ['c', 'Em curso', x => x.estado === 'Em curso'], ['f', 'Fechadas', x => x.estado === 'Fechada'], ['l', 'Já existe (localizar)', x => x.estado === 'Já existe (localizar)']],
  filtros: [],
  extra: { estadoChip: { rot: 'Estado', v: x => x.estado, cel: x => autChip(x.estado) } },
  cel: {},
  defeito: ['num', 'lacuna', 'evidencia', 'risco', 'acao', 'respNome', 'prazo', 'estadoChip', 'acoes'],
  novo: 'Nova lacuna'
});
autLista('rot', {
  id: 'aut_rt', pg: 'autrt', nome: 'Auditorias_roteiro', un: 'tarefas', un1: 'tarefa', fixa: 'tarefa',
  base: L => L,
  ordem: L => L,
  pilulas: [['t', 'Todas', () => true], ['i', 'Por iniciar', x => x.estado === 'Por iniciar'], ['c', 'Em curso', x => x.estado === 'Em curso'], ['f', 'Concluídas', x => x.estado === 'Concluída'], ['b', 'Bloqueadas', x => x.estado === 'Bloqueada']],
  filtros: [{ k: 'fa', todos: 'Todas as fases', opcoes: b => autDistintos(b, 'fase'), teste: (x, v) => x.fase === v }, { k: 'no', todos: 'Todas as normas', opcoes: b => autDistintos(b, 'norma'), teste: (x, v) => x.norma === v }],
  extra: { estadoChip: { rot: 'Estado', v: x => x.estado, cel: x => autChip(x.estado) } },
  defeito: ['fase', 'tarefa', 'norma', 'resp', 'inicio', 'fim', 'entregavel', 'estadoChip', 'acoes'],
  novo: 'Nova tarefa'
});
autLista('req', {
  id: 'aut_rq', pg: 'autrq', nome: 'Auditorias_requisitos', un: 'requisitos', un1: 'requisito', fixa: 'clausula',
  base: L => L,
  ordem: L => L,
  pilulas: [['t', 'Todos', () => true], ['a', 'Prioridade alta', x => x.prioridade === 'Alta'], ['m', 'Prioridade média', x => x.prioridade === 'Média']],
  filtros: [],
  cel: { clausula: x => `<b>${e(x.clausula)}</b>` },
  extra: { prioChip: { rot: 'Prioridade', v: x => x.prioridade, cel: x => autChip(x.prioridade) } },
  defeito: ['clausula', 'tema', 'iso9001', 'iso14001', 'iso45001', 'iso19443', 'estado_atual', 'prioChip', 'acoes'],
  novo: 'Novo requisito'
});
autLista('fon', {
  id: 'aut_fo', pg: 'autfo', nome: 'Auditorias_fontes', un: 'fontes', un1: 'fonte', fixa: 'fonte',
  base: L => L,
  ordem: L => L,
  pilulas: [['t', 'Todas', () => true]],
  filtros: [],
  defeito: ['fonte', 'aspetos', 'acoes'],
  novo: 'Nova fonte'
});

// ---------------------------------------------------------------- abas
const autSub = (k, padrao) => autS.sub[k] || padrao;
autA.sub = d => {
  autS.sub[d.k] = d.v;
  render();
};
const autVistas = (k, atual, ops) => mnVista('aut', k, atual, ops).replace(/data-aut="vista"/g, 'data-aut="sub"');

/** Matriz «documento obrigatório × ano»: ✔ arquivado (com os ficheiros) ou ✖ em falta, a partir da lista de documentos.
 *  Cada linha: [rótulo, tipo de documento, {so: função(ano) → «n/a» se devolver false}]. */
function autMatriz(titulo, reqs, anos, nota) {
  const docs = autS.d.docs;
  const linhas = reqs
    .map(([lab, tipo, o]) => {
      const cels = anos
        .map(y => {
          if (o && o.so && !o.so(y)) return '<td class="note">n/a</td>';
          const f = tipo ? docs.filter(d => d.tipo === tipo && String(d.ano) === String(y)) : [];
          return f.length ? `<td>${mnEstadoChip('v', '✔ arquivado')}<br><span class="note">${f.map(d => e(d.ficheiro)).join('<br>')}</span></td>` : `<td>${mnEstadoChip('r', '✖ em falta')}</td>`;
        })
        .join('');
      return `<tr><td><b>${e(lab)}</b></td>${cels}</tr>`;
    })
    .join('');
  return modelo('auditorias/matriz', { titulo: e(titulo), nota: e(nota), colunas: anos.map(y => `<th>${y}</th>`).join(''), linhas });
}
function autCalendario(L) {
  const anos = [...new Set(L.map(x => x.ano))].sort();
  return `<section class="mn-cartao"><h3>Calendário</h3>${anos.map(y => `<div class="aut-ano">${y}</div><div class="aut-tl">${L.filter(x => x.ano === y).map(x => `<div><b>${mnData(x.planeada) || 'a definir'}</b><br>${e(x.tipo)} – ${e(x.ref)}</div>`).join('')}</div>`).join('') || '<p class="note">Sem auditorias.</p>'}</section>`;
}
/** Anos da matriz: os das auditorias da classe (e o ano atual, se não houver nenhuma). */
const autAnosMatriz = prog => [...new Set(prog.map(x => x.ano).filter(Boolean))].sort().slice(-3).concat(prog.length ? [] : [new Date().getFullYear()]);
const nota = (titulo, texto) => modelo('auditorias/nota', { titulo: e(titulo), texto: autTexto(texto) });
/** Internas, Externas e Clientes e fornecedores: o mesmo ecrã, com as auditorias e as constatações da classe. */
function autClasse(k) {
  const classes = AUT_CLASSES[k],
    v = autSub(k, 'pr'),
    prog = autS.d.prog.filter(x => classes.includes(x.classe)),
    cons = autS.d.cons.filter(x => classes.includes(x.classe));
  const co = { in: 'Constatações (NC e OM)', ex: 'Constatações (PAC e OBS)', cf: 'Constatações' }[k];
  const topo = autVistas(k, v, [['pr', 'Programa'], ['co', co], ['ob', 'Documentos e calendário']]);
  const anos = autAnosMatriz(prog);
  const temPac = y => cons.some(x => /PAC/.test(x.tipo) && String((x.data || '').slice(0, 4)) === String(y));
  const doc =
    k === 'ex'
      ? nota('Auditorias externas – certificação SGS', autS.d.textos.externas) +
        autMatriz('Documentos obrigatórios por auditoria', [['Plano de auditoria do organismo', 'Plano auditoria externa'], ['Relatório de auditoria', 'Relatório auditoria externa'], ['Registos de ação corretiva dos PAC (Imp. 851.01)', 'Registo ação corretiva', { so: temPac }], ['Resposta formal aos PAC e aceitação da SGS', null, { so: temPac }], ['Certificado e decisão de certificação', null]], anos, 'Os «n/a» são os anos sem PAC. Os documentos arquivados vêm da lista de Documentos (tipo e ano).')
      : k === 'cf'
        ? nota('Clientes e fornecedores (2.ª parte)', autS.d.textos.cliforn) + autCliFornDocs()
        : nota('Auditorias internas – PGQ 82.1', autS.d.textos.internas) +
          autMatriz('Documentos obrigatórios por ano', [['Programa anual (Imp. 821.01)', null], ['Plano de auditoria (Imp. 821.02)', 'Plano auditoria interna'], ['Lista de comprovação (Imp. 821.03)', null], ['Relatório (Imp. 821.04)', 'Relatório auditoria interna'], ['Qualificação do auditor (≥40 h, PGQ 82.1)', null], ['Ocorrências abertas (Imp. 851.01)', 'Lista de ocorrências'], ['Revisão pela gestão com entradas da AI', 'Revisão pela gestão']], anos, autS.d.textos.internas_nota);
  const corpo = v === 'ob' ? `<div class="aut-rolar">${doc + (k === 'cf' ? '' : autCalendario(prog))}</div>` : LP.corpo(`aut_${k}_${v}`);
  const titulo = { in: 'Auditorias internas', ex: 'Auditorias externas (SGS)', cf: 'Clientes e fornecedores' }[k];
  return autPagina(titulo, k === 'cf' ? 'Auditorias de 2.ª parte: de clientes à EMPRESA EXEMPLO e da EMPRESA EXEMPLO a fornecedores. Clique numa linha para ver ou editar.' : 'Programa e constatações. Clique numa linha para ver ou editar.', corpo, topo);
}
function autCliFornDocs() {
  const L = autS.d.docs.filter(d => /Fornecedores|Calibr/.test(d.pasta) || /741/.test(d.ficheiro));
  const t = L.map(d => `<tr><td><b>${e(d.ficheiro)}</b></td><td>${e(d.titulo)}</td><td class="note">${e(d.pasta)}</td></tr>`).join('') || '<tr><td colspan="3" class="note">Nenhum.</td></tr>';
  return `<section class="mn-cartao"><h3>Documentos de base no dossiê</h3><div class="mn-w"><table class="mn-tab"><thead><tr><th>Ficheiro</th><th>Título</th><th>Pasta</th></tr></thead><tbody>${t}</tbody></table></div></section>`;
}
const autEficacia = () => autPagina('Eficácia pendente', 'Ações com verificação de eficácia: estado calculado pelo prazo e pela execução. AC 25_52/53/54 transcritas da cópia do dossiê: confirme no original.', LP.corpo('aut_ef'));
const autDocumentos = () => autPagina('Documentos', `${autS.d.docs.length} ficheiros do dossiê (${autS.d.docs.reduce((a, r) => a + (+r.pags || 0), 0)} páginas); as restantes páginas são cópias repetidas.`, LP.corpo('aut_dc'));
const autLacunas = () => autPagina('Lacunas', 'Lacunas e inconsistências por fechar antes da próxima auditoria.', LP.corpo('aut_lc'));
function autRoteiro() {
  const R = autS.d.rot,
    f = R.filter(x => x.estado === 'Concluída').length;
  const pr = modelo('auditorias/roteiro', { titulo: `Progresso do roteiro: ${f}/${R.length}`, pct: R.length ? Math.round((100 * f) / R.length) : 0, nota: e(autS.d.textos.roteiro) });
  return autPagina('Roteiro 14001 / 45001 / 19443', 'Tarefas e datas para as novas certificações.', pr + LP.corpo('aut_rt'));
}
function autRequisitos() {
  const v = autSub('rq', 'rq');
  return autPagina('Requisitos', 'O que cada norma acrescenta à ISO 9001, cláusula a cláusula.', LP.corpo(v === 'rq' ? 'aut_rq' : 'aut_fo'), autVistas('rq', v, [['rq', 'Requisitos'], ['fo', 'Fontes de aspetos e perigos']]));
}
