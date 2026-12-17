/* build:16 */
/* =====================================================================
   RMM — recursos de monitorização e medição (RMMs sujeitos a verificação).
   Este ficheiro: estado, ajudas, comunicação com o servidor, janela, eventos e o Painel.
   Os outros ecrãs estão em rmm-equip.js, rmm-calib.js, rmm-criterios.js (Cadastros), rmm-excel.js e rmm-admin.js. Os relatórios e as etiquetas usam o desenhador comum (maquinas/equip-relatorios.js).
   Convenção: tudo o que é do RMM começa por «rm» (rmS = estado, rmA = ações dos botões, rmI = escrita em campos, rmC = escolhas em listas).
   ===================================================================== */

/** Semana atual (segunda a domingo) em AAAA-MM-DD, para o filtro de datas das Verificações. */
function rmSemana() {
  const d = new Date(),
    iso = x => new Date(x.getTime() - x.getTimezoneOffset() * 60000).toISOString().slice(0, 10),
    ini = new Date(d.getFullYear(), d.getMonth(), d.getDate() - ((d.getDay() + 6) % 7)),
    fim = new Date(ini.getFullYear(), ini.getMonth(), ini.getDate() + 6);
  return { de: iso(ini), ate: iso(fim) };
}
const rmS = {
  d: null, // dados do servidor: equipamentos, tipos, critérios, config, resumo
  carregando: false,
  vista: '', // aba para a qual os dados já foram atualizados
  cal: null, // lista de verificações
  o: {}, // ordenação de cada lista (clique nos cabeçalhos): { lista: { k: coluna, d: 1 | -1 } }
  crSub: 'gf',
  verHist: false,
  adSub: 'alertas',
  eqTab: 'dados',
  C: null // verificação aberta no editor
};

// ---------------------------------------------------------------- permissões
const rmEd = () => podeEditar('rmm');
const rmEdCr = () => podeEditar('rmmcr');
const rmEdAd = () => podeEditar('rmmadm');
const rmAnular = () => !!U && (U.papel === 'admin' || (!!U.permissoes?.rmmAnular && rmEd()));

// ---------------------------------------------------------------- pequenas ajudas
const rmHoje = () => today;
const rmN = v => (v == null || v === '' ? '' : String(v).replace('.', ','));
const rmNum = v => {
  v = String(v == null ? '' : v).trim().replace(',', '.');
  if (v === '') return null;
  const n = Number(v);
  return isNaN(n) ? null : n;
};
const rmP2 = n => String(n).padStart(2, '0');
const rmAddMeses = (iso, m) => {
  const [y, mo, d] = iso.split('-').map(Number),
    t = mo - 1 + m,
    yy = y + Math.floor(t / 12),
    mm = ((t % 12) + 12) % 12;
  return yy + '-' + rmP2(mm + 1) + '-' + rmP2(Math.min(d, new Date(yy, mm + 1, 0).getDate()));
};
/** Validade: até ao dia anterior ao aniversário (igual ao servidor). */
const rmProx = (iso, m) => {
  const x = rmAddMeses(iso, m).split('-').map(Number),
    dt = new Date(x[0], x[1] - 1, x[2] - 1);
  return dt.getFullYear() + '-' + rmP2(dt.getMonth() + 1) + '-' + rmP2(dt.getDate());
};
const rmOpts = (arr, sel, vazio) =>
  (vazio != null ? `<option value="">${e(vazio)}</option>` : '') +
  arr.map(([v, t]) => `<option value="${e(v)}"${String(v) === String(sel) ? ' selected' : ''}>${e(t)}</option>`).join('');
const rmCor = { 'Em dia': 'ok', 'A vencer': 'warn', Urgente: 'warn', Vencido: 'bad', 'Não conforme': 'bad', 'Sem verificação': 'bad', 'Sem periodicidade': 'warn', 'Não sujeito': 'mut', 'Fora de serviço': 'mut' };
const rmBadge = s => `<span class="rm-b rm-b-${rmCor[s] || 'mut'}">${e(s)}</span>`;
const rmRes = r => (r ? `<span class="rm-b rm-b-${r === 'Aprovado' ? 'ok' : r === 'Sem limite' || r === 'Incompleto' ? 'warn' : 'bad'}">${e(r)}</span>` : '');
const rmPrazo = x => (x.dias == null ? '' : x.dias === 0 ? 'hoje' : x.dias < 0 ? 'há ' + -x.dias + (x.dias === -1 ? ' dia' : ' dias') : 'em ' + x.dias + (x.dias === 1 ? ' dia' : ' dias'));
const rmClasseDias = x => (x.dias == null ? '' : x.dias < 0 ? 'bad' : x.dias <= (rmS.d.resumo.urgenteDias || 7) ? 'bad' : x.dias <= (rmS.d.resumo.avisoDias || 30) ? 'warn' : '');
const rmEq = id => rmS.d.equipamentos.find(x => x.id == id);
/** Campo de formulário: rmF('Rótulo', 'chave', valor, {type, w, dis, ph, extra}). */
const rmF = (rot, k, v, o = {}) =>
  `<label${o.w ? ' class="w"' : ''}>${rot}<input data-f="${k}"${o.id ? ` id="${o.id}"` : ''} type="${o.type || 'text'}" value="${e(v == null ? '' : v)}"${o.dis ? ' disabled' : ''}${o.ph ? ` placeholder="${e(o.ph)}"` : ''}${o.extra || ''}></label>`;
const rmSel = (rot, k, opts, o = {}) => `<label${o.w ? ' class="w"' : ''}>${rot}<select data-f="${k}"${o.id ? ` id="${o.id}"` : ''}${o.dis ? ' disabled' : ''}${o.ch ? ` data-rmc="${o.ch}"` : ''}>${opts}</select></label>`;
const rmLer = sel => {
  const o = {};
  document.querySelectorAll(sel + ' [data-f]').forEach(t => (o[t.dataset.f] = t.type === 'checkbox' ? t.checked : t.value));
  return o;
};
/** Opções de pessoas (do cadastro de Pessoas, só dos setores visíveis no RMM) + a que já está escolhida. */
const rmPessoasOpts = (atual, textoAntigo) => {
  const l = pessoasSecao('rmm', atual).map(p => [p.id, p.nome + (p.setor ? ' · ' + p.setor : '')]);
  const t = !atual && textoAntigo ? [['_t', textoAntigo + ' (só texto, por ligar a uma pessoa)']] : [];
  return rmOpts(t.concat(l), atual || (t.length ? '_t' : ''), '— ninguém —');
};

// ---------------------------------------------------------------- comunicação
const rmGet = url => api(url).then(r => r.json());
const rmEnviar = (m, url, b) => jpost(url, m, b);
async function rmCarregar(silencioso) {
  rmS.carregando = true;
  try {
    const d = await rmGet('/api/rmm/dados');
    const mudou = !rmS.d || JSON.stringify(d) !== JSON.stringify(rmS.d);
    rmS.d = d;
    rmS.carregando = false;
    if (mudou || !silencioso) render();
  } catch (x) {
    rmS.carregando = false;
    toast(x.message, 'erro');
  }
}
async function rmRecarregar() {
  rmS.cal = null;
  await rmCarregar();
}
function rmUpload(url, ficheiro) {
  return api(url + '&nome=' + encodeURIComponent(ficheiro.name) + '&tipo=' + encodeURIComponent(ficheiro.type || ''), { method: 'POST', body: ficheiro }).then(r => r.json());
}

// ---------------------------------------------------------------- janela
/** Mostra (ou atualiza) a janela do RMM. */
function rmDlg(html, larga) {
  const d = $('#dlg');
  d.classList.remove('ro');
  d.classList.add('rmdlg');
  d.classList.toggle('rmw', !!larga);
  if (d.open) {
    d.innerHTML = '<button type="button" class="dlg-close" aria-label="Fechar" title="Fechar">×</button>' + html;
    d.querySelector('.dlg-close').onclick = () => d.close();
  } else {
    d.innerHTML = html;
    d.addEventListener('close', () => d.classList.remove('rmdlg', 'rmw'), { once: true });
    abrirDialogo();
  }
  return d;
}
const rmFechar = () => {
  const d = $('#dlg');
  if (d.open) d.close();
};

/* Uma verificação aberta a partir da ficha de um RMM: ao fechá-la (Fechar, ×, Esc, concluir ou apagar o rascunho) volta-se à ficha desse RMM,
   no separador das verificações, em vez de fechar tudo. rmS.fichaAberta = RMM cuja ficha está aberta; rmS.volta = RMM a reabrir. */
$('#dlg').addEventListener('close', () => {
  const v = rmS.volta;
  rmS.volta = null;
  rmS.fichaAberta = null;
  if (v) setTimeout(() => ((rmS.eqTab = 'cals'), rmA.eqAbrir({ id: v, keep: 1 })), 0);
});

// ---------------------------------------------------------------- eventos (uma só vez, para todo o RMM)
const rmA = {}; // ações: botões com data-rm="nome"
const rmI = {}; // escrita: campos com data-rmi="nome"
const rmC = {}; // escolhas: listas/caixas com data-rmc="nome"
document.addEventListener('click', ev => {
  const t = ev.target.closest('[data-rm]');
  if (!t || !rmA[t.dataset.rm]) return;
  if (t.tagName === 'A' && !t.hasAttribute('download')) ev.preventDefault();
  Promise.resolve(rmA[t.dataset.rm](t.dataset, t, ev)).catch(x => toast(x.message || String(x), 'erro'));
});
document.addEventListener('input', ev => {
  const t = ev.target;
  if (t.dataset && t.dataset.rmi && rmI[t.dataset.rmi]) rmI[t.dataset.rmi](t);
});
document.addEventListener('change', ev => {
  const t = ev.target;
  if (t.dataset && t.dataset.rmc && rmC[t.dataset.rmc]) Promise.resolve(rmC[t.dataset.rmc](t)).catch(x => toast(x.message || String(x), 'erro'));
});

// ---------------------------------------------------------------- ordenar clicando nos cabeçalhos
const rmCmp = (a, b) => String(a).localeCompare(String(b), 'pt', { numeric: true, sensitivity: 'base' });
/* ---------- colunas das listas de RMM e de Verificações: a lista padrão (LP) trata do ⚙ Colunas, da seleção e da ordenação.
   Aqui ficam só as definições das colunas (rmColDefs) e o botão de imprimir os selecionados. */
const rmColDefs = {}; // lista -> [{ k, rot, def (visível por omissão), get(x) (valor para ordenar), cel(x) }]
rmA.selImprimir = d => rptImprimirSel('rmm', d.l === 'eq' ? 'rmm_equip' : 'rmm_cal', rmSelIds(d.l));


/** Refaz o ecrã mantendo o cursor num campo de pesquisa. */
function rmRefazerPesquisa(id) {
  render();
  const n = $('#' + id);
  if (n) {
    n.focus();
    n.setSelectionRange(n.value.length, n.value.length);
  }
}

// ---------------------------------------------------------------- aba do RMM
/** Aba «Relatórios»: o desenhador comum (folhas e etiquetas); os modelos iniciais são criados pelo servidor. */
const rmRelV = () => `${rmCab('Relatórios e etiquetas', 'Os seus relatórios e etiquetas do RMM (por exemplo, «Etiqueta de verificação» e «Plano de verificações»). Clique em Gerar para imprimir ou guardar em PDF; Editar para desenhar à sua maneira.')}${rptListaV('rmm')}`;
const rmVistas = () => ({ rm_pn: rmPainel, rm_eq: rmEquipV, rm_cal: rmCalV, rm_cr: rmCritV, rm_rel: rmRelV, rm_ad: rmAdmV });

/** Chamado pelo ecrã principal (navegacao.js) para desenhar a aba do RMM em que se está. */
function vRmm() {
  if (!rmS.d) {
    if (!rmS.carregando) rmCarregar();
    return `<div class="rm-vazio">${e(t('rmm.carregar'))}</div>`;
  }
  if (rmS.vista !== tab) {
    rmS.vista = tab;
    rmCarregar(true); // atualiza em segundo plano e só redesenha se algo mudou
  }
  return (rmVistas()[tab] || rmPainel)();
}
/** Cabeçalho de cada ecrã: título, explicação curta e botões à direita. */
const rmCab = (titulo, sub, botoes) => `<div class="rm-cab"><div><h2>${titulo}</h2>${sub ? `<p class="note">${sub}</p>` : ''}</div><div class="rm-cab-bt">${botoes || ''}</div></div>`;
/** Vai para a lista de RMMs com um filtro já aplicado. */
function rmIrEquip(est, prob) {
  rmFiltrarEq(est, prob);
  tab = 'rm_eq';
  render();
}
rmA.rascunhos = () => ((LP.est.rmm_cal.p = 'Rascunho'), (tab = 'rm_cal'), render());
rmA.filtro = d => (d.est === 'crit' ? ((rmS.crSub = 'crit'), (tab = 'rm_cr'), render()) : rmIrEquip(d.est === 'prob' ? '' : d.est, d.est === 'prob' ? d.prob || 'todos' : ''));

// ---------------------------------------------------------------- PAINEL
function rmPainel() {
  const { equipamentos: EQ, resumo: R } = rmS.d,
    c = R.contagem || {},
    nu = EQ.filter(x => (R.naoUtilizaveis || []).includes(x.id)),
    cartao = (n, t, cls, est, dica) => `<button class="rm-k rm-k-${cls}" data-rm="filtro" data-est="${e(est)}" title="${e(dica || 'Ver estes RMMs')}"><b>${n || 0}</b><span>${t}</span></button>`,
    aviso = EQ.filter(x => ['A vencer', 'Urgente'].includes(x.estado_cal) && x.estado === 'Ativo').sort((a, b) => a.proxima.localeCompare(b.proxima)),
    atencao = nu.slice().sort((a, b) => (a.proxima || '0').localeCompare(b.proxima || '0')),
    linha = x => `<tr class="c" data-rm="eqAbrir" data-id="${x.id}"><td class="rm-cod">${e(x.codigo)}</td><td><b>${e(x.designacao)}</b>${x.detentor ? `<div class="note">${e(x.detentor)}${x.detentor_setor ? ' · ' + e(x.detentor_setor) : ''}</div>` : ''}</td><td>${x.proxima ? fmt(x.proxima) : '—'}<div class="note ${rmClasseDias(x)}">${e(rmPrazo(x))}</div></td><td>${rmBadge(x.estado_cal)}</td></tr>`,
    lista = (l, vazio, max) =>
      l.length
        ? `<div class="tw"><table><thead><tr><th>Código</th><th>RMM</th><th>Validade</th><th>Estado</th></tr></thead><tbody>${l.slice(0, max).map(linha).join('')}</tbody></table></div>${l.length > max ? `<p class="note">A mostrar ${max} de ${l.length}. <a href="#" data-rm="filtro" data-est="${e(l === aviso ? 'A vencer' : 'nu')}">Ver todos</a></p>` : ''}`
        : `<div class="rm-ok">✔ ${vazio}</div>`;
  const partes = [
    ['Em dia', c['Em dia'], 'ok'],
    ['A vencer', (c['A vencer'] || 0) + (c['Urgente'] || 0), 'warn'],
    ['Vencido', c['Vencido'], 'bad'],
    ['Não conforme', c['Não conforme'], 'bad'],
    ['Sem verificação', c['Sem verificação'], 'bad2'],
    ['Outros', (c['Sem periodicidade'] || 0), 'mut']
  ].filter(p => p[1]);
  const tot = R.sujeitos || 1;
  return modelo('rmm/painel', { cabecalho: rmCab('Painel', 'Situação das verificações dos RMMs sujeitos a verificação, a ' + fmt(rmHoje()) + '.', `<a href="/api/rmm/exportar/plano.csv" download><button class="s">Exportar plano (Excel/CSV)</button></a>`), alerta: nu.length ? `<div class="rm-alerta"><div><b>${nu.length} RMM${nu.length > 1 ? 's' : ''} NÃO pode${nu.length > 1 ? 'm' : ''} ser usado${nu.length > 1 ? 's' : ''}</b><br><span>Verificação vencida, resultado não conforme ou ainda sem verificação registada.</span></div><button class="p" data-rm="filtro" data-est="nu">Ver lista</button></div>` : '<div class="rm-ok rm-ok-g">✔ Todos os RMMs sujeitos a verificação podem ser usados.</div>', cartaoSujeitos: cartao(R.sujeitos, 'Sujeitos a verificação', 'acc', '', 'Ver todos os RMMs'), cartaoEmDia: cartao(c['Em dia'], 'Em dia', 'ok', 'Em dia'), cartaoAVencer: cartao((c['A vencer'] || 0) + (c['Urgente'] || 0), 'A vencer em ' + R.avisoDias + ' dias', 'warn', 'A vencer'), cartaoVencidos: cartao(c['Vencido'], 'Vencidos', c['Vencido'] ? 'bad' : 'mut', 'Vencido'), cartaoNaoConformes: cartao(c['Não conforme'], 'Não conformes', c['Não conforme'] ? 'bad' : 'mut', 'Não conforme'), cartaoSemVerif: cartao(c['Sem verificação'], 'Sem verificação', c['Sem verificação'] ? 'sv' : 'mut', 'Sem verificação'), distribuicao: partes.length ? `<div class="rm-dist" role="img" aria-label="Distribuição por estado">${partes.map(p => `<i class="rm-d-${p[2]}" style="flex:${p[1]}" title="${e(p[0])}: ${p[1]}"></i>`).join('')}</div><div class="rm-leg">${partes.map(p => `<span><i class="rm-d-${p[2]}"></i>${e(p[0])} <b>${p[1]}</b> <small>(${Math.round((p[1] * 100) / tot)}%)</small></span>`).join('')}</div>` : '', atencao: lista(atencao, 'Nenhum RMM fora de validade.', 12), dias: R.avisoDias, aviso: lista(aviso, 'Nada a vencer neste prazo.', 12), avisoRascunhos: R.rascunhos ? `<div class="rm-aviso rm-rasc"><span>📝 <b>${R.rascunhos} ${R.rascunhos === 1 ? 'verificação em rascunho' : 'verificações em rascunho'}</b>: só contam para o estado do RMM depois de concluídas e assinadas.</span><button class="s" data-rm="rascunhos">Ver rascunhos</button></div>` : '', padroesRisco: (R.padroesRisco || []).length ? `<section class="rm-risco"><h3>Padrões que afetam outros RMMs</h3><p class="note">Se um padrão vence, os RMMs verificados com ele deixam de poder ser verificados internamente.</p><div class="tw"><table><thead><tr><th>Padrão</th><th>Estado</th><th>Validade</th><th>RMMs afetados</th></tr></thead><tbody>${R.padroesRisco.map(x => `<tr class="c" data-rm="eqAbrir" data-id="${x.id}"><td class="rm-cod">${e(x.codigo)}</td><td><b>${e(x.designacao)}</b><div class="note">${rmBadge(x.estado_cal)}</div></td><td>${x.proxima ? fmt(x.proxima) : '—'}${x.dias != null ? `<div class="note ${x.dias < 0 ? 'bad' : 'warn'}">${x.dias < 0 ? 'há ' + -x.dias + ' dias' : x.dias === 0 ? 'hoje' : 'em ' + x.dias + ' dias'}</div>` : ''}</td><td><b>${x.n}</b></td></tr>`).join('')}</tbody></table></div></section>` : '', qualidadeDados: R.semCriterio || R.semPadrao || R.semPeriodicidade || (R.criteriosRever || []).length ? `<h3>Dados por completar</h3><div class="rm-pend">
   ${R.semCriterio ? `<button class="s" data-rm="filtro" data-est="prob" data-prob="Sem critério de aceitação">${R.semCriterio} sem critério de aceitação</button>` : ''}${R.semPadrao ? `<button class="s" data-rm="filtro" data-est="prob" data-prob="Sem padrão definido">${R.semPadrao} sem padrão definido</button>` : ''}${R.semPeriodicidade ? `<button class="s" data-rm="filtro" data-est="prob" data-prob="Sem periodicidade">${R.semPeriodicidade} sem periodicidade</button>` : ''}${(R.criteriosRever || []).length ? `<button class="s" data-rm="filtro" data-est="crit">${R.criteriosRever.length} critério${R.criteriosRever.length > 1 ? 's' : ''} por rever</button>` : ''}</div>` : '' });
}
