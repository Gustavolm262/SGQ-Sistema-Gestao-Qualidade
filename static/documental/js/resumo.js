/* build:5 */
/* =====================================================================
   ECRÃ «RESUMO» — visão geral: cartões por norma, revisões e tarefas em atraso.
   ===================================================================== */

/** Estado vazio amigável: ícone, frase e (opcional) um botão de atalho. */
const vazioUI = (msg, ok = false, botao = '', go = '') =>
  `<div class="vazio"><span class="vz-i${ok ? ' ok' : ''}">${ok ? '✓' : '○'}</span><p>${msg}</p>${botao ? `<button type="button" class="s" data-vz="${go}">${botao}</button>` : ''}</div>`;

/** Gráfico de barras horizontais simples: itens = [{ l: texto, v: número, cls: classe de cor, d: dados do clique }]. */
function barrasH(titulo, itens, vazio) {
  const max = Math.max(1, ...itens.map(x => x.v));
  return `<div class="ind"><h3>${titulo}</h3>${
    itens.length
      ? itens
          .map(
            x =>
              `<div class="brh${x.d ? ' c' : ''}"${x.d ? ` data-ind="${e(x.d)}"` : ''}><span class="brl" title="${e(x.l)}">${e(x.l)}</span><span class="brb"><i class="${x.cls || ''}" style="width:${Math.max(2, Math.round((100 * x.v) / max))}%"></i></span><b>${x.v}</b></div>`
          )
          .join('')
      : vazio || '<p class="note">Sem dados.</p>'
  }</div>`;
}

/** Números principais do Resumo (clicáveis) e gráficos por setor, responsável e estado de documento. */
function indicadoresResumo() {
  const cont = (L, f) => {
    const m = new Map();
    L.forEach(t => m.set(f(t), (m.get(f(t)) || 0) + 1));
    return [...m.entries()].sort((a, b) => b[1] - a[1] || String(a[0]).localeCompare(String(b[0]), 'pt'));
  };
  const atr = S.tasks.filter(emAtraso),
    pend = S.tasks.filter(t => t.est !== 'Concluída');
  const porArea = cont(atr, t => t.area || '').map(([k, v]) => ({ l: k || '(sem setor)', v, cls: 'bad', d: 'area|' + (k || '__v') + '|__atr' }));
  const porResp = cont(pend, t => t.resp || '')
    .slice(0, 10)
    .map(([k, v]) => ({ l: k || '(sem responsável)', v, d: 'resp|' + (k || '__v') + '|' }));
  const porEstado = cont(S.docs.filter(d => d.est !== 'Obsoleto'), d => d.est || '(sem estado)').map(([k, v]) => ({ l: k, v, d: k === '(sem estado)' ? '' : 'doc|' + k }));
  return `<div class="inds">${barrasH('Tarefas em atraso por setor', porArea, vazioUI('Nenhuma tarefa em atraso. Tudo em dia.', true))}${barrasH('Tarefas pendentes por responsável', porResp, vazioUI('Sem tarefas pendentes.', false, 'Nova tarefa', 'tarefa'))}${barrasH('Documentos por estado', porEstado, vazioUI('Ainda não há documentos.', false, 'Novo documento', 'doc'))}</div>
 <p class="note">Clique numa barra para ver as tarefas na vista Geral do Planeamento, ou os documentos desse estado.</p>`;
}

/** Lista curta de tarefas (clicáveis) para o Resumo. */
function listaTarefasResumo(titulo, L, vazio) {
  return `<div class="ind"><h3>${titulo}</h3>${
    L.length
      ? `<div class="lt">${L.slice(0, 8)
          .map(
            ({ t, i }) =>
              `<div class="lt-i c" data-t="${i}"><span class="lt-n">${e(t.tit)}</span><span class="note">${e(t.resp) || '(sem responsável)'}</span><span class="${emAtraso(t) ? 'bad' : 'note'}">${fmt(t.prazo)}</span></div>`
          )
          .join('')}${L.length > 8 ? `<p class="note">+ ${L.length - 8} na vista Geral do Planeamento.</p>` : ''}</div>`
      : vazio
  }</div>`;
}

/** Cartão «Revisões a fazer»: vencidas e a vencer nos próximos 30 dias (só para quem vê Documentos). */
function cartaoRevisoes() {
  if (!podeVer('docs')) return '';
  const L = S.docs
    .map((d, i) => ({ d, i }))
    .filter(({ d }) => d.est !== 'Obsoleto' && d.rev && d.rev <= add(30))
    .sort((a, b) => (a.d.rev > b.d.rev ? 1 : -1));
  const venc = L.filter(({ d }) => d.rev < today).length;
  return `<div class="ind" data-rev-card><h3>Revisões a fazer${venc ? ` <span class="bad">· ${venc} vencida${venc > 1 ? 's' : ''}</span>` : ''}</h3>${
    L.length
      ? `<div class="lt">${L.slice(0, 8)
          .map(
            ({ d, i }) =>
              `<div class="lt-i c" data-rd="${i}"><span class="lt-n">${e(d.cod)} · ${e(d.tit)}</span><span class="note">${e(d.resp) || '(sem responsável)'}</span><span class="${d.rev < today ? 'bad' : 'warn'}">${fmt(d.rev)}${d.rev < today ? ' · vencida' : ''}</span></div>`
          )
          .join('')}${L.length > 8 ? `<p class="note">+ ${L.length - 8} na lista de Documentos (coluna Revisão).</p>` : ''}</div>`
      : vazioUI('Nenhuma revisão vencida nem a vencer nos próximos 30 dias.', true)
  }</div>`;
}

/** Cartão «Documentos para ler»: documentos que exigem confirmação de leitura e que esta pessoa ainda não confirmou. Preenche-se depois do desenho. */
function cartaoLeituras() {
  return podeVer('docs') && S.docs.some(d => d.lei && d.est !== 'Obsoleto') ? '<div class="ind" id="rs-leit"><h3>Documentos para ler</h3><p class="note">A carregar…</p></div>' : '';
}
async function leiturasResumo() {
  const el = $('#rs-leit');
  if (!el) return;
  try {
    const L = (await (await api('/api/docver/pendentes')).json()).pendentes;
    if (!$('#rs-leit')) return;
    el.innerHTML = `<h3>Documentos para ler${L.length ? ` <span class="warn">· ${L.length}</span>` : ''}</h3>${
      L.length
        ? `<div class="lt">${L.slice(0, 8)
            .map(x => `<div class="lt-i c" data-rl="${e(x.id)}"><span class="lt-n">${e(x.cod)} · ${e(x.tit)}</span><span class="note">versão ${e(x.ver) || '—'}</span><span class="warn">por ler</span></div>`)
            .join('')}${L.length > 8 ? `<p class="note">+ ${L.length - 8} por ler.</p>` : ''}</div>`
        : vazioUI('Leu tudo o que lhe foi pedido.', true)
    }`;
    el.querySelectorAll('[data-rl]').forEach(r => (r.onclick = () => {
      const k = S.docs.findIndex(d => d.id === r.dataset.rl);
      if (k >= 0) editDoc(k);
    }));
  } catch (x) {
    el.innerHTML = `<h3>Documentos para ler</h3><p class="bad">${e(x.message)}</p>`;
  }
}

/** Desenha a aba Resumo. */
function vResumo() {
  const cards = NK()
    .map(n => {
      const rs = REQ.filter(r => r.n === n),
        ok = rs.filter(r => cov(r.id).length).length,
        p = rs.length ? Math.round((100 * ok) / rs.length) : 0,
        sem = rs.length - ok;
      return `<div class="k c" data-n="${n}" style="--nc:${corNorma(n)}"><div class="k-t"><b>${e(N[n])}</b><span class="pct ${semaforo(p)}">${p}%</span></div><div class="m"><i class="${semaforo(p)}" style="width:${p}%"></i></div><span class="note">${ok} de ${rs.length} com documento<br>${sem} sem documento · ${rs.filter(r => !cov(r.id).length && pla(r.id).length).length} a criar</span></div>`;
    })
    .join('');
  const docsVig = S.docs.filter(d => d.est === 'Em vigor').length,
    pend = S.tasks.filter(t => t.est !== 'Concluída').length,
    atr = S.tasks.filter(emAtraso).length,
    cobertos = REQ.filter(r => cov(r.id).length).length,
    sem = REQ.length - cobertos,
    pct = REQ.length ? Math.round((100 * cobertos) / REQ.length) : 0;
  const tile = (n, l, cls, go) => `<button type="button" class="tile c" data-go="${go}" title="Ver"><b class="${cls || ''}">${n}</b><span>${l}</span></button>`;
  const estado = atr || sem ? 'Atenção' : 'Tudo em dia';
  const tl = S.tasks.filter(emAtraso);
  const idx = S.tasks.map((t, i) => ({ t, i }));
  const prox = idx
    .filter(({ t }) => t.est !== 'Concluída' && t.prazo && t.prazo >= today && t.prazo <= add(7))
    .sort((x, y) => (x.t.prazo > y.t.prazo ? 1 : -1));
  const minhas = U && U.pessoaId ? idx.filter(({ t }) => t.est !== 'Concluída' && t.respId === U.pessoaId).sort((x, y) => ((x.t.prazo || '9') > (y.t.prazo || '9') ? 1 : -1)) : null;
  // o corpo da página está em documental/html/resumo.html
  return modelo('documental/resumo', {
    botaoRelatorio: relBotao() ? `<div class="bar" style="margin-bottom:8px"><span class="sp"></span>${relBotao()}</div>` : '',
    estado,
    numeros: `${tile(docsVig, 'documentos em vigor', '', 'docs')}${tile(pct + '%', 'requisitos com documento', semaforo(pct), 'cov')}${tile(sem, 'requisitos sem documento', sem ? 'warn' : 'ok', 'lac')}${tile(pend, 'tarefas pendentes', '', 'pend')}${tile(atr, 'tarefas em atraso', atr ? 'bad' : 'ok', 'atr')}`,
    cartoes: cards,
    indicadores: indicadoresResumo(),
    listas: `${listaTarefasResumo('Próximos 7 dias', prox, vazioUI('Nada com prazo nos próximos 7 dias.', true))}${minhas ? listaTarefasResumo('As minhas tarefas', minhas, vazioUI('Não tem tarefas pendentes.', true)) : ''}`,
    revisoes: podeVer('docs') ? `<div class="inds2">${cartaoRevisoes()}${cartaoLeituras()}</div>` : '',
    atrasadas: tl.length ? `<div class="tw"><table><tr><th>Tarefa</th><th>Responsável</th><th>Prazo</th></tr>${tl.map(t => `<tr class="c" data-t="${S.tasks.indexOf(t)}"><td>${e(t.tit)}</td><td>${e(t.resp)}</td><td class="bad">${fmt(t.prazo)}</td></tr>`).join('')}</table></div>` : vazioUI('Nenhuma tarefa em atraso.', true)
  });
}

/** Nome do ecrã (para a mensagem de «sem permissão»). */
const NOME_ACESSO = { docs: 'Documentos', req: 'Matriz de conformidade', plan: 'Planeamento', equ: 'Equipamentos' };

/** Se o utilizador não tiver acesso ao ecrã (ou, com «editar», à criação), mostra um aviso e devolve true. */
function semAcesso(mod, nivel) {
  if (nivelMod(mod) === 'nada' || (nivel === 'editar' && !podeEditar(mod))) {
    toast(
      nivelMod(mod) === 'nada'
        ? `Não tem permissão para abrir «${NOME_ACESSO[mod]}». Peça acesso ao administrador do sistema.`
        : `Só tem acesso de consulta a «${NOME_ACESSO[mod]}»: não pode criar nem alterar. Se precisar, peça ao administrador para lhe dar permissão de edição.`,
      'info',
      8000
    );
    return true;
  }
  return false;
}

/** Resumo: clicar numa norma abre os seus requisitos. Chamada por bind() depois de cada render(). */
function ligarResumo() {
  /* números do topo dos Indicadores: levam à página respetiva já filtrada */
  document.querySelectorAll('[data-go]').forEach(b => {
    b.onclick = () => {
      const g = b.dataset.go;
      if (semAcesso(g === 'docs' ? 'docs' : g === 'lac' || g === 'cov' ? 'req' : 'plan')) return;
      if (g === 'docs') {
        tab = 'docs';
        docFiltrar('Em vigor');
      } else if (g === 'lac') {
        tab = 'req';
        mxFiltrar({ lac: true });
      } else if (g === 'cov') {
        tab = 'req';
        mxFiltrar({ com: true });
      } else {
        tab = 'plan';
        planFiltrar({ est: g === 'pend' ? '__pend' : '__atr' });
      }
      render();
    };
  });
  document.querySelectorAll('[data-vz]').forEach(b => {
    b.onclick = () => {
      if (semAcesso(b.dataset.vz === 'doc' ? 'docs' : 'plan', 'editar')) return;
      if (b.dataset.vz === 'doc') {
        tab = 'docs';
        render();
        editDoc(-1);
      } else {
        tab = 'plan';
        render();
        editTask(-1);
      }
    };
  });
  if (tab === 'resumo') leiturasResumo();
  document.querySelectorAll('#app [data-rd].c').forEach(r => (r.onclick = () => (semAcesso('docs') ? 0 : editDoc(+r.dataset.rd))));
  if (tab === 'resumo') document.querySelectorAll('#app [data-t].c').forEach(r => (r.onclick = () => (semAcesso('plan') ? 0 : editTask(+r.dataset.t))));
  document.querySelectorAll('[data-ind]').forEach(b => {
    b.onclick = () => {
      const [campo, valor, est] = b.dataset.ind.split('|');
      if (semAcesso(campo === 'doc' ? 'docs' : 'plan')) return;
      if (campo === 'doc') {
        tab = 'docs';
        docFiltrar(valor);
        render();
        return;
      }
      planFiltrar({ est: est || '', f: { [campo]: valor } });
      tab = 'plan';
      render();
    };
  });
  document.querySelectorAll('.k[data-n]').forEach(
    c =>
      (c.onclick = () => {
        if (semAcesso('req')) return;
        tab = 'req';
        mxFiltrar();
        fN = c.dataset.n;
        render();
      })
  );
}
