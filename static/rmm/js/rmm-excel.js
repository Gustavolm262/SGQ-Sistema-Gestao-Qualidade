/* build:6 */
/* =====================================================================
   RMM › IMPORTAR DE EXCEL (equipamentos, verificações, critérios e tipos)
   Em cada aba: «Modelo Excel» (descarrega a planilha para preencher) e «Importar Excel» (escolhe o ficheiro, o programa
   mostra o que vai acontecer linha a linha, e só grava depois de confirmar; linhas com erro ficam de fora).
   ===================================================================== */

const rmXl = { ent: '', ficheiro: null, res: null, existentes: 'atualizar', so: false, ocupado: false, folhas: null, folha: 0, cab: 0, mapa: {}, campos: [], ocultas: new Set() };
const rmXlNomes = { rm_equip: 'RMMs', rm_cal: 'verificações', rm_crit: 'critérios', rm_tipos: 'tipos de RMM' };
const rmXlEst = { novo: ['ok', 'Nova'], atualizado: ['ok', 'Atualizada'], existe: ['mut', 'Já existe'], erro: ['bad', 'Erro'] };

/** Os dois botões de uma aba; só aparecem a quem pode editar essa tabela. */
function rmXlBotoes(ent) {
  if (!(ent === 'rm_crit' || ent === 'rm_tipos' ? rmEdCr() : rmEd())) return '';
  return `<a href="/api/rmm/excel/modelo?entidade=${ent}" download><button class="s" title="Descarrega a planilha modelo, com instruções e listas">Modelo Excel</button></a><button class="s" data-rm="xlAbrir" data-e="${ent}">Importar Excel</button>`;
}

function rmXlPasso1(msg) {
  const ent = rmXl.ent,
    ex = ent === 'rm_equip' || ent === 'rm_tipos';
  return modelo('rmm/importar-passo1', { entidade: rmXlNomes[ent], ent, opcaoExistentes: ex ? `<label class="rm-opc">Se o registo já existir <select data-rmc="xlExistentes">${rmOpts([['atualizar', 'Atualizar com o que estiver preenchido'], ['ignorar', 'Ignorar (não mexer)']], rmXl.existentes)}</select></label>` : '', aviso: msg ? `<div class="rm-aviso bad">${e(msg)}</div>` : '', entrada: rmXl.ocupado ? '<div class="rm-info">A ler o ficheiro…</div>' : '<input type="file" accept=".xlsx" data-rmc="xlFicheiro">' });
}

const rmXlPassos = n => `<div class="imp-passos">${['Ficheiro', 'Colunas', 'Conferir e importar'].map((p, i) => `<span class="${i + 1 === n ? 'on' : ''}">${i + 1}. ${p}</span>`).join('')}</div>`;
const rmXlFolhaAtual = () => rmXl.folhas[rmXl.folha];
function rmXlPassoColunas() {
  const f = rmXlFolhaAtual(),
    cab = f.linhas[rmXl.cab] || [],
    dados = f.linhas.slice(rmXl.cab + 1).filter(l => l.some(x => x)),
    opts = i => `<option value="">— ignorar esta coluna —</option>${rmXl.campos.map(c => `<option value="${c.k}"${rmXl.mapa[i] === c.k ? ' selected' : ''}>${e(c.rot)}${c.obrig ? ' *' : ''}</option>`).join('')}`,
    todas = cab.map((h, i) => (h || dados.some(l => l[i]) ? i : -1)).filter(i => i >= 0),
    linhas = todas
      .filter(i => !rmXl.ocultas.has(i))
      .map(i => `<tr><td><b>${e(cab[i] || '(sem título)')}</b></td><td class="note">${dados.slice(0, 3).map(l => l[i]).filter(Boolean).map(x => e(String(x).slice(0, 40))).join(' · ') || '—'}</td><td><select data-rmc="xlCol" data-col="${i}">${opts(i)}</select></td><td><button class="s" data-rm="xlTirar" data-col="${i}" title="Tirar esta coluna da importação">✕</button></td></tr>`)
      .join(''),
    tiradas = todas.filter(i => rmXl.ocultas.has(i));
  return modelo('rmm/importar-passo2', { entidade: rmXlNomes[rmXl.ent], passos: rmXlPassos(2), ficheiro: e(rmXl.ficheiro.name), nLinhasDados: Math.max(0, f.total - rmXl.cab - 1), filtroFolha: rmXl.folhas.length > 1 ? `<label>Folha <select data-rmc="xlFolha">${rmXl.folhas.map((x, i) => `<option value="${i}"${i === rmXl.folha ? ' selected' : ''}>${e(x.nome)}</option>`).join('')}</select></label>` : '', nAmostra: Math.min(f.linhas.length, 30), linhaCab: rmXl.cab + 1, linhas, maisColunas: tiradas.length ? `<div class="bar"><label>＋ Adicionar coluna <select data-rmc="xlMais"><option value="">— escolha uma coluna do ficheiro —</option>${tiradas.map(i => `<option value="${i}">${e(cab[i] || '(sem título)')}</option>`).join('')}</select></label></div>` : '', estadoCols: rmXlEstadoCols(), botaoOff: rmXlFaltam().length || rmXlRep() ? 'disabled' : '' });
}
const rmXlFaltam = () => rmXl.campos.filter(c => c.obrig && !Object.values(rmXl.mapa).includes(c.k));
const rmXlRep = () => {
  const u = Object.values(rmXl.mapa);
  return u.find((k, i) => u.indexOf(k) !== i);
};
function rmXlEstadoCols() {
  const fa = rmXlFaltam(),
    rep = rmXlRep();
  let h = '';
  if (fa.length) h += `<p class="imp-erro">Falta associar uma coluna a: <b>${fa.map(c => e(c.rot) + ' *').join(', ')}</b>.</p>`;
  if (rep) h += `<p class="imp-erro">O campo «${e(rmXl.campos.find(c => c.k === rep).rot)}» está associado a mais do que uma coluna.</p>`;
  return h || '<p class="imp-ok">Campos obrigatórios associados.</p>';
}

function rmXlPasso2() {
  const r = rmXl.res,
    s = r.resumo,
    n = (s.novo || 0) + (s.atualizado || 0),
    avisos = r.linhas.filter(l => l.estado !== 'erro' && l.msgs.length).length,
    lista = r.linhas.filter(l => !rmXl.so || l.estado === 'erro' || l.msgs.length),
    chip = (t, v, c) => (v ? `<span class="rm-b rm-b-${c}">${v} ${t}</span>` : '');
  return modelo('rmm/importar-passo3', { ficheiro: e(rmXl.ficheiro.name), passos: rmXlPassos(3), folha: e(r.folha), nLinhas: r.linhas.length, chipNovas: chip(s.novo === 1 ? 'nova' : 'novas', s.novo, 'ok'), chipAtualizadas: chip(s.atualizado === 1 ? 'atualizada' : 'atualizadas', s.atualizado, 'ok'), chipExistiam: chip('já existiam', s.existe, 'mut'), chipAvisos: chip(avisos === 1 ? 'com aviso' : 'com avisos', avisos, 'warn'), chipErros: chip(s.erro === 1 ? 'com erro (fica de fora)' : 'com erro (ficam de fora)', s.erro, 'bad'), soNovos: rmXl.so ? 'checked' : '', linhas: lista.length ? lista.map(l => `<tr><td>${l.linha}</td><td><b>${e(l.ref)}</b></td><td><span class="rm-b rm-b-${rmXlEst[l.estado][0]}">${rmXlEst[l.estado][1]}</span></td><td class="${l.estado === 'erro' ? 'bad' : ''}">${l.msgs.map(e).join('<br>')}</td></tr>`).join('') : '<tr><td colspan="4" class="note">Sem avisos nem erros.</td></tr>', botaoOff: n && !rmXl.ocupado ? '' : 'disabled', botaoRotulo: n ? 'Importar ' + n + (n === 1 ? ' linha' : ' linhas') : 'Nada para importar' });
}

const rmXlDesenhar = msg => rmDlg(rmXl.res ? rmXlPasso2() : rmXl.folhas ? rmXlPassoColunas() : rmXlPasso1(msg), true);

rmA.xlAbrir = d => {
  Object.assign(rmXl, { ent: d.e, ficheiro: null, res: null, so: false, ocupado: false, folhas: null, mapa: {} });
  rmXlDesenhar();
};
rmA.xlOutro = () => {
  // do passo «Conferir» volta às colunas; das colunas volta à escolha do ficheiro
  if (rmXl.res) rmXl.res = null;
  else Object.assign(rmXl, { ficheiro: null, folhas: null });
  rmXlDesenhar();
};
rmC.xlExistentes = t => (rmXl.existentes = t.value);
rmC.xlSo = t => {
  rmXl.so = t.checked;
  rmXlDesenhar();
};
const rmXlPedido = gravar => api(`/api/rmm/excel?entidade=${rmXl.ent}&existentes=${rmXl.existentes}&folha=${rmXl.folha}&cab=${rmXl.cab}&mapa=${encodeURIComponent(JSON.stringify(rmXl.mapa))}${gravar ? '&gravar=1' : ''}`, { method: 'POST', body: rmXl.ficheiro }).then(x => x.json());
const rmXlFolha = i => {
  rmXl.folha = i;
  rmXl.cab = rmXlFolhaAtual().cabecalho;
  rmXl.mapa = Object.assign({}, rmXlFolhaAtual().sugestao);
  rmXl.ocultas = new Set();
};
rmC.xlFicheiro = async t => {
  const f = t.files[0];
  if (!f) return;
  rmXl.ficheiro = f;
  rmXl.ocupado = true;
  rmXlDesenhar();
  try {
    const r = await (await api(`/api/rmm/excel/ler?entidade=${rmXl.ent}`, { method: 'POST', body: f })).json();
    Object.assign(rmXl, { folhas: r.folhas, campos: r.campos });
    rmXlFolha(r.folha);
    rmXl.ocupado = false;
    rmXlDesenhar();
  } catch (x) {
    rmXl.ocupado = false;
    rmXl.ficheiro = null;
    rmXl.folhas = null;
    rmXlDesenhar(x.message);
  }
};
rmC.xlFolha = t => {
  rmXlFolha(+t.value);
  rmXlDesenhar();
};
rmC.xlCab = t => {
  rmXl.cab = Math.max(0, Math.min((+t.value || 1) - 1, rmXlFolhaAtual().linhas.length - 1));
  rmXl.mapa = {};
  rmXl.ocultas = new Set();
  const norm = x => String(x || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '');
  (rmXlFolhaAtual().linhas[rmXl.cab] || []).forEach((h, i) => {
    const c = rmXl.campos.find(c => norm(c.rot.replace(/\*/g, '')) === norm(h) && !Object.values(rmXl.mapa).includes(c.k));
    if (c) rmXl.mapa[i] = c.k;
  });
  rmXlDesenhar();
};
rmA.xlTirar = d => {
  rmXl.ocultas.add(+d.col);
  delete rmXl.mapa[d.col];
  rmXlDesenhar();
};
rmC.xlMais = t => {
  if (t.value === '') return;
  rmXl.ocultas.delete(+t.value);
  rmXlDesenhar();
};
rmC.xlCol = t => {
  if (t.value) rmXl.mapa[t.dataset.col] = t.value;
  else delete rmXl.mapa[t.dataset.col];
  $('#rm-xl-estado').innerHTML = rmXlEstadoCols();
  const b = document.querySelector('[data-rm=xlSeguir]');
  if (b) b.disabled = !!(rmXlFaltam().length || rmXlRep());
};
rmA.xlSeguir = async () => {
  rmXl.ocupado = true;
  try {
    rmXl.res = await rmXlPedido(false);
    rmXl.so = rmXl.res.linhas.length > 25;
  } catch (x) {
    toast(x.message, 'erro');
  }
  rmXl.ocupado = false;
  rmXlDesenhar();
};
rmA.xlGravar = async () => {
  const s = rmXl.res.resumo,
    n = (s.novo || 0) + (s.atualizado || 0);
  if (!n || rmXl.ocupado) return;
  rmXl.ocupado = true;
  rmXlDesenhar();
  try {
    const r = await rmXlPedido(true);
    rmXl.ocupado = false;
    rmFechar();
    toast(`Importação concluída: ${(r.resumo.novo || 0) + (r.resumo.atualizado || 0)} registos gravados${r.resumo.erro ? ', ' + r.resumo.erro + ' com erro ficaram de fora' : ''}.`, r.resumo.erro ? 'info' : 'ok', 6000);
    rmS.cal = null;
    await rmRecarregar();
  } catch (x) {
    rmXl.ocupado = false;
    rmXlDesenhar();
    toast(x.message, 'erro');
  }
};
