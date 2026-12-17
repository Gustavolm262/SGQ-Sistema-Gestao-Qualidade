/* build:3 */
/* =====================================================================
   DADOS — estado da aplicação, ligação ao servidor (api, guardar, carregar) e normas/requisitos.
   ===================================================================== */

let N = {},
  REQ = [],
  NORMAS = [],
  CH = {};

const NK = () => NORMAS.map(n => n.id);

// ordem das normas (um objeto JS reordenaria chaves numéricas)
const chaveC = c =>
  String(c)
    .split('.')
    .map(x => (/^\d+$/.test(x) ? +x : 999));

const cmC = (p, q) => {
  const x = chaveC(p),
    y = chaveC(q);
  for (let i = 0; i < Math.max(x.length, y.length); i++) {
    const d = (x[i] ?? -1) - (y[i] ?? -1);
    if (d) return d;
  }
  return String(p).localeCompare(String(q), 'pt', { numeric: true });
};

/** Recebe as normas e requisitos do servidor e prepara as tabelas usadas nos ecrãs. */
function aplicarNormas(lista) {
  NORMAS = lista;
  N = {};
  REQ = [];
  CH = {};
  lista.forEach(n => {
    N[n.id] = n.nome;
    n.reqs
      .map(r => ({ id: r.id, n: n.id, c: r.codigo, t: r.titulo, nota: r.nota || '', docs: r.docs || 0 }))
      .sort((p, q) => cmC(p.c, q.c))
      .forEach(r => {
        REQ.push(r);
        if (r.nota) CH[r.id] = r.nota;
      });
  });
}

let S = { v: 2, versao: 0, docs: [], tasks: [] },
  U = null,
  P = [],
  AREAS = [],
  SETORES = [];

/** Faz um pedido ao servidor; se falhar devolve um erro com a mensagem. Se a sessão caiu, volta ao ecrã de entrada. */
let apiPendentes = 0, // pedidos de escrita em curso (para o aviso «A guardar…»)
  apiTimer = null;
const esperar = ms => new Promise(r => setTimeout(r, ms));
function apiAviso(ligar) {
  apiPendentes = Math.max(0, apiPendentes + (ligar ? 1 : -1));
  let el = document.getElementById('api-guardar');
  if (apiPendentes > 0) {
    clearTimeout(apiTimer);
    apiTimer = setTimeout(() => {
      // só aparece se demorar (pedidos rápidos não piscam)
      if (!el) {
        el = document.createElement('div');
        el.id = 'api-guardar';
        el.setAttribute('role', 'status');
        el.textContent = 'A guardar…';
        document.body.appendChild(el);
      }
      el.hidden = false;
    }, 400);
  } else {
    clearTimeout(apiTimer);
    if (el) el.hidden = true;
  }
}

/** Faz um pedido ao servidor. As leituras (GET) tentam de novo, até 2 vezes, se a rede falhar um instante; as gravações mostram «A guardar…» se demorarem. */
async function api(url, opt) {
  const metodo = ((opt && opt.method) || 'GET').toUpperCase(),
    leitura = metodo === 'GET';
  let r;
  if (!leitura) apiAviso(true);
  try {
    for (let t = 0; ; t++) {
      try {
        r = await fetch(url, opt);
        if (leitura && (r.status === 502 || r.status === 504) && t < 2) {
          await esperar(600 * (t + 1));
          continue;
        }
        break;
      } catch (x) {
        if (!leitura || t >= 2) {
          if (x instanceof TypeError && typeof erroDeRede === 'function') x.message = erroDeRede();
          throw x;
        }
        await esperar(600 * (t + 1)); // rede a falhar um instante (ex.: o servidor a reiniciar)
      }
    }
  } finally {
    if (!leitura) apiAviso(false);
  }
  if (!r.ok) {
    const m = (await r.text()) || 'Erro ' + r.status;
    if (r.status === 401 && U && !/^\/api\/(login|setup|sessao)/.test(url)) {
      U = null;
      ecraLogin('A sessão expirou. Inicie sessão novamente.');
    }
    if (r.status === 503 && U && !U.suporte && /manuten/i.test(m) && typeof avisoManutencao === 'function') avisoManutencao(); // o servidor fechou o acesso: mostra o ecrã de manutenção
    const x = new Error(typeof mensagemComSolucao === 'function' ? mensagemComSolucao(r.status, m) : m);
    x.status = r.status;
    x.bruta = m; // a mensagem tal como o servidor a enviou (para comparações)
    throw x;
  }
  return r;
}

/** Envia dados JSON ao servidor (POST/PUT/DELETE) e devolve a resposta. */
const jpost = (url, m, b) =>
  api(url, {
    method: m,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(b || {})
  }).then(r => r.json());

/** Resumo de uma alteração em massa a registar na Auditoria junto com a próxima gravação (ver massa.js). */
let MASSA_PEND = null;
let fila = Promise.resolve(),
  ocupado = 0;

/* ---------------------------------------------------------------------------------------------
   GRAVAÇÃO REGISTO A REGISTO
   Em vez de enviar todos os documentos e tarefas, o navegador compara o que está no ecrã com o que veio do servidor
   (BASE) e envia só o que foi criado, alterado ou apagado. Cada registo tem a sua versão (rv): só há conflito se
   outra pessoa mexeu NESSE registo; edições em registos diferentes não se atrapalham.
   --------------------------------------------------------------------------------------------- */
const CAMPOS_GRAV = {
  tarefa: ['id', 'tit', 'tipo', 'area', 'doc', 'prazo', 'est', 'resp', 'respId', 'notif', 'per', 'dataAuto'],
  documento: ['id', 'cod', 'tit', 'tipo', 'ver', 'apr', 'rev', 'est', 'ob', 'loc', 'resp', 'respId', 'reqs']
};
/** Texto que representa só a parte gravável de um registo (para saber se mudou). */
const chaveReg = (tipo, r) => JSON.stringify(CAMPOS_GRAV[tipo].map(k => (k === 'reqs' ? [...(r.reqs || [])].sort() : (r[k] ?? null))));
const baseVazia = () => ({ tarefa: new Map(), documento: new Map() });
let BASE = baseVazia(); // tipo -> id -> { k: chave, rv: versão do registo }

/** Guarda o estado recebido do servidor e memoriza-o como ponto de partida para calcular as alterações. */
function definirEstado(j) {
  S = { v: 2, versao: j.versao, docs: j.docs, tasks: j.tasks };
  BASE = baseVazia();
  S.docs.forEach(r => BASE.documento.set(String(r.id), { k: chaveReg('documento', r), rv: r.rv || 1 }));
  S.tasks.forEach(r => BASE.tarefa.set(String(r.id), { k: chaveReg('tarefa', r), rv: r.rv || 1 }));
}

/** Lista as operações (criar / alterar / apagar) necessárias para o servidor ficar igual ao ecrã. */
function calcularOps() {
  const ops = [];
  for (const [tipo, lista] of [['documento', S.docs], ['tarefa', S.tasks]]) {
    const base = BASE[tipo],
      vistos = new Set();
    for (const r of lista) {
      const id = String(r.id),
        k = chaveReg(tipo, r),
        b = base.get(id);
      vistos.add(id);
      const { files, nc, ...dados } = r;
      if (!b) ops.push({ op: 'criar', tipo, id, dados, _k: k });
      else if (b.k !== k) ops.push({ op: 'alterar', tipo, id, rv: b.rv, dados, _k: k });
    }
    for (const [id, b] of base) if (!vistos.has(id)) ops.push({ op: 'apagar', tipo, id, rv: b.rv });
  }
  return ops;
}

/** Guarda na base de dados SÓ o que mudou. Se houver erro mostra-o e recarrega os dados reais. */
const save = () =>
  (fila = fila.then(async () => {
    ocupado++;
    try {
      const ops = calcularOps();
      const massa = MASSA_PEND;
      MASSA_PEND = null;
      if (!ops.length && !massa) return true; // nada mudou
      const r = await jpost('/api/registos', 'POST', { versao: S.versao, ops: ops.map(({ _k, ...o }) => o), massa });
      const porId = { tarefa: new Map(S.tasks.map(x => [String(x.id), x])), documento: new Map(S.docs.map(x => [String(x.id), x])) };
      for (const o of ops) {
        if (o.op === 'apagar') BASE[o.tipo].delete(o.id);
        else {
          const rv = r.revs[o.tipo[0] + ':' + o.id] || 1,
            reg = porId[o.tipo].get(o.id);
          BASE[o.tipo].set(o.id, { k: o._k, rv });
          if (reg) reg.rv = rv;
        }
      }
      S.versao = r.versao;
      setSt('Guardado na base de dados ' + (r.banco || ''));
      if (r.recarregar) await load();
      return true;
    } catch (x) {
      if (x.status === 409) {
        toast(x.message, 'erro', 20000); // fica 20 s no ecrã: diz quem alterou o quê
        await load();
      } else if (x.status !== 401) {
        setSt('ERRO ao guardar: ' + x.message);
        alert(
          'NÃO foi possível guardar a alteração:\n\n' +
            x.message +
            '\n\nA página vai ser recarregada com os dados que estão realmente na base de dados.'
        );
        await load();
      }
      return false;
    } finally {
      ocupado--;
    }
  }));

/* Atualização automática: o servidor manda, em cada resposta, a «geração» dos dados (sobe a cada gravação de qualquer pessoa).
   De 10 em 10 s os ecrãs só perguntam esse número (um pedido minúsculo) e só recarregam os dados se ele mudou. */
let GER_ULT = { t: 0, g: null };
/** A geração atual no servidor (guarda a resposta 4 s, para que vários ecrãs partilhem o mesmo pedido). */
async function geracaoServidor() {
  if (Date.now() - GER_ULT.t < 4000 && GER_ULT.g !== null) return GER_ULT.g;
  const g = (await api('/api/geracao').then(r => r.json())).g;
  GER_ULT = { t: Date.now(), g };
  return g;
}
/** A geração em que estavam os dados do estado/pessoas/normas quando foram lidos (a mais antiga das três respostas: na dúvida, recarrega). */
let GER_DADOS = null;
/** Pede ao servidor o estado, as pessoas e as normas. */
const buscar = async () => {
  const rs = await Promise.all([api('/api/estado'), api('/api/pessoas'), api('/api/normas')]);
  GER_DADOS = Math.min(...rs.map(r => +r.headers.get('X-SGQ-Geracao') || 0)) || null;
  const [j, p, n] = await Promise.all(rs.map(r => r.json()));
  return { j, p, n };
};

/** Carrega os dados do servidor e redesenha o ecrã. */
async function load() {
  try {
    const { j, p, n } = await buscar();
    P = p;
    aplicarNormas(n);
    if (fN && !N[fN]) fN = '';
    if (j.vazio && U.papel !== 'admin') {
      // base ainda vazia: só um administrador carrega os dados de exemplo; os outros veem a lista vazia
      j.docs = [];
      j.tasks = [];
    } else if (j.vazio) {
      S = Object.assign(seed2(), { versao: j.versao });
      BASE = baseVazia(); // tudo é novo: o primeiro administrador grava os dados de exemplo
      await save();
      await load();
      return;
    }
    AREAS = j.areas || [];
    SETORES = j.setores || [];
    aplicarListas(j.listas);
    definirEstado(j);
    setSt('Ligado à base de dados ' + (j.banco || '') + ' · sessão de ' + U.nome);
    try {
      await carregarNot(tab === 'not');
    } catch (x) {}
  } catch (x) {
    if (!U) return;
    setSt('Sem ligação ao servidor: ' + x.message);
  }
  render();
  guiaAutomatico(); // primeira entrada desta pessoa: abre o guia do programa
}

/** Documentos (em vigor) que cobrem um requisito. */
const cov = id => S.docs.filter(d => d.est !== 'Obsoleto' && d.est !== 'A criar' && d.reqs.includes(id));

/** Documentos ainda «A criar» que vão cobrir um requisito. */
const pla = id => S.docs.filter(d => d.est === 'A criar' && d.reqs.includes(id));

/** Ligações para os ficheiros anexados a um documento. */
const linksAnexos = d => {
  const fs = Array.isArray(d.files) ? d.files : [];
  if (!fs.length) return `<span class="tag" title="${e(d.tit)}">${e(d.cod)}</span>`;
  return fs
    .map(f => {
      const nome = String(f.name || 'Anexo');
      const curto = nome.replace(/\.[^.]+$/, '');
      return `<a class="tag file-link" href="${e(f.url)}" data-prev="1" data-nome="${e(nome)}" target="_blank" rel="noopener" title="${e(d.tit)}${f.num > 1 ? ' (versão ' + f.num + ')' : ''}" aria-label="${e(nome)} — ${e(d.tit)}">${e(curto)}${f.num > 1 ? ' <small>v' + f.num + '</small>' : ''}</a>`;
    })
    .join(' ');
};

/** Estado da revisão de um documento: vencida, a vencer ou em dia. */
const rv = d =>
  !d.rev
    ? ['—', '']
    : d.rev < today
      ? ['vencida', 'bad']
      : d.rev <= add(30)
        ? ['a vencer', 'warn']
        : ['em dia', 'ok'];
