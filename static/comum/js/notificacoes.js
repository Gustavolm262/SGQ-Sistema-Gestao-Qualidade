/* build:5 */
/* =====================================================================
   ECRÃ «NOTIFICAÇÕES» — avisos de tarefas, banner de novas e marcação como vistas.
   ===================================================================== */

let NN = { lista: [], nao: 0, mais: false },
  NEW = new Set();

const NOT_TIPOS = { criada: 'Tarefa criada', alterada: 'Tarefa alterada', excluida: 'Tarefa apagada', concluida: 'Tarefa concluída', atraso: 'Tarefa em atraso', equip_avaria: 'Avaria', equip_concluida: 'Avaria/reparação concluída', equip_stock: 'Stock baixo', equip_atraso: 'Intervenção preventiva em atraso', equip_breve: 'Intervenção preventiva a vencer', sistema_copia: 'Falha na cópia de segurança', sistema_atualizacao: 'Atualização do programa' };
const notTipo = n => (/^aviso\d*$/.test(n.tipo) ? 'Prazo a chegar' : NOT_TIPOS[n.tipo] || n.tipo || 'Outro');
const notCat = n => (/^eq:/.test(n.tid) ? 'equip' : /^mat:/.test(n.tid) ? 'mat' : /^sis:/.test(n.tid) ? 'sistema' : 'tarefa');
/** Lista da aba Notificações: o componente comum de listas (abas «só novas / todas», pesquisa, seletores, período, ⚙ Colunas, Exportar, seleção, ordenação). */
const notNova = n => NEW.has(n.id) || !n.lida;
const notEq = n => /^eq:/.test(n.tid) && podeVer('equ');
const notDist = f => () => [...new Set(NN.lista.map(f))].sort((a, b) => a.localeCompare(b, 'pt')).map(v => [v, v]);
LP.criar({
  id: 'not',
  ensina: { titulo: 'Sem notificações', texto: 'Os avisos de prazos, intervenções preventivas a vencer e tarefas atribuídas a si aparecem aqui assim que existirem.' }, pg: 'not', nome: 'Notificacoes', un: 'notificações', un1: 'notificação', busca: 'Pesquisar no aviso, tarefa, pessoa…', off: 440,
  base: () => NN.lista, chave: n => n.id,
  pesq: n => [n.msg, n.tit, n.resp, n.por, notTipo(n)].join(' '),
  pilulas: [['n', 'Só novas', notNova], ['t', 'Todas', () => true]],
  filtros: [
    { k: 'cat', todos: 'Todas as secções', opcoes: () => [['tarefa', 'Tarefas'], ['equip', 'Equipamentos'], ['mat', 'Materiais'], ['sistema', 'Sistema']], teste: (n, v) => notCat(n) === v },
    { k: 'tipo', todos: 'Todos os tipos', opcoes: notDist(notTipo), teste: (n, v) => notTipo(n) === v },
    { k: 'resp', todos: 'Todos os responsáveis', opcoes: notDist(n => n.resp || '—'), teste: (n, v) => (n.resp || '—') === v },
    { k: 'por', todos: 'Feito por (todos)', opcoes: notDist(n => n.por || '—'), teste: (n, v) => (n.por || '—') === v }
  ],
  periodo: { rot: 'Data', valor: n => (n.em || '').slice(0, 10) },
  ordem: L => L.sort((a, b) => String(b.em).localeCompare(String(a.em))),
  colunas: {
    data: { rot: 'Data', v: n => n.em, cel: n => dt(n.em) },
    tipo: { rot: 'Tipo', v: n => notTipo(n), cel: n => e(notTipo(n)) },
    aviso: { rot: 'Aviso', v: n => n.msg, cel: n => (/^eq:/.test(n.tid) ? '🔧 ' : /^mat:/.test(n.tid) ? '📦 ' : '') + e(n.msg) },
    tit: { rot: 'Tarefa / equipamento', v: n => n.tit, cel: n => e(n.tit) },
    resp: { rot: 'Responsável', v: n => n.resp, cel: n => e(n.resp) || '—' },
    prazo: { rot: 'Prazo', v: n => n.prazo, cel: n => fmt(n.prazo) },
    estado: { rot: 'Estado', v: n => (notNova(n) ? 0 : 1), cel: n => (notNova(n) ? '<span class="tag">Nova</span>' : '<span class="note">Vista</span>') }
  },
  defeito: ['data', 'tipo', 'aviso', 'tit', 'resp', 'prazo', 'estado'], fixa: 'aviso',
  classe: n => (notNova(n) ? 'nova' : ''),
  linha: n => (notEq(n) ? `data-neq="${e(n.tid.slice(3))}" title="Abrir o equipamento"` : '')
});
/** Pede as notificações mais recentes (100 de cada vez; as atualizações automáticas mantêm as que já foram carregadas). `maisAntigas` junta mais 100. */
async function carregarNot(marcar, maisAntigas) {
  const tam = Math.max(100, NN.lista.length) + (maisAntigas ? 100 : 0);
  const j = await api('/api/notificacoes?tam=' + tam).then(r => r.json());
  NN = { lista: j.lista, nao: j.naoLidas, mais: !!j.temMais };
  if (marcar) {
    // abrir a aba = ver: guarda no servidor que já foram vistas (por utilizador); as novas ficam realçadas nesta visita
    const ids = NN.lista.filter(n => !n.lida).map(n => n.id);
    if (j.naoLidas) {
      ids.forEach(i => NEW.add(i));
      await jpost('/api/notificacoes/lidas', 'POST', { todas: true });
      NN.lista.forEach(n => (n.lida = true));
      NN.nao = 0;
    }
  }
}

/** Ao abrir a aba Notificações: marca as novas como vistas. */
function abrirNot() {
  NEW = new Set();
  carregarNot(true)
    .then(() => {
      if (tab === 'not') render();
    })
    .catch(() => {});
}

/** Atualiza o número vermelho do sino do cabeçalho. */
function pintarNb() {
  const b = $('#bellb');
  if (!b) return;
  const n = U ? (tab === 'not' ? NEW.size : NN.nao) : 0;
  b.hidden = !n;
  b.textContent = n > 99 ? '99+' : String(n);
  $('#bell').title = n ? n + (n === 1 ? ' notificação nova' : ' notificações novas') : 'Sem notificações novas';
}

/* ---------- painel do sino: as últimas notificações sem sair do ecrã em que está ---------- */
const NOTP_MAX = 6;

/** Texto do painel do sino (as últimas, mais recentes primeiro). */
function conteudoNotp() {
  const L = NN.lista.slice().sort((a, b) => (a.lida ? 1 : 0) - (b.lida ? 1 : 0) || String(b.em).localeCompare(String(a.em))), // novas primeiro, depois as mais recentes
    novas = L.filter(n => !n.lida).length,
    item = n =>
      modelo('comum/conteudo-notp-2', { lida: n.lida ? '' : ' nova', id: e(n.id), msg: e(n.msg), icone: /^eq:/.test(n.tid) ? '🔧 ' : /^mat:/.test(n.tid) ? '📦 ' : '', tipo: e(notTipo(n)), tit: n.tit ? ' · ' + e(n.tit) : '', data: dt(n.em) });
  return modelo('comum/conteudo-notp', { novas: novas ? novas + (novas === 1 ? ' nova' : ' novas') : 'Tudo visto', lista: L.length ? `<div class="np-l">${L.slice(0, NOTP_MAX).map(item).join('')}</div>` : '<p class="note np-v">Ainda não há notificações.</p>', botaoMarcarVistas: novas ? '<button type="button" class="s" id="np-vistas">Marcar como vistas</button>' : '', contagem: L.length > NOTP_MAX ? ' (' + L.length + ')' : '' });
}

/** Abre ou fecha o painel do sino (forcar = true: só redesenha se já estiver aberto/for pedido). */
async function alternarNotp(forcar) {
  const p = $('#notp'),
    b = $('#bell');
  if (!p) return;
  const abrir = forcar === true ? true : p.hidden;
  p.hidden = !abrir;
  b.setAttribute('aria-expanded', String(abrir));
  if (!abrir) return;
  // ecrã estreito: o painel ocupa a largura toda (CSS) e fica logo por baixo do sino
  p.style.top = window.matchMedia && matchMedia('(max-width: 700px)').matches ? Math.round(b.getBoundingClientRect().bottom + 6) + 'px' : '';
  const um = $('#umm');
  if (um) um.hidden = true;
  p.innerHTML = conteudoNotp();
  ligarNotp();
  if (forcar === true) return;
  try {
    await carregarNot(false); // dados frescos, sem marcar como vistas
    if (!p.hidden) {
      p.innerHTML = conteudoNotp();
      ligarNotp();
    }
  } catch (x) {}
}

/** Liga os botões do painel do sino. */
function ligarNotp() {
  const p = $('#notp'),
    fechar = () => ((p.hidden = true), $('#bell').setAttribute('aria-expanded', 'false')),
    abrirTodas = () => {
      fechar();
      tabAntes = tab;
      tab = 'not';
      render();
      abrirNot();
    };
  $('#np-todas').onclick = abrirTodas;
  const v = $('#np-vistas');
  if (v)
    v.onclick = async () => {
      try {
        await jpost('/api/notificacoes/lidas', 'POST', { todas: true });
        NN.lista.forEach(n => (n.lida = true));
        NN.nao = 0;
        pintarNb();
        p.innerHTML = conteudoNotp();
        ligarNotp();
      } catch (x) {
        toast(x.message, 'erro');
      }
    };
  p.querySelectorAll('[data-np]').forEach(b => {
    b.onclick = () => {
      const n = NN.lista.find(x => String(x.id) === b.dataset.np);
      if (n && /^eq:/.test(n.tid) && podeVer('equ')) {
        fechar();
        entrarSecao('maq', true);
        tab = 'equ';
        EQS.sub = 'eq';
        render();
        const abrir = () => (eqEq(+n.tid.slice(3)) ? eqAbrir(+n.tid.slice(3)) : toast('Esse equipamento já não existe.', 'info'));
        EQ && !EQ.erro ? abrir() : carregarEqu().then(abrir);
      } else abrirTodas();
    };
  });
}

/** Desenha a aba Notificações. */
function vNot() {
  const novas = NN.lista.filter(notNova).length;
  return modelo('comum/v-not', { mais: NN.mais ? '<button class="s" data-not="mais">Carregar mais antigas</button>' : '', texto: `${novas} novas · ${NN.lista.length} no total. ${U.papel === 'admin' ? 'Como administrador vê todas as notificações.' : 'Vê as notificações das tarefas em que é o responsável.'} Ao abrir esta aba, as novas ficam marcadas como vistas.`, lista: LP.corpo('not') });
}

/** Notificações: abrir o equipamento ao clicar na linha. Chamada por bind() depois de cada render(). */
function ligarNotificacoes() {
  document.querySelectorAll('#app tr[data-neq]').forEach(
    r =>
      (r.onclick = ev => {
        if (ev.target.closest('.lp-cx')) return;
        tab = 'equ';
        EQS.sub = 'eq';
        render();
        const abrir = () => (eqEq(+r.dataset.neq) ? eqAbrir(+r.dataset.neq) : toast('Esse equipamento já não existe.', 'info'));
        EQ && !EQ.erro ? abrir() : carregarEqu().then(abrir);
      })
  );
}

// «Carregar mais antigas»: pede mais 100 ao servidor (a lista de notificações cresce sem parar, por isso vem por partes)
document.addEventListener('click', async ev => {
  if (!ev.target.closest('[data-not="mais"]')) return;
  try {
    await carregarNot(false, true);
    render();
  } catch (x) {
    toast('Não foi possível carregar mais notificações.', 'erro');
  }
});
