/* build:7 */
/* =====================================================================
   GESTÃO ESTRATÉGICA — indicadores da qualidade, dados de base, evolução, riscos e oportunidades, revisão pela gestão e administração.
   Este ficheiro: estado, permissões, ajudas, comunicação com o servidor, janelas, eventos e o ecrã principal (abas).
   Os ecrãs estão noutros ficheiros desta pasta:
     ge-painel.js        Painel (eficácia, processos, objetivos, NC)
     ge-indicadores.js   Indicadores (lista, ficha, gráfico)
     ge-dados.js         Dados de base (lista, preencher um mês, volume de negócios de referência)
     ge-evolucao.js      Evolução e análise (gráfico, quadro por ano, lacunas)
     ge-riscos.js        Riscos e oportunidades (SWOT / MIAR)
     ge-revisao.js       Revisão pela gestão
     ge-admin.js         Administração (avisos, indicadores e metas, dados de base, processos, objetivos, responsáveis e Reciclagem)
   Convenção: tudo o que é da Gestão Estratégica começa por «ge» (geS = estado, geA = ações dos botões [data-ge], geC = escolhas [data-gec]).
   Os cálculos (resultado de cada mês, média anual, estado, tendência) são feitos no servidor (sgq/estrategica/calculo.py): aqui só se mostram.
   ===================================================================== */

const geS = {
  d: null, // dados do servidor: indicadores (com séries), processos, dados de base do ano, riscos, revisão, NC…
  ano: 0, // ano escolhido (0 até chegar o que o servidor sugere)
  carregando: false,
  vista: '', // aba para a qual os dados já foram atualizados
  ev: 0, // indicador escolhido na Evolução
  adSub: 'avisos', // sub-aba da Administração
  cfg: null, // configuração dos avisos
  lig: null // responsáveis por ligar às Pessoas
};

// ---------------------------------------------------------------- permissões
const geEd = () => podeEditar('ge');
const geRevEd = () => podeEditar('gerev');
const geAdEd = () => podeEditar('geadm');
const geCriar = () => !!U && (U.papel === 'admin' || (!!U.permissoes?.geCriar && geEd()));
const geApagar = () => !!U && (U.papel === 'admin' || (!!U.permissoes?.geApagar && geEd()));
/** Pode preencher os dados de qualquer responsável? (o servidor confirma). */
const geTodos = () => !!U && (U.papel === 'admin' || geAdEd() || !!U.permissoes?.geDadosTodos);

// ---------------------------------------------------------------- ajudas
const geGet = url => api(url).then(r => r.json());
const geEnviar = (m, url, b) => jpost(url, m, b);
const GE_MESES = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'];
const GE_MESES_LONGOS = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];
const GE_ESTADO = { c: 'Cumpre', n: 'Não cumpre', s: 'Sem dados', d: 'A definir' };
const GE_SENTIDOS = [['', 'Sem meta'], ['>', 'Maior que (>)'], ['>=', 'Maior ou igual a (≥)'], ['<', 'Menor que (<)'], ['<=', 'Menor ou igual a (≤)']];
const GE_FREQ = { M: 'Mensal', T: 'Trimestral', S: 'Semestral', A: 'Anual' };
/** Número com vírgula decimal e, no máximo, 2 casas. */
const geN = v => (v == null || v === '' ? '–' : (Math.round(Number(v) * 100) / 100).toLocaleString('pt-PT'));
/** Lê «12,5» ou «12.5» → número; vazio = null; texto que não é número = NaN. */
const geNum = v => {
  v = String(v == null ? '' : v).trim().replace(/\s/g, '').replace(',', '.');
  return v === '' ? null : Number(v);
};
const geVal = v => (v == null ? '' : String(Math.round(v * 10000) / 10000).replace('.', ','));
const geLer = sel => {
  const o = {};
  document.querySelectorAll(sel + ' [data-f]').forEach(t => (o[t.dataset.f] = t.type === 'checkbox' ? t.checked : t.value));
  return o;
};
const geF = (rot, k, v, o = {}) => `<label${o.w ? ' class="w"' : ''}>${rot}${o.ob ? ' *' : ''}<input data-f="${k}" type="${o.type || 'text'}" value="${e(v == null ? '' : v)}"${o.dis ? ' disabled' : ''}${o.ph ? ` placeholder="${e(o.ph)}"` : ''}${o.extra || ''}></label>`;
const geSel = (rot, k, opcoes, sel, o = {}) =>
  `<label${o.w ? ' class="w"' : ''}>${rot}${o.ob ? ' *' : ''}<select data-f="${k}"${o.dis ? ' disabled' : ''}>${opcoes.map(([v, t]) => `<option value="${e(v)}"${String(v) === String(sel) ? ' selected' : ''}>${e(t)}</option>`).join('')}</select></label>`;
const geChip = k => `<span class="ge-c ${k}">${GE_ESTADO[k]}</span>`;
/** Semáforo de um indicador (verde: cumpre e não piora · amarelo: a vigiar ou a recuperar · vermelho: não cumpre e não melhora) e a tendência dos últimos resultados. */
const GE_SEM = { v: ['Verde', 'cumpre e não piora'], a: ['Amarelo', 'cumpre mas piora, ou não cumpre mas melhora'], r: ['Vermelho', 'não cumpre e não melhora'] };
const GE_TEND = { melhora: '<span class="ge-ok">▲ a melhorar</span>', piora: '<span class="ge-ko">▼ a piorar</span>', igual: '→ estável' };
const geSemaforo = s => (s && GE_SEM[s] ? `<span class="ge-semw" title="${e(GE_SEM[s][1])}"><span class="ge-sem ge-sem-${s}"></span>${GE_SEM[s][0]}</span>` : '<span class="note">—</span>');
const geTendMes = t => GE_TEND[t] || '<span class="note">—</span>';
/** Ano fechado: só a administração do módulo pode alterar resultados, dados de base e revisão (o servidor confirma). */
const geFechado = () => !!(geS.d && geS.d.anoFechado);
const geBloq = () => geFechado() && !geAdEd();
const geAvisoFecho = () => {
  const f = geFechado() && geS.d.fechos[String(geS.ano)];
  return f
    ? `<div class="ge-alerta ge-fechado"><span>🔒 O ano <b>${geS.ano}</b> está fechado (por ${e(f.por)} em ${e(f.em.slice(0, 10))}${f.nota ? ' · ' + e(f.nota) : ''}). ${geAdEd() ? 'Como administrador pode alterar; a alteração fica registada na auditoria.' : 'Só a administração pode alterar.'}</span></div>`
    : '';
};
const geSem = s => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
const geInd = id => (geS.d ? geS.d.indicadores.find(x => x.id === id) : null);
const geSerie = (i, ano) => i.serie[String(ano || geS.ano)];
const geMeta = i => (i.sentido ? `${i.sentido} ${geN(i.meta)} ${i.unidade}`.trim() : '—');
const gePessoaNome = id => ((geS.d && geS.d.pessoas.find(p => p.id === id)) || {}).nome || '';
/** Opções de pessoa para um <select>: «— sem pessoa —» e as pessoas ativas do cadastro. */
const gePessoasOpc = atual => [['', '— sem pessoa do cadastro —'], ...pessoasSecao('est', atual).map(p => [p.id, p.nome + (p.cargo ? ' · ' + p.cargo : '')])];

// ---------------------------------------------------------------- dados
async function geCarregar(silencioso) {
  geS.carregando = true;
  try {
    const d = await geGet('/api/ge/dados' + (geS.ano ? '?ano=' + geS.ano : ''));
    const mudou = !geS.d || JSON.stringify(d) !== JSON.stringify(geS.d);
    geS.d = d;
    geS.ano = d.ano;
    geS.carregando = false;
    if (mudou || !silencioso) geRepintar();
  } catch (x) {
    geS.carregando = false;
    toast(x.message || String(x), 'erro');
  }
}
/** Redesenha a aba mantendo o campo onde a pessoa está a escrever. */
function geRepintar() {
  if (!secao || secao !== 'ge') return;
  const a = document.activeElement,
    id = a && a.id && a.id.startsWith('ge-') ? a.id : '',
    ini = id && a.selectionStart != null ? [a.selectionStart, a.selectionEnd] : null;
  render();
  if (id && $('#' + id)) {
    $('#' + id).focus();
    if (ini)
      try {
        $('#' + id).setSelectionRange(...ini);
      } catch (_) {}
  }
}
const geRecarregar = () => geCarregar();

/** Janela (usa o diálogo comum do programa). «mod» = módulo cujo acesso decide se a janela é só de consulta. */
function geDlg(html, mod) {
  const d = $('#dlg');
  d.classList.remove('ro');
  d.classList.add('gedlg');
  if (d.open) {
    d.innerHTML = '<button type="button" class="dlg-close" aria-label="Fechar" title="Fechar">×</button>' + html;
    d.querySelector('.dlg-close').onclick = () => d.close();
    d.scrollTo({ top: 0, behavior: 'smooth' });
  } else {
    d.innerHTML = html;
    d.addEventListener('close', () => d.classList.remove('gedlg'), { once: true });
    dlgMod = mod || 'ge';
    abrirDialogo();
  }
  return d;
}
const geFechar = () => {
  const d = $('#dlg');
  if (d.open) d.close();
};

// ---------------------------------------------------------------- eventos (uma só vez)
const geA = {}, // ações: botões com data-ge="nome"
  geC = {}; // escolhas: listas e caixas com data-gec="nome"
document.addEventListener('click', ev => {
  const t = ev.target.closest('[data-ge]');
  if (!t || !geA[t.dataset.ge]) return;
  if (t.tagName === 'A' && !t.hasAttribute('download')) ev.preventDefault();
  Promise.resolve(geA[t.dataset.ge](t.dataset, t, ev)).catch(x => toast(x.message || String(x), 'erro'));
});
document.addEventListener('change', ev => {
  const t = ev.target;
  if (t.dataset && t.dataset.gec && geC[t.dataset.gec]) Promise.resolve(geC[t.dataset.gec](t)).catch(x => toast(x.message || String(x), 'erro'));
});
geA.fechar = () => geFechar();

// ---------------------------------------------------------------- páginas
const geCab = (titulo, sub, botoes) => `<div class="ge-cab"><div><h2>${titulo}</h2>${sub ? `<p class="note">${sub}</p>` : ''}</div><div class="ge-cab-bt">${botoes || ''}</div></div>`;
const gePagina = (titulo, sub, corpo, botoes) => modelo('estrategica/pagina', { cabecalho: geCab(titulo, sub, botoes), corpo });
/** Seletor de ano (Painel, Indicadores, Dados de base, Revisão). */
const geSeletorAno = () => `<label>Ano <select data-gec="ano" aria-label="Ano">${geS.d.anos.map(a => `<option value="${a}"${a === geS.ano ? ' selected' : ''}>${a}</option>`).join('')}</select></label>`;
geC.ano = async t => {
  geS.ano = +t.value;
  geS.d = null;
  render();
};

/** Aba «Relatórios»: a lista de modelos é a mesma das outras áreas (desenhador, «Gerar», duplicar, apagar); os dados vêm dos indicadores, objetivos e riscos. */
const geRelatorios = () => gePagina('Relatórios', 'Os seus relatórios da Gestão Estratégica: indicadores por processo, indicadores fora da meta, riscos e oportunidades. Clique em «Gerar» para imprimir ou guardar em PDF, ou crie os seus.', rptListaV('ge'));

const GE_VISTAS = () => ({ ge_pn: gePainel, ge_in: geIndicadores, ge_da: geDadosV, ge_ev: geEvolucao, ge_ri: geRiscos, ge_rv: geRevisao, ge_rel: geRelatorios, ge_ad: geAdmin });
/** Chamado pelo ecrã principal (navegacao.js) para desenhar a aba da Gestão Estratégica em que se está. */
function vGe() {
  if (!geS.d) {
    if (!geS.carregando) geCarregar();
    return '<div class="ge-vazio">A carregar a Gestão Estratégica…</div>';
  }
  if (geS.vista !== tab) {
    geS.vista = tab;
    geCarregar(true); // atualiza em segundo plano e só redesenha se algo mudou
  }
  return (GE_VISTAS()[tab] || gePainel)();
}
