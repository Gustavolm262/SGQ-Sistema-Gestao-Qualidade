/* build:2 */
/* =====================================================================
   MANUTENÇÃO › BASE DE DADOS — guia das tabelas para suporte: o que cada tabela guarda e quanto pesa (dados, índices, ficheiros, total).
   O servidor (sgq/nucleo/guia_bd.py, rota GET /api/basedados) junta a descrição escrita à mão com os tamanhos medidos pelo PostgreSQL.
   Botões: data-bd="…". Só administradores com a Manutenção liberada.
   ===================================================================== */

let BD = null; // resposta do servidor; null = por carregar
const [bdA] = mnRegistar('bd');

/** Tamanho legível: bytes → KB / MB / GB (vírgula decimal). */
const bdTam = n => (n >= 1073741824 ? (n / 1073741824).toFixed(2) + ' GB' : n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : n >= 1024 ? Math.round(n / 1024) + ' KB' : n + ' B').replace('.', ',');
const bdNum = n => Number(n).toLocaleString('pt-PT');
const bdCat = t => (BD && BD.categorias[t.categoria]) || t.categoria;
const bdMax = () => Math.max(1, ...(BD ? BD.tabelas.map(t => t.total) : [1]));

async function bdCarregar() {
  try {
    BD = await mnGet('/api/basedados');
  } catch (x) {
    BD = { erro: x.message || String(x), categorias: {}, tabelas: [], bytes: 0, versao: '' };
  }
  if (emCfg('bd')) render();
}

LP.criar({
  id: 'bd',
  pg: 'bd',
  nome: 'Tabelas_da_base_de_dados',
  un: 'tabelas',
  un1: 'tabela',
  busca: 'Pesquisar tabela, módulo ou o que guarda…',
  base: () => (BD ? BD.tabelas : []),
  chave: t => t.nome,
  pesq: t => [t.nome, t.modulo, bdCat(t), t.descricao, t.nota].join(' '),
  linha: t => `data-bd="ver" data-n="${e(t.nome)}"`,
  vazio: () => 'Nenhuma tabela corresponde.',
  pilulas: [
    ['', 'Todas', () => true],
    ['principal', 'Principais', t => t.categoria === 'principal'],
    ['ficheiros', 'Ficheiros e fotos', t => t.categoria === 'ficheiros'],
    ['historico', 'Histórico', t => t.categoria === 'historico'],
    ['config', 'Listas e definições', t => t.categoria === 'config'],
    ['sistema', 'Sistema', t => t.categoria === 'sistema']
  ],
  ordem: L => L.sort((a, b) => b.total - a.total),
  colunas: {
    modulo: { rot: 'Módulo', v: t => t.modulo, cel: t => e(t.modulo) },
    tabela: { rot: 'Tabela', v: t => t.nome, cel: t => `<code>${e(t.nome)}</code>` },
    tipo: { rot: 'Tipo', v: t => bdCat(t), cel: t => `<span class="tag" style="white-space:nowrap">${e(bdCat(t))}</span>` },
    descr: { rot: 'O que guarda', v: t => t.descricao, cel: t => `<span title="${e(t.descricao)}">${e(t.descricao)}</span>` },
    linhas: { rot: 'Linhas', v: t => t.linhas, cel: t => `<span class="num">${bdNum(t.linhas)}</span>` },
    dados: { rot: 'Dados', v: t => t.dados, cel: t => `<span class="num">${bdTam(t.dados)}</span>` },
    fich: { rot: 'Ficheiros/textos grandes', v: t => t.ficheiros, cel: t => `<span class="num">${bdTam(t.ficheiros)}</span>` },
    indices: { rot: 'Índices', v: t => t.indices, cel: t => `<span class="num">${bdTam(t.indices)}</span>` },
    total: {
      rot: 'Total',
      v: t => t.total,
      cel: t => `<span class="bd-peso" title="${Math.round((t.total / bdMax()) * 100)}% da maior tabela"><i style="width:${Math.max(2, Math.round((t.total / bdMax()) * 100))}%"></i></span> <span class="num"><b>${bdTam(t.total)}</b></span>`
    },
    acao: { rot: '', acao: true, cel: t => `<button class="s" data-bd="ver" data-n="${e(t.nome)}">Ver</button>` }
  },
  defeito: ['modulo', 'tabela', 'tipo', 'descr', 'linhas', 'total', 'acao'],
  fixa: 'tabela',
  semExp: ['acao']
});

/** Desenha a aba «Base de dados» da Manutenção. */
function vBd() {
  if (BD === null) {
    bdCarregar();
    return '<p class="note">A medir as tabelas…</p>';
  }
  if (BD.erro) return `<p class="bad">${e(BD.erro)}</p>`;
  const maiores = [...BD.tabelas]
    .sort((a, b) => b.total - a.total)
    .slice(0, 3)
    .map(t => `<code>${e(t.nome)}</code> (${bdTam(t.total)})`)
    .join(', ');
  return modelo('comum/v-bd', { total: bdTam(BD.bytes), nTabelas: BD.tabelas.length, maiores, versao: BD.versao ? 'Servidor: ' + BD.versao.split(' on ')[0] + '.' : '', lista: LP.corpo('bd') });
}

function bdAbrir(nome) {
  const t = BD.tabelas.find(x => x.nome === nome);
  if (!t) return;
  mnDlg(
    modelo('comum/bd-ficha', {
      nome: t.nome,
      modulo: t.modulo,
      tipo: bdCat(t),
      descricao: t.descricao,
      nota: t.nota ? `<p class="note"><b>Nota para o suporte:</b> ${e(t.nota)}</p>` : '',
      linhas: bdNum(t.linhas),
      dados: bdTam(t.dados),
      ficheiros: bdTam(t.ficheiros),
      indices: bdTam(t.indices),
      total: bdTam(t.total),
      nColunas: t.colunas.length,
      colunas: t.colunas.map(([n, ty, ob]) => `<tr><td><code>${e(n)}</code></td><td>${e(ty)}</td><td>${ob ? 'sim' : ''}</td></tr>`).join('')
    }),
    ''
  );
}

bdA.ver = d => bdAbrir(d.n);
bdA.fechar = () => mnFechar();
bdA.atualizar = () => {
  BD = null;
  render();
};
