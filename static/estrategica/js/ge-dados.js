/* build:5 */
/* =====================================================================
   GESTÃO ESTRATÉGICA › Dados de base — os números mensais de que dependem os indicadores calculados.
   Cada responsável preenche os seus (a ligação é à Pessoa do cadastro); quem tem «preencher os dados de qualquer responsável» ou administra, preenche todos.
   Janelas: «ficha» de um dado (12 meses) e «Preencher um mês» (um mês, todos os dados de uma vez). Também a referência do volume de negócios do ano anterior.
   ===================================================================== */

const geMeus = x => x.editavel;
/** Meses que já deviam ter valor e ainda não têm: do ano já passado, todos os esperados; do ano em curso, os dos meses anteriores ao atual; de anos futuros, nenhum. */
const geEmFalta = x => {
  const h = new Date(),
    lim = geS.ano < h.getFullYear() ? 12 : geS.ano > h.getFullYear() ? 0 : h.getMonth();
  return x.esperados.filter(k => k < lim && x.v[k] == null);
};
const geFaltam = x => x.ativo && geEmFalta(x).length > 0;

LP.criar({
  id: 'ge_da', pg: 'geda', nome: 'Gestao_Estrategica_dados_de_base', un: 'dados de base', un1: 'dado de base', fixa: 'desc', busca: 'Pesquisar (dado ou responsável…)',
  chave: x => x.chave,
  base: () => (geS.d ? geS.d.dados.filter(x => x.ativo) : []),
  pesq: x => [x.descricao, x.resp, x.unidade].join(' '),
  linha: x => `data-ge="daAbrir" data-id="${e(x.chave)}"`,
  ordem: L => L.sort((a, b) => a.ordem - b.ordem),
  pilulas: [
    ['t', 'Todos', () => true],
    ['f', 'Por preencher', x => geFaltam(x)],
    ['c', 'Completos', x => !geFaltam(x)],
    ['m', 'Os meus', x => x.meu]
  ],
  filtros: [{ k: 'rp', todos: 'Todos os responsáveis', opcoes: b => [...new Set(b.map(x => x.resp).filter(Boolean))].sort().map(r => [r, r]), teste: (x, v) => x.resp === v }],
  colunas: (() => {
    const c = {
      desc: { rot: 'Dado de base', v: x => x.descricao, cel: x => `<b>${e(x.descricao)}</b><small>${e(x.unidade || '')} · ${e(GE_FREQ[x.freq] || '')}</small>` },
      resp: { rot: 'Responsável', v: x => x.resp, cel: x => (x.pessoaId ? e(x.resp) : x.resp ? `${e(x.resp)} <small>sem pessoa ligada</small>` : '<span class="note">sem responsável</span>') },
      n: { rot: 'Preenchidos', v: x => x.n, cel: x => `<span class="${geFaltam(x) ? 'ge-wa' : 'ge-ok'}">${x.esperados.filter(k => x.v[k] != null).length} de ${x.esperados.length}</span>` },
      media: { rot: 'Média', v: x => x.media, cel: x => geN(x.media) },
      acoes: { rot: 'Ações', acao: true, cel: x => `<button class="s" data-ge="daAbrir" data-id="${e(x.chave)}">${x.editavel && geEd() ? 'Preencher' : 'Ver'}</button>` }
    };
    GE_MESES.forEach((m, k) => (c['m' + k] = { rot: m, v: x => x.v[k], cel: x => geN(x.v[k]) }));
    return c;
  })(),
  defeito: ['desc', 'resp', 'n', 'm0', 'm1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm7', 'm8', 'm9', 'm10', 'm11', 'acoes'],
  acoes: () => (geEd() && !geBloq() ? '<button class="p" data-ge="daMes">Preencher um mês</button>' : '')
});

function geDadosV() {
  return modelo('estrategica/pagina', {
    cabecalho: geCab('Dados de base', `Números mensais de ${geS.ano} dos quais dependem os indicadores calculados. Cada responsável preenche os seus.`, '<button class="s" data-ge="vnAbrir">Volume de negócios de referência</button>' + geSeletorAno()),
    corpo: geAvisoFecho() + LP.corpo('ge_da')
  });
}
/** Janela do volume de negócios do ano anterior: referência dos indicadores de crescimento e de carteira. */
geA.vnAbrir = () => {
  const r = geS.d.vnRef,
    pode = (geAdEd() || geTodos()) && !geBloq();
  geDlg(
    `<h2>Volume de negócios de referência (${geS.ano})</h2>
    <p class="note">Serve de referência aos indicadores de crescimento e de carteira de ${geS.ano}. ${r.manual ? 'Valor definido à mão.' : 'Por omissão é a soma dos meses de ' + (geS.ano - 1) + '.'} Em uso: <b>${geN(r.usado)} €</b>.</p>
    <div class="f"><label>Valor definido à mão (€)<input id="ge-vn" data-f="v" inputmode="decimal" value="${e(geVal(r.manual))}"${pode ? '' : ' disabled'}></label></div>
    <p class="note">Deixe vazio (ou 0) para voltar a usar a soma dos meses do ano anterior.</p>
    <div class="bar ge-fim"><span class="sp"></span><button class="s" data-ge="fechar">Fechar</button>${pode ? '<button class="p" data-ge="vnGravar">Guardar</button>' : ''}</div>`,
    'ge'
  );
};
geA.vnGravar = async () => {
  const v = geNum($('#ge-vn').value);
  if (Number.isNaN(v)) return toast('Escreva só um número.', 'erro');
  await geEnviar('PUT', '/api/ge/vn-ref', { ano: geS.ano, valor: v || 0 });
  toast('Guardado.');
  geFechar();
  await geCarregar();
};

/** Ficha de um dado de base: 12 meses. */
geA.daAbrir = d => {
  const x = geS.d.dados.find(z => z.chave === d.id);
  if (!x) return;
  const pode = geEd() && x.editavel && !geBloq();
  geDlg(
    `<h2>${e(x.descricao)}</h2>
    <p class="note">Responsável: ${e(x.resp || '—')}${x.pessoaId ? '' : ' (sem pessoa ligada: ligue em Administração › Responsáveis)'} · ${e(GE_FREQ[x.freq] || '')} · unidade ${e(x.unidade || '—')}${pode || !geEd() ? '' : '<br><b>Só o responsável (ou quem pode preencher todos) altera estes valores.</b>'}</p>
    <h4>Valores de ${geS.ano}</h4><div id="ge-fi" class="ge-meses">${GE_MESES.map((m, k) => `<label>${m}<input data-f="m${k}" inputmode="decimal" value="${e(geVal(x.v[k]))}"${pode ? '' : ' disabled'}></label>`).join('')}</div>
    <div class="bar ge-fim"><span class="sp"></span><button class="s" data-ge="fechar">Fechar</button>${emfBt('ge')}${pode ? `<button class="p" data-ge="daGravar" data-id="${e(x.chave)}">Guardar</button>` : ''}</div>`,
    'ge'
  );
};
geA.daGravar = async d => {
  const x = geS.d.dados.find(z => z.chave === d.id),
    valores = {};
  for (let k = 0; k < 12; k++) {
    const t = $('#ge-fi [data-f=m' + k + ']'),
      v = geNum(t.value);
    if (Number.isNaN(v)) return toast(`«${GE_MESES[k]}»: escreva só um número.`, 'erro');
    if (t.value.trim() !== geVal(x.v[k])) valores[k] = v; // texto igual ao que estava = não mudou (o valor guardado pode ter mais casas do que as mostradas)
  }
  if (!Object.keys(valores).length) return toast('Nada para guardar.');
  await geEnviar('PUT', '/api/ge/dados', { ano: geS.ano, linhas: [{ chave: x.chave, valores }] });
  toast('Guardado.');
  geFechar();
  await geCarregar();
};

/** «Preencher um mês»: um mês, todos os dados que a pessoa pode preencher, numa só janela. */
geA.daMes = () => {
  Object.keys(geRasc).forEach(k => delete geRasc[k]);
  const hoje = new Date(),
    mDef = geS.ano === hoje.getFullYear() ? Math.max(0, hoje.getMonth() - 1) : 11;
  geDlg(
    `<h2>Preencher um mês</h2><p class="note">Escolha o mês e preencha de uma vez todos os seus dados de base. Só aparecem os dados que pode preencher.</p>
    <div class="f"><label>Mês de ${geS.ano}<select id="ge-mes" data-gec="mesLista">${GE_MESES_LONGOS.map((m, k) => `<option value="${k}"${k === mDef ? ' selected' : ''}>${m}</option>`).join('')}</select></label>
    <label class="ck"><input type="checkbox" id="ge-so-falta" data-gec="mesLista" checked> só os que faltam</label></div>
    <div id="ge-ml" class="ge-linhas"></div>
    <div class="bar ge-fim"><span class="sp"></span><button class="s" data-ge="fechar">Cancelar</button><button class="p" data-ge="mesGravar">Guardar</button></div>`,
    'ge'
  );
  geC.mesLista();
};
/** O que já se escreveu em «Preencher um mês» (por dado e mês): não se perde ao mudar de mês ou de filtro. */
const geRasc = {};
document.addEventListener('input', ev => {
  const t = ev.target;
  if (t.dataset && t.dataset.ch && $('#ge-mes')) geRasc[t.dataset.ch + '|' + $('#ge-mes').value] = t.value;
});
geC.mesLista = () => {
  const k = +$('#ge-mes').value,
    so = $('#ge-so-falta').checked,
    L = geS.d.dados.filter(x => x.ativo && x.editavel && (!so || x.v[k] == null));
  $('#ge-ml').innerHTML = L.length
    ? L.map(x => `<div class="ge-linha"><label>${e(x.descricao)}<small>${e(x.resp || '')} · ${e(x.unidade || '')}</small></label><input data-ch="${e(x.chave)}" data-ant="${x.v[k] == null ? '' : x.v[k]}" inputmode="decimal" value="${e(geRasc[x.chave + '|' + k] ?? geVal(x.v[k]))}"></div>`).join('')
    : '<p class="ge-vazio">Nenhum dado para preencher neste mês.</p>';
};
geA.mesGravar = async () => {
  // tudo o que se escreveu, em qualquer dos meses vistos nesta janela (mudar de mês não perde o que já estava escrito)
  const porDado = {};
  for (const [chave, texto] of Object.entries(geRasc)) {
    const [ch, k] = chave.split('|'),
      x = geS.d.dados.find(z => z.chave === ch),
      v = geNum(texto);
    if (!x || !x.editavel) continue;
    if (Number.isNaN(v)) return toast(`«${x.descricao}» (${GE_MESES[+k]}): escreva só um número.`, 'erro');
    if (texto.trim() !== geVal(x.v[+k])) (porDado[ch] = porDado[ch] || {})[+k] = v;
  }
  const linhas = Object.entries(porDado).map(([chave, valores]) => ({ chave, valores })),
    n = linhas.reduce((a, l) => a + Object.keys(l.valores).length, 0);
  if (!n) return toast('Nada para guardar.');
  await geEnviar('PUT', '/api/ge/dados', { ano: geS.ano, linhas });
  toast(`${n} valor(es) guardados.`);
  Object.keys(geRasc).forEach(k => delete geRasc[k]);
  geFechar();
  await geCarregar();
};
