/* build:1 */
/* =====================================================================
   ORÇAMENTAÇÃO › Parâmetros de cálculo (módulo «orccus») e Administração (módulo «orcadm»: avisos de validade e Reciclagem).
   Os parâmetros valem para todos os orçamentos (preços do aço, custos horários, percentagens, rendimentos, tratamentos, caleiras).
   ===================================================================== */

// ---------------------------------------------------------------- Parâmetros
const orcGp = (p, path) => path.split('.').reduce((a, k) => (a ? a[k] : undefined), p);
async function orcGuardarPar(corpo) {
  orcS.par = await mnEnviar('PUT', '/api/orc/parametros', corpo);
}
orcC.par = async t => {
  const v = mnNum(t.value);
  if (v === null || isNaN(v) || v < 0) {
    toast('Escreva um número igual ou maior que zero.', 'erro');
    t.value = orcGp(orcS.par, t.dataset.p);
    return;
  }
  await orcGuardarPar({ p: { [t.dataset.p]: v } });
  t.value = orcGp(orcS.par, t.dataset.p);
  toast('Parâmetro guardado.');
};
const orcCpFiltro = g => (orcS.par.custom || []).filter(c => c.g === g);
orcC.cp = async t => {
  const lista = (orcS.par.custom || []).map(c => ({ ...c })),
    c = lista.find(x => x.id === t.dataset.id);
  if (!c) return;
  c[t.dataset.k] = t.dataset.k === 'valor' ? mnNum(t.value) || 0 : t.value;
  await orcGuardarPar({ custom: lista });
  toast('Guardado.');
};
orcA.addp = async d => {
  await orcGuardarPar({ custom: [...(orcS.par.custom || []), { id: 'p' + Date.now().toString(36), g: d.g, nome: '', un: '', valor: 0 }] });
  render();
};
orcA.delp = async d => {
  await orcGuardarPar({ custom: (orcS.par.custom || []).filter(c => c.id !== d.id) });
  render();
};
orcA.addg = async () => {
  const n = ($('#orc-ng').value || '').trim();
  if (!n) return toast('Escreva o nome da categoria.', 'erro');
  if ((orcS.par.cgrupos || []).includes(n)) return toast('Essa categoria já existe.', 'erro');
  await orcGuardarPar({ cgrupos: [...(orcS.par.cgrupos || []), n] });
  render();
};
orcA.delg = async d => {
  if (!(await confirmar(`Apagar a categoria «${d.g}» e os seus parâmetros adicionais?`, { perigo: true, ok: 'Apagar' }))) return;
  await orcGuardarPar({ cgrupos: (orcS.par.cgrupos || []).filter(g => g !== d.g), custom: (orcS.par.custom || []).filter(c => c.g !== d.g) });
  render();
};
orcA.repor = async () => {
  if (!(await confirmar('Repor todos os parâmetros para os valores do programa original (Excel)? Os parâmetros adicionais e a folha de apoio mantêm-se.', { perigo: true, ok: 'Repor valores' }))) return;
  orcS.par = await mnEnviar('POST', '/api/orc/parametros/repor', {});
  toast('Valores repostos.');
  render();
};
function orcCpHtml(g, ed) {
  const L = orcCpFiltro(g)
    .map(
      c => `<div><input data-orcc="cp" data-id="${c.id}" data-k="nome" placeholder="Nome do parâmetro" value="${e(c.nome)}"${ed ? '' : ' disabled'}>
        <div class="orc-cp"><input type="number" step="any" data-orcc="cp" data-id="${c.id}" data-k="valor" value="${c.valor}"${ed ? '' : ' disabled'}><input data-orcc="cp" data-id="${c.id}" data-k="un" placeholder="un." style="width:72px" value="${e(c.un)}"${ed ? '' : ' disabled'}>${ed ? `<button class="x" data-orc="delp" data-id="${c.id}" title="Apagar o parâmetro">×</button>` : ''}</div></div>`
    )
    .join('');
  return `${L ? `<div class="orc-par" style="margin-top:10px">${L}</div>` : ''}${ed ? `<p><button class="s" data-orc="addp" data-g="${e(g)}">+ Adicionar parâmetro</button></p>` : ''}`;
}
function orcParV() {
  if (!orcVerCus()) return orcPagina('Parâmetros', '', '<div class="mn-vazio">Sem acesso aos parâmetros.</div>');
  if (!orcS.par) {
    mnGet('/api/orc/parametros').then(r => {
      orcS.par = r;
      if (tab === 'orc_pa') render();
    });
    return orcPagina('Parâmetros', '', '<div class="mn-vazio">A carregar…</div>');
  }
  const ed = orcEdCus();
  const grupos = orcS.est.pg
    .map(
      ([t, fs]) =>
        `<section class="mn-cartao"><h3>${e(t)}</h3><div class="orc-par">${fs.map(([p, l, u]) => `<label>${e(l)} (${e(u)})<input type="number" step="any" min="0" data-orcc="par" data-p="${p}" value="${orcGp(orcS.par, p)}"${ed ? '' : ' disabled'}></label>`).join('')}</div>${orcCpHtml(t, ed)}</section>`
    )
    .join('');
  const custom =
    (orcS.par.cgrupos || []).map(g => `<section class="mn-cartao"><h3>${e(g)}</h3>${orcCpHtml(g, ed)}${ed ? `<p><button class="s perigo" data-orc="delg" data-g="${e(g)}">Apagar categoria</button></p>` : ''}</section>`).join('') +
    (ed ? '<section class="mn-cartao"><h3>Nova categoria de parâmetros</h3><div class="orc-cp"><input id="orc-ng" placeholder="Nome da categoria (ex.: Subempreitadas)"><button class="p" data-orc="addg">+ Criar categoria</button></div></section>' : '');
  return orcPagina(
    'Parâmetros de cálculo',
    'Preços, custos horários, percentagens, rendimentos e tratamentos que entram no cálculo de todos os orçamentos. Cada valor grava logo ao sair do campo.',
    modelo('orcamentacao/parametros', {
      aviso: ed ? 'Alterar um parâmetro muda o cálculo de todos os orçamentos (os valores das linhas calculam-se sempre de novo). Os parâmetros adicionais servem de apontamento: ainda não entram em contas.' : 'Só consulta: para alterar é preciso o acesso «Orçamentação: custos, margens e parâmetros» com «Pode editar».',
      grupos: grupos + custom,
      backup: ed ? '<button class="s perigo" data-orc="repor">Repor valores do Excel</button>' : '<span class="note">Sem permissão para repor.</span>'
    })
  );
}

// ---------------------------------------------------------------- Administração
const orcAdAbas = () => [['avisos', 'Avisos'], ['lixeira', 'Reciclagem']];
function orcAdminV() {
  if (!podeVer('orcadm')) return orcPagina('Administração', '', '<div class="mn-vazio">Sem acesso à administração.</div>');
  const abas = orcAdAbas(),
    sub = abas.some(x => x[0] === orcS.adSub) ? orcS.adSub : 'avisos';
  return modelo('orcamentacao/admin', {
    cabecalho: mnCab('Administração', 'Avisos de validade dos orçamentos e Reciclagem. Quem tem acesso define-se em Configurações › Utilizadores.', ''),
    abas: abas.map(([k, t]) => `<button role="tab" aria-selected="${sub === k}" data-orc="adSub" data-k="${k}">${t}</button>`).join(''),
    corpo: { avisos: orcAdAvisos, lixeira: vLix }[sub]()
  });
}
orcA.adSub = d => {
  orcS.adSub = d.k;
  orcS.cfg = null;
  LIX = null;
  render();
};
function orcAdAvisos() {
  if (orcS.cfg === null) {
    orcS.cfg = 'a';
    mnGet('/api/orc/config')
      .then(r => {
        orcS.cfg = r;
        mnDestIniciar(r.destinatariosIds, r.pessoas, orcAdEd());
        if (tab === 'orc_ad') render();
      })
      .catch(x => toast(x.message, 'erro'));
  }
  if (orcS.cfg === 'a') return '<div class="mn-vazio">A carregar…</div>';
  const c = orcS.cfg,
    ed = orcAdEd(),
    dis = ed ? '' : ' disabled';
  return modelo('orcamentacao/avisos', {
    quando: 'Os avisos são criados de segunda a sexta, a partir das 07:00, enquanto houver orçamentos «Em elaboração» ou «Enviado» a acabar a validade (ou com ela acabada há menos de 60 dias).',
    tipos: mnCk('Orçamentos a acabar a validade ou já fora de validade (resumo para os destinatários)', 'avisarValidade', c.avisarValidade, !ed) + mnCk('Lembrar cada orçamentista dos <b>seus</b> orçamentos', 'avisarOrcamentista', c.avisarOrcamentista, !ed),
    destinatarios: mnDestHtml(),
    dias: `<div class="f">${mnF('Avisar quantos dias antes de acabar a validade', 'diasAntes', c.diasAntes, { type: 'number', dis: !ed, extra: ' min="0" max="365"' })}</div>`,
    ativos: c.alertasAtivos ? 'checked' : '',
    desativar: dis,
    ultimo: c.ultimoAlerta ? `Último dia em que foram criados avisos: ${e(c.ultimoAlerta)}.` : 'Ainda não foram criados avisos.',
    botoes: ed ? '<div class="bar"><button class="p" data-orc="cfgOk">Guardar</button><button class="s" data-orc="avisosJa">Criar os avisos agora</button><button class="s" data-orc="prev">Ver o resumo de hoje</button></div>' : '<div class="bar"><button class="s" data-orc="prev">Ver o resumo de hoje</button></div>'
  });
}
orcA.cfgOk = async () => {
  const f = mnLer('#orc-fcfg');
  await mnEnviar('PUT', '/api/orc/config', { ...f, diasAntes: +f.diasAntes, destinatariosIds: MN_DEST.ids });
  toast('Configuração guardada.');
  orcS.cfg = null;
  await orcCarregar();
  render();
};
orcA.avisosJa = async () => {
  const r = await mnEnviar('POST', '/api/orc/alertas/enviar', {});
  toast(r.criadas + ' aviso(s) criado(s) nas Notificações.');
};
orcA.prev = async () => {
  const r = await mnGet('/api/orc/alertas/previsao');
  mnDlg(modelo('orcamentacao/resumo-dia', { n: r.n + (r.n === 1 ? ' orçamento' : ' orçamentos'), destinatarios: r.destinatarios.length ? e(r.destinatarios.join(', ')) : '<b>ninguém ainda</b> (é preciso uma conta ligada a uma Pessoa)', texto: e(r.texto || 'Nada a avisar hoje.') }), 'orcadm');
};
