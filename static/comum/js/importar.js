/* build:10 */
/* Importação a partir de Excel: escolher o ficheiro → associar as colunas → rever e resolver valores novos → importar.
   Serve para Tarefas, Documentos, Pessoas e Setores (o servidor define os campos de cada uma). */
const IMP_NOMES = { tarefas: 'tarefas', documentos: 'documentos', pessoas: 'pessoas', areas: 'setores', materiais: 'materiais' };
const IMP_GRUPOS = {
  tipos: 'Tipos que não existem na lista',
  estados: 'Estados que não existem na lista',
  periodos: 'Periodicidades não reconhecidas',
  areas: 'Setores que não existem',
  responsaveis: 'Responsáveis que não estão em Pessoas',
  docs: 'Documentos que não foram encontrados'
};
let IMP = null;

function importarPode(ent) {
  return ent === 'tarefas' ? podeEditar('plan') : ent === 'documentos' ? podeEditar('docs') : ent === 'materiais' ? podeEq('mat') : podeEditarCfg('pessoas');
}
/** Botão «Importar Excel» para as barras dos ecrãs (só aparece a quem pode editar). */
const botaoImportar = ent => (importarPode(ent) ? `<button class="s" data-imp="${ent}" title="Criar ${IMP_NOMES[ent]} a partir de uma folha de Excel">Importar Excel</button>` : '');

document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-imp]');
  if (b) importarAbrir(b.dataset.imp);
});

function importarAbrir(ent) {
  IMP = { ent, passo: 1, ficheiro: '', folhas: [], folha: 0, cab: 0, mapa: {}, campos: [], opc: { duplicadas: 'ignorar', extrasNoComentario: true }, res: {}, aceites: [], val: null, filtro: '' };
  const dlg = $('#dlg');
  dlg.classList.add('imp');
  dlg.onclose = () => {
    dlg.classList.remove('imp');
    IMP = null;
  };
  dlg.innerHTML = '';
  abrirDialogo();
  importarDesenhar();
}

function importarDesenhar() {
  const dlg = $('#dlg');
  dlg.querySelector('.dlg-close')?.remove();
  const passos = ['Ficheiro', 'Colunas', 'Rever e importar'];
  const cab = `<h2>Importar ${e(IMP_NOMES[IMP.ent])} do Excel</h2><div class="imp-passos">${passos.map((p, i) => `<span class="${i + 1 === IMP.passo ? 'on' : i + 1 < IMP.passo ? 'feito' : ''}">${i + 1}. ${p}</span>`).join('')}</div>`;
  dlg.innerHTML = cab + `<div id="imp-corpo">${[, importarP1, importarP2, importarP3, importarP4][IMP.passo]()}</div>`;
  dlg.insertAdjacentHTML('afterbegin', '<button type="button" class="dlg-close" aria-label="Fechar" title="Fechar">×</button>');
  dlg.querySelector('.dlg-close').onclick = () => dlg.close();
  [, importarL1, importarL2, importarL3, importarL4][IMP.passo]();
}

// ------------------------------------------------------------------ passo 1: ficheiro
function importarP1() {
  return modelo('comum/importar-p1', { entidade: e(IMP_NOMES[IMP.ent]), chaveEntidade: IMP.ent });
}
/** Pede confirmação e desfaz uma importação (apaga os registos que ela criou). */
async function impDesfazer(id, botao, msg) {
  if (!(await confirmar('Desfazer esta importação? Os registos criados por ela serão apagados.', { ok: 'Desfazer' }))) return;
  botao.disabled = true;
  try {
    const r = await jpost('/api/importar/desfazer', 'POST', { entidade: IMP.ent, id });
    msg.textContent = `Importação desfeita: ${r.apagados} registo(s) apagado(s).`;
    botao.hidden = true;
    toast('Importação desfeita.', 'ok');
    await load();
    if (IMP.ent === 'materiais' && typeof eqAtualizar === 'function') await eqAtualizar();
    render();
  } catch (x) {
    botao.disabled = false;
    msg.textContent = x.message;
    toast(x.message, 'erro');
  }
}
/** No passo 1: mostra a última importação deste tipo, se ainda puder ser desfeita. */
async function impMostrarUltima() {
  const z = $('#imp-ult');
  if (!z) return;
  try {
    const r = (await jpost('/api/importar/ultima', 'POST', { entidade: IMP.ent })).ultima;
    if (!r) return;
    z.innerHTML = modelo('comum/importar-ultima', { quando: e(r.quando), quem: e(r.utilizador), ficheiro: e(r.ficheiro || 'Excel'), n: r.n });
    $('#imp-ult-btn').onclick = async ev => {
      await impDesfazer(r.id, ev.target, $('#imp-ult-m'));
      if (!$('#imp-ult-btn').disabled) return;
      z.innerHTML = '';
    };
  } catch (_) {
    /* sem a informação, o ecrã funciona na mesma */
  }
}

function importarL1() {
  impMostrarUltima();
  $('#imp-f').onchange = async ev => {
    const f = ev.target.files[0];
    if (!f) return;
    const msg = $('#imp-msg');
    msg.textContent = 'A ler o ficheiro…';
    try {
      const r = await (await api('/api/importar/ler?entidade=' + IMP.ent, { method: 'POST', body: await f.arrayBuffer() })).json();
      Object.assign(IMP, { ficheiro: f.name, folhas: r.folhas, folha: r.folha, campos: r.campos, passo: 2 });
      importarFolha(r.folha);
      importarDesenhar();
    } catch (x) {
      msg.textContent = x.message;
      msg.style.color = 'var(--bad, #b00020)';
    }
  };
}

// ------------------------------------------------------------------ passo 2: colunas
function importarFolha(i) {
  IMP.folha = i;
  const f = IMP.folhas[i];
  IMP.cab = f.cabecalho;
  IMP.mapa = Object.assign({}, f.sugestao);
}
const impCab = () => IMP.folhas[IMP.folha].linhas[IMP.cab] || [];
const impDados = () => IMP.folhas[IMP.folha].linhas.slice(IMP.cab + 1);

function importarP2() {
  const f = IMP.folhas[IMP.folha];
  const cab = impCab();
  const dados = impDados().filter(l => l.some(x => x));
  const campos = IMP.campos;
  const opts = i => `<option value="">— ignorar esta coluna —</option>${campos.map(c => `<option value="${c.k}"${IMP.mapa[i] === c.k ? ' selected' : ''}>${e(c.rot)}${c.obrig ? ' *' : ''}${c.multi ? ' (texto livre)' : ''}</option>`).join('')}`;
  const linhas = cab
    .map((h, i) => (h || dados.some(l => l[i]) ? i : -1))
    .filter(i => i >= 0)
    .map(i => {
      const ex = dados.slice(0, 3).map(l => l[i]).filter(Boolean).map(x => e(String(x).slice(0, 40))).join(' · ');
      return `<tr><td><b>${e(cab[i] || '(sem título)')}</b></td><td class="note">${ex || '—'}</td><td><select data-col="${i}">${opts(i)}</select></td></tr>`;
    })
    .join('');
  return modelo('comum/importar-p2', { ficheiro: e(IMP.ficheiro), nLinhas: dados.length, folhas: IMP.folhas.length > 1 ? `<label>Folha <select id="imp-folha">${IMP.folhas.map((x, i) => `<option value="${i}"${i === IMP.folha ? ' selected' : ''}>${e(x.nome)}</option>`).join('')}</select></label>` : '', min: Math.min(f.linhas.length, 30), cab: IMP.cab + 1, linhas });
}
function importarL2() {
  const estado = () => {
    const usados = Object.values(IMP.mapa);
    const faltam = IMP.campos.filter(c => c.obrig && !usados.includes(c.k));
    const rep = usados.filter((k, i) => usados.indexOf(k) !== i && !IMP.campos.find(c => c.k === k)?.multi);
    const el = $('#imp-estado');
    let h = '';
    if (faltam.length) h += `<p class="imp-erro">Falta associar uma coluna a: <b>${faltam.map(c => e(c.rot) + ' *').join(', ')}</b>.</p>`;
    if (rep.length) h += `<p class="imp-erro">O campo «${e(IMP.campos.find(c => c.k === rep[0]).rot)}» está associado a mais do que uma coluna.</p>`;
    if (!h) h = '<p class="imp-ok">Campos obrigatórios associados.</p>';
    el.innerHTML = h;
    $('#imp-seg').disabled = !!(faltam.length || rep.length);
  };
  estado();
  document.querySelectorAll('select[data-col]').forEach(s => (s.onchange = () => {
    if (s.value) IMP.mapa[s.dataset.col] = s.value;
    else delete IMP.mapa[s.dataset.col];
    estado();
  }));
  const fo = $('#imp-folha');
  if (fo) fo.onchange = () => {
    importarFolha(+fo.value);
    importarDesenhar();
  };
  $('#imp-cab').onchange = ev => {
    IMP.cab = Math.max(0, (+ev.target.value || 1) - 1);
    const f = IMP.folhas[IMP.folha];
    IMP.mapa = {};
    // volta a sugerir pelo nome das colunas: pedido ao servidor não é preciso, o nome igual ao do modelo é reconhecido ao reler
    const norm = s => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '');
    for (const [i, h] of impCab().entries()) {
      const c = IMP.campos.find(c => norm(c.rot) === norm(h) && !Object.values(IMP.mapa).includes(c.k));
      if (c) IMP.mapa[i] = c.k;
    }
    importarDesenhar();
  };
  $('#imp-volta').onclick = () => {
    IMP.passo = 1;
    importarDesenhar();
  };
  $('#imp-seg').onclick = async () => {
    IMP.res = {};
    IMP.aceites = [];
    IMP.passo = 3;
    IMP.val = null;
    importarDesenhar();
    await importarValidar();
  };
}

// ------------------------------------------------------------------ passo 3: rever
const impPedido = () => ({
  entidade: IMP.ent,
  cabecalho: impCab(),
  linhas: impDados(),
  mapa: IMP.mapa,
  opcoes: IMP.opc,
  resolucoes: IMP.res,
  aceites: IMP.aceites,
  ficheiro: IMP.ficheiro
});

async function importarValidar() {
  const zona = $('#imp-rev');
  if (zona) zona.classList.add('imp-ocupado');
  try {
    IMP.val = await jpost('/api/importar/validar', 'POST', impPedido());
    importarRever();
  } catch (x) {
    if (zona) zona.innerHTML = `<p class="imp-erro">${e(x.message)}</p><div class="bar"><button class="s" id="imp-volta2">← Voltar às colunas</button></div>`;
    $('#imp-volta2').onclick = () => {
      IMP.passo = 2;
      importarDesenhar();
    };
  }
}

function importarP3() {
  return `<div id="imp-rev"><p class="note">A analisar o ficheiro…</p></div>`;
}
function importarL3() {}

function impOpcoesGrupo(g, v) {
  const L = IMP.val.opcoesLista,
    pode = IMP.val.pode;
  const sel = (IMP.res[g] || {})[v.valor] || v.sugestao;
  const atual = sel.acao === 'mapear' ? 'm:' + sel.para : sel.acao;
  const o = [];
  const add = (val, txt) => o.push(`<option value="${e(val)}"${val === atual ? ' selected' : ''}>${e(txt)}</option>`);
  if (g === 'tipos' || g === 'estados') {
    if (pode.listas) add('criar', 'Criar este valor na lista');
    L[g].forEach(x => add('m:' + x, 'Usar «' + x + '»'));
    add('vazio', 'Usar o valor por omissão');
  } else if (g === 'areas') {
    if (pode.areas) add('criar', 'Criar este setor');
    L.areas.forEach(x => add('m:' + x, 'Usar «' + x + '»'));
    add('vazio', 'Deixar sem setor');
  } else if (g === 'responsaveis') {
    add('texto', 'Manter como texto (sem ligar a uma pessoa)');
    if (pode.pessoas) add('criar', 'Criar esta pessoa em Configurações › Pessoas');
    L.pessoas.forEach(x => add('m:' + x.id, 'Ligar a «' + x.nome + '»'));
    add('vazio', 'Deixar sem responsável');
  } else if (g === 'periodos') {
    add('m:', 'Sem repetição');
    ['mensal', 'trimestral', 'semestral', 'anual'].forEach(x => add('m:' + x, x[0].toUpperCase() + x.slice(1)));
  } else if (g === 'docs') {
    add('ignorar', 'Ignorar (não ligar nenhum documento)');
    L.docs.forEach(x => add('m:' + x.cod, 'Ligar a «' + x.cod + '»'));
  }
  return o.join('');
}

function importarRever() {
  const v = IMP.val;
  const zona = $('#imp-rev');
  if (!zona) return;
  zona.classList.remove('imp-ocupado');
  const novos = Object.entries(v.novos || {}).map(([k, a]) => `${{ tiposTarefa: 'tipos de tarefa', estadosTarefa: 'estados de tarefa', tiposDoc: 'tipos de documento', estadosDoc: 'estados de documento', areas: 'setores', pessoas: 'pessoas' }[k]}: ${a.length}`).join(' · ');
  const pend = Object.entries(v.pendencias || {})
    .map(([g, itens]) => `<details class="imp-pend"${itens.length <= 6 ? ' open' : ''}><summary><b>${IMP_GRUPOS[g]}</b> (${itens.length})</summary><table><tbody>${itens
      .map((it, i) => `<tr><td>${e(it.valor || '(vazio)')} <span class="note">×${it.n}</span></td><td><select data-g="${g}" data-i="${i}">${impOpcoesGrupo(g, it)}</select></td></tr>`)
      .join('')}</tbody></table></details>`)
    .join('');
  const f = IMP.filtro;
  const linhas = v.linhas.filter(l => !f || l.e === f);
  const rot = { ok: 'OK', aviso: 'Aviso', erro: 'Erro', dup: 'Já existe' };
  const cols = Object.keys(v.linhas.find(l => l.d && Object.keys(l.d).length > 1)?.d || { titulo: 1 });
  const nomeCol = { titulo: 'Registo', tipo: 'Tipo', area: 'Setor', resp: 'Responsável', prazo: 'Prazo', per: 'Repete', estado: 'Estado', setor: 'Setor', cargo: 'Cargo', cor: 'Cor', revisao: 'Revisão', grupo: 'Grupo', familia: 'Família', un: 'Unid.', qtd: 'Stock', custo: 'Custo' };
  const aImportar = v.ok + v.aviso + (IMP.opc.duplicadas === 'criar' ? v.dup : 0);
  zona.innerHTML = modelo('comum/importar-rever', { selTodas: f === '' ? ' on' : '', total: v.total, selOk: f === 'ok' ? ' on' : '', nOk: v.ok, selAviso: f === 'aviso' ? ' on' : '', aviso: v.aviso, selDup: f === 'dup' ? ' on' : '', dup: v.dup, selErro: f === 'erro' ? ' on' : '', erro: v.erro, botaoRejeitados: v.erro + v.dup ? '<button class="s" id="imp-rej" title="Descarrega um Excel só com as linhas com erro (e as que já existem), com o motivo, para corrigir e importar de novo">⬇ Baixar linhas rejeitadas</button>' : '', botaoValidarAvisos: v.aviso ? '<button class="p" id="imp-valav" title="Confirma as decisões tomadas nos valores novos: as linhas que ficarem conformes passam a OK; as outras continuam com aviso">✔ Validar avisos</button>' : '', pend: pend ? `<h3>Valores novos: decida o que fazer</h3><p class="note" style="margin:0 0 4px">Só se criam valores novos nas listas, setores ou pessoas se escolher «Criar» (e tiver permissão).</p>${pend}` : '', opcaoExistentes: v.dup ? `<label>Linhas que já existem: <select id="imp-dup"><option value="ignorar"${IMP.opc.duplicadas === 'ignorar' ? ' selected' : ''}>ignorar</option><option value="criar"${IMP.opc.duplicadas === 'criar' ? ' selected' : ''}>criar mesmo assim</option></select></label>` : '', opcaoComentario: IMP.ent === 'tarefas' ? `<label title="Datas inválidas e documentos não encontrados ficam registados num comentário da tarefa"><input type="checkbox" id="imp-ext"${IMP.opc.extrasNoComentario ? ' checked' : ''}> Guardar nos comentários o que não for aplicado</label>` : '', opcaoAvisar: IMP.ent === 'tarefas' ? `<label><input type="checkbox" id="imp-avisar"${IMP.opc.avisar ? ' checked' : ''}> Notificar os responsáveis das tarefas novas</label>` : '', cabecalhos: cols.map(c => `<th>${nomeCol[c] || c}</th>`).join(''), linhas: linhas
    .slice(0, 400)
    .map(l => `<tr class="imp-${l.e}"><td>${l.n}</td><td><span class="imp-est ${l.e}">${rot[l.e]}</span></td>${cols.map(c => `<td>${e((l.d || {})[c] || '')}</td>`).join('')}<td class="note">${e(l.m.join('; '))}</td></tr>`)
    .join(''), notaLimite: linhas.length > 400 ? `<p class="note">A mostrar as primeiras 400 de ${linhas.length} linhas (o filtro acima aplica-se à lista).</p>` : '', novos: novos ? `<span class="note">Serão criados: ${e(novos)}.</span>` : '', aImportar, importarOff: aImportar ? '' : ' disabled' });
  zona.querySelectorAll('.imp-chip').forEach(b => (b.onclick = () => {
    IMP.filtro = b.dataset.f;
    importarRever();
  }));
  zona.querySelectorAll('select[data-g]').forEach(s => (s.onchange = () => {
    const g = s.dataset.g,
      it = v.pendencias[g][+s.dataset.i];
    const val = s.value;
    const r = val.startsWith('m:') ? { acao: 'mapear', para: g === 'responsaveis' ? +val.slice(2) : val.slice(2) } : { acao: val };
    (IMP.res[g] = IMP.res[g] || {})[it.valor] = r;
    it.sugestao = r;
    IMP.aceites = IMP.aceites.filter(a => !(a[0] === g && a[1] === it.valor)); // mudou a decisão: tem de voltar a validar
    importarValidar();
  }));
  const va = $('#imp-valav');
  if (va) va.onclick = async () => {
    const antes = v.aviso;
    IMP.aceites = Object.entries(v.pendencias || {}).flatMap(([g, itens]) => itens.map(it => [g, it.valor]));
    va.disabled = true;
    await importarValidar();
    const dep = IMP.val ? IMP.val.aviso : antes;
    toast(`${antes - dep} linha(s) passaram a OK; ${dep} continuam com aviso.`, dep ? 'info' : 'ok');
  };
  const rej = $('#imp-rej');
  if (rej) rej.onclick = () => importarBaixarRejeitadas();
  const dup = $('#imp-dup');
  if (dup) dup.onchange = () => {
    IMP.opc.duplicadas = dup.value;
    importarValidar();
  };
  const ext = $('#imp-ext');
  if (ext) ext.onchange = () => {
    IMP.opc.extrasNoComentario = ext.checked;
    importarValidar();
  };
  const av = $('#imp-avisar');
  if (av) av.onchange = () => (IMP.opc.avisar = av.checked);
  $('#imp-volta').onclick = () => {
    IMP.passo = 2;
    importarDesenhar();
  };
  $('#imp-go').onclick = async () => {
    $('#imp-go').disabled = true;
    $('#imp-go').textContent = 'A importar…';
    try {
      IMP.fim = await jpost('/api/importar/executar', 'POST', impPedido());
      IMP.passo = 4;
      importarDesenhar();
      await load();
      if (IMP.ent === 'materiais' && typeof eqAtualizar === 'function') await eqAtualizar();
      render();
    } catch (x) {
      toast(x.message, 'erro');
      $('#imp-go').disabled = false;
      $('#imp-go').textContent = 'Importar';
    }
  };
}

// ------------------------------------------------------------------ passo 4: resultado
function importarP4() {
  const r = IMP.fim;
  const novos = Object.entries(r.novos || {}).map(([k, a]) => `<li>${{ tiposTarefa: 'Tipos de tarefa', estadosTarefa: 'Estados de tarefa', tiposDoc: 'Tipos de documento', estadosDoc: 'Estados de documento', areas: 'Áreas', pessoas: 'Pessoas' }[k]} criados: ${a.map(e).join(', ')}</li>`).join('');
  return modelo('comum/importar-p4', { criados: r.criados, ignorados: r.ignorados, erros: r.erros, avisos: r.avisos, novos });
}
/** Excel só com as linhas rejeitadas: as colunas originais do ficheiro + «Estado» e «Motivo» (a linha 1 é o cabeçalho, para voltar a importar). */
function importarBaixarRejeitadas() {
  const v = IMP.val,
    dados = impDados(),
    cab = impCab();
  const rej = v.linhas.filter(l => l.e === 'erro' || (l.e === 'dup' && IMP.opc.duplicadas !== 'criar'));
  if (!rej.length) return toast('Não há linhas rejeitadas.', 'info');
  const rot = { erro: 'Erro', dup: 'Já existe' };
  baixarXlsx(`Rejeitadas_${IMP_NOMES[IMP.ent]}_${hojeNome()}.xlsx`, [
    {
      nome: 'Rejeitadas',
      larguras: [...cab.map(() => 18), 12, 50],
      linhas: [
        [...cab, 'Estado', 'Motivo'],
        ...rej.map(l => {
          const orig = dados[l.n - 1] || [];
          return [...cab.map((_, i) => (orig[i] === undefined || orig[i] === null ? '' : orig[i])), rot[l.e], l.m.join('; ')];
        })
      ]
    }
  ]);
  toast(rej.length + ' linha(s) rejeitada(s) descarregada(s). Corrija-as, apague as colunas «Estado» e «Motivo» (ou deixe-as por associar) e importe de novo.', 'ok', 9000);
}

function importarL4() {
  $('#imp-fim').onclick = () => $('#dlg').close();
  const bd = $('#imp-desfaz');
  if (!IMP.fim.importacaoId) bd.hidden = true;
  bd.onclick = () => impDesfazer(IMP.fim.importacaoId, bd, $('#imp-desfaz-m'));
}
