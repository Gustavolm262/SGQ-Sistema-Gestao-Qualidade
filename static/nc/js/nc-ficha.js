/* build:13 */
/* =====================================================================
   NC — a ficha do registo: janela grande com as fases (Identificação, Ocorrência, Correção, Causas, Ações, Eficácia, Resposta, Fecho),
   progresso de cada fase, gravar, fechar, arquivar, histórico e impressão.
   Os campos vêm da Configuração (cfg.campos): cada um tem tipo, fase, se é obrigatório e em que tipos de registo aparece.
   Tipos de campo: t texto · a texto longo · d data · n número · s:lista escolha · m:lista várias escolhas.
   ===================================================================== */

const NC_FASES_FECHO = ['Eficácia', 'Fecho']; // só quem tem «Eficácia e fecho» em «Pode editar» altera
const NC_MIN_ABRIR = ['Identificação', 'Ocorrência']; // fases cujos campos obrigatórios são exigidos para criar o registo

/** Campos visíveis de uma fase (e de um grupo de linhas: '' | 'causa' | 'acao') para o tipo do registo aberto. */
const ncCamposVis = (fase, grupo = '') => ncCfg().campos.filter(x => x.s === fase && (x.g || '') === grupo && (!x.tp.length || x.tp.includes(ncS.F.tipo)));
const ncFases = () => ncCfg().seccoes.filter(s => ncCamposVis(s, ncCfg().seccoesLista[s] || '').length);
const ncFaseTrancada = s => NC_FASES_FECHO.includes(s) && !ncFec();
const ncVazio = v => v == null || String(v).trim() === '' || (Array.isArray(v) && !v.length);

/** Opções de uma lista da Configuração (mais o valor atual, se já não existir lá). */
const ncLista = (nome, atual) => {
  const l = nome === 'tipo' ? ncTipoAtivo().map(t => t.nome) : nome === 'decisao' ? ncDecisoes : ncCfg().listas[nome] || [];
  return atual && !l.includes(atual) ? [...l, atual] : l;
};

/** Um campo de formulário. «attr» liga-o ao estado (data-nci…); «dis» desativa. */
function ncCampoHtml(x, valor, attr, dis) {
  const rot = `<span class="nc-rot">${e(x.l)}${x.o ? ' <span class="nc-ast" title="Obrigatório">*</span>' : ''}</span>`,
    d = dis ? ' disabled' : '',
    id = '';
  const [t, lista] = x.t.split(':');
  if (t === 'a') return `<label class="w2">${rot}<textarea ${attr}${d} rows="3"${id}>${e(valor ?? '')}</textarea></label>`;
  if (t === 's') return `<label>${rot}<select ${attr}${d}>${ncOpts(ncLista(lista, valor), valor, '—')}</select></label>`;
  if (t === 'm') {
    const sel = Array.isArray(valor) ? valor : [];
    return `<fieldset class="nc-multi w2"><legend>${rot}</legend>${ncLista(lista).concat(sel.filter(v => !ncLista(lista).includes(v))).map(v => `<label class="nc-ck"><input type="checkbox" ${attr.replace('data-nci="campo"', 'data-nci="multi"')} data-v="${e(v)}"${sel.includes(v) ? ' checked' : ''}${d}> ${e(v)}</label>`).join('') || '<span class="note">Sem opções (Configuração › Listas).</span>'}</fieldset>`;
  }
  if (t === 'd') return `<label>${rot}<input type="date" ${attr}${d} value="${e(valor ?? '')}"></label>`;
  if (t === 'n') return `<label>${rot}<input type="text" inputmode="decimal" ${attr}${d} value="${e(ncN(valor))}"></label>`;
  return `<label>${rot}<input type="text" ${attr}${d} value="${e(valor ?? '')}"></label>`;
}

// ---------------------------------------------------------------- abrir
async function ncFichaNova() {
  if (!ncEd()) return;
  const t = ncTipoAtivo()[0];
  // pede a referência ao servidor no momento: se a página ficou aberta de um dia (ou ano) para o outro, vem a certa (27_01 no ano novo)
  let ref = ncS.d.proximaRef;
  try {
    ref = (await (await api('/api/nc/proxima-ref')).json()).ref;
    ncS.d.proximaRef = ref;
  } catch (x) {}
  ncS.F = { ref, tipo: t ? t.nome : '', dataAbertura: today, departamento: [], causas: [], acoes: [] };
  ncS.Fnovo = true;
  ncS.Fsec = 'Identificação';
  ncS.Fsujo = false;
  ncS.FHist = null;
  ncFichaDesenhar(true);
}
function ncFichaAbrir(ref, sec) {
  const n = ncPorRef(ref);
  if (!n) return toast('Registo não encontrado (atualize a lista).', 'erro');
  ncS.F = JSON.parse(JSON.stringify(n));
  ncS.Fnovo = false;
  ncS.Fsujo = false;
  ncS.FHist = null;
  ncS.Fsec = sec && (ncFases().includes(sec) || sec === 'Histórico') ? sec : ncFases()[0] || 'Identificação';
  ncFichaDesenhar(true);
}

// ---------------------------------------------------------------- progresso das fases
/** [preenchidos, obrigatórios] de uma fase (nas fases com linhas, conta cada linha). */
function ncProgresso(fase) {
  const F = ncS.F,
    g = ncCfg().seccoesLista[fase] || '',
    obr = ncCamposVis(fase, g).filter(x => x.o && !(x.k === 'ref'));
  if (!g) return [obr.filter(x => !ncVazio(F[x.k])).length, obr.length];
  const linhas = F[g === 'causa' ? 'causas' : 'acoes'] || [];
  if (!linhas.length) return [0, obr.length ? 1 : 0];
  return [linhas.reduce((s, l) => s + obr.filter(x => !ncVazio(l[x.k])).length, 0), linhas.length * obr.length];
}
const ncFaseEstado = fase => {
  const [a, b] = ncProgresso(fase);
  return b === 0 ? 'ok' : a >= b ? 'ok' : a === 0 ? 'vazio' : 'parcial';
};

// ---------------------------------------------------------------- desenho
function ncFichaCampos(fase) {
  const F = ncS.F,
    dis = ncFaseTrancada(fase) || !ncEd();
  const grupo = ncCfg().seccoesLista[fase] || '';
  if (!grupo) {
    return `<div class="nc-grid">${ncCamposVis(fase)
      .map(x => ncCampoHtml(x, F[x.k], `data-nci="campo" data-k="${x.k}"`, dis || (x.k === 'ref' && !ncS.Fnovo)))
      .join('')}</div>`;
  }
  const chave = grupo === 'causa' ? 'causas' : 'acoes',
    L = F[chave] || [],
    cs = ncCamposVis(fase, grupo);
  const causasN = F.causas.map(c => c.n).filter(Boolean);
  const linha = (l, i) =>
    modelo('nc/ficha-linha', {
      nome: (grupo === 'causa' ? 'Causa' : 'Ação') + ' ' + (i + 1),
      estado: grupo === 'acao' && l.e ? ncBadge(l.e) : '',
      concluir: grupo === 'acao' && !l.conc && !dis ? `<button type="button" class="s" data-nc="fConcHoje" data-i="${i}" title="Preencher a data de conclusão com hoje">✔ Concluir hoje</button>` : '',
      remover: dis ? '' : `<button type="button" class="s" data-nc="fLinhaDel" data-l="${chave}" data-i="${i}" title="Remover esta linha">🗑</button>`,
      campos: cs
        .map(x =>
          grupo === 'acao' && x.k === 'causa'
            ? `<label><span class="nc-rot">${e(x.l)}${x.o ? ' <span class="nc-ast">*</span>' : ''}</span><select data-nci="linha" data-l="${chave}" data-i="${i}" data-k="causa"${dis ? ' disabled' : ''}>${ncOpts(causasN.concat(l.causa && !causasN.includes(l.causa) ? [l.causa] : []), l.causa, '—')}</select></label>`
            : ncCampoHtml(x, l[x.k], `data-nci="linha" data-l="${chave}" data-i="${i}" data-k="${x.k}"`, dis)
        )
        .join('')
    });
  return `${L.map(linha).join('') || `<p class="note">Ainda sem ${grupo === 'causa' ? 'causas' : 'ações'}.</p>`}${dis ? '' : `<button type="button" class="s" data-nc="fLinhaAdd" data-l="${chave}">＋ Adicionar ${grupo === 'causa' ? 'causa' : 'ação'}</button>`}`;
}

function ncFichaHtml() {
  const F = ncS.F,
    n = ncS.Fnovo ? null : ncPorRef(F.ref),
    fases = ncFases(),
    sec = ncS.Fsec,
    c = n ? n.c : null;
  const passos = fases
    .map(s => {
      const [a, b] = ncProgresso(s),
        st = ncFaseEstado(s);
      return `<button type="button" class="nc-fase nc-fase-${st}${s === sec ? ' on' : ''}" data-nc="fFase" data-s="${e(s)}" role="tab" aria-selected="${s === sec}">${e(s)}${ncFaseTrancada(s) ? ' 🔒' : ''}<small>${b ? a + '/' + b : '—'}</small></button>`;
    })
    .join('');
  const hist = !ncS.Fnovo ? `<button type="button" class="nc-fase${sec === 'Histórico' ? ' on' : ''}" data-nc="fFase" data-s="Histórico" role="tab" aria-selected="${sec === 'Histórico'}">Histórico<small>alterações</small></button>` : '';
  let corpo;
  if (sec === 'Histórico') {
    if (!ncS.FHist) {
      api('/api/nc/historico?ref=' + encodeURIComponent(F.ref)).then(r => r.json()).then(r => { ncS.FHist = r.historico; if (ncS.F && ncS.Fsec === 'Histórico') ncFichaDesenhar(); }).catch(x => toast(x.message, 'erro'));
      corpo = '<p class="note">A carregar…</p>';
    } else corpo = modelo('nc/ficha-historico', { linhas: ncS.FHist.map(h => `<tr><td>${fmt(h.quando.slice(0, 10))} ${e(h.quando.slice(11, 16))}</td><td>${e(h.utilizador)}</td><td>${e(h.texto)}</td></tr>`).join('') || '<tr><td colspan="3" class="nc-vazio">Sem alterações.</td></tr>' });
  } else {
    corpo = `${ncFaseTrancada(sec) ? '<p class="nc-aviso">🔒 Esta fase só é alterada por quem tem acesso a «Eficácia e fecho». Pode consultá-la.</p>' : ''}${sec === 'Fecho' && c ? ncFichaResumoFecho(n) : ''}${ncFichaCampos(sec)}`;
  }
  const cab = n
    ? `${ncBadge(c.e)}${c.pronto && !n.dataFecho ? ' <span class="nc-b nc-b-ok">Pronta a fechar</span>' : ''}${n.arquivada ? ' <span class="nc-b nc-b-mut">Arquivado</span>' : ''} <span class="note">Custo total: <b>${ncEuro(c.custo)}</b>${c.dias != null ? ' · ' + c.dias + ' dias' : ''}</span>`
    : '<span class="note">Novo registo — preencha as fases e grave.</span>';
  const botoes = [
    ncEd() && sec !== 'Histórico' ? '<button type="button" class="p" data-nc="fGravar">Guardar</button>' : '',
    !ncS.Fnovo ? emfBt('nc', '', 'ncEmailItens') : '',
    !ncS.Fnovo ? '<button type="button" class="s" data-nc="fImprimir" title="Abre a ficha para imprimir ou guardar em PDF">🖨 Imprimir / PDF</button>' : '',
    '<span class="sp"></span>',
    !ncS.Fnovo && ncFec() && n && !n.dataFecho && !n.legado ? '<button type="button" class="s" data-nc="fFechar" title="Grava e fecha o registo (data de fecho = hoje)">✔ Fechar registo</button>' : '',
    !ncS.Fnovo && ncFec() && n ? `<button type="button" class="s" data-nc="fArquivar" data-a="${n.arquivada ? 0 : 1}">${n.arquivada ? 'Desarquivar' : '🗄 Arquivar'}</button>` : ''
  ].join('\n   ');
  // o esqueleto da janela está em nc/html/ficha.html
  return modelo('nc/ficha', {
    apagar: !ncS.Fnovo && n && ncEd() && (U.papel === 'admin' || U.permissoes?.ncApagar) ? '<button type="button" class="nc-apagar" data-nc="fApagar" title="Apagar este registo (vai para a Reciclagem)">🗑 Apagar</button>' : '',
    titulo: ncS.Fnovo ? 'Novo registo' : 'Registo ' + F.ref,
    tipo: F.tipo || '',
    cabecalho: cab,
    aviso: F.legado ? '<p class="nc-aviso">Registo histórico: só tem os dados de identificação (veio de um programa anterior). Pode completá-lo.</p>' : '',
    fases: passos + hist,
    corpo,
    botoes
  });
}
/** O que falta preencher para se poder fechar o registo aberto na ficha (a mesma regra do servidor: registos.em_falta).
 *  Todos os campos obrigatórios do tipo, em todas as fases, pelo menos uma linha onde há campos obrigatórios, ações concluídas e a decisão da eficácia. */
function ncEmFalta() {
  const F = ncS.F,
    falta = [],
    cs = ncCfg().campos.filter(x => x.o && (!x.tp.length || x.tp.includes(F.tipo)));
  cs.filter(x => !x.g && !['ref', 'tipo', 'dataFecho'].includes(x.k) && ncVazio(F[x.k])).forEach(x => falta.push(`${x.s} › ${x.l}`));
  [['causa', 'causas', 'Causas', 'Causa', 'uma causa'], ['acao', 'acoes', 'Ações', 'Ação', 'uma ação']].forEach(([g, chave, nome, um, art]) => {
    const gc = cs.filter(x => x.g === g),
      L = F[chave] || [];
    if (!gc.length) return;
    if (!L.length) falta.push(`${nome} › registe pelo menos ${art}`);
    L.forEach((ln, i) => gc.filter(x => ncVazio(ln[x.k])).forEach(x => falta.push(`${um} ${i + 1} › ${x.l}`)));
  });
  if (!(F.acoes || []).length && !falta.some(f => f.startsWith('Ações'))) falta.push('Ações › registe pelo menos uma ação');
  (F.acoes || []).forEach((a, i) => !a.conc && !falta.some(f => f.startsWith(`Ação ${i + 1} › `) && /conclusão/i.test(f)) && falta.push(`Ação ${i + 1} › data de conclusão (ação por concluir)`));
  if (!F.eficDecisao && !falta.some(f => f.includes('Decisão'))) falta.push('Eficácia › Decisão');
  return falta;
}
/** No topo do Fecho: o que falta para o registo poder ser fechado. */
function ncFichaResumoFecho(n) {
  if (n.dataFecho) return '';
  const falta = ncEmFalta();
  return falta.length
    ? `<div class="nc-aviso"><b>Para fechar ainda falta preencher (${falta.length}):</b><ul class="nc-falta">${falta.map(f => `<li>${e(f)}</li>`).join('')}</ul></div>`
    : '<p class="nc-ok">✔ Tudo preenchido: o registo pode ser fechado.</p>';
}
function ncFichaDesenhar(larga) {
  // ao fechar a janela (X, Esc ou depois de Guardar) a ficha de trabalho é descartada e a lista redesenha-se
  if (!$('#dlg').open) $('#dlg').addEventListener('close', () => { ncS.F = null; if (ncS.d) render(); }, { once: true });
  ncDlg(ncFichaHtml(), larga !== undefined ? true : $('#dlg').classList.contains('ncw'));
}

// ---------------------------------------------------------------- escrita nos campos
ncI.campo = t => {
  const k = t.dataset.k;
  ncS.F[k] = t.value;
  ncS.Fsujo = true;
  if (k === 'tipo') ncFichaDesenhar(); // os campos visíveis dependem do tipo
  else ncFichaProgresso();
};
ncI.multi = t => {
  const k = t.dataset.k,
    v = t.dataset.v,
    a = new Set(ncS.F[k] || []);
  t.checked ? a.add(v) : a.delete(v);
  ncS.F[k] = [...a].sort(ncCmp);
  ncS.Fsujo = true;
  ncFichaProgresso();
};
ncI.linha = t => {
  const L = ncS.F[t.dataset.l][+t.dataset.i];
  L[t.dataset.k] = t.value;
  ncS.Fsujo = true;
  if (t.dataset.l === 'causas' && t.dataset.k === 'n') return; // o número da causa só atualiza as ações ao sair do campo
  ncFichaProgresso();
};
/** Atualiza os contadores das fases sem redesenhar a janela (para não perder o cursor). */
function ncFichaProgresso() {
  document.querySelectorAll('#dlg .nc-fase[data-s]').forEach(b => {
    const s = b.dataset.s;
    if (s === 'Histórico') return;
    const [a, c] = ncProgresso(s);
    b.className = `nc-fase nc-fase-${ncFaseEstado(s)}${s === ncS.Fsec ? ' on' : ''}`;
    b.querySelector('small').textContent = c ? a + '/' + c : '—';
  });
}
ncA.fFase = d => {
  ncS.Fsec = d.s;
  ncFichaDesenhar();
};
ncA.fLinhaAdd = d => {
  const F = ncS.F;
  if (d.l === 'causas') F.causas.push({ n: String(F.causas.length + 1), m: '', desc: '', colab: '' });
  else F.acoes.push({ causa: (F.causas[0] || {}).n || '', tipo: '', desc: '', custo: null, resp: '', prazo: '', conc: '', obs: '' });
  ncS.Fsujo = true;
  ncFichaDesenhar();
};
ncA.fLinhaDel = async d => {
  const l = ncS.F[d.l][+d.i] || {},
    n = Object.entries(l).filter(([k, v]) => k !== 'n' && !ncVazio(v)).length, // campos já preenchidos nesta linha (o número da causa não conta)
    nome = d.l === 'causas' ? 'a causa ' + (+d.i + 1) : 'a ação ' + (+d.i + 1);
  if (!(await confirmar(n ? `Remover ${nome}? Tem ${n} campo${n === 1 ? '' : 's'} preenchido${n === 1 ? '' : 's'}. Só sai do registo quando guardar (e fica anotado no histórico).` : `Remover ${nome}? Está vazia.`, { ok: 'Remover' }))) return;
  ncS.F[d.l].splice(+d.i, 1);
  ncS.Fsujo = true;
  ncFichaDesenhar();
};
ncA.fConcHoje = d => {
  ncS.F.acoes[+d.i].conc = today;
  ncS.Fsujo = true;
  ncFichaDesenhar();
};

/** Resumo do registo para «Enviar por e-mail»: todas as fases (não só a que está aberta). Lê da cópia de trabalho da ficha. */
function ncEmailItens() {
  const F = ncS.F,
    itens = [];
  const v = x => (Array.isArray(x) ? x.join(', ') : String(x == null ? '' : x).trim());
  ncFases().forEach(fase => {
    const g = ncCfg().seccoesLista[fase] || '';
    if (!g) {
      ncCamposVis(fase).forEach(x => {
        const t = v(F[x.k]);
        if (t) itens.push([fase + ' · ' + x.l, t]);
      });
      return;
    }
    (F[g === 'causa' ? 'causas' : 'acoes'] || []).forEach((l, i) => {
      const t = ncCamposVis(fase, g)
        .map(x => (v(l[x.k]) ? x.l + ': ' + v(l[x.k]) : ''))
        .filter(Boolean)
        .join(' | ');
      if (t) itens.push([(g === 'causa' ? 'Causa ' : 'Ação ') + (i + 1), t]);
    });
  });
  return { titulo: 'Registo ' + F.ref + (F.tipo ? ' · ' + F.tipo : ''), itens };
}
