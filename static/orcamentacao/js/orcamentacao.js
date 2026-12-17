/* build:4 */
/* =====================================================================
   ORÇAMENTAÇÃO — orçamentos de fabrico e montagem de estruturas metálicas (adaptado do programa «Empresa Orçamentação»).
   Este ficheiro: estado, permissões, comunicação com o servidor, o ecrã principal (abas) e o Painel.
   Os restantes ecrãs estão noutros ficheiros desta pasta:
     orc-lista.js     Lista de orçamentos, novo, nova revisão e a ficha (dados, linhas, valores calculados)
     orc-custos.js    Especificação do cliente, Resumo de custos e Documento do cliente
     orc-param.js     Parâmetros de cálculo e Administração (avisos e Reciclagem)
   Convenção: tudo o que é da Orçamentação começa por «orc» (orcS = estado, orcA = ações dos botões [data-orc], orcC = escolhas [data-orcc]).
   Os cálculos (custos, margem, preço, total) são feitos no servidor (sgq/orcamentacao/calculo.py): aqui só se mostram.
   ===================================================================== */

const orcS = {
  d: null, // lista, painel e permissões vindos do servidor
  est: null, // constantes (capítulos, mapa de trabalhos, perfis…), carregadas uma vez
  carregando: false,
  vista: '', // aba para a qual os dados já foram atualizados
  aberto: null, // id do orçamento aberto (null = lista)
  o: null, // o orçamento aberto (cabeçalho, linhas e calc)
  sub: 'orc', // separador da ficha: orc, esp, cus, doc
  fila: Promise.resolve(), // gravações em fila (uma de cada vez, pela ordem em que se escreveu)
  imgMudou: false,
  par: null, // parâmetros (carregam-se ao abrir o Resumo de custos ou os Parâmetros)
  adSub: 'avisos',
  cfg: null
};
const [orcA, orcC] = mnRegistar('orc');

// ---------------------------------------------------------------- permissões
const orcEd = () => podeEditar('orc');
const orcVerCus = () => podeVer('orccus');
const orcEdCus = () => podeEditar('orccus');
const orcAdEd = () => podeEditar('orcadm');
const orcCriar = () => !!U && (U.papel === 'admin' || (!!U.permissoes?.orcCriar && orcEd()));
const orcApagar = () => !!U && (U.papel === 'admin' || (!!U.permissoes?.orcApagar && orcEd()));
const orcExp = () => !!U && (U.papel === 'admin' || !!U.permissoes?.orcExportar);
const ORC_ESTADO = { 'Em elaboração': 'z', Enviado: 'b', Adjudicado: 'v', 'Não adjudicado': 'r', Substituído: 'z' };
/** Orçamento fechado (Enviado, Adjudicado…): o conteúdo não se altera; só se muda o estado (reabrir) ou se cria uma nova revisão. */
const orcFechado = () => !!orcS.o && orcS.o.estado !== 'Em elaboração';
const orcEdF = () => orcEd() && !orcFechado();
const orcChipEstado = s => mnEstadoChip(ORC_ESTADO[s] || 'z', s);

// ---------------------------------------------------------------- dados
async function orcCarregar(silencioso) {
  orcS.carregando = true;
  try {
    if (!orcS.est) orcS.est = await mnGet('/api/orc/estrutura');
    const d = await mnGet('/api/orc/dados');
    const mudou = !orcS.d || JSON.stringify(d) !== JSON.stringify(orcS.d);
    orcS.d = d;
    orcS.carregando = false;
    if (mudou || !silencioso) orcRepintar();
  } catch (x) {
    orcS.carregando = false;
    toast(x.message || String(x), 'erro');
  }
}
/** Redesenha a aba. Com um orçamento aberto não se redesenha sozinho (para não perder o que se está a escrever). */
function orcRepintar() {
  if (secao !== 'orc' || (orcS.aberto && tab === 'orc_lt')) return;
  render();
}
const orcPagina = (titulo, sub, corpo, botoes) => modelo('orcamentacao/pagina', { cabecalho: mnCab(titulo, sub, botoes), corpo });

const ORC_VISTAS = () => ({ orc_pn: orcPainel, orc_lt: orcListaV, orc_pa: orcParV, orc_ad: orcAdminV });
/** Chamado pelo ecrã principal (navegacao.js) para desenhar a aba da Orçamentação em que se está. */
function vOrc() {
  if (!orcS.d || !orcS.est) {
    if (!orcS.carregando) orcCarregar();
    return '<div class="mn-vazio">A carregar a Orçamentação…</div>';
  }
  if (orcS.vista !== tab) {
    orcS.vista = tab;
    if (tab !== 'orc_lt') orcS.aberto = null;
    orcCarregar(true);
  }
  return (ORC_VISTAS()[tab] || orcPainel)();
}

// ---------------------------------------------------------------- Painel
const ORC_PILULA = { 'Em elaboração': 'e', Enviado: 'v', Adjudicado: 'a', 'Não adjudicado': 'n', Substituído: 's' };
orcA.irLista = d => {
  const S = LP.est.orc_lt;
  S.p = d.p || 't';
  S.q = '';
  S.f = d.ano ? { ano: d.ano, rev: 'u' } : { rev: 'u' }; // a partir do Painel vê-se só a última revisão de cada Nº (é o que o Painel conta)
  orcS.aberto = null;
  orcS.o = null;
  tab = 'orc_lt';
  render();
};

function orcPainel() {
  const D = orcS.d,
    P = D.painel,
    pe = P.porEstado,
    nx = P.expirar.length,
    nz = P.expirados.length;
  const kpis =
    mnK('', pe['Em elaboração'].n, 'Em elaboração', 'orc', 'irLista', 'data-p="e"') +
    mnK('', pe.Enviado.n, 'Enviados (à espera de resposta)', 'orc', 'irLista', 'data-p="v"') +
    mnK('v', pe.Adjudicado.n, 'Adjudicados', 'orc', 'irLista', 'data-p="a"') +
    mnK(pe['Não adjudicado'].n ? 'a' : '', pe['Não adjudicado'].n, 'Não adjudicados', 'orc', 'irLista', 'data-p="n"') +
    mnK(nx ? 'a' : 'v', nx, `A acabar a validade (${D.diasAviso} dias)`, 'orc', 'irLista', 'data-p="x"') +
    mnK(nz ? 'r' : 'v', nz, 'Validade acabada', 'orc', 'irLista', 'data-p="z"');
  const valores = Object.entries(pe)
    .filter(([k, v]) => k !== 'Substituído' || v.n)
    .map(([k, v]) => `<tr class="mn-lk" data-orc="irLista" data-p="${ORC_PILULA[k]}" title="Ver os orçamentos: ${k}"><td>${orcChipEstado(k)}</td><td class="n">${v.n}</td><td class="n">${mnEur(v.valor)}</td></tr>`)
    .join('');
  const anos =
    P.anos.map(a => `<tr class="mn-lk" data-orc="irLista" data-p="t" data-ano="${a.ano}" title="Ver os orçamentos de ${a.ano}"><td><b>${a.ano}</b></td><td class="n">${a.n}</td><td class="n">${a.enviados}</td><td class="n">${a.adjudicados ? `<button class="s" data-orc="irLista" data-p="a" data-ano="${a.ano}" title="Ver os adjudicados de ${a.ano}">${a.adjudicados}</button>` : 0}</td><td class="n">${a.taxa == null ? '–' : a.taxa + ' %'}</td><td class="n">${mnEur(a.valorAdjudicado)}</td></tr>`).join('') ||
    '<tr><td colspan="6" class="note">Ainda não há orçamentos.</td></tr>';
  const porId = Object.fromEntries(D.orcamentos.map(o => [o.id, o]));
  const exp = [...P.expirados, ...P.expirar]
    .map(id => porId[id])
    .filter(Boolean)
    .map(o => `<tr class="mn-lk" data-orc="abrir" data-id="${o.id}"><td><b>${e(o.num)}</b> rev. ${o.rev}</td><td>${e(o.cliente)}</td><td>${e(o.obra)}</td><td>${orcChipEstado(o.estado)}</td><td class="${o.diasValidade < 0 ? 'mn-ko' : 'mn-wa'}">${mnData(o.validade)} <small>${o.diasValidade < 0 ? 'acabou há ' + -o.diasValidade + ' dia(s)' : o.diasValidade === 0 ? 'acaba hoje' : 'faltam ' + o.diasValidade + ' dia(s)'}</small></td><td class="n">${mnEur(o.total)}</td></tr>`)
    .join('') || '<tr><td colspan="6" class="note">Nenhum orçamento em elaboração ou enviado com a validade a acabar.</td></tr>';
  return modelo('orcamentacao/painel', {
    cabecalho: mnCab('Painel', 'Estado dos orçamentos, valores e validades.', orcCriar() ? '<button class="p" data-orc="novo">Novo orçamento</button>' : ''),
    kpis,
    alerta: (D.orcamentos.some(x => x.ultima && x.parMudou) ? `<div class="mn-alerta"><span><b>${D.orcamentos.filter(x => x.ultima && x.parMudou).length}</b> orçamento(s) fechado(s) com os Parâmetros de cálculo alterados desde que foram fechados: o total de hoje já não é o da altura.</span><button class="s" data-orc="irLista" data-p="p">Ver</button></div>` : '') + (nz ? `<div class="mn-alerta"><span><b>${nz}</b> orçamento(s) com a validade acabada: confirme com o cliente ou atualize a data/validade.</span><button class="s" data-orc="irLista" data-p="z">Ver</button></div>` : ''),
    valores,
    anos,
    expirar: exp
  });
}
