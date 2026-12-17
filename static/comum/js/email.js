/* build:1 */
/* =====================================================================
   CONFIGURAÇÕES › E-MAIL — várias contas de e-mail (SMTP) e a conta que cada módulo usa para enviar os seus avisos
   (Soldadura, Orçamentação… podem ter endereços diferentes). Como em «Gerenciador de e-mails» de outros sistemas: cadastrar a conta,
   enviar um e-mail de teste, e escolher a conta de cada módulo. O servidor guarda tudo (sgq/comum/avisos/correio.py); a senha nunca volta ao ecrã.
   Botões: data-eml="…"; escolhas: data-emlc="…".
   ===================================================================== */

let EML = null; // estado vindo do servidor (contas, atribuição por módulo, fila); null = por carregar
const [emlA, emlC] = mnRegistar('eml');

const emlEd = () => podeEditarCfg('email');
const emlContaNome = id => (EML.contas.find(c => c.id === id) || {}).nome || '';
const emlUsada = c => {
  const L = EML.todos === c.id ? ['todos os módulos'] : EML.lista.filter(([k]) => EML.modulos[k] === c.id).map(x => x[1].replace(/ \(.*\)$/, ''));
  return L;
};
const EML_SEG = [['starttls', 'STARTTLS (porta 587)'], ['ssl', 'SSL/TLS (porta 465)'], ['nenhuma', 'Nenhuma (só em redes internas)']];

async function emlCarregar() {
  try {
    EML = await mnGet('/api/email');
  } catch (x) {
    EML = { erro: x.message || String(x), contas: [], modulos: {}, lista: [], todos: 0, erros: [] };
  }
  if (tab === 'cfg' && cfgSub === 'eml' && !$('#dlg').open) render();
}

LP.criar({
  id: 'eml_contas',
  pg: 'emlcontas',
  nome: 'Contas_de_email',
  un: 'contas',
  un1: 'conta',
  busca: 'Pesquisar conta…',
  base: () => (EML ? EML.contas : []),
  chave: c => c.id,
  pesq: c => [c.nome, c.remetente, c.servidor, c.usuario].join(' '),
  linha: c => `data-eml="editar" data-id="${c.id}"`,
  acoes: () => (emlEd() ? '<button class="p" data-eml="nova">Nova conta</button>' : ''),
  pilulas: [['', 'Todas', () => true], ['a', 'Ativas', c => c.ativo], ['d', 'Desligadas', c => !c.ativo]],
  ordem: L => L.sort((a, b) => a.nome.localeCompare(b.nome, 'pt')),
  ensina: { titulo: 'Ainda não há contas de e-mail', texto: 'Crie uma conta para o programa poder enviar avisos por e-mail (por exemplo, a conta da Soldadura).', novo: '[data-eml=nova]' },
  colunas: {
    nome: { rot: 'Conta', v: c => c.nome, cel: c => `<b>${e(c.nome)}</b>` },
    remetente: { rot: 'Envia como', v: c => c.remetente, cel: c => e(c.nomeRemetente ? `${c.nomeRemetente} <${c.remetente}>` : c.remetente) },
    servidor: { rot: 'Servidor SMTP', v: c => c.servidor, cel: c => `${e(c.servidor)}:${c.porta}` },
    seg: { rot: 'Segurança', v: c => c.seguranca, cel: c => e((EML_SEG.find(x => x[0] === c.seguranca) || [0, c.seguranca])[1].replace(/ \(.*\)$/, '')) },
    usada: { rot: 'Usada por', cel: c => e(emlUsada(c).join(', ') || '— (nenhum módulo)') },
    estado: { rot: 'Estado', v: c => (c.ativo ? 'Ativa' : 'Desligada'), cel: c => `<span class="${c.ativo ? 'ok' : 'note'}">${c.ativo ? 'Ativa' : 'Desligada'}</span>` },
    acoes: { rot: 'Ações', acao: true, cel: c => (emlEd() ? `<button class="s" data-eml="editar" data-id="${c.id}">Editar</button> <button class="s" data-eml="apagar" data-id="${c.id}">Apagar</button>` : `<button class="s" data-eml="editar" data-id="${c.id}">Ver</button>`) }
  },
  defeito: ['nome', 'remetente', 'servidor', 'seg', 'usada', 'estado', 'acoes'],
  fixa: 'nome',
  semExp: ['acoes']
});

/** Tabela «conta de cada módulo». */
function emlModulos() {
  const dis = emlEd() ? '' : ' disabled',
    opc = sel => `<option value="0">— nenhuma —</option>` + EML.contas.map(c => `<option value="${c.id}"${c.id === sel ? ' selected' : ''}>${e(c.nome)}${c.ativo ? '' : ' (desligada)'}</option>`).join(''),
    todos = EML.todos > 0;
  const linhas = EML.lista
    .map(([k, nome]) => {
      const id = EML.modulos[k] || 0,
        c = EML.contas.find(x => x.id === (todos ? EML.todos : id));
      return `<tr><td>${e(nome)}</td><td><select data-f="m_${k}" data-emlc="mod"${dis}${todos ? ' disabled' : ''}>${opc(todos ? EML.todos : id)}</select></td><td class="note" data-eml-env="${k}">${c ? e(c.remetente) : '—'}</td></tr>`;
    })
    .join('');
  return modelo('comum/eml-modulos', {
    todosMarca: (todos ? ' checked' : '') + (emlEd() ? '' : ' disabled'),
    todosOpcoes: opc(EML.todos),
    linhas,
    url: mnF('Endereço do sistema (para o link nos e-mails)', 'urlBase', EML.urlBase, { w: true, ph: 'http://servidor-sgq:porta', dis: !emlEd() }),
    botao: emlEd() ? '<button class="p" data-eml="guardarMod">Guardar</button>' : ''
  });
}

/** Desenha a aba E-mail de Configurações. */
function vEmail() {
  if (!EML) {
    emlCarregar();
    return '<div class="mn-vazio">A carregar…</div>';
  }
  if (EML.erro) return `<p class="bad">${e(EML.erro)}</p>`;
  const n = EML.contas.filter(c => c.ativo).length,
    sem = EML.lista.filter(([k]) => !EML.todos && !EML.modulos[k]).length;
  const erros = EML.erros.length ? `<ul>${EML.erros.map(x => `<li><b>${e(x.para)}</b> · ${e(x.erro)}</li>`).join('')}</ul>` : '';
  return modelo('comum/v-eml', {
    resumo: `${EML.contas.length} conta(s), ${n} ativa(s). ${EML.todos ? 'Todos os módulos usam a mesma conta.' : sem ? `${sem} módulo(s) ainda sem conta (não enviam e-mail).` : 'Todos os módulos têm conta.'}`,
    lista: LP.corpo('eml_contas'),
    modulos: emlModulos(),
    fila: modelo('comum/eml-fila', { pendentes: String(EML.pendentes), enviados: String(EML.enviados24h), falhados: String(EML.falhados), erros })
  });
}

/** Janela de uma conta (id = 0: nova). */
function emlAbrir(id) {
  const c = id ? EML.contas.find(x => x.id === id) : { id: 0, nome: '', ativo: true, servidor: '', porta: 587, seguranca: 'starttls', usuario: '', remetente: '', nomeRemetente: '', temSenha: false },
    dis = emlEd() ? false : true;
  const prov = [['', '— escolher o provedor —'], ['gmail', 'Gmail / Google Workspace'], ['microsoft', 'Microsoft 365 / Outlook'], ['uol', 'UOL'], ['hostinger', 'Hostinger'], ['kinghost', 'KingHost'], ['outro', 'Outro (preencher à mão)']];
  const campos =
    mnF('Nome da conta', 'nome', c.nome, { ob: true, w: true, ph: 'Ex.: Soldadura', dis }) +
    mnSel('Provedor (preenche o servidor e a porta)', 'provedor', prov, '', { w: true, dis }) +
    mnF('Servidor SMTP', 'servidor', c.servidor, { ob: true, ph: 'smtp.gmail.com', dis }) +
    mnF('Porta', 'porta', c.porta, { ob: true, type: 'number', dis }) +
    mnSel('Segurança da ligação', 'seguranca', EML_SEG, c.seguranca, { dis }) +
    mnF('Utilizador (normalmente o próprio e-mail)', 'usuario', c.usuario, { dis }) +
    mnF('Senha', 'senha', '', { type: 'password', ph: c.temSenha ? '(guardada: deixe em branco para manter)' : '', dis }) +
    mnF('E-mail do remetente', 'remetente', c.remetente, { ob: true, type: 'email', ph: 'soldadura@empresa.pt', dis }) +
    mnF('Nome do remetente', 'nomeRemetente', c.nomeRemetente, { ph: 'Ex.: Soldadura EMPRESA EXEMPLO', dis }) +
    mnCk('Conta ativa (desligada, não envia)', 'ativo', c.ativo, dis);
  const ajuda = '<b>Dicas:</b> no Gmail e no Microsoft 365 use uma <b>senha de aplicação</b> (não a senha normal do e-mail) e a porta 587 com STARTTLS. Se não tiver a certeza dos dados, peça-os ao responsável pelo e-mail ou pela informática da empresa. Use «Enviar e-mail de teste» antes de guardar.';
  mnDlg(modelo('comum/edit-eml', { titulo: id ? 'Conta de e-mail: ' + c.nome : 'Nova conta de e-mail', campos, ajuda, botaoApagar: id && emlEd() ? '<button class="s" data-eml="apagar" data-id="' + id + '">Apagar conta</button>' : '' }), 'cfg:email');
  const d = $('#dlg');
  d.dataset.emlId = id;
  d.querySelector('[data-f=provedor]').onchange = ev => {
    const p = EML.provedores[ev.target.value];
    if (!p) return;
    if (p[0]) d.querySelector('[data-f=servidor]').value = p[0];
    d.querySelector('[data-f=porta]').value = p[1];
    d.querySelector('[data-f=seguranca]').value = p[2];
  };
}
const emlForm = () => {
  const f = mnLer('#eml-f'),
    n = mnNum(f.porta);
  if (!String(f.nome).trim()) throw new Error('Indique o nome da conta.');
  if (!String(f.servidor).trim()) throw new Error('Indique o servidor SMTP.');
  if (!(n > 0 && n < 65536)) throw new Error('Indique uma porta válida (1 a 65535).');
  return { nome: f.nome, servidor: f.servidor, porta: n, seguranca: f.seguranca, usuario: f.usuario, senha: f.senha, remetente: f.remetente, nomeRemetente: f.nomeRemetente, ativo: f.ativo };
};

emlA.nova = () => emlAbrir(0);
emlA.editar = d => emlAbrir(+d.id);
emlA.fechar = () => mnFechar();
emlA.guardar = async () => {
  const id = +$('#dlg').dataset.emlId;
  try {
    EML = await mnEnviar(id ? 'PUT' : 'POST', id ? '/api/email/contas/' + id : '/api/email/contas', emlForm());
  } catch (x) {
    $('#eml-em').textContent = x.message || String(x);
    return;
  }
  mnFechar();
  toast('Conta guardada.');
  render();
};
emlA.testar = async () => {
  const id = +$('#dlg').dataset.emlId,
    para = $('#eml-para').value.trim();
  $('#eml-em').textContent = '';
  try {
    if (!para) throw new Error('Escreva o e-mail para onde enviar o teste.');
    await mnEnviar('POST', '/api/email/teste', { id, conta: emlForm(), para });
    toast('E-mail de teste enviado para ' + para + '.');
  } catch (x) {
    $('#eml-em').textContent = x.message || String(x);
  }
};
emlA.apagar = async d => {
  const c = EML.contas.find(x => x.id === +d.id);
  const uso = emlUsada(c);
  if (!(await confirmar(`Apagar a conta «${c.nome}»?${uso.length ? ' Os módulos que a usam (' + uso.join(', ') + ') ficam sem conta e deixam de enviar e-mail.' : ''}`, { perigo: true, ok: 'Apagar' }))) return;
  EML = await mnEnviar('DELETE', '/api/email/contas/' + c.id);
  mnFechar();
  toast('Conta apagada.');
  render();
};
emlC.todos = t => {
  document.querySelectorAll('#eml-mod [data-emlc=mod]').forEach(s => (s.disabled = t.checked));
  emlPreview();
};
emlC.mod = () => emlPreview();
/** Mostra, na última coluna, o e-mail com que cada módulo vai enviar (sem guardar). */
function emlPreview() {
  const f = mnLer('#eml-mod'),
    todos = f.usaTodos ? +f.todos : 0;
  EML.lista.forEach(([k]) => {
    const c = EML.contas.find(x => x.id === (todos || +f['m_' + k]));
    const el = document.querySelector(`[data-eml-env="${k}"]`);
    if (el) el.textContent = c ? c.remetente : '—';
  });
}
emlA.guardarMod = async () => {
  const f = mnLer('#eml-mod'),
    modulos = {};
  EML.lista.forEach(([k]) => (modulos[k] = +f['m_' + k] || 0));
  EML = await mnEnviar('PUT', '/api/email/modulos', { todos: f.usaTodos ? +f.todos || 0 : 0, modulos, urlBase: f.urlBase });
  toast('Contas por módulo guardadas.');
  render();
};
