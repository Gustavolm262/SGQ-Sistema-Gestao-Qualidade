/* build:8 */
/* Soldadura › Validações: o REGISTO das validações de cada certificado, em duas abas.
   · Internas: a revalidação feita dentro da empresa (de 6 em 6 meses). Regista a data e quem confirmou; a próxima fica 6 meses depois.
   · Externas: a validação feita por uma entidade/examinador externo. Regista a data, a entidade e a NOVA validade (vencimento).
   Cada registo atualiza as datas do certificado em vigor. Não se apagam: anulam-se com um motivo (ficam riscados no registo). */

const SOL_VV = [['int', 'Internas'], ['ext', 'Externas']];
const solVals = tipo => (solS.d.vals || []).filter(v => v.tipo === tipo);
const solValOrigem = v => (v.origem === 'inicial' ? 'Dados iniciais' : v.origem === 'automatica' ? 'Gerada ao criar o certificado' : 'Registo');
/** Situação de cada validação: só a MAIS RECENTE de cada certificado e tipo vale, e só até à data em que expira.
 *  v = válida · x = vencida (a mais recente, mas já passou a data) · s = substituída (há uma mais recente) · a = anulada (registada por engano) ·
 *  p = prevista (gerada ao criar o certificado, ainda por confirmar) · z = em atraso (prevista cuja data já passou sem confirmação). As previstas não contam como «a mais recente». */
function solValUlt(L) {
  const m = new Map();
  L.filter(v => !v.anulada && !v.prevista).forEach(v => {
    const k = v.grupo + '|' + v.tipo,
      a = m.get(k);
    if (!a || v.data > a.data || (v.data === a.data && v.id > a.id)) m.set(k, v);
  });
  return new Set([...m.values()].map(v => v.id));
}
let solValMemo = { l: null, s: null };
const solValSit = (v, L) => {
  L = L || solS.d.vals;
  if (solValMemo.l !== L) solValMemo = { l: L, s: solValUlt(L) };
  return v.anulada ? 'a' : v.prevista ? (v.data < today ? 'z' : 'p') : !solValMemo.s.has(v.id) ? 's' : v.ate && v.ate < today ? 'x' : 'v';
};
const SOL_VAL_SIT = { v: ['Válida', 'sol-s2'], x: ['Vencida', 'sol-s0'], s: ['Substituída', 'sol-s3'], a: ['Anulada', 'sol-s3'], p: ['Prevista', 'sol-s1'], z: ['Em atraso', 'sol-s0'] };
const SOL_VAL_DICA = { v: 'É a validação em vigor', x: 'A validade desta validação já terminou', s: 'Há uma validação mais recente deste certificado', a: 'Registada por engano', p: 'Gerada ao criar o certificado: ainda por confirmar na data', z: 'A data prevista já passou e ninguém confirmou a validação' };
const solValEstado = (v, L) => {
  const k = solValSit(v, L);
  return `<span class="sol-c ${SOL_VAL_SIT[k][1]}" title="${SOL_VAL_DICA[k]}">${SOL_VAL_SIT[k][0]}</span>`;
};

function solValColunas(tipo) {
  const int = tipo === 'int';
  return {
    data: { rot: 'Data da validação', v: x => x.data, cel: x => fmt(x.data) },
    nome: { rot: 'Soldador', v: x => x.nome, cel: x => `<b class="sol-nw">${e(x.nome || '—')}</b><small>Nº ${e(x.num || '')}</small>` },
    cod: { rot: 'Certificado', v: x => x.codigo, cel: x => e(x.codigo || '—') },
    quem: int
      ? { rot: 'Confirmado por', v: x => x.por, cel: x => e(x.por || '—') }
      : { rot: 'Entidade / examinador', v: x => x.entidade, cel: x => e(x.entidade || '—') },
    ate: int ? { rot: 'Próxima revalidação', v: x => x.ate, cel: x => fmt(x.ate) } : { rot: 'Nova validade (vencimento)', v: x => x.ate, cel: x => fmt(x.ate) },
    obs: { rot: 'Observações', v: x => x.obs, cel: x => e(x.obs || '') + (x.anulada ? `<small>Anulada por ${e(x.anuladaPor)} em ${fmt(x.anuladaEm)}: ${e(x.motivo)}</small>` : '') },
    anx: { rot: 'Anexos', v: x => (x.anx || []).length, cel: x => solAnxLinks(x) || '<span class="note">—</span>' },
    est: { rot: 'Situação', v: x => ['v', 'p', 'z', 'x', 's', 'a'].indexOf(solValSit(x)), cel: x => solValEstado(x) },
    reg: { rot: 'Registado por', v: x => x.criadoPor, cel: x => `${e(x.criadoPor || '—')}<small>${fmt(x.criadoEm)} · ${solValOrigem(x)}</small>` },
    acoes: {
      rot: 'Ações',
      acao: true,
      cel: x =>
        `${x.certId ? `<button class="s" data-sol="abrir" data-id="${x.certId}" data-sec="val">Certificado</button>` : ''}${solEd() && x.prevista && !x.anulada && x.certId ? ` <button class="s" data-sol="valNova" data-tipo="int" data-id="${x.certId}">Confirmar</button>` : ''}${solEd() && !x.anulada ? ` <button class="s perigo" data-sol="valAnular" data-id="${x.id}">Anular</button>` : ''}`
    }
  };
}
const SOL_DEF_VAL = ['data', 'nome', 'cod', 'quem', 'ate', 'obs', 'anx', 'est', 'acoes'];
const solValBase = { chave: x => x.id, pesq: x => solPesq(x.num, x.nome, x.codigo, x.por, x.entidade, x.obs), linha: x => (x.certId ? `data-sol="abrir" data-id="${x.certId}" data-sec="val"` : ''), fraco: x => solValSit(x) !== 'v',
  fixa: 'nome', busca: 'Pesquisar (soldador, nº, certificado, quem confirmou…)', ordem: L => L.sort((a, b) => b.data.localeCompare(a.data) || b.id - a.id),
  filtros: [{ k: 's', todos: 'Todos os soldadores', opcoes: solOpSold, teste: (x, v) => x.num === v }],
  pilulas: [
    ['t', 'Todas', () => true],
    ['v', 'Válidas', x => solValSit(x) === 'v'],
    ['i', 'Inválidas', x => ['s', 'x'].includes(solValSit(x))],
    ['p', 'Previstas', x => ['p', 'z'].includes(solValSit(x))],
    ['a', 'Anuladas', x => x.anulada]
  ] };
LP.criar({ ...solValBase, id: 'sol_vi', pg: 'solvi', nome: 'Soldadura_validacoes_internas', un: 'validações internas', un1: 'validação interna', colunas: solValColunas('int'), defeito: SOL_DEF_VAL, base: () => solVals('int') });
LP.criar({ ...solValBase, id: 'sol_ve', pg: 'solve', nome: 'Soldadura_validacoes_externas', un: 'validações externas', un1: 'validação externa', colunas: solValColunas('ext'), defeito: SOL_DEF_VAL, base: () => solVals('ext') });
LP.est.sol_vi.p = 't';
LP.est.sol_ve.p = 't';

function solValidacoes() {
  if (!SOL_VV.some(x => x[0] === solS.vv)) solS.vv = 'int';
  const n = t => solVals(t).filter(v => solValSit(v) === 'v').length,
    sub = {
      int: 'Cada revalidação interna (feita dentro da empresa): data e quem confirmou. Ao criar um certificado com data de execução, o programa gera sozinho as validações de 6 em 6 meses até ao vencimento: a da execução fica registada e as seguintes ficam «Previstas» até alguém as confirmar na data (botão «Confirmar»).',
      ext: 'Cada validação externa (entidade ou examinador): data e nova validade. A nova validade passa a ser o «Vencimento» do certificado em vigor. Para um certificado novo, use «Nova versão» nos Certificados.'
    }[solS.vv];
  return solPagina(
    'Validações',
    e(sub),
    `<div class="subnav" role="tablist">${SOL_VV.map(([k, t]) => `<button role="tab" aria-selected="${solS.vv === k}" data-sol="vv" data-k="${k}">${t} (${n(k)})</button>`).join('')}</div>` + LP.corpo(solS.vv === 'int' ? 'sol_vi' : 'sol_ve'),
    solEd() ? `<button class="p" data-sol="valNova" data-tipo="${solS.vv}">＋ Registar validação ${solS.vv === 'int' ? 'interna' : 'externa'}</button>` : ''
  );
}
solA.vv = d => {
  solS.vv = d.k;
  render();
};

/** Janela de registo. d.id = certificado já escolhido (vem da ficha); d.vol = reabrir a ficha desse certificado ao terminar. */
solA.valNova = d => {
  const int = d.tipo === 'int',
    certs = [...solS.d.certs].filter(c => !c.arq && c.s < 3).sort((a, b) => a.nome.localeCompare(b.nome, 'pt') || a.codigo.localeCompare(b.codigo)),
    sel = +d.id || 0;
  solDlg(
    `<h2>Registar validação ${int ? 'interna' : 'externa'}</h2>
    <div class="f" id="sol-fv">
      <label class="w">Certificado *<select data-f="certId">${sel ? '' : '<option value="">— escolha o certificado —</option>'}${certs.map(c => `<option value="${c.id}"${c.id === sel ? ' selected' : ''}>${e(c.nome)} · ${e(c.codigo)}</option>`).join('')}</select></label>
      <label>Data da validação *<input data-f="data" type="date" value="${e(today)}" max="${e(today)}"></label>
      ${int ? '<label>Confirmado por *<input data-f="por" autocomplete="off" placeholder="Nome de quem confirmou"></label>' : '<label>Entidade / examinador *<input data-f="entidade" autocomplete="off" placeholder="Ex.: organismo certificador"></label><label>Nova validade (vencimento) *<input data-f="ate" type="date"></label>'}
      <label class="w">Observações<textarea data-f="obs" rows="2"></textarea></label>
    </div>
    <label class="w">Anexar à validação (opcional): ata, registo, foto… — fica guardado e aparece no certificado<input type="file" id="sol-val-up" data-acumula accept="application/pdf,image/*" multiple></label>
    <p class="note">${int ? 'A próxima revalidação interna fica 6 meses depois da data indicada (ou na data prevista seguinte, se o certificado já a tiver). Se houver validações previstas por confirmar, esta confirma a mais antiga.' : 'O vencimento do certificado passa a ser a nova validade (se for posterior à atual).'}</p>
    <div class="bar sol-fim"><button class="p" data-sol="valGuardar" data-tipo="${d.tipo}" data-vol="${d.vol || ''}">Registar</button><span class="sp"></span><button class="s" data-sol="${d.vol ? 'abrir' : 'fechar'}" data-id="${d.vol || ''}" data-sec="val">Cancelar</button></div>`
  );
};
solA.valGuardar = async d => {
  const o = solLer('#sol-fv');
  o.tipo = d.tipo;
  const ficheiros = [...($('#sol-val-up')?.files || [])];
  ficheiros.forEach(f => {
    if (f.size > 25 * 1048576) throw new Error(f.name + ' é grande demais (máximo 25 MB).');
  });
  const v = await solEnviar('POST', '/api/sol/validacoes', o);
  for (const f of ficheiros) await solAnexarVal(v, f);
  toast('Validação ' + (d.tipo === 'int' ? 'interna' : 'externa') + ' registada' + (ficheiros.length ? ' com ' + ficheiros.length + ' anexo(s).' : '.'), 'ok');
  await solRecarregar();
  if (d.vol) solFicha(await solObter(+o.certId), 'ver', '', 'val');
  else solFechar();
};
/** «Validação interna de 04/12/2026» — para dizer, na lista de ficheiros do certificado, a que validação pertence o anexo. */
const solValRot = (x, vid) => {
  const v = (x.validacoes || []).find(z => z.id === vid);
  return v ? 'Validação ' + (v.tipo === 'int' ? 'interna' : 'externa') + ' de ' + fmt(v.data) : 'Validação';
};
/** Envia um ficheiro como anexo de uma validação (v = a validação, como a API a devolve). */
const solAnexarVal = (v, f) => api('/api/sol/ficheiros?grupo=' + v.grupo + '&cert=' + v.certId + '&val=' + v.id + '&nome=' + encodeURIComponent(f.name) + '&tipo=' + encodeURIComponent(f.type || ''), { method: 'POST', body: f });
/** Links dos anexos de uma validação. */
const solAnxLinks = v => (v.anx || []).map(f => `<a href="/api/sol/ficheiros/${f.id}" target="_blank" rel="noopener" title="${e(f.nome)}">${icoFicheiro(f.nome)} ${e(f.nome.length > 22 ? f.nome.slice(0, 20) + '…' : f.nome)}</a>`).join('<br>');
solC.anexarVal = async t => {
  const L = [...t.files];
  if (!L.length) return;
  const v = { id: +t.dataset.val, grupo: +t.dataset.g, certId: +t.dataset.cert };
  for (const f of L) {
    if (f.size > 25 * 1048576) throw new Error(f.name + ' é grande demais (máximo 25 MB).');
    await solAnexarVal(v, f);
  }
  toast(L.length + ' anexo(s) juntado(s) à validação.', 'ok');
  await solRecarregar();
  const x = await solObter(v.certId);
  x.valTab = t.dataset.k;
  solFicha(x, 'ver', '', 'val');
};
solA.valAnular = d => {
  const v = (solS.d.vals || []).find(x => x.id === +d.id);
  if (!v) return;
  solDlg(
    `<h2>Anular validação ${v.tipo === 'int' ? 'interna' : 'externa'}</h2>
    <p>${e(v.nome)} · ${e(v.codigo)} · ${fmt(v.data)}. O registo fica na lista, riscado, com o motivo; as datas do certificado voltam à validação anterior (se esta era a que estava em vigor).</p>
    <div class="f" id="sol-fa"><label class="w">Motivo da anulação *<textarea data-f="motivo" rows="2"></textarea></label></div>
    <div class="bar sol-fim"><button class="p perigo" data-sol="valAnularOk" data-id="${v.id}" data-vol="${d.vol || ''}">Anular validação</button><span class="sp"></span><button class="s" data-sol="${d.vol ? 'abrir' : 'fechar'}" data-id="${d.vol || ''}" data-sec="val">Cancelar</button></div>`
  );
};
solA.valAnularOk = async d => {
  await solEnviar('POST', '/api/sol/validacoes/' + d.id + '/anular', solLer('#sol-fa'));
  toast('Validação anulada.', 'ok');
  await solRecarregar();
  if (d.vol) solFicha(await solObter(+d.vol), 'ver', '', 'val');
  else solFechar();
};

/** Secção «Validações» da ficha do certificado: duas abas (Internas | Externas) com o histórico deste certificado. */
function solValidacoesFicha(x, ed) {
  const V = x.validacoes || [],
    tipo = x.valTab || 'int',
    L = V.filter(v => v.tipo === tipo).sort((a, b) => (a.data < b.data ? -1 : a.data > b.data ? 1 : a.id - b.id));
  return `<h4 id="sol-sec-val">Validações</h4>
    <div class="subnav" role="tablist">${SOL_VV.map(([k, t]) => `<button role="tab" aria-selected="${tipo === k}" data-sol="valAba" data-id="${x.id}" data-k="${k}">${t} (${V.filter(v => v.tipo === k && solValSit(v, V) === 'v').length}${V.filter(v => v.tipo === k && v.prevista && !v.anulada).length ? ' + ' + V.filter(v => v.tipo === k && v.prevista && !v.anulada).length + ' previstas' : ''})</button>`).join('')}</div>
    ${
      L.length
        ? `<div class="sol-w"><table class="sol-tab"><thead><tr><th>Data</th><th>${tipo === 'int' ? 'Confirmado por' : 'Entidade / examinador'}</th><th>${tipo === 'int' ? 'Próxima' : 'Nova validade'}</th><th>Observações</th><th>Anexos</th><th></th></tr></thead><tbody>${L.map(
            v => `<tr${solValSit(v, V) !== 'v' ? ' class="sol-fraco"' : ''}><td>${fmt(v.data)} ${solValEstado(v, V)}</td><td>${e((tipo === 'int' ? v.por : v.entidade) || '—')}</td><td>${fmt(v.ate)}</td><td>${e(v.prevista && v.origem === 'automatica' ? 'Prevista (6 em 6 meses)' : v.obs || '')}${v.anulada ? `<small>${e(v.motivo)}</small>` : ''}</td><td>${solAnxLinks(v) || '<span class="note">—</span>'}${ed && x.atual && !v.anulada && !v.prevista ? `<span class="sol-anexar-m" title="Juntar um ficheiro a esta validação"><input type="file" multiple hidden accept="application/pdf,image/*" data-mini="Anexar PDF" data-solc="anexarVal" data-val="${v.id}" data-g="${x.grupo}" data-cert="${x.id}" data-k="${tipo}"></span>` : ''}</td><td style="white-space:nowrap">${ed && x.atual && v.prevista && !v.anulada ? `<button class="s" data-sol="valNova" data-tipo="int" data-id="${x.id}" data-vol="${x.id}">Confirmar</button> ` : ''}${ed && x.atual && !v.anulada ? `<button class="s perigo" data-sol="valAnular" data-id="${v.id}" data-vol="${x.id}">Anular</button>` : ''}</td></tr>`
          ).join('')}</tbody></table></div>`
        : `<p class="note">Ainda não há validações ${tipo === 'int' ? 'internas' : 'externas'} registadas neste certificado.</p>`
    }
    ${ed && x.atual ? `<div class="bar"><button class="s" data-sol="valNova" data-tipo="${tipo}" data-id="${x.id}" data-vol="${x.id}">＋ Registar validação ${tipo === 'int' ? 'interna' : 'externa'}</button></div>` : ''}`;
}
solA.valAba = async d => {
  const x = await solObter(+d.id);
  x.valTab = d.k;
  solFicha(x, 'ver', '', 'val');
};
