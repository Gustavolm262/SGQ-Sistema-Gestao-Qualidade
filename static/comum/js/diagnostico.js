/* build:26 */
/* =====================================================================
   CONFIGURAÇÕES › DIAGNÓSTICO (só administradores): o que mudou em cada versão e o registo do servidor, legível no ecrã.
   Também mostra, depois de uma atualização, um aviso «O que mudou» uma vez por versão (e se foi revertida automaticamente).
   ===================================================================== */

let DIA = null; // { log, nov } carregado de /api/diagnostico/log e /api/novidades
let SAU = null; // Manutenção › Geral › saúde do sistema
let GER = null; // Manutenção › Geral: { itens, uso } de /api/servidor/geral

/** Uma frase acima dos cartões: «Tudo em ordem» ou o que pede atenção (cores dos cartões: verde, âmbar, vermelho). */
function resumoSaude(S0, corBk, corDisco, corLig) {
  const mal = [], atencao = [];
  [[corBk, 'backup'], [corDisco, 'espaço em disco'], [corLig, 'ligações à base de dados']].forEach(([c, t]) => (c === 'bad' ? mal : c === 'warn' ? atencao : []).push(t));
  (S0.erros.programa ? mal : S0.erros.ambiente ? atencao : []).push('erros do servidor');
  return mal.length ? `<p class="bad"><b>Atenção urgente:</b> ${mal.join(', ')}.</p>` : atencao.length ? `<p class="warn"><b>A acompanhar:</b> ${atencao.join(', ')}.</p>` : '<p class="ok"><b>Tudo em ordem.</b></p>';
}

/** Manutenção › Geral: definições só do suporte (por agora, quanto tempo se guardam os dados antigos). */
function vGer() {
  if (GER === null) {
    api('/api/servidor/geral')
      .then(r => r.json())
      .then(g => {
        GER = g;
        if (emCfg('ger')) render();
      })
      .catch(x => {
        GER = { itens: [], uso: {}, erro: x.message };
        if (emCfg('ger')) render();
      });
    return '<p class="note">A carregar…</p>';
  }
  if (SAU === null && !vGer.p) {
    vGer.p = true;
    api('/api/servidor/saude')
      .then(r => r.json())
      .then(v => (SAU = v))
      .catch(() => (SAU = { erro: true }))
      .finally(() => {
        vGer.p = false;
        if (emCfg('ger')) render();
      });
  }
  const gb = n => (n == null ? '—' : n >= 1073741824 ? (n / 1073741824).toFixed(1) + ' GB' : (n / 1048576).toFixed(0) + ' MB'),
    tempo = s => (s >= 86400 ? Math.floor(s / 86400) + ' d ' : '') + Math.floor((s % 86400) / 3600) + ' h ' + Math.floor((s % 3600) / 60) + ' min',
    S0 = SAU && !SAU.erro ? SAU : null,
    pctLivre = S0 && S0.disco.total ? Math.round((100 * S0.disco.livre) / S0.disco.total) : null,
    hBk = S0 && S0.backup.ultima ? (Date.now() - new Date(S0.backup.ultima.replace(' ', 'T') + 'Z')) / 3600000 : null,
    // cores: verde = em ordem · âmbar = atenção · vermelho = agir já
    corBk = hBk === null || hBk > 48 ? 'bad' : hBk > 24 ? 'warn' : 'ok',
    notaBk = hBk === null ? 'Faça uma cópia em Backup.' : hBk > 48 ? 'há ' + Math.floor(hBk / 24) + ' dias: faça já uma cópia' : hBk > 24 ? 'há mais de 24 h: confirme o backup automático' : S0.backup.n + ' cópia(s) guardada(s)',
    corDisco = pctLivre === null ? '' : pctLivre < 10 ? 'bad' : pctLivre < 20 ? 'warn' : 'ok',
    corLig = S0 && S0.banco.ligacoes != null && S0.banco.maximo ? (S0.banco.ligacoes / S0.banco.maximo >= 0.9 ? 'bad' : S0.banco.ligacoes / S0.banco.maximo >= 0.7 ? 'warn' : '') : '',
    cartao = (t, v, cls, nota) => `<div class="tile"><span class="note">${t}</span><b class="${cls || ''}">${v}</b>${nota ? `<span class="note">${nota}</span>` : ''}</div>`,
    saude = !S0
      ? `<p class="note">${SAU && SAU.erro ? 'Não foi possível ler a saúde do sistema.' : 'A carregar a saúde do sistema…'}</p>`
      : `${resumoSaude(S0, corBk, corDisco, corLig)}<div class="tiles">${[
          cartao('Versão', e(S0.versao), '', 'ligado há ' + tempo(S0.ligadoHa)),
          cartao('Último backup', S0.backup.ultima ? fmt(S0.backup.ultima.slice(0, 10)) : 'nenhum', corBk, notaBk),
          cartao('Espaço livre', gb(S0.disco.livre), corDisco, pctLivre !== null ? pctLivre + '% do disco' + (pctLivre < 10 ? ': pouco espaço!' : pctLivre < 20 ? ': a ficar curto' : '') : ''),
          cartao('Base de dados', gb(S0.banco.tamanho), corLig, e(S0.banco.motor) + (S0.banco.ligacoes != null ? ' · ' + S0.banco.ligacoes + (S0.banco.maximo ? ' de ' + S0.banco.maximo : '') + ' ligações' + (corLig ? ': perto do limite' : '') : '')),
          cartao('Erros desde ontem', S0.erros.programa, S0.erros.programa ? 'bad' : S0.erros.ambiente ? 'warn' : 'ok', S0.erros.ambiente + ' de ambiente · ' + S0.erros.avisos + ' avisos')
        ].join('')}</div>`;
  const u = GER.uso || {},
    nota = {
      auditoria_meses: `Hoje há ${u.auditoria || 0} registo(s)${u.auditoriaDesde ? ', o mais antigo de ' + fmt(u.auditoriaDesde) : ''}. A auditoria é a memória do sistema: só se apaga o que passou do prazo. 0 = nunca apagar.`,
      lixeira_dias: `Hoje há ${u.lixeira || 0} item(ns) na Reciclagem. Passado o prazo, são apagados definitivamente. 0 = nunca apagar. (O mesmo valor também se vê na Reciclagem, em Administração.)`,
      email_dias: `Hoje há ${u.email || 0} mensagem(ns) na fila. As mensagens antigas (enviadas ou não) são apagadas passado o prazo.`
    };
  const eqApagar = `<label class="ck"><input type="checkbox" id="ger-eqapagar"${GER.opcoes && GER.opcoes.eqApagarUsados ? ' checked' : ''}> Permitir apagar cadastros de Máquinas que já foram usados</label><p class="note">Normalmente desligado: um equipamento com intervenções, uma intervenção preventiva já feita, um material com movimentos de stock ou uma família/grupo em uso <b>não se apagam</b> (põe-se «Inativo»), para o histórico ficar intacto. Ligue só se for mesmo necessário e volte a desligar depois. Atenção: apagar um equipamento com intervenções apaga também essas intervenções (não vão para a Reciclagem). Fica tudo registado na Auditoria.</p>`;
  return modelo('comum/v-ger', { erro: GER.erro ? `<p class="bad">${e(GER.erro)}</p>` : '', saude, eqApagar, itens: GER.itens
   .map(i => `<label class="w">${e(i.nome)} (${e(i.unidade)}) *<input type="number" min="${i.min}" max="${i.max}" step="1" data-ger="${e(i.chave)}" value="${i.valor}"><span class="note">${e(nota[i.chave] || '')} Padrão: ${i.padrao}.</span></label>`)
   .join('') });
}

function ligarGeral() {
  if (!$('#ger-ok')) return;
  const ler = () => Object.fromEntries([...document.querySelectorAll('[data-ger]')].map(x => [x.dataset.ger, x.value]));
  const gravar = async corpo => {
    $('#ger-m').textContent = '';
    try {
      GER = await jpost('/api/servidor/geral', 'POST', corpo);
      toast('Guardado.', 'ok');
      render();
    } catch (x) {
      $('#ger-m').textContent = x.message;
    }
  };
  $('#ger-ok').onclick = () => gravar({ ...ler(), eqApagarUsados: !!($('#ger-eqapagar') && $('#ger-eqapagar').checked) });
  $('#ger-rep').onclick = () => gravar(Object.fromEntries(GER.itens.map(i => [i.chave, i.padrao])));
}

let diaRolo = null; // posição da página antes de filtrar: volta-se a ela quando o registo chega
let diaF = { cat: 'programa', de: '', ate: '', texto: '', semana: '' }; // semana = um dia da semana mostrada (vazio = a atual); «de/até» substituem a semana

function diaRepor() {
  if (!diaRolo) return;
  const r = diaRolo;
  diaRolo = null;
  window.scrollTo(0, r.y);
  if (r.m && document.querySelector('main')) document.querySelector('main').scrollTop = r.m;
}

function vDia() {
  if (DIA === null) {
    const q = new URLSearchParams({ cat: diaF.cat, de: diaF.de, ate: diaF.ate, texto: diaF.texto, semana: diaF.semana, limite: 200 });
    Promise.all([api('/api/diagnostico/log?' + q).then(r => r.json()), api('/api/novidades').then(r => r.json())])
      .then(([log, nov]) => {
        DIA = { log, nov };
        if (emCfg('dia')) {
          render();
          diaRepor();
        }
      })
      .catch(x => {
        if (/bloqueada/.test(x.message)) {
          DIA = null;
          U.manutencao = false;
          return render();
        }
        DIA = { log: { entradas: [], total: 0, tamanho: 0, ficheiros: 0, resumo: { erros: 0, avisos: 0, dias: 7 } }, nov: { versao: '', lista: [] }, erro: x.message };
        if (emCfg('dia')) {
          render();
          diaRepor();
        }
      });
    return '<p class="note">A carregar…</p>';
  }
  const { log, nov } = DIA,
    r = log.resumo || {},
    personalizado = !!(diaF.de || diaF.ate),
    hoje = new Date().toISOString().slice(0, 10),
    ehAtual = !personalizado && log.ate >= hoje,
    nivCls = { ERROR: 'bad', CRITICAL: 'bad', WARNING: 'warn' };
  return modelo('comum/v-dia', { erro: DIA.erro ? `<p class="bad">${e(DIA.erro)}</p>` : '', versao: e(nov.versao), dias: r.dias || 7, erros: r.erros ? 'bad' : '', nErros: r.erros || 0, ambiente: r.ambiente || 0, avisos: r.avisos || 0, opcoesTipo: [['programa', 'Erros do programa'], ['ambiente', 'Ambiente e operação (porta, e-mail, cópias, atualizações)'], ['', 'Tudo (inclui informação)']].map(([v, l]) => `<option value="${v}"${diaF.cat === v ? ' selected' : ''}>${l}</option>`).join(''), de: e(diaF.de), ate: e(diaF.ate), texto: e(diaF.texto), personalizado: personalizado ? '<button class="s" id="dia-semanal">Voltar à vista semanal</button>' : '', botoesSemanaOff: personalizado ? ' disabled' : '', rotuloPeriodo: personalizado ? 'Intervalo escolhido: ' : 'Semana de ', semanaDe: fmt(log.de), semanaAte: fmt(log.ate), ehAtual: ehAtual || personalizado ? ' disabled' : '', botaoSemanaAtual: !ehAtual && !personalizado ? '<button class="s" id="dia-hoje">Semana atual</button>' : '', total: log.total, notaMostradas: log.total > log.entradas.length ? `, a mostrar as ${log.entradas.length} mais recentes` : '', ficheiros: log.ficheiros, tamanho: tamanho(log.tamanho || 0), linhas: log.entradas.map(x => `<tr><td style="white-space:nowrap">${fmt(x.data)} ${e(x.hora)}</td><td class="${nivCls[x.nivel] || ''}">${e(x.nivel)}</td><td>${x.codigo ? `<span class="note" title="Veja a solução em docs/se-nao-abre.md"><b>[${e(x.codigo)}]</b></span> ` : ''}<button class="s" style="float:right;margin-left:8px" data-dia-cp="${log.entradas.indexOf(x)}" title="Copia esta entrada, com a versão do programa, para enviar ao suporte">Copiar</button><pre style="margin:0;white-space:pre-wrap;font:inherit">${e(x.texto)}</pre>${x.n > 1 ? `<div class="note">Repetido ${x.n} vezes (desde ${e(x.primeira)}).</div>` : ''}</td></tr>`).join('') ||
   '<tr><td colspan="3" class="note">Nada com estes filtros. Mude o campo «Mostrar» ou o intervalo de datas.</td></tr>' });
}

function ligarDiagnostico() {
  ligarManutencao();
  if (!$('#dia-filtrar')) return;
  const recarregar = () => {
    diaRolo = { y: window.scrollY, m: document.querySelector('main') ? document.querySelector('main').scrollTop : 0 };
    DIA = null;
    render();
  };
  const mover = dias => {
    const d = new Date(DIA.log.de + 'T00:00:00Z');
    d.setUTCDate(d.getUTCDate() + dias);
    diaF.semana = d.toISOString().slice(0, 10);
    recarregar();
  };
  $('#dia-filtrar').onclick = () => {
    diaF = { cat: $('#dia-niv').value, de: $('#dia-de').value, ate: $('#dia-ate').value, texto: $('#dia-txt').value.trim(), semana: diaF.semana };
    recarregar();
  };
  $('#dia-limpar').onclick = async () => {
    if (!(await confirmar('Limpar o registo do servidor?\nAs linhas atuais deixam de existir (descarregue-o antes se precisar). Fica apenas a indicação na Auditoria.'))) return;
    await jpost('/api/diagnostico/log/limpar', 'POST', {});
    toast('Registo limpo.', 'ok');
    recarregar();
  };
  // «Copiar»: uma entrada (ou todas as da lista) em texto simples, com a versão do programa, pronta para colar numa mensagem ao suporte
  const textoEntrada = x => `${x.data} ${x.hora} [${x.codigo || x.nivel}] ${x.texto}${x.n > 1 ? ` (repetido ${x.n} vezes)` : ''}`;
  const copiar = async txt => {
    try {
      await navigator.clipboard.writeText(txt);
    } catch (_) {
      const t = document.createElement('textarea');
      t.value = txt;
      document.body.appendChild(t);
      t.select();
      document.execCommand('copy');
      t.remove();
    }
    toast('Copiado: cole na mensagem ao suporte.', 'ok');
  };
  document.querySelectorAll('[data-dia-cp]').forEach(b => (b.onclick = () => copiar(`SGQ ${SGQ_VERSAO}\n` + textoEntrada(DIA.log.entradas[+b.dataset.diaCp]))));
  if ($('#dia-copiar')) $('#dia-copiar').onclick = () => copiar(`SGQ ${SGQ_VERSAO}\n` + DIA.log.entradas.map(textoEntrada).join('\n\n'));
  $('#dia-ant').onclick = () => mover(-7);
  $('#dia-seg').onclick = () => mover(7);
  if ($('#dia-hoje')) $('#dia-hoje').onclick = () => { diaF.semana = ''; recarregar(); };
  if ($('#dia-semanal')) $('#dia-semanal').onclick = () => { diaF.de = diaF.ate = ''; recarregar(); };
  $('#dia-txt').onkeydown = ev => {
    if (ev.key === 'Enter') $('#dia-filtrar').click();
  };
}

/** Depois de uma atualização: mostra ao administrador, uma vez por versão, o que mudou (e avisa se uma atualização foi revertida sozinha). */
/** «Sobre o programa»: versão, data da última atualização e as novidades mais recentes (menu do utilizador). */
async function abrirSobre() {
  let n = { versao: SGQ_VERSAO, lista: [] };
  try {
    n = await (await api('/api/novidades')).json();
  } catch (_) {}
  const l = n.lista || [],
    ult = l[0] || {};
  $('#dlg').innerHTML = modelo('comum/abrir-sobre', { versao: e(n.versao || SGQ_VERSAO), data: ult.data ? ` · atualizado em ${e(fmt(ult.data))}` : '', historico: l.length ? l.slice(0, 20).map((v, i) => `<details${i === 0 ? ' open' : ''}><summary><b>${e(v.versao)}</b> — ${e(v.titulo)} <span class="note">${v.data ? e(fmt(v.data)) : ''}</span></summary><ul>${v.itens.map(x => `<li>${e(x)}</li>`).join('')}</ul></details>`).join('') : '<p class="note">Sem novidades registadas.</p>' });
  abrirDialogo();
  $('#sobre-x').onclick = () => $('#dlg').close();
}

async function avisoNovidades() {
  if (!U || U.papel !== 'admin') return;
  try {
    const ult = (await (await api('/api/novidades')).json()).ultima;
    if (ult && ult.estado === 'revertida-auto' && ult.avisar) {
      await jpost('/api/servidor/atualizacoes/lido', 'POST', {});
      return svJanelaAviso(modelo('comum/aviso-novidades', { para: e(ult.para), de: e(ult.de), motivo: e(ult.motivo) }));
    }
    let visto = '';
    try {
      visto = localStorage.getItem('sgq-novidades-' + U.username) || '';
    } catch (x) {}
    const n = await (await api('/api/novidades?desde=' + encodeURIComponent(visto))).json();
    if (!visto) {
      // primeira vez neste navegador: só regista a versão atual, sem incomodar
      try {
        localStorage.setItem('sgq-novidades-' + U.username, n.ultimaEntrada || n.versao);
      } catch (x) {}
      return;
    }
    if (!n.lista.length) return;
    try {
      // guarda a novidade mais recente mostrada (e não o nome da versão exibida, que pode ser diferente): assim só volta a aparecer com uma entrada nova
      localStorage.setItem('sgq-novidades-' + U.username, n.ultimaEntrada || n.lista[0].versao);
    } catch (x) {}
    svJanelaAviso(`<h3 style="margin-top:0">O que mudou</h3>${n.lista.map(v => `<h4>Versão ${e(v.versao)} — ${e(v.titulo)}</h4><ul>${v.itens.map(i => `<li>${e(i)}</li>`).join('')}</ul>`).join('')}`);
  } catch (x) {}
}

function svJanelaAviso(html) {
  const d = svJanela(html + '<div class="bar"><button class="p" data-fechar>Entendi</button></div>');
  svFech(d);
}

/** Área «Manutenção»: pede a palavra-passe do suporte (exceto ao utilizador suporte) e mostra Backup e Diagnóstico. */
function vMan() {
  if (!U.suporte && !U.manutencao) {
    return modelo('comum/v-man');
  }
  const L = [['ger', 'Geral'], ['cop', 'Backup'], ['atu', 'Manutenção/Atualização'], ['dia', 'Diagnóstico'], ['ses', 'Sessões'], ['bd', 'Base de dados'], ['fer', 'Ferramentas']];
  if (U.suporte) L.push(['lig', 'Ligação à base de dados']);
  return `<div class="subnav sub2" role="tablist">${L.map(([k, l]) => `<button role="tab" aria-selected="${k === manSub}" data-ms="${k}">${l}</button>`).join('')}<span class="sp"></span>${
    U.suporte ? '<button class="s" id="man-senha">Mudar a palavra-passe</button>' : '<button class="s" id="man-bloq">Bloquear de novo</button>'
  }</div>${manSub === 'ger' ? vGer() : manSub === 'dia' ? vDia() : manSub === 'atu' ? vAtu() : manSub === 'ses' ? vSes() : manSub === 'bd' ? vBd() : manSub === 'fer' ? vFer() : manSub === 'lig' ? vLig() : vCop()}`;
}

function ligarManutencao() {
  if (tab !== 'cfg' || cfgSub !== 'man') return;
  ligarAvisoManutencao();
  if (manSub === 'ses') ligarSessoes();
  if (manSub === 'ger') ligarGeral();
  if (manSub === 'fer') ligarFerramentas();
  if (manSub === 'lig') ligarLigacaoBD();
  if ($('#man-ok')) {
    const entrar = async () => {
      $('#man-m').textContent = '';
      try {
        await jpost('/api/manutencao/desbloquear', 'POST', { senha: $('#man-pw').value });
        U.manutencao = true;
        CP = null;
        DIA = null;
        render();
      } catch (x) {
        $('#man-m').textContent = x.message;
        $('#man-pw').select();
      }
    };
    $('#man-ok').onclick = entrar;
    $('#man-pw').onkeydown = ev => {
      if (ev.key === 'Enter') entrar();
    };
    $('#man-pw').focus();
  }
  document.querySelectorAll('[data-ms]').forEach(
    b =>
      (b.onclick = () => {
        manSub = b.dataset.ms;
        BD = null;
        SES = null;
        CP = null;
        DIA = null;
        GER = null;
        SAU = null;
        BC = null;
        render();
      })
  );
  if ($('#man-bloq'))
    $('#man-bloq').onclick = async () => {
      await jpost('/api/manutencao/bloquear', 'POST', {});
      U.manutencao = false;
      render();
    };
  if ($('#man-senha'))
    $('#man-senha').onclick = () => {
      const d = svJanela(modelo('comum/ligar-manutencao'));
      svFech(d);
      d.querySelector('#mp-ok').onclick = async () => {
        try {
          await jpost('/api/manutencao/senha', 'POST', { nova: d.querySelector('#mp-n').value });
          d.close();
          toast('Palavra-passe da manutenção alterada.', 'ok');
        } catch (x) {
          d.querySelector('#mp-m').textContent = x.message;
        }
      };
    };
}

/* ---------------------------------------------------------------- Aviso de atualização e modo manutenção */
let MAN = { fase: 'nenhuma', desvio: 0 }; // estado lido do servidor; «desvio» = relógio do servidor − relógio deste computador

/** Cartão do suporte: avisa os utilizadores e, passado o tempo, fecha o acesso a todos menos ao suporte. */
function avisoCard() {
  const f = MAN.fase;
  return modelo('comum/aviso-card', { avisoAtualizacao: f === 'nenhuma'
     ? `<p class="note" style="margin:0 0 8px">Antes de atualizar, avise os outros utilizadores para gravarem o trabalho. Quando o tempo acabar, o acesso fecha para todos e só o suporte fica ligado, até carregar em «Encerrar manutenção».</p>
 <div class="f" style="display:flex;gap:10px;flex-wrap:wrap;align-items:end"><label>Manutenção dentro de (minutos)<input type="number" id="av-min" min="0" max="180" value="5" style="width:90px"></label>
 <label style="flex:1;min-width:220px">Mensagem (opcional)<input id="av-msg" maxlength="300" placeholder="ex.: Atualização do sistema"></label><button class="p perigo" id="av-ok">Aviso de atualização</button></div><p class="note" style="margin:6px 0 0">Com 0 minutos, a manutenção começa já.</p>`
     : f === 'aviso'
       ? `<p style="margin:0 0 8px">⚠ Aviso enviado: o sistema entra em manutenção em <b id="av-rest">…</b>. Os outros utilizadores veem a contagem no ecrã.</p><div class="bar"><button class="s" id="av-cancel">Cancelar aviso</button></div>`
       : `<p style="margin:0 0 8px">🔧 <b>Manutenção ativa:</b> só o suporte tem acesso. Faça a atualização e, no fim, encerre a manutenção.</p><div class="bar"><button class="p" id="av-cancel">Encerrar manutenção</button></div>` });
}

function ligarAvisoManutencao() {
  if ($('#av-ok'))
    $('#av-ok').onclick = async () => {
      const min = +$('#av-min').value;
      if (!(await confirmar(`Enviar o aviso? Daqui a ${min} minuto(s) o acesso fecha para todos, exceto para o suporte.`, { ok: 'Enviar aviso', perigo: true }))) return;
      try {
        await jpost('/api/manutencao/aviso', 'POST', { minutos: min, mensagem: $('#av-msg').value });
        await avisoManutencao();
        render();
      } catch (x) {
        $('#av-m').textContent = x.message;
      }
    };
  if ($('#av-cancel'))
    $('#av-cancel').onclick = async () => {
      await jpost('/api/manutencao/aviso/cancelar', 'POST', {});
      await avisoManutencao();
      render();
    };
}

const fmtResto = ms => {
  const s = Math.max(0, Math.ceil(ms / 1000));
  return String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
};

/** Lê o estado no servidor e mostra a faixa de aviso (todos), o bloqueio (todos menos o suporte) ou nada. */
async function avisoManutencao() {
  if (!U) return;
  let j;
  try {
    j = await (await fetch('/api/manutencao/aviso', { cache: 'no-store' })).json();
  } catch (x) {
    return;
  }
  const antes = MAN.fase;
  MAN = { ...j, desvio: j.agora - Date.now() };
  desenharFaixaManutencao();
  if (antes !== j.fase && U && U.suporte && tab === 'cfg' && cfgSub === 'man' && !$('#dlg').open) render();
}

function desenharFaixaManutencao() {
  let b = document.getElementById('man-faixa');
  const bloq = MAN.fase === 'manutencao' && !(U && U.suporte);
  const resto = MAN.fim - (Date.now() + MAN.desvio);
  if (MAN.fase === 'nenhuma' || !U) {
    if (b) b.remove();
    if (document.getElementById('av-rest')) document.getElementById('av-rest').textContent = '';
    return;
  }
  if (!b) {
    b = document.createElement('div');
    b.id = 'man-faixa';
    document.body.prepend(b); // no início da página, sem tapar o cabeçalho
  }
  const msg = MAN.mensagem ? ` — ${e(MAN.mensagem)}` : '';
  if (bloq) {
    b.style.cssText = 'position:fixed;inset:0;z-index:99999;background:#10151c;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:24px';
    b.innerHTML = modelo('comum/desenhar-faixa-manutencao', { msg });
  } else if (MAN.fase === 'aviso') {
    b.style.cssText = 'position:sticky;top:0;z-index:99998;background:#b45309;color:#fff;text-align:center;padding:8px 12px;font-weight:600';
    b.innerHTML = `⚠ Aviso de atualização: o sistema entra em manutenção em <span style="font-size:1.15em">${fmtResto(resto)}</span>${msg}. Termine e grave o que está a fazer.`;
    if (document.getElementById('av-rest')) document.getElementById('av-rest').textContent = fmtResto(resto);
  } else {
    b.style.cssText = 'position:sticky;top:0;z-index:99998;background:#7f1d1d;color:#fff;text-align:center;padding:6px 12px;font-weight:600';
    b.innerHTML = '🔧 Manutenção ativa: só o suporte tem acesso.';
  }
}

// a faixa e a contagem atualizam-se a cada segundo; o estado no servidor é lido de 5 em 5 segundos (ou logo que a contagem chega a zero)
let manTick = 0;
setInterval(() => {
  if (!U) return desenharFaixaManutencao();
  manTick++;
  if (MAN.fase === 'aviso' && MAN.fim - (Date.now() + MAN.desvio) <= 0) return avisoManutencao();
  if (manTick % 5 === 0) {
    if (MAN.fase === 'manutencao' && !U.suporte) {
      // bloqueado: quando o suporte encerrar, recarrega a página
      return fetch('/api/manutencao/aviso', { cache: 'no-store' })
        .then(r => r.json())
        .then(j => j.fase === 'nenhuma' && location.reload())
        .catch(() => {});
    }
    return avisoManutencao();
  }
  desenharFaixaManutencao();
}, 1000);
