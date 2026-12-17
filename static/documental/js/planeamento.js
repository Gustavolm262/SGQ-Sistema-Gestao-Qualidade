/* build:11 */
/* =====================================================================
   ECRÃ «PLANEAMENTO» — vistas Lista, Calendário e Geral; formulário de tarefa e tarefas periódicas.
   ===================================================================== */

// notificações: lista, nº por ver, ids novos desta visita
let planVista = 'lista',
  calMes = today.slice(0, 7),
  calF = { area: '', resp: '', est: '' }; // filtros do calendário

/** Tarefas que passam nos filtros do calendário (setor, responsável, estado). */
const tarefasCal = () =>
  S.tasks.filter(
    t =>
      (!calF.area || (calF.area === '__v' ? !t.area : t.area === calF.area)) &&
      (!calF.resp || (calF.resp === '__v' ? !t.resp : t.resp === calF.resp)) &&
      (!calF.est || (calF.est === '__pend' ? t.est !== 'Concluída' : calF.est === '__atr' ? emAtraso(t) : t.est === calF.est))
  );

/** Número da semana ISO de uma data (aaaa-mm-dd). */
const semanaISO = iso => {
  const d = new Date(iso + 'T00:00:00Z'),
    dia = (d.getUTCDay() + 6) % 7;
  d.setUTCDate(d.getUTCDate() - dia + 3); // quinta-feira dessa semana
  const a1 = new Date(Date.UTC(d.getUTCFullYear(), 0, 4));
  return 1 + Math.round(((d - a1) / 864e5 - 3 + ((a1.getUTCDay() + 6) % 7)) / 7);
};

/** Barra de filtros do calendário. */
function filtrosCal() {
  const coll = new Intl.Collator('pt', { numeric: true, sensitivity: 'base' });
  const op = (vals, cur, vazio) =>
    `<option value="">${vazio}</option>` + vals.map(v => `<option value="${e(v[0])}"${v[0] === cur ? ' selected' : ''}>${e(v[1])}</option>`).join('');
  const areas = [...new Set(AREAS.map(a => a.nome).concat(S.tasks.map(t => t.area).filter(Boolean)))].sort(coll.compare);
  const resps = [...new Set(S.tasks.map(t => t.resp).filter(Boolean))].sort(coll.compare);
  // o corpo está em documental/html/plan-filtros-cal.html
  return modelo('documental/plan-filtros-cal', {
    optEstado: op([['__pend', 'Pendentes (não concluídas)'], ['__atr', 'Em atraso'], ['Por iniciar', 'Por iniciar'], ['Em curso', 'Em curso'], ['Concluída', 'Concluída']], calF.est, 'Todos os estados'),
    optSetor: op(areas.map(a => [a, a]).concat([['__v', '(sem setor)']]), calF.area, 'Todos os setores'),
    optResp: op(resps.map(a => [a, a]).concat([['__v', '(sem responsável)']]), calF.resp, 'Todos os responsáveis'),
    limparOff: Object.values(calF).some(Boolean) ? '' : ' disabled'
  });
}

/** Texto da coluna «Repetição» de uma tarefa (periodicidade, próxima criação, sino). */
const repTxt = t =>
  [
    t.per ? `${PER[t.per] || e(t.per)} · ${t.prox ? 'próxima ' + fmt(t.prox) : 'dia ' + t.dia}` : '',
    t.serie ? '<span class="tag">automática</span>' : ''
  ]
    .filter(Boolean)
    .join(' ') || '—';

/** Desenha o calendário do mês. */
function vCal() {
  const [y, m] = calMes.split('-').map(Number),
    lead = (new Date(Date.UTC(y, m - 1, 1)).getUTCDay() + 6) % 7,
    nd = new Date(Date.UTC(y, m, 0)).getUTCDate();
  const por = {},
    todas = tarefasCal();
  todas.forEach(t => {
    if (t.prazo) (por[t.prazo] = por[t.prazo] || []).push(t);
  });
  let cel = '';
  const dataDe = n => new Date(Date.UTC(y, m - 1, n)).toISOString().slice(0, 10);
  for (let k = 0; k < Math.ceil((lead + nd) / 7) * 7; k++) {
    const n = k - lead + 1;
    if (k % 7 === 0) {
      /* resumo da semana (segunda a domingo): nº de tarefas e quantas em atraso */
      var semana = [0, 1, 2, 3, 4, 5, 6].flatMap(j => por[dataDe(k - lead + 1 + j)] || []);
      var semIni = dataDe(k - lead + 1);
    }
    if (n < 1 || n > nd) {
      cel += '<div class="cal-d vazio"></div>';
      if (k % 7 === 6) cel += semanaCal(semana, semIni);
      continue;
    }
    const iso = `${calMes}-${String(n).padStart(2, '0')}`,
      L = por[iso] || [];
    const fimSemana = k % 7 === 6;
    cel += `<div class="cal-d${k % 7 > 4 ? ' fim' : ''}${iso === today ? ' hoje' : ''}" data-dia="${iso}" role="button" tabindex="0" aria-label="${n} de ${MESES[m - 1]}: ${L.length} tarefa(s)"><span class="cal-n">${n}</span>${L.slice(
      0,
      3
    )
      .map(
        t =>
          `<span class="cal-t${t.est === 'Concluída' ? ' feita' : t.prazo < today ? ' atr' : ''}"${corArea(t.area) ? ` style="border-left-color:${corArea(t.area)}"` : ''} title="${e(t.tit)}${t.area ? ' · ' + e(t.area) : ''}">${e(t.tit)}</span>`
      )
      .join(
        ''
      )}${L.length > 3 ? `<span class="cal-m">+${L.length - 3} mais</span>` : ''}${L.length ? `<span class="cal-c">${L.length}</span>` : ''}</div>`;
    if (fimSemana) cel += semanaCal(semana, semIni);
  }
  return `<div class="cal">${['seg', 'ter', 'qua', 'qui', 'sex', 'sáb', 'dom'].map(x => `<div class="cal-h">${x}</div>`).join('')}<div class="cal-h cal-sh">semana</div>${cel}</div>`;
}

/** Célula-resumo de uma semana: número da semana, total de tarefas e em atraso. */
function semanaCal(L, ini) {
  const atr = L.filter(emAtraso).length,
    pend = L.filter(t => t.est !== 'Concluída').length;
  return `<div class="cal-s" title="Semana ${semanaISO(ini)}: ${L.length} tarefa(s), ${pend} por concluir${atr ? ', ' + atr + ' em atraso' : ''}"><span class="cal-sn">S${semanaISO(ini)}</span>${L.length ? `<b>${L.length}</b> ${L.length === 1 ? 'tarefa' : 'tarefas'}${pend !== L.length ? `<br><span class="note">${pend} por concluir</span>` : ''}${atr ? `<br><span class="bad">${atr} em atraso</span>` : ''}` : '<span class="note">—</span>'}</div>`;
}

/** Desenha os botões de mês anterior / seguinte / mês atual. */
function navMes() {
  const [y, m] = calMes.split('-').map(Number),
    n = (planVista === 'cal' ? tarefasCal() : S.tasks).filter(t => t.prazo && t.prazo.slice(0, 7) === calMes).length;
  // o corpo está em documental/html/plan-mes.html
  return modelo('documental/plan-mes', {
    mes: `${MESES[m - 1]} de ${y}`,
    contagem: `${n} ${n === 1 ? 'tarefa' : 'tarefas'}`,
    dica: planVista === 'cal' ? ' Clique num dia para ver as tarefas ou criar uma nova.' : '',
    filtros: planVista === 'cal' ? filtrosCal() : ''
  });
}

/** Abre a janela com as tarefas de um dia (e permite criar uma nova nesse dia). */
function diaCal(iso) {
  const ok = new Set(tarefasCal());
  const L = S.tasks.map((t, i) => ({ t, i })).filter(({ t }) => t.prazo === iso && ok.has(t));
  // o corpo da janela está em documental/html/plan-dia.html
  $('#dlg').innerHTML = modelo('documental/plan-dia', {
    dia: fmt(iso),
    conteudo: L.length ? `<div class="tw"><table><tr><th>Tarefa</th><th>Tipo</th><th>Resp.</th><th>Estado</th></tr>${L.map(({ t, i }) => `<tr class="c" data-ti="${i}"><td>${e(t.tit)}</td><td>${e(t.tipo)}</td><td>${e(t.resp) || '—'}</td><td>${e(t.est)}</td></tr>`).join('')}</table></div><p class="note">Clique numa tarefa para a abrir.</p>` : '<p class="note">Sem tarefas neste dia.</p>'
  });
  abrirDialogo();
  $('#cx').onclick = () => $('#dlg').close();
  $('#dn').onclick = () => {
    $('#dlg').close();
    editTask(-1, iso);
  };
  $('#dlg')
    .querySelectorAll('tr[data-ti]')
    .forEach(
      r =>
        (r.onclick = () => {
          $('#dlg').close();
          editTask(+r.dataset.ti);
        })
    );
}

/** Códigos dos documentos ligados à tarefa (podem ser vários; guardam-se separados por «; »). */
const docsDe = t => (t.docs && t.docs.length ? t.docs : String(t.doc || '').split(';').map(x => x.trim()).filter(Boolean));

/** True se a tarefa não está concluída e o prazo já passou. */
const emAtraso = t => t.est !== 'Concluída' && !!t.prazo && t.prazo < today;

/** Origem de uma tarefa: Manual, Periódica (original) ou Automática (criada pela repetição). */
const origemT = t =>
  t.serie ? 'Automática (criada pela repetição)' : t.per ? 'Periódica (original)' : 'Manual';

/* ---------- Lista de tarefas: uma só lista no desenho padrão (LP), com abas Pendentes · Em atraso · Periódicas · Concluídas · Todas ---------- */
const vazioT = v => (v === '' || v == null ? '__v' : v);
const tarefaVal = {
  tipo: t => t.tipo || '',
  area: t => t.area || '',
  resp: t => t.resp || '',
  doc: t => docsDe(t).join(', '),
  est: t => t.est || ''
};
/** Opções de um seletor da lista: valores existentes (ordenados) + «(sem …)» quando há tarefas sem valor. */
const opcoesTarefa = (k, extra) => base => {
  const coll = new Intl.Collator('pt', { numeric: true, sensitivity: 'base' });
  let vals = k === 'doc' ? base.flatMap(docsDe) : base.map(t => t[k]).filter(Boolean);
  if (k === 'area') vals = vals.concat(AREAS.map(a => a.nome));
  const L = [...new Set(vals)].sort(coll.compare).map(v => [v, v]);
  return L.concat(extra ? [['__v', extra]] : []);
};
const testeTarefa = k => (t, v) => (v === '__v' ? !(k === 'doc' ? docsDe(t).length : t[k]) : k === 'doc' ? docsDe(t).includes(v) : t[k] === v);
const ordemTarefas = L => {
  const p = LP.est.plan.p,
    conc = p === 'conc';
  L.sort((a, b) => {
    if (!conc) {
      const x = emAtraso(a) ? 0 : 1,
        y = emAtraso(b) ? 0 : 1;
      if (x !== y) return x - y; // em atraso sempre primeiro
    }
    const x = a.prazo || (conc ? '0000' : '9999'),
      y = b.prazo || (conc ? '0000' : '9999');
    return conc ? (x < y ? 1 : x > y ? -1 : 0) : x < y ? -1 : x > y ? 1 : 0; // concluídas: mais recentes primeiro
  });
};
const celTarefa = {
  tit: t => `${e(t.tit)}${t.files && t.files.length ? ` <span class="note" title="${t.files.length} anexo(s)">📎${t.files.length}</span>` : ''}${t.nc ? ` <span class="note" title="${t.nc} comentário(s)">💬${t.nc}</span>` : ''}`
};
LP.criar({
  id: 'plan',
  ensina: { titulo: 'Ainda não há tarefas', texto: 'As tarefas são o que há a fazer sobre os documentos e processos: têm responsável, prazo e estado, e avisam quando atrasam. Crie a primeira tarefa ou importe-as de uma folha.', novo: '#nt' },
  pg: 'plan',
  nome: 'Planeamento_tarefas',
  un: 'tarefas',
  un1: 'tarefa',
  busca: 'Pesquisar (tarefa, tipo, setor, documento, responsável)…',
  base: () => S.tasks,
  chave: t => t.id,
  pesq: t => [t.tit, t.tipo, t.area, t.doc, t.resp].join(' '),
  abrir: t => editTask(S.tasks.indexOf(t)),
  classe: t => (emAtraso(t) ? 'atr' : ''),
  acoes: () => `${podeEditar('plan') && podeFlag('planCriar') ? '<button class="p" id="nt">Nova tarefa</button>' : ''}${typeof botaoImportar === 'function' ? botaoImportar('tarefas') : ''}`,
  selExtra: () => (podeEditar('plan') ? '<button class="s" data-massa="plan">✎ Alterar campos…</button>' : ''),
  vazio: f => (f ? 'Nenhuma tarefa corresponde à pesquisa ou aos filtros.' : 'Sem tarefas nesta aba.'),
  pilulas: [
    ['pend', 'Pendentes', t => t.est !== 'Concluída'],
    ['atr', 'Em atraso', emAtraso],
    ['per', 'Periódicas (60 dias)', t => !!t.serie && t.est !== 'Concluída' && t.prazo >= today && t.prazo <= add(60)],
    ['conc', 'Concluídas', t => t.est === 'Concluída'],
    ['todas', 'Todas', () => true]
  ],
  filtros: [
    { k: 'tipo', todos: 'Todos os tipos', opcoes: b => opcoesTarefa('tipo')(b), teste: testeTarefa('tipo') },
    { k: 'area', todos: 'Todos os setores', opcoes: b => opcoesTarefa('area', '(sem setor)')(b), teste: testeTarefa('area') },
    { k: 'resp', todos: 'Todos os responsáveis', opcoes: b => opcoesTarefa('resp', '(sem responsável)')(b), teste: testeTarefa('resp') },
    { k: 'doc', todos: 'Todos os documentos', opcoes: b => opcoesTarefa('doc', '(sem documento)')(b), teste: testeTarefa('doc') },
    { k: 'est', todos: 'Todos os estados', opcoes: () => ['Por iniciar', 'Em curso', 'Concluída'].map(v => [v, v]), teste: (t, v) => t.est === v },
    { k: 'orig', todos: 'Todas as origens', opcoes: () => ['Manual', 'Periódica (original)', 'Automática (criada pela repetição)'].map(v => [v, v]), teste: (t, v) => origemT(t) === v }
  ],
  extras: [{ k: 'semprazo', rot: 'Sem prazo', teste: t => !t.prazo }],
  periodo: { rot: 'Prazo', valor: t => t.prazo || '' },
  periodoMes: true,
  semPeriodo: ['todas'],
  periodoAviso: 'abre no mês atual (apague as datas para ver tudo). As datas filtram só Pendentes, Em atraso, Periódicas e Concluídas, pelo prazo; «Todas» mostra tudo.',
  pilulasFiltradas: true, // a contagem de cada aba (Pendentes, Em atraso…) respeita as datas, a pesquisa e os seletores
  ordem: ordemTarefas,
  colunas: {
    tit: { rot: 'Tarefa', v: t => t.tit || '', cel: celTarefa.tit },
    tipo: { rot: 'Tipo', v: t => t.tipo || '', cel: t => e(t.tipo) },
    area: { rot: 'Setor', v: t => t.area || '', cel: t => (t.area ? tagArea(t.area) : '—') },
    doc: { rot: 'Documento', v: t => docsDe(t).join(', '), cel: t => e(docsDe(t).join(', ')) || '—' },
    resp: { rot: 'Responsável', v: t => t.resp || '', cel: t => e(t.resp) || '—' },
    prazo: { rot: 'Prazo', v: t => t.prazo || '', cel: t => fmt(t.prazo) },
    est: { rot: 'Estado', v: t => t.est || '', cel: t => `${e(t.est)}${emAtraso(t) ? ' <span class="tag">em atraso</span>' : ''}` },
    rep: { rot: 'Repetição', v: t => origemT(t), cel: t => repTxt(t) },
    origem: { rot: 'Origem', v: t => origemT(t), cel: t => e(origemT(t)) },
    anexos: { rot: 'Anexos', v: t => (t.files || []).length, cel: t => (t.files || []).length || '—' }
  },
  defeito: ['tit', 'tipo', 'area', 'doc', 'resp', 'prazo', 'est', 'rep'],
  fixa: 'tit'
});
/** Abre a lista de tarefas já filtrada (usado pelos números do painel, dos indicadores e da capa). est: '__atr' | '__pend' | estado; f: { area|resp|tipo|doc: valor }. */
function planFiltrar({ est = '', f = {} } = {}) {
  const aba = { __atr: 'atr', __pend: 'pend', Concluída: 'conc' }[est] || 'todas',
    F = { ...f };
  if (est && !['__atr', '__pend', 'Concluída'].includes(est)) F.est = est;
  planVista = 'lista';
  Object.assign(LP.est.plan, { p: aba, q: '', f: F, x: {}, de: '', ate: '' });
  LP.est.plan.sel.clear();
}

/** Desenha a aba Planeamento (botões de vista + a vista escolhida + revisões automáticas). */
function vPlan() {
  // tarefas periódicas já criadas, nos próximos 60 dias
  const auto = S.tasks
    .map((t, i) => ({ t, i }))
    .filter(({ t }) => t.serie && t.est !== 'Concluída' && t.prazo >= today && t.prazo <= add(60))
    .map(({ t, i }) => ({
      tit: `${e(t.tit)}${t.doc ? ' (' + e(docsDe(t).join(', ')) + ')' : ''} <span class="tag">tarefa periódica</span>`,
      resp: t.resp,
      data: t.prazo,
      cls: '',
      i
    }))
    .sort((x, y) => (x.data > y.data ? 1 : x.data < y.data ? -1 : 0));
  // o corpo da página está em documental/html/planeamento.html
  return modelo('documental/planeamento', {
    botoes: `${planVista === 'lista' ? '' : `${podeFlag('planCriar') ? '<button class="p" id="nt">Nova tarefa</button>' : ''}${botaoImportar('tarefas')}`}<span class="sp"></span><button class="${planVista === 'lista' ? 'p' : 's'}" id="pv-lista">Lista</button><button class="${planVista === 'cal' ? 'p' : 's'}" id="pv-cal">Calendário</button><button class="${planVista === 'painel' ? 'p' : 's'}" id="pv-painel">Por área</button>`,
    vista: planVista === 'painel' ? vPainelPlan() : planVista === 'cal' ? navMes() + vCal() : LP.corpo('plan'),
    periodicas: planVista === 'lista' ? '' : modelo('documental/plan-periodicas', { linhas: auto.map(x => `<tr${x.i >= 0 ? ` class="c" data-t="${x.i}"` : ''}><td>${x.tit}</td><td>${e(x.resp)}</td><td class="${x.cls}">${fmt(x.data)}</td></tr>`).join('') || '<tr><td colspan="3" class="note">Sem revisões nos próximos 60 dias.</td></tr>' })
  });
}

/** Formulário de criar/editar uma tarefa (inclui periodicidade e apagar com confirmação). */
function editTask(i, dtIni) {
  if (i < 0 && !podeEditar('plan')) return;
  dlgMod = 'plan';
  const t =
    i < 0
      ? {
          id: 'T' + Date.now(),
          tit: '',
          tipo: 'Revisão de documento',
          doc: '',
          area: '',
          docs: [],
          resp: '',
          prazo: dtIni || '',
          est: 'Por iniciar',
          notif: true,
          per: '',
          dataAuto: ''
        }
      : S.tasks[i];
  // o corpo da janela está em documental/html/tarefa-form.html
  $('#dlg').innerHTML = modelo('documental/tarefa-form', {
    titulo: i < 0 ? 'Nova tarefa' : 'Editar tarefa',
    camposTarefa: `${fld('Tarefa *', 'b1', t.tit, 'text', 'w')}
 ${sel('Tipo', 'b2', t.tipo, so(TIPOS_TAREFA))}
 ${sel('Setor', 'b10', t.area || '', [['', '— nenhum —']].concat(so(areasParaEscolha(t.area || '', 'doc'))))}`,
    camposResponsavel: `${selResp('Responsável', 'b4', t)}${fld('Prazo', 'b5', t.prazo, 'date')}
 ${sel('Estado', 'b6', t.est, so(ESTADOS_TAREFA))}
 ${sel('Periodicidade (criação automática)', 'b9', t.per || '', [['', '— não repetir —']].concat(Object.entries(PER)))}`,
    comentarios: i < 0 ? '<span class="note">Grave a tarefa para poder comentar.</span>' : '<span class="note">A carregar…</span>',
    novoComentario: i < 0 ? '' : '<div class="cm-novo"><textarea id="tct" rows="2" maxlength="2000" placeholder="Escreva um comentário (ex.: aguardando retorno do fornecedor)…"></textarea><button type="button" class="s" id="tcb">Comentar</button></div>',
    serie: t.serie ? '<p class="note">Esta tarefa foi criada automaticamente a partir de uma tarefa periódica.</p>' : '',
    auditoria: i < 0 ? '' : `<p class="note">${aud(t)}</p>`,
    apagar: (i < 0 ? '' : emfBt('doc')) + (i < 0 || !(U.papel === 'admin' || U.permissoes?.planApagar) ? '' : '<button class="s" id="dl">Apagar</button>')
  });
  abrirDialogo();
  /* documentos ligados: escolher na lista acrescenta; o × retira */
  let dsel = docsDe(t).slice();
  const desenharDocs = () => {
    const livres = S.docs.filter(d => !dsel.includes(d.cod));
    $('#b3').innerHTML =
      '<option value="">— acrescentar documento… —</option>' +
      livres.map(d => `<option value="${e(d.cod)}">${e(d.cod)} – ${e(d.tit)}</option>`).join('');
    $('#b3chips').innerHTML = dsel.length
      ? dsel.map(c => {
          const d = S.docs.find(x => x.cod === c);
          return `<span class="tag chip" title="${e(d ? d.tit + ' — clique para ver o documento' : '')}"><a href="#" class="chip-ver" data-c="${e(c)}" style="color:inherit;text-decoration:underline">${e(c)}</a> <button type="button" class="chip-x" data-c="${e(c)}" aria-label="Retirar ${e(c)}">×</button></span>`;
        }).join(' ')
      : '<span class="note">Nenhum documento ligado.</span>';
    /* ficheiros dos documentos ligados: ver na tela (PDF e imagens) e descarregar */
    const pode = !semAcesso('docs');
    $('#b3files').innerHTML = dsel.length
      ? dsel
          .map(c => {
            const d = S.docs.find(x => x.cod === c),
              fs = (d && d.files) || [];
            return `<div class="fv" style="margin-top:6px"><b>${e(c)}</b>${d ? ' – ' + e(d.tit) : ' <span class="note">(documento não encontrado)</span>'}${d && d.ver ? ` <span class="note">· versão ${e(d.ver)}</span>` : ''}${
              !pode
                ? ' <span class="note">(sem acesso à Gestão documental para ver os ficheiros)</span>'
                : d && !d._fichCarregados
                  ? ' <span class="note">· a carregar os anexos…</span>'
                  : fs.length
                    ? fs
                        .map(
                          f =>
                            `<div style="margin-left:14px">${icoFicheiro(f.name)} <a href="${e(f.url)}" data-prev="1" data-nome="${e(f.name)}" target="_blank" rel="noopener">${previsivel(f.name) ? 'Ver' : 'Abrir'}: ${e(f.name)}</a> · <a href="${e(f.url)}" download="${e(f.name)}">Descarregar</a></div>`
                        )
                        .join('')
                    : ' <span class="note">· sem ficheiro anexado</span>'
            }</div>`;
          })
          .join('')
      : '';
    // os anexos de cada documento ligado só se leem aqui (ver carregarFichDoc em documentos.js); ao chegarem, volta a desenhar
    if (pode) {
      const faltam = dsel.map(c => S.docs.find(x => x.cod === c)).filter(d => d && !d._fichCarregados);
      if (faltam.length) Promise.all(faltam.map(d => carregarFichDoc(d))).then(desenharDocs);
    }
    $('#b3chips').querySelectorAll('.chip-ver').forEach(a => {
      a.onclick = async ev => {
        ev.preventDefault();
        const d = S.docs.find(x => x.cod === a.dataset.c);
        if (semAcesso('docs')) return toast('Sem acesso à Gestão documental para ver os ficheiros.', 'erro');
        await carregarFichDoc(d);
        const fs = (d && d.files) || [];
        if (!fs.length) return toast('Este documento não tem ficheiro anexado.', 'erro');
        const pv = fs.filter(f => previsivel(f.name));
        if (pv.length) return verAnexo(pv.map(f => ({ url: f.url, nome: f.name })), 0);
        location.href = fs[0].url; // tipos que o navegador não mostra (Word, Excel…): descarrega
      };
    });
    $('#b3chips').querySelectorAll('.chip-x').forEach(b => {
      b.onclick = () => {
        dsel = dsel.filter(c => c !== b.dataset.c);
        desenharDocs();
      };
    });
  };
  $('#b3').onchange = () => {
    if ($('#b3').value) dsel.push($('#b3').value);
    desenharDocs();
  };
  desenharDocs();
  $('#cx').onclick = () => $('#dlg').close();
  const rep = () => {
    const per = $('#b9').value,
      d = $('#b5').value;
    const dia = d ? +d.slice(8, 10) : 0;
    $('#nrep').textContent = per
      ? d
        ? `Esta tarefa fica com o prazo de ${fmt(d)}. ${{ mensal: 'Todos os meses', trimestral: 'De 3 em 3 meses', semestral: 'De 6 em 6 meses', anual: 'Todos os anos' }[per]} é criada automaticamente uma nova tarefa no dia 1 do mês, com prazo no dia ${dia} (nos meses mais curtos, no último dia).${t.prox && t.per === per ? ' Próxima criação: ' + fmt(t.prox) + '.' : ''}${t.per && (per !== t.per || d !== t.prazo) ? ' Ao guardar, as cópias futuras ainda por iniciar e sem alterações são substituídas pelas do novo calendário (não ficam repetidas).' : ''}`
        : 'Indique o prazo: as tarefas repetidas mantêm o dia do prazo e são criadas no dia 1 do mês.'
      : '';
  };
  /* anexos da tarefa: os novos seguem depois de gravar a tarefa; os removidos são apagados ao gravar */
  const curF = (t.files || []).slice(),
    pendF = [],
    rmF = [];
  const desenharAnexos = () => {
    $('#tfl').innerHTML =
      curF
        .map(
          (f, k) =>
            `<div class="fv"><span class="fic">${icoFicheiro(f.name)}</span> <a href="${e(f.url)}" data-prev="1" data-nome="${e(f.name)}" target="_blank" rel="noopener">${e(f.name)}</a> <span class="note">${f.por ? e(f.por) + ' · ' + dt(f.em) : ''}</span> <button type="button" class="s" data-k="${k}" style="padding:2px 8px">Remover</button></div>`
        )
        .join('') +
        pendF
          .map(
            (f, k) =>
              `<div>${e(f.name)} <span class="note">(será anexado ao guardar)</span> <button type="button" class="s" data-p="${k}" style="padding:2px 8px">Remover</button></div>`
          )
          .join('') || '<span class="note">Sem anexos.</span>';
    $('#tfl')
      .querySelectorAll('button')
      .forEach(b => {
        b.onclick = () => {
          if (b.dataset.p !== undefined) pendF.splice(+b.dataset.p, 1);
          else rmF.push(curF.splice(+b.dataset.k, 1)[0].id);
          desenharAnexos();
        };
      });
  };
  desenharAnexos();
  /* comentários: gravam-se logo (não esperam pelo botão Guardar) */
  const desenharComentarios = lista => {
    $('#tcm').innerHTML =
      lista
        .map(
          c =>
            `<div class="cm"><div class="note"><b>${e(c.nome)}</b> · ${dt(c.em)}${U.papel === 'admin' || c.por === U.username ? ` <button type="button" class="s" data-cd="${c.id}" style="padding:1px 6px">Apagar</button>` : ''}</div><div class="cm-t">${e(c.texto)}</div></div>`
        )
        .join('') || '<span class="note">Sem comentários.</span>';
    $('#tcm')
      .querySelectorAll('button[data-cd]')
      .forEach(
        b =>
          (b.onclick = async () => {
            if (!(await confirmar('Apagar este comentário?', { ok: 'Apagar' }))) return;
            try {
              desenharComentarios(await (await api('/api/tarefa-comentarios/' + b.dataset.cd, { method: 'DELETE' })).json());
            } catch (z) {
              alert('Erro: ' + z.message);
            }
          })
      );
  };
  if (i >= 0) {
    api('/api/tarefa-comentarios?tarefa=' + encodeURIComponent(t.id))
      .then(r => r.json())
      .then(desenharComentarios)
      .catch(z => ($('#tcm').innerHTML = `<span class="note">${e(z.message)}</span>`));
    $('#tcb').onclick = async () => {
      const txt = $('#tct').value.trim();
      if (!txt) return;
      try {
        const r = await api('/api/tarefa-comentarios', { method: 'POST', body: JSON.stringify({ tarefa: t.id, texto: txt }) });
        $('#tct').value = '';
        t.nc = (t.nc || 0) + 1;
        desenharComentarios(await r.json());
      } catch (z) {
        alert('Erro ao comentar: ' + z.message);
      }
    };
  }
  $('#tfu').onchange = x => {
    [...x.target.files].forEach(f => pendF.push(f));
    x.target.value = '';
    desenharAnexos();
  };
  /* ao escolher o responsável, o setor dele é sugerido (só se a tarefa ainda não tiver setor) */
  $('#b4').addEventListener('change', () => {
    const v = $('#b4').value;
    const p = v[0] === 'p' ? P.find(q => 'p' + q.id === v) : null;
    if (p && p.area && !$('#b10').value && [...$('#b10').options].some(o => o.value === p.area)) $('#b10').value = p.area;
  });
  $('#b9').onchange = rep;
  $('#b5').onchange = rep;
  $('#b5').oninput = rep;
  rep();
  if ($('#dl'))
    $('#dl').onclick = async () => {
      /* tarefa periódica: apagar esta apaga também as seguintes da série (as anteriores ficam) */
      const serie = t.per ? t.id : t.serie;
      const seguintes = serie && t.prazo ? S.tasks.filter(x => x !== t && (x.id === serie || x.serie === serie) && x.prazo && x.prazo >= t.prazo) : [];
      const aviso = serie
        ? '\n\nEsta tarefa faz parte de uma série periódica: serão apagadas também as ' + seguintes.length +
          ' tarefas seguintes (de ' + (t.prazo ? fmt(t.prazo) : 'esta data') + ' em diante) e a criação automática termina. As anteriores mantêm-se.'
        : '';
      if (
        !(await confirmar(
          'Tem a certeza de que quer apagar a tarefa «' + t.tit + '»?' + aviso +
            '\n\nEsta ação não pode ser desfeita e os administradores serão notificados.', { ok: 'Apagar' }
        ))
      )
        return;
      S.tasks = S.tasks.filter(x => x !== t && !seguintes.includes(x));
      save();
      $('#dlg').close();
      render();
    };
  $('#sv').onclick = () => {
    const v = k => $('#' + k).value.trim();
    if (!v('b1')) {
      alert('Indique a tarefa.');
      return;
    }
    if ($('#b9').value && !$('#b5').value) {
      alert('Indique o prazo: as tarefas repetidas mantêm o dia do prazo.');
      return;
    }
    Object.assign(t, { tit: v('b1'), tipo: v('b2'), area: $('#b10').value, docs: dsel.slice(), doc: dsel.join('; '), prazo: v('b5'), est: v('b6') });
    lerResp('b4', t);
    t.notif = true; // avisos sempre ativos
    t.per = $('#b9').value;
    t.dataAuto = '';
    t.files = curF;
    if (i < 0) S.tasks.push(t);
    save().then(async ok => {
      if (!ok || (!rmF.length && !pendF.length)) return;
      try {
        for (const id of rmF) await api('/api/tarefa-ficheiros/' + id, { method: 'DELETE' });
        for (const f of pendF)
          await api(
            '/api/tarefa-ficheiros?tarefa=' + encodeURIComponent(t.id) + '&nome=' + encodeURIComponent(f.name) + '&tipo=' + encodeURIComponent(f.type || ''),
            { method: 'POST', body: f }
          );
      } catch (z) {
        alert('Erro nos anexos: ' + z.message);
      }
      await load();
    });
    $('#dlg').close();
    render();
  };
}

/** Planeamento: vistas Lista/Calendário/Geral, filtros, ordenação, navegação por mês e abrir tarefas. Chamada por bind() depois de cada render(). */
function ligarPlaneamento() {
  const q = s => $(s);
  if (q('#nt')) q('#nt').onclick = () => editTask(-1);
  if (q('#pv-cal'))
    q('#pv-cal').onclick = () => {
      planVista = 'cal';
      render();
    };
  if (q('#pv-lista'))
    q('#pv-lista').onclick = () => {
      planVista = 'lista';
      render();
    };
  ligarPainelPlan();
  if (q('#pv-painel'))
    q('#pv-painel').onclick = () => {
      planVista = 'painel';
      render();
    };
  const mv = n => {
    const [y, m] = calMes.split('-').map(Number),
      d = new Date(Date.UTC(y, m - 1 + n, 1));
    calMes = d.getUTCFullYear() + '-' + String(d.getUTCMonth() + 1).padStart(2, '0');
    render();
  };
  if (q('#cm-prev')) q('#cm-prev').onclick = () => mv(-1);
  if (q('#cm-next')) q('#cm-next').onclick = () => mv(1);
  if (q('#cm-hoje'))
    q('#cm-hoje').onclick = () => {
      calMes = today.slice(0, 7);
      render();
    };
  document.querySelectorAll('select[data-cf]').forEach(
    sl =>
      (sl.onchange = () => {
        calF[sl.dataset.cf] = sl.value;
        render();
      })
  );
  if (q('#cf-limpar'))
    q('#cf-limpar').onclick = () => {
      calF = { area: '', resp: '', est: '' };
      render();
    };
  document.querySelectorAll('.cal-d[data-dia]').forEach(c => {
    c.onclick = () => diaCal(c.dataset.dia);
    c.onkeydown = ev => {
      if (ev.key === 'Enter' || ev.key === ' ') {
        ev.preventDefault();
        diaCal(c.dataset.dia);
      }
    };
  });
  document.querySelectorAll('tr[data-t]').forEach(r => (r.onclick = () => editTask(+r.dataset.t)));
}
