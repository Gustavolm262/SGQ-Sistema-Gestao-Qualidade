/* build:5 */
/* =====================================================================
   DOSSIERS — dossier de controlo de qualidade de cada obra de estruturas metálicas (adaptado do «Dossier de Qualidade» da EMPRESA EXEMPLO).
   Cada dossier tem a identificação da obra, um índice em português, inglês e francês (capítulos e itens que se ligam, desligam, movem e renomeiam) e os
   documentos (PDF, JPG, PNG) de cada item. No fim gera-se UM só PDF (capa, índice, separadores e documentos), escrito no servidor.
   Este ficheiro: estado, permissões, lista, novo dossier / nova revisão, ficha (identificação) e Administração. O índice e os documentos estão em dos-indice.js.
   Convenção: tudo começa por «dos» (dosS = estado, dosA = ações [data-dos], dosC = escolhas [data-dosc]).
   ===================================================================== */

const dosS = { d: null, carregando: false, vista: '', aberto: null, o: null, fila: Promise.resolve(), modelo: null, adSub: 'modelo' };
const [dosA, dosC] = mnRegistar('dos');

const dosEd = () => podeEditar('dos');
const dosAdEd = () => podeEditar('dosadm');
const dosCriar = () => !!U && (U.papel === 'admin' || (!!U.permissoes?.dosCriar && dosEd()));
const dosApagar = () => !!U && (U.papel === 'admin' || (!!U.permissoes?.dosApagar && dosEd()));
const dosExp = () => !!U && (U.papel === 'admin' || !!U.permissoes?.dosExportar);
const DOS_ESTADO = { 'Em preparação': 'a', Emitido: 'v' };
const dosChip = s => mnEstadoChip(DOS_ESTADO[s] || 'z', s);

async function dosCarregar(silencioso) {
  dosS.carregando = true;
  try {
    const d = await mnGet('/api/dos/dados');
    const mudou = !dosS.d || JSON.stringify(d) !== JSON.stringify(dosS.d);
    dosS.d = d;
    dosS.carregando = false;
    if (mudou || !silencioso) dosRepintar();
  } catch (x) {
    dosS.carregando = false;
    toast(x.message || String(x), 'erro');
  }
}
/** Com um dossier aberto não se redesenha sozinho (para não perder o que se está a escrever). */
function dosRepintar() {
  if (secao !== 'dos' || (dosS.aberto && tab === 'dos_lt') || $('#dlg').open) return;
  render();
}
const dosPagina = (titulo, sub, corpo, botoes) => modelo('dossiers/pagina', { cabecalho: mnCab(titulo, sub, botoes), corpo });

/** Chamado pelo ecrã principal (navegacao.js) para desenhar a aba dos Dossiers. */
function vDos() {
  if (!dosS.d) {
    if (!dosS.carregando) dosCarregar();
    return '<div class="mn-vazio">A carregar os Dossiers…</div>';
  }
  if (dosS.vista !== tab) {
    dosS.vista = tab;
    if (tab !== 'dos_lt') dosS.aberto = null;
    dosCarregar(true);
  }
  return tab === 'dos_ad' ? dosAdminV() : dosListaV();
}

// ---------------------------------------------------------------- lista
LP.criar({
  id: 'dos_lt', pg: 'doslt', nome: 'Dossiers_lista', un: 'dossiers', un1: 'dossier', fixa: 'num', busca: 'Pesquisar (obra, cliente, local…)',
  chave: x => x.id,
  base: () => (dosS.d ? dosS.d.dossiers : []),
  pesq: x => [x.num, x.cli, x.obra, x.loc, x.estado].join(' '),
  linha: x => `data-dos="abrir" data-id="${x.id}"`,
  ordem: L => L.sort((a, b) => (b.data || '').localeCompare(a.data || '') || String(b.num).localeCompare(String(a.num), 'pt', { numeric: true })),
  pilulas: [['t', 'Todos', () => true], ['p', 'Em preparação', x => x.estado === 'Em preparação'], ['e', 'Emitidos', x => x.estado === 'Emitido']],
  filtros: [
    { k: 'ano', todos: 'Todos os anos', opcoes: b => [...new Set(b.map(x => (x.data || '').slice(0, 4)).filter(Boolean))].sort().reverse().map(a => [a, a]), teste: (x, v) => (x.data || '').slice(0, 4) === v },
    { k: 'cli', todos: 'Todos os clientes', opcoes: b => [...new Set(b.map(x => x.cli).filter(Boolean))].sort((a, c) => a.localeCompare(c, 'pt')).map(a => [a, a]), teste: (x, v) => x.cli === v }
  ],
  colunas: {
    num: { rot: 'Nº da obra', v: x => x.num, cel: x => `<b>${e(x.num)}</b>` },
    rev: { rot: 'Rev.', v: x => x.rev, cel: x => e(x.rev) },
    cli: { rot: 'Cliente', v: x => x.cli, cel: x => e(x.cli) },
    obra: { rot: 'Designação', v: x => x.obra, cel: x => e(x.obra) },
    loc: { rot: 'Localização', v: x => x.loc, cel: x => e(x.loc) },
    exc: { rot: 'Classe', v: x => x.exc, cel: x => e(x.exc) },
    data: { rot: 'Data', v: x => x.data, cel: x => mnData(x.data) },
    estado: { rot: 'Estado', v: x => x.estado, cel: x => dosChip(x.estado) },
    itens: { rot: 'Itens com documentos', v: x => x.itensComDocs, cel: x => `${x.itensComDocs} de ${x.itens}` },
    nFicheiros: { rot: 'Ficheiros', v: x => x.nFicheiros, cel: x => x.nFicheiros },
    geradoEm: { rot: 'PDF gerado em', v: x => x.geradoEm, cel: x => (x.geradoEm ? mnData(x.geradoEm.slice(0, 10)) : '') },
    acoes: { rot: 'Ações', acao: true, cel: x => `<button class="s" data-dos="abrir" data-id="${x.id}">${dosEd() ? 'Abrir' : 'Ver'}</button>${dosCriar() ? ` <button class="s" data-dos="revisao" data-id="${x.id}">Nova revisão</button>` : ''}${dosApagar() ? ` <button class="s perigo" data-dos="apagar" data-id="${x.id}">Apagar</button>` : ''}` }
  },
  defeito: ['num', 'rev', 'cli', 'obra', 'loc', 'data', 'estado', 'itens', 'nFicheiros', 'acoes'],
  acoes: () => (dosCriar() ? '<button class="p" data-dos="novo">Novo dossier</button>' : '')
});
function dosListaV() {
  if (dosS.aberto) return dosEditorV();
  return dosPagina('Dossiers', 'Dossiers de controlo de qualidade por obra. Clique numa linha para abrir; no fim gere o PDF único.', LP.corpo('dos_lt'));
}

// ---------------------------------------------------------------- novo, nova revisão, apagar
function dosCamposNovo(x) {
  const hoje = new Date().toISOString().slice(0, 10);
  return (
    mnF('Nº da obra', 'num', x ? x.num : '', { ob: 1 }) +
    mnF('Revisão', 'rev', x ? String(+x.rev + 1 || x.rev).padStart(2, '0') : '00', { ob: 1 }) +
    mnF('Cliente', 'cli', x ? x.cli : '') +
    mnF('Designação', 'obra', x ? x.obra : '', { ob: 1 }) +
    mnF('Localização', 'loc', x ? x.loc : '') +
    mnSel('Classe de execução', 'exc', ['EXC1', 'EXC2', 'EXC3', 'EXC4'].map(v => [v, v]), x ? x.exc : 'EXC2') +
    mnF('Data', 'data', hoje, { type: 'date' })
  );
}
dosA.novo = () => mnDlg(modelo('dossiers/novo', { titulo: 'Novo dossier', campos: dosCamposNovo(), nota: 'Os campos com * são obrigatórios. O índice vem do modelo (Administração › Modelo de índice); depois ajuste-o e carregue os documentos.', botao: '<button class="p" data-dos="novoOk">Criar dossier</button>' }), 'dos');
dosA.revisao = d => {
  const x = dosS.d.dossiers.find(z => z.id === +d.id);
  if (!x) return;
  mnDlg(modelo('dossiers/novo', { titulo: `Nova revisão de ${e(x.num)}`, campos: dosCamposNovo(x), nota: 'Copia a identificação e o índice (sem os documentos). Os documentos carregam-se de novo.', botao: `<button class="p" data-dos="novoOk" data-copiar="${x.id}">Criar revisão</button>` }), 'dos');
};
dosA.novoOk = async d => {
  const f = mnLer('#dos-fnovo');
  if (!f.num.trim() || !f.obra.trim() || !f.rev.trim()) return toast('Preencha o nº da obra, a revisão e a obra.', 'erro');
  const o = await mnEnviar('POST', '/api/dos/dossiers', { ...f, copiarDe: d.copiar ? +d.copiar : undefined, vazios: true, estado: 'Em preparação' });
  mnFechar();
  toast('Dossier criado.');
  await dosCarregar();
  await dosAbrir(o.id);
};
dosA.apagar = async d => {
  const x = dosS.d.dossiers.find(z => z.id === +d.id);
  if (!x) return;
  if (!(await confirmar(`Apagar o dossier ${x.num} rev. ${x.rev} (${x.obra})? Vai para a Reciclagem com os documentos e pode ser restaurado.`, { perigo: true, ok: 'Apagar' }))) return;
  await mnEnviar('DELETE', '/api/dos/dossiers/' + x.id);
  toast('Enviado para a Reciclagem.');
  if (dosS.aberto === x.id) {
    dosS.aberto = null;
    dosS.o = null;
  }
  await dosCarregar();
  render();
};

// ---------------------------------------------------------------- ficha
async function dosAbrir(id) {
  dosS.o = await mnGet('/api/dos/dossiers/' + id);
  dosS.aberto = id;
  dosS.fila = Promise.resolve();
  tab = 'dos_lt';
  render();
}
dosA.abrir = d => dosAbrir(+d.id);
dosA.voltar = async () => {
  await dosS.fila;
  dosS.aberto = null;
  dosS.o = null;
  await dosCarregar();
  render();
};
const dosCorpoGravar = o => ({ num: o.num, rev: o.rev, cli: o.cli, obra: o.obra, loc: o.loc, exc: o.exc, data: o.data, vazios: o.vazios, estado: o.estado, versao: o.versao, estrutura: o.estrutura });
/** Muda algo na ficha e grava (em fila, uma gravação de cada vez, pela ordem em que se escreveu). «estrutural» = redesenha a ficha. */
function dosMudar(fn, estrutural) {
  const o = dosS.o;
  fn(o);
  dosS.fila = dosS.fila.then(async () => {
    try {
      const r = await mnEnviar('PUT', '/api/dos/dossiers/' + o.id, dosCorpoGravar(o));
      o.versao = r.versao;
      o.ficheiros = r.ficheiros;
      o.numeros = r.numeros;
      o.alteradoEm = r.alteradoEm;
      o.alteradoPor = r.alteradoPor;
    } catch (x) {
      toast(x.message || String(x), 'erro');
      dosS.o = await mnGet('/api/dos/dossiers/' + o.id);
      render();
    }
  });
  if (estrutural) render();
  return dosS.fila;
}
dosC.id = t => {
  const k = t.dataset.k,
    obrig = k === 'num' || k === 'obra' || k === 'rev';
  if (obrig && !t.value.trim()) {
    toast('Este campo é obrigatório.', 'erro');
    t.value = dosS.o[k];
    return;
  }
  return dosMudar(o => (o[k] = t.type === 'checkbox' ? t.checked : t.value.trim()), k === 'estado');
};
function dosIdentHtml(o) {
  const ed = dosEd(),
    f = (rot, k, ob, extra) => mnF(rot, k, o[k], { ob, dis: !ed, ...(extra || {}) }).replace('data-f=', 'data-dosc="id" data-k="' + k + '" data-f=');
  return (
    f('Nº da obra · Job No. · Nº Ouvrage', 'num', 1) +
    f('Cliente · Client · Client', 'cli') +
    f('Designação · Designation · Désignation', 'obra', 1) +
    f('Localização · Location · Emplacement', 'loc') +
    mnSel('Classe de execução · Execution Class · Classe d’Exécution', 'exc', ['EXC1', 'EXC2', 'EXC3', 'EXC4'].map(v => [v, v]), o.exc, { dis: !ed }).replace('data-f=', 'data-dosc="id" data-k="exc" data-f=') +
    f('Data · Date · Date', 'data', 0, { type: 'date' }) +
    f('Revisão · Revision · Révision', 'rev', 1) +
    mnSel('Estado', 'estado', dosS.d.estados.map(v => [v, v]), o.estado, { dis: !ed }).replace('data-f=', 'data-dosc="id" data-k="estado" data-f=') +
    `<label class="ck"><input type="checkbox" data-dosc="id" data-k="vazios" data-f="vazios"${o.vazios ? ' checked' : ''}${ed ? '' : ' disabled'}> Incluir separadores de itens sem documentos</label>`
  );
}
function dosEditorV() {
  const o = dosS.o;
  const itens = o.estrutura.filter(c => c.on).flatMap(c => c.items.filter(i => i.on)),
    com = itens.filter(i => (o.ficheiros[i.id] || []).length).length,
    nf = Object.values(o.ficheiros).reduce((a, l) => a + l.length, 0);
  const kpis = mnK('', o.estrutura.filter(c => c.on).length, 'Capítulos', '', '') + mnK('', itens.length, 'Itens no índice', '', '') + mnK(com === itens.length && itens.length ? 'v' : 'a', `${com} / ${itens.length}`, 'Itens com documentos', '', '') + mnK('', nf, 'Ficheiros carregados', '', '');
  const botoes = `<button class="s" data-dos="voltar">← Dossiers</button>${dosExp() ? '<button class="p" data-dos="pdf">Gerar dossier completo (PDF)</button>' : ''}${dosCriar() ? '<button class="s" data-dos="revisao" data-id="' + o.id + '">Nova revisão</button>' : ''}${dosApagar() ? '<button class="s perigo" data-dos="apagar" data-id="' + o.id + '">Apagar</button>' : ''}${emfBt('dos', '#app', '', dosExp() ? [`/api/dos/dossiers/${o.id}/pdf`, `dossier-${o.num}-rev-${o.rev}.pdf`] : null)}`;
  return modelo('dossiers/editor', {
    cabecalho: mnCab(`Dossier · obra ${e(o.num)} · rev. ${e(o.rev)}`, `${e(o.cli)} — ${e(o.obra)}. ${o.geradoEm ? 'PDF gerado em ' + mnData(o.geradoEm.slice(0, 10)) + ' por ' + e(o.geradoPor) + '.' : 'Ainda sem PDF gerado.'} Cada alteração grava logo.`, botoes + '<span class="dos-msg" id="dos-msg"></span>'),
    kpis,
    ident: dosIdentHtml(o),
    indice: dosIndiceHtml('f')
  });
}
dosA.pdf = async () => {
  const o = dosS.o,
    m = $('#dos-msg');
  await dosS.fila;
  if (m) m.textContent = 'A gerar o PDF… (pode demorar com muitos documentos)';
  try {
    const r = await api(`/api/dos/dossiers/${o.id}/pdf`);
    const blob = await r.blob(),
      av = decodeURIComponent(r.headers.get('X-Dossier-Avisos') || ''),
      n = r.headers.get('X-Dossier-Paginas');
    const nome = (/filename\*=UTF-8''([^;]+)/.exec(r.headers.get('Content-Disposition') || '') || [])[1];
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = nome ? decodeURIComponent(nome) : 'Dossier.pdf';
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 20000);
    if (m) m.textContent = `Dossier gerado: ${n} páginas.${av ? ' Atenção, não foi possível juntar: ' + av : ''}`;
    if (av) toast('Alguns documentos não foram juntados: ' + av, 'erro');
    dosS.o = await mnGet('/api/dos/dossiers/' + o.id);
  } catch (x) {
    if (m) m.textContent = '';
    throw x;
  }
};

// ---------------------------------------------------------------- Administração (modelo de índice e Reciclagem)
function dosAdminV() {
  if (!podeVer('dosadm')) return dosPagina('Administração', '', '<div class="mn-vazio">Sem acesso à administração.</div>');
  const abas = [['modelo', 'Modelo de índice'], ['lixeira', 'Reciclagem']];
  const corpo = dosS.adSub === 'lixeira' ? vLix() : dosModeloV();
  return dosPagina('Administração', 'Modelo de índice dos dossiers novos e Reciclagem.', `<div class="mn-sub" role="tablist">${abas.map(([k, t]) => `<button role="tab" aria-selected="${dosS.adSub === k}" data-dos="adSub" data-k="${k}">${t}</button>`).join('')}</div>${corpo}`);
}
dosA.adSub = d => {
  dosS.adSub = d.k;
  dosS.modelo = null;
  LIX = null;
  render();
};
function dosModeloV() {
  if (!dosS.modelo) {
    mnGet('/api/dos/modelo').then(r => {
      dosS.modelo = r.estrutura;
      if (tab === 'dos_ad') render();
    });
    return '<div class="mn-vazio">A carregar…</div>';
  }
  return modelo('dossiers/indice', {
    titulo: 'Modelo de índice',
    nota: 'É o índice com que começa cada dossier novo (os dossiers já criados não mudam). Escreva os nomes em português, inglês e francês.',
    capitulos: dosCapitulosHtml('m'),
    topo: dosAdEd() ? `<button class="p" data-dos="modeloOk">Guardar o modelo</button><button class="s" data-dos="capNovo" data-ctx="m">+ Capítulo</button><button class="s perigo" data-dos="modeloRepor">Repor o índice original</button>` : '',
    rodape: ''
  });
}
dosA.modeloOk = async () => {
  const r = await mnEnviar('PUT', '/api/dos/modelo', { estrutura: dosS.modelo });
  dosS.modelo = r.estrutura;
  toast('Modelo guardado.');
  render();
};
dosA.modeloRepor = async () => {
  if (!(await confirmar('Repor o índice original (Materiais, Fabrico, Soldadura, Tratamento de Superfície, Declaração de Desempenho)? Perde as alterações ao modelo.', { perigo: true, ok: 'Repor' }))) return;
  const r = await mnEnviar('POST', '/api/dos/modelo/repor', {});
  dosS.modelo = r.estrutura;
  toast('Modelo reposto.');
  render();
};
