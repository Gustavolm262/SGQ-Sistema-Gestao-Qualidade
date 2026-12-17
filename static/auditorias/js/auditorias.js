/* build:8 */
/* =====================================================================
   AUDITORIAS — programa de auditorias (internas, externas, de clientes e de fornecedores), constatações, eficácia, documentos, lacunas, roteiro e requisitos
   (adaptado do «Programa de Auditorias 2025-2027» da EMPRESA EXEMPLO). Este ficheiro: estado, permissões, carregamento, Resumo, janela de registo
   (criar/alterar/apagar, a mesma para todas as listas, com anexos, histórico e fecho das constatações) e Administração (avisos, textos, Reciclagem).
   As listas estão em aut-listas.js.
   Convenção: tudo começa por «aut» (autS = estado, autA = ações [data-aut], autC = escolhas [data-autc]). Os estados (Realizada, Em atraso…) calculam-se no servidor.
   ===================================================================== */

const autS = { d: null, carregando: false, vista: '', sub: {}, adSub: 'avisos', cfg: null, txt: null, versao: '' };
const [autA, autC] = mnRegistar('aut');

const autEd = () => podeEditar('aut');
const autCriar = () => !!U && (U.papel === 'admin' || (!!U.permissoes?.autCriar && autEd()));
const autApagar = () => !!U && (U.papel === 'admin' || (!!U.permissoes?.autApagar && autEd()));
const autExp = () => !!U && (U.papel === 'admin' || U.permissoes?.autExportar !== false);
const autAdEd = () => podeEditar('autadm');
const autHoje = () => new Date().toISOString().slice(0, 10);

async function autCarregar(silencioso) {
  autS.carregando = true;
  try {
    const d = await mnGet('/api/aut/dados');
    const mudou = !autS.d || JSON.stringify(d) !== JSON.stringify(autS.d);
    autS.d = d;
    autS.carregando = false;
    if (mudou || !silencioso) autRepintar();
  } catch (x) {
    autS.carregando = false;
    toast(x.message || String(x), 'erro');
  }
}
const autRepintar = () => {
  if (secao === 'aut' && !$('#dlg').open) render();
};
const autPagina = (titulo, sub, corpo, botoes) => modelo('auditorias/pagina', { cabecalho: mnCab(titulo, sub, botoes), corpo });
const AUT_CHIP = { Realizada: 'v', Concluída: 'v', Fechada: 'v', Planeada: 'b', 'No prazo': 'b', 'Em curso': 'b', 'Sem evidência / em atraso': 'r', 'Em atraso': 'r', 'Sem prazo definido': 'a', 'A definir': 'a', 'Por fechar': 'a', 'Por iniciar': 'z', Bloqueada: 'r', Alta: 'r', Média: 'a', Baixa: 'z' };
const autChip = s => (s ? mnEstadoChip(AUT_CHIP[s] || 'z', s) : '');
/** Texto simples (com quebras de linha) → HTML seguro. Linhas em branco separam parágrafos. */
const autTexto = t =>
  String(t || '')
    .split(/\n{2,}/)
    .map(p => `<p class="note">${e(p).replace(/\n/g, '<br>')}</p>`)
    .join('');

const AUT_VISTAS = () => ({ aut_pn: autResumo, aut_in: () => autClasse('in'), aut_ex: () => autClasse('ex'), aut_cf: () => autClasse('cf'), aut_ef: autEficacia, aut_dc: autDocumentos, aut_lc: autLacunas, aut_rt: autRoteiro, aut_rq: autRequisitos, aut_rl: autRelatorios, aut_ad: autAdminV });
/** Chamado pelo ecrã principal (navegacao.js) para desenhar a aba das Auditorias. */
function vAut() {
  if (!autS.d) {
    if (!autS.carregando) autCarregar();
    return '<div class="mn-vazio">A carregar as Auditorias…</div>';
  }
  if (autS.vista !== tab) {
    autS.vista = tab;
    autCarregar(true);
  }
  return (AUT_VISTAS()[tab] || autResumo)();
}
const autRelatorios = () => autPagina('Relatórios', 'Os seus relatórios das Auditorias: programa, constatações por fechar, eficácia pendente. Clique em «Gerar» para imprimir ou guardar em PDF, ou crie os seus.', rptListaV('aut'));

// ---------------------------------------------------------------- Resumo
// Leva para outra aba já com a vista e o filtro certos (data-cls = in/ex/cf; data-sub = pr/co; data-lp/data-p = lista e aba de filtro)
autA.ir = d => {
  if (d.cls && d.sub) autS.sub[d.cls] = d.sub;
  if (d.lp && LP.est[d.lp]) Object.assign(LP.est[d.lp], { p: d.p || LP.est[d.lp].p, q: '', f: {}, x: {}, de: '', ate: '', sel: new Set() });
  tab = d.tab;
  render();
};
function autResumo() {
  const I = autS.d.ind,
    k = (cls, n, rot, tb, lp, p) => mnK(cls, n, rot, 'aut', 'ir', `data-tab="${tb}"${lp ? ` data-lp="${lp}" data-p="${p}"` : ''}`),
    // cartão de uma classe: abre a aba da classe na vista «pr» (programa) ou «co» (constatações) com a aba de filtro escolhida
    kc = (cls, n, rot, c, v, p) => k(cls, n, rot, { in: 'aut_in', ex: 'aut_ex', cf: 'aut_cf' }[c], `aut_${c}_${v}`, p).replace('data-aut="ir"', `data-aut="ir" data-cls="${c}" data-sub="${v}"`);
  const kpis =
    k(I.eficaciaAtraso ? 'r' : 'v', I.eficaciaAtraso, 'Ações em atraso', 'aut_ef', 'aut_ef', 'a') +
    k(I.eficaciaSemPrazo ? 'a' : 'v', I.eficaciaSemPrazo, 'Itens sem prazo', 'aut_ef', 'aut_ef', 's') +
    k(I.lacunas ? 'a' : 'v', I.lacunas, 'Lacunas por fechar', 'aut_lc', 'aut_lc', 'p') +
    k('', I.ficheiros, 'Ficheiros arquivados', 'aut_dc');
  const em = I.internas.atraso + I.externas.atraso + I.cliforn.atraso;
  const t = I.mesmoTema.map(x => `<tr><td><b>${e(x.tema)}</b></td><td>${e(x.internas.join(', '))}</td><td>${e(x.externas.join(', '))}</td></tr>`).join('') || '<tr><td colspan="3" class="note">Nenhum tema em comum.</td></tr>';
  const al = autS.d.alertas.map(a => `<li><span class="mn-c ${a.nivel === 'r' ? 'r' : a.nivel === 'a' ? 'a' : 'b'}">${a.nivel === 'r' ? 'Urgente' : a.nivel === 'a' ? 'A tratar' : 'Informação'}</span> ${e(a.texto)} <button class="s" data-aut="ir" data-tab="${a.aba}">Ver</button></li>`).join('');
  const pdf = autExp() ? '<a class="s" href="/api/aut/resumo.pdf" download="resumo-auditorias.pdf">Descarregar PDF</a>' : '';
  return modelo('auditorias/painel', {
    cabecalho: mnCab('Painel', 'Programa de auditorias ISO 9001 + EN 1090-1 e caminho para ISO 14001, ISO 45001 e ISO 19443.', pdf),
    kpis,
    alerta: em ? `<div class="mn-alerta"><span><b>${em}</b> auditoria(s) planeada(s) para uma data passada, sem data de realização.</span><button class="s" data-aut="ir" data-tab="aut_in" data-cls="in" data-sub="pr" data-lp="aut_in_pr" data-p="a">Ver internas</button></div>` : '',
    internas: kc('v', I.internas.realizadas, 'Atividades realizadas', 'in', 'pr', 'r') + kc(I.internas.atraso ? 'r' : 'v', I.internas.atraso, 'Sem evidência / atraso', 'in', 'pr', 'a') + kc('', I.internas.nc, 'NC', 'in', 'co', 'n') + kc('', I.internas.om, 'OM', 'in', 'co', 'o'),
    externas: kc('v', I.externas.realizadas, 'Auditorias realizadas', 'ex', 'pr', 'r') + kc(I.externas.atraso ? 'r' : 'v', I.externas.atraso, 'Sem evidência / atraso', 'ex', 'pr', 'a') + kc('', I.externas.pac, 'PAC', 'ex', 'co', 'n') + kc('', I.externas.obs, 'OBS', 'ex', 'co', 'o'),
    cliforn: kc('', I.cliforn.auditorias, 'Auditorias', 'cf', 'pr', 't') + kc('v', I.cliforn.realizadas, 'Realizadas', 'cf', 'pr', 'r') + kc(I.cliforn.atraso ? 'r' : 'v', I.cliforn.atraso, 'Sem evidência / atraso', 'cf', 'pr', 'a') + kc('', I.cliforn.constatacoes, 'Constatações', 'cf', 'co', 't'),
    temas: t,
    alertas: al ? `<ul class="aut-al">${al}</ul>` : '<p class="note">Nada a assinalar.</p>',
    notas: autTexto(autS.d.textos.notas_resumo) + autTexto(autS.d.textos.estrutura_pastas)
  });
}

// ---------------------------------------------------------------- janela de registo (a mesma para todas as listas)
const autCampos = ent => autS.d.campos[ent];
const AUT_REFS = { prog: x => `${x.cod} · ${x.ano} · ${x.tipo}`, cons: x => `${x.cod} · ${x.tipo}${x.aberta ? '' : ' (fechada)'}` };
function autCampoHtml(c, v, ed, lista) {
  const dis = ed && !c.ro ? '' : ' disabled';
  const off = !ed || c.ro;
  if (c.t === 'ta') return mnTa(c.rot, c.k, v, { ob: c.ob, rows: 3, dis: off });
  if (c.t === 'i') return mnF(c.rot, c.k, v == null ? '' : v, { type: 'number', ob: c.ob, dis: off, extra: ' step="1"' });
  if (c.t === 'dl') return mnF(c.rot, c.k, v || '', { type: /^\d{4}-\d\d-\d\d$/.test(v || '') || !v ? 'date' : 'text', ob: c.ob, dis: off });
  if (c.t === 'p') return mnSel(c.rot, c.k, [['', '— sem responsável —'], ...pessoasSecao('aud', v || null).map(p => [p.id, p.nome])], v || '', { dis: off });
  if (c.t === 'r') return mnSel(c.rot, c.k, [['', '— nenhuma —'], ...autS.d[c.ref].map(x => [x.id, AUT_REFS[c.ref](x)])], v || '', { dis: off });
  if (c.t === 's') {
    const ops = c.fixa ? [...(c.ops || []), ...(v && !(c.ops || []).includes(v) ? [v] : [])] : [...new Set([...(c.ops || []), ...lista.map(x => x[c.k]).filter(Boolean), ...(v ? [v] : [])])];
    return mnSel(c.rot, c.k, [c.fixa || c.ob ? ['', '— escolher —'] : ['', ''], ...ops.map(o => [o, o])], v || '', { ob: c.ob, dis: off });
  }
  return mnF(c.rot, c.k, v, { ob: c.ob, dis: off, w: c.mx > 200 });
}
const AUT_CLASSE_ABA = { aut_in: 'Interna', aut_ex: 'Externa', aut_cf: 'Cliente' };
function autAbrir(ent, id, classe) {
  const lista = autS.d[ent],
    x = id ? lista.find(z => z.id === +id) : null,
    ed = autEd();
  if (id && !x) return;
  const novo = !x;
  autS.versao = x ? x.versao : '';
  const campos = autCampos(ent)
    .map(c => autCampoHtml(c, x ? x[c.k] : c.k === 'estado' && c.ops ? c.ops[0] : c.k === 'classe' ? classe || AUT_CLASSE_ABA[tab] || '' : '', ed, lista))
    .join('');
  const botoes = (ed ? `<button class="p" data-aut="guardar" data-ent="${ent}" data-id="${x ? x.id : ''}">${novo ? 'Criar' : 'Guardar'}</button>` : '') + (x ? emfBt('aut') : '');
  const comAnexos = ['prog', 'cons', 'efic'].includes(ent);
  let extra = '';
  if (x) {
    const fecho = ent === 'cons' ? autFechoHtml(x, ed) : '';
    const enviar = ed ? `<div class="aut-anx-l"><label>Nota (opcional)<input id="aut-anx-nota" maxlength="300" placeholder="Ex.: relatório assinado"></label><label>Ficheiro<input id="aut-anx-f" type="file" data-mini="Escolher ficheiro"></label><button class="s" data-aut="anxEnviar" data-ent="${ent}" data-id="${x.id}">Anexar</button></div>` : '';
    extra = modelo('auditorias/extra', { fecho, anexos: comAnexos ? modelo('auditorias/anexos', { enviar }) : '' });
  }
  mnDlg(modelo('auditorias/form', { titulo: e((novo ? 'Novo registo' : 'Registo') + ' · ' + AUT_NOMES[ent]), campos, botoes, extra }), 'aut');
  if (x) {
    if (comAnexos) autAnexosCarregar(ent, x.id);
    autHistCarregar(ent, x.id);
  }
}
const AUT_NOMES = { prog: 'Auditoria do programa', cons: 'Constatação', efic: 'Verificação de eficácia', docs: 'Documento do dossiê', lac: 'Lacuna', rot: 'Tarefa do roteiro', req: 'Requisito', fon: 'Fonte de aspetos e perigos' };
autA.abrir = d => autAbrir(d.ent, d.id);
autA.novo = d => autAbrir(d.ent, null, d.classe);
autA.guardar = async d => {
  const f = mnLer('#aut-form'),
    falta = autCampos(d.ent).find(c => c.ob && !c.ro && !String(f[c.k] ?? '').trim());
  if (falta) return toast(`Preencha «${falta.rot}».`, 'erro');
  if (d.id) f.versao = autS.versao; // se outra pessoa gravou entretanto, o servidor recusa (nada se perde sem aviso)
  await mnEnviar(d.id ? 'PUT' : 'POST', `/api/aut/${d.ent}${d.id ? '/' + d.id : ''}`, f);
  mnFechar();
  toast(d.id ? 'Guardado.' : 'Criado.');
  await autCarregar();
};
autA.apagar = async d => {
  const x = autS.d[d.ent].find(z => z.id === +d.id);
  if (!x) return;
  const k = ENT_TITULO[d.ent];
  if (!(await confirmar(`Apagar «${x[k]}»? Vai para a Reciclagem (com os anexos) e pode ser restaurado.`, { perigo: true, ok: 'Apagar' }))) return;
  await mnEnviar('DELETE', `/api/aut/${d.ent}/${d.id}`);
  toast('Enviado para a Reciclagem.');
  await autCarregar();
};
const ENT_TITULO = { prog: 'cod', cons: 'cod', efic: 'ocorr', docs: 'ficheiro', lac: 'lacuna', rot: 'tarefa', req: 'clausula', fon: 'fonte' };

// ---------------------------------------------------------------- fechar e reabrir uma constatação
function autFechoHtml(x, ed) {
  if (!ed || x.classe === undefined) return '';
  const fechada = !!x.decisao || /^Fechada|^Validada/.test(x.estado || '');
  const info = x.decisao ? `Fechada em <b>${e(mnData(x.fechada_em))}</b> · decisão: <b>${e(x.decisao)}</b>.` : fechada ? 'Estado de fecho escrito à mão (sem decisão registada).' : x.efPend ? `Tem <b>${x.efPend}</b> verificação(ões) de eficácia por concluir.` : 'Ainda por fechar.';
  const botao = x.decisao || fechada ? `<button class="s" data-aut="reabrir" data-id="${x.id}">Reabrir</button>` : `<button class="p" data-aut="fechar" data-id="${x.id}">Fechar a constatação…</button>`;
  return `<section class="mn-cartao aut-sec"><h3>Fecho da constatação</h3><p class="note">${info}</p><div class="bar">${botao}</div></section>`;
}
autA.fechar = async d => {
  const x = autS.d.cons.find(z => z.id === +d.id);
  if (!x) return;
  if (x.efPend && !(await confirmar(`Esta constatação tem ${x.efPend} verificação(ões) de eficácia ainda por concluir. Fechar mesmo assim?`, { perigo: false, ok: 'Continuar' }))) return;
  mnDlg(modelo('auditorias/fechar', { titulo: e('Fechar «' + x.cod + '»'), aviso: '<p class="note">Escolha se as ações tomadas foram eficazes. Fica registado no histórico, com a data.</p>', decisoes: '<option value="">— escolher —</option><option>Eficaz</option><option>Não eficaz</option>', hoje: autHoje() }), 'aut');
  autS.fechando = x.id;
};
autA.fecharOk = async () => {
  const f = mnLer('#aut-ffecho');
  if (!f.decisao) return toast('Escolha a decisão de eficácia.', 'erro');
  await mnEnviar('POST', `/api/aut/cons/${autS.fechando}/fechar`, f);
  mnFechar();
  toast('Constatação fechada.');
  await autCarregar();
};
autA.reabrir = d => {
  const x = autS.d.cons.find(z => z.id === +d.id);
  if (!x) return;
  mnDlg(modelo('auditorias/reabrir', { titulo: e('Reabrir «' + x.cod + '»') }), 'aut');
  autS.fechando = x.id;
};
autA.reabrirOk = async () => {
  const f = mnLer('#aut-freab');
  if (!String(f.motivo || '').trim()) return toast('Escreva o motivo da reabertura.', 'erro');
  await mnEnviar('POST', `/api/aut/cons/${autS.fechando}/reabrir`, f);
  mnFechar();
  toast('Constatação reaberta.');
  await autCarregar();
};

// ---------------------------------------------------------------- anexos e histórico (dentro da janela de um registo)
const autTam = n => (n >= 1048576 ? (n / 1048576).toFixed(1).replace('.', ',') + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB');
const autDH = s => (s ? s.slice(8, 10) + '/' + s.slice(5, 7) + '/' + s.slice(0, 4) + ' ' + s.slice(11, 16) : '');
async function autAnexosCarregar(ent, id) {
  const b = $('#aut-anx');
  if (!b) return;
  try {
    const L = (await mnGet(`/api/aut/anexos?ent=${ent}&id=${id}`)).anexos;
    b.innerHTML = L.length
      ? `<div class="mn-w"><table class="mn-tab"><thead><tr><th>Ficheiro</th><th>Nota</th><th>Quando / quem</th><th>Tam.</th><th></th></tr></thead><tbody>${L.map(
          f => `<tr><td><a href="/api/aut/anexos/${f.id}" target="_blank" rel="noopener">${e(f.nome)}</a></td><td>${e(f.nota)}</td><td>${e(autDH(f.em))}<small> ${e(f.por)}</small></td><td>${autTam(f.tamanho)}</td><td>${autApagar() ? `<button class="s perigo" data-aut="anxApagar" data-id="${f.id}" data-ent="${ent}" data-reg="${id}">Apagar</button>` : ''}</td></tr>`
        ).join('')}</tbody></table></div>`
      : '<p class="note">Ainda sem anexos.</p>';
  } catch (x) {
    b.innerHTML = `<p class="bad">${e(x.message || String(x))}</p>`;
  }
}
autA.anxEnviar = async d => {
  const f = $('#aut-anx-f')?.files[0];
  if (!f) return toast('Escolha um ficheiro.', 'erro');
  if (f.size > 15 * 1024 * 1024) return toast('O ficheiro é demasiado grande (máximo 15 MB).', 'erro');
  const r = await api(`/api/aut/anexos?ent=${d.ent}&id=${d.id}&nome=${encodeURIComponent(f.name)}&nota=${encodeURIComponent($('#aut-anx-nota').value)}`, { method: 'POST', body: f });
  if (r.ok === false) return;
  toast('Anexo guardado.');
  await autAnexosCarregar(d.ent, +d.id);
  autCarregar(true);
};
autA.anxApagar = async d => {
  if (!(await confirmar('Apagar este anexo? Vai para a Reciclagem e pode ser restaurado.', { perigo: true, ok: 'Apagar' }))) return;
  await mnEnviar('DELETE', '/api/aut/anexos/' + d.id);
  toast('Enviado para a Reciclagem.');
  await autAnexosCarregar(d.ent, +d.reg);
  autCarregar(true);
};
async function autHistCarregar(ent, id) {
  const b = $('#aut-hist');
  if (!b) return;
  try {
    const L = (await mnGet(`/api/aut/historico?ent=${ent}&id=${id}`)).linhas;
    const acao = { criar: 'Criado', alterar: 'Alterado', apagar: 'Apagado', fechar: 'Fechada', reabrir: 'Reaberta' };
    b.innerHTML = L.length
      ? `<div class="mn-w"><table class="mn-tab"><thead><tr><th>Quando</th><th>Quem</th><th>O quê</th><th>Antes</th><th>Depois</th></tr></thead><tbody>${L.map(
          l => `<tr><td>${e(autDH(l.em))}</td><td>${e(l.por)}</td><td><b>${e(acao[l.acao] || l.acao)}</b>${l.campo ? ' · ' + e(l.campo) : ''}${l.motivo ? `<small> ${e(l.motivo)}</small>` : ''}</td><td>${e(l.antes)}</td><td>${e(l.depois)}</td></tr>`
        ).join('')}</tbody></table></div>`
      : '<p class="note">Sem alterações registadas desde que o histórico existe.</p>';
  } catch (x) {
    b.innerHTML = `<p class="bad">${e(x.message || String(x))}</p>`;
  }
}

// ---------------------------------------------------------------- Administração (avisos, textos e Reciclagem)
const autAdAbas = () => [['avisos', 'Avisos'], ['textos', 'Textos'], ['lixeira', 'Reciclagem']];
function autAdminV() {
  if (!podeVer('autadm')) return autPagina('Administração', '', '<div class="mn-vazio">Sem acesso à administração.</div>');
  const abas = autAdAbas(),
    sub = abas.some(x => x[0] === autS.adSub) ? autS.adSub : 'avisos';
  return modelo('auditorias/admin', {
    cabecalho: mnCab('Administração', 'Avisos, textos descritivos e Reciclagem das Auditorias. Quem tem acesso define-se em Configurações › Utilizadores.', ''),
    abas: abas.map(([k, t]) => `<button role="tab" aria-selected="${sub === k}" data-aut="adSub" data-k="${k}">${t}</button>`).join(''),
    corpo: { avisos: autAdAvisos, textos: autAdTextos, lixeira: vLix }[sub]()
  });
}
autA.adSub = d => {
  autS.adSub = d.k;
  autS.cfg = null;
  autS.txt = null;
  LIX = null;
  render();
};
function autAdAvisos() {
  if (autS.cfg === null) {
    autS.cfg = 'a';
    mnGet('/api/aut/config')
      .then(r => {
        autS.cfg = r;
        mnDestIniciar(r.destinatariosIds, r.pessoas, autAdEd());
        if (tab === 'aut_ad') render();
      })
      .catch(x => toast(x.message, 'erro'));
  }
  if (autS.cfg === 'a') return '<div class="mn-vazio">A carregar…</div>';
  const c = autS.cfg,
    ed = autAdEd(),
    dis = ed ? '' : ' disabled';
  return modelo('auditorias/avisos', {
    quando: 'Os avisos são criados às segundas-feiras, a partir das 07:00, enquanto houver pontos a pedir atenção. Cada responsável (Pessoa) recebe só as suas linhas.',
    tipos:
      mnCk('Auditorias em atraso e a realizar em breve', 'avisarAuditorias', c.avisarAuditorias, !ed) +
      mnCk('Verificações de eficácia e ações em atraso ou a vencer', 'avisarEficacia', c.avisarEficacia, !ed) +
      mnCk('Lacunas com o prazo ultrapassado', 'avisarLacunas', c.avisarLacunas, !ed) +
      mnCk('NC/PAC por fechar sem responsável (só no resumo completo)', 'avisarConstatacoes', c.avisarConstatacoes, !ed) +
      mnCk('Lembrar cada <b>responsável</b> dos <b>seus</b> pontos', 'avisarResponsaveis', c.avisarResponsaveis, !ed),
    destinatarios: mnDestHtml(),
    dias: `<div class="f">${mnF('Avisar quantos dias antes (auditorias e prazos a vencer)', 'diasAntes', c.diasAntes, { type: 'number', dis: !ed, extra: ' min="0" max="365"' })}</div>`,
    ativos: c.alertasAtivos ? 'checked' : '',
    desativar: dis,
    ultimo: c.ultimoAlerta ? `Último dia em que foram criados avisos: ${e(c.ultimoAlerta)}.` : 'Ainda não foram criados avisos.',
    botoes: ed ? '<div class="bar"><button class="p" data-aut="cfgOk">Guardar</button><button class="s" data-aut="avisosJa">Criar os avisos agora</button><button class="s" data-aut="prev">Ver o resumo de hoje</button></div>' : '<div class="bar"><button class="s" data-aut="prev">Ver o resumo de hoje</button></div>'
  });
}
autA.cfgOk = async () => {
  const f = mnLer('#aut-fcfg');
  await mnEnviar('PUT', '/api/aut/config', { ...f, diasAntes: +f.diasAntes, destinatariosIds: MN_DEST.ids });
  toast('Configuração guardada.');
  autS.cfg = null;
  render();
};
autA.avisosJa = async () => {
  const r = await mnEnviar('POST', '/api/aut/alertas/enviar', {});
  toast(r.criadas + ' aviso(s) criado(s) nas Notificações.');
};
autA.prev = async () => {
  const r = await mnGet('/api/aut/alertas/previsao');
  mnDlg(modelo('auditorias/resumo-dia', { n: r.n + (r.n === 1 ? ' ponto' : ' pontos'), destinatarios: r.destinatarios.length ? e(r.destinatarios.join(', ')) : '<b>ninguém ainda</b> (é preciso uma conta ligada a uma Pessoa)', texto: e(r.texto || 'Nada a avisar hoje.') }), 'autadm');
};
function autAdTextos() {
  if (autS.txt === null) {
    autS.txt = 'a';
    mnGet('/api/aut/textos')
      .then(r => {
        autS.txt = r.textos;
        if (tab === 'aut_ad') render();
      })
      .catch(x => toast(x.message, 'erro'));
  }
  if (autS.txt === 'a') return '<div class="mn-vazio">A carregar…</div>';
  const ed = autAdEd();
  const blocos = autS.txt
    .map(
      t => `<div class="aut-txt-b"><label class="w"><b>${e(t.rot)}</b>${t.alterado ? ` <span class="mn-c a">alterado</span><small> ${e(autDH(t.em))} ${e(t.por)}</small>` : ''}<textarea id="aut-t-${t.chave}" rows="4" maxlength="4000"${ed ? '' : ' disabled'}>${e(t.texto)}</textarea></label>${
        ed ? `<div class="bar"><button class="p" data-aut="txtOk" data-k="${t.chave}">Guardar</button>${t.alterado ? `<button class="s" data-aut="txtRepor" data-k="${t.chave}">Repor o original</button>` : ''}</div>` : ''
      }</div>`
    )
    .join('');
  return modelo('auditorias/textos', { blocos });
}
autA.txtOk = async d => {
  const r = await mnEnviar('PUT', '/api/aut/textos', { chave: d.k, texto: $('#aut-t-' + d.k).value });
  autS.txt = r.textos;
  toast('Texto guardado.');
  autCarregar(true);
  render();
};
autA.txtRepor = async d => {
  if (!(await confirmar('Voltar ao texto de origem? O texto alterado perde-se.', { perigo: true, ok: 'Repor' }))) return;
  const r = await mnEnviar('PUT', '/api/aut/textos', { chave: d.k, texto: '' });
  autS.txt = r.textos;
  toast('Texto reposto.');
  autCarregar(true);
  render();
};
