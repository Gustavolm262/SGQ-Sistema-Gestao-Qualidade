/* build:3 */
/* =====================================================================
   MANUTENÇÃO › FERRAMENTAS — 1) verificação de integridade dos dados, 2) histórico de um registo (Auditoria + Reciclagem com «Restaurar»),
   3) «ver como» outro utilizador (só leitura). O servidor está em sgq/comum/acesso/suporte.py (rotas /api/suporte/…).
   Botões: data-fe="…". Só administradores com a Manutenção liberada.
   ===================================================================== */

let FER = { int: null, hist: null, q: '', vc: null, ocupado: '' }; // int = resultado da verificação; hist = resultado da pesquisa; vc = lista de utilizadores
const [feA] = mnRegistar('fe');

const feIco = { ok: ['✔', 'ok'], info: ['ℹ', ''], aviso: ['⚠', 'warn'], erro: ['✖', 'bad'] };

function feInteg() {
  if (FER.ocupado === 'int') return '<p class="note">A verificar…</p>';
  if (!FER.int) return '<p class="note">Procura registos que já não apontam para nada, e-mails presos, ficheiros vazios e outros sinais de problema. Só lê; nada é alterado.</p><div class="bar"><button class="p" data-fe="verificar">Verificar agora</button></div>';
  const v = FER.int,
    seguras = v.verificacoes.filter(x => x.corrigivel).map(x => x.id);
  return `<p class="${v.problemas ? 'warn' : 'ok'}"><b>${v.problemas ? v.problemas + ' ponto(s) a ver' : 'Tudo em ordem'}</b> <span class="note">· verificado em ${fmt(v.em.slice(0, 10))} ${e(v.em.slice(11, 16))}</span></p>
  <div class="bar"><button class="p" data-fe="verificar">Verificar de novo</button>${seguras.length ? `<button class="s" data-fe="corrigir" data-ids="${seguras.join(',')}" title="Apaga só o que já não aponta para nada. Fica na Auditoria.">Corrigir tudo o que é seguro</button>` : ''}</div>
  <div class="tw"><table><tr><th></th><th>Verificação</th><th>Casos</th><th></th></tr>${v.verificacoes
    .map(x => {
      const [ic, cls] = feIco[x.gravidade] || feIco.info;
      return `<tr><td class="${cls}" style="white-space:nowrap"><b>${ic}</b></td><td><b>${e(x.titulo)}</b><div class="note">${e(x.explica)}</div>${x.exemplos.length ? `<div class="note">Exemplos: ${x.exemplos.map(e).join(' · ')}${x.n > x.exemplos.length ? ` … (+${x.n - x.exemplos.length})` : ''}</div>` : ''}</td><td>${x.n}</td><td>${x.corrigivel ? `<button class="s" data-fe="corrigir" data-ids="${e(x.id)}">Corrigir</button>` : ''}</td></tr>`;
    })
    .join('')}</table></div>`;
}

function feHist() {
  const caixa = `<div class="bar"><input id="fe-q" placeholder="Número ou texto do registo (ex.: RMM-0012, NC-2026-004, nome do cliente)" value="${e(FER.q)}" style="min-width:340px"><button class="p" data-fe="pesquisar">Pesquisar</button></div>`;
  if (FER.ocupado === 'hist') return caixa + '<p class="note">A pesquisar…</p>';
  const h = FER.hist;
  if (!h) return caixa + '<p class="note">Mostra quem criou, alterou e apagou um registo, e quando. Se foi apagado e ainda está na Reciclagem, pode restaurá-lo daqui.</p>';
  const apag = h.apagados.length
    ? `<h4>Apagados (na Reciclagem)</h4><div class="tw"><table><tr><th>Registo</th><th>Apagado por</th><th>Quando</th><th></th></tr>${h.apagados
        .map(x => `<tr><td>${e(x.titulo)} <span class="note">${e(x.entidade)}</span></td><td>${e(x.por)}</td><td>${fmt(x.em.slice(0, 10))} ${e(x.em.slice(11, 16))}</td><td><button class="s" data-fe="restaurar" data-id="${x.id}">Restaurar</button></td></tr>`)
        .join('')}</table></div>`
    : '';
  const aud = h.auditoria.length
    ? `<h4>Auditoria (${h.auditoria.length}${h.auditoria.length >= h.limite ? ', só as mais recentes' : ''})</h4><div class="tw" style="max-height:45vh;overflow:auto"><table><tr><th>Quando</th><th>Quem</th><th>Ação</th><th>Onde</th><th>Detalhe</th></tr>${h.auditoria
        .map(x => `<tr><td style="white-space:nowrap">${fmt(x.quando.slice(0, 10))} ${e(x.quando.slice(11, 16))}</td><td>${e(x.utilizador)}</td><td>${e(x.acao)}</td><td>${e(x.entidade)}${x.ref ? ' · ' + e(x.ref) : ''}</td><td>${e(x.detalhe)}</td></tr>`)
        .join('')}</table></div>`
    : '<p class="note">Nada na Auditoria com esse texto.</p>';
  return caixa + apag + aud;
}

function feVc() {
  if (FER.vc === null) {
    mnGet('/api/suporte/ver-como')
      .then(r => (FER.vc = r.utilizadores))
      .catch(() => (FER.vc = []))
      .finally(() => emCfg('fer') && render());
    return '<p class="note">A carregar…</p>';
  }
  return `<p class="note">Abre o programa com as <b>permissões e o aspeto</b> do utilizador escolhido, para ver o que ele vê. É <b>só leitura</b> (nada se grava) e fica registado na Auditoria. Uma faixa no fundo do ecrã permite voltar ao seu utilizador.</p>
  <div class="bar"><select id="fe-vc" style="min-width:300px"><option value="">Escolha o utilizador…</option>${FER.vc.map(u => `<option value="${u.id}">${e(u.nome)} (${e(u.username)}${u.papel === 'admin' ? ', administrador' : ''})</option>`).join('')}</select><button class="p" data-fe="vercomo">Ver como este utilizador</button></div>`;
}

/** Desenha a aba «Ferramentas» da Manutenção. */
function vFer() {
  return modelo('comum/v-fer', { integ: feInteg(), hist: feHist(), vc: feVc() });
}

feA.verificar = async () => {
  FER.ocupado = 'int';
  render();
  try {
    FER.int = await mnGet('/api/suporte/integridade');
  } finally {
    FER.ocupado = '';
    render();
  }
};

feA.corrigir = async d => {
  if (!(await confirmar('Corrigir agora?\nApaga só o que já não aponta para nada (fica na Auditoria).'))) return;
  const r = await mnEnviar('POST', '/api/suporte/integridade/corrigir', { ids: d.ids.split(',') });
  FER.int = r.estado;
  toast('Correção feita: ' + Object.values(r.corrigidos).reduce((a, b) => a + b, 0) + ' registo(s) limpos.', 'ok');
  render();
};

feA.pesquisar = async () => {
  FER.q = ($('#fe-q') ? $('#fe-q').value : FER.q).trim();
  if (FER.q.length < 2) return toast('Escreva pelo menos 2 letras ou números.', 'erro');
  FER.ocupado = 'hist';
  render();
  try {
    FER.hist = await mnGet('/api/suporte/historico?q=' + encodeURIComponent(FER.q));
  } catch (x) {
    FER.hist = null;
    toast(x.message || String(x), 'erro');
  } finally {
    FER.ocupado = '';
    render();
  }
};

feA.restaurar = async d => {
  if (!(await confirmar('Restaurar este registo da Reciclagem?'))) return;
  await mnEnviar('POST', '/api/lixeira/' + d.id + '/restaurar');
  toast('Registo restaurado.', 'ok');
  await feA.pesquisar();
};

feA.vercomo = async () => {
  const id = $('#fe-vc') ? $('#fe-vc').value : '';
  if (!id) return toast('Escolha o utilizador.', 'erro');
  await mnEnviar('POST', '/api/suporte/ver-como', { id: +id });
  location.reload();
};

/** Faixa no topo quando o suporte está a «ver como» outro utilizador: o servidor devolve U.verComo. */
function faixaVerComo() {
  const antiga = document.getElementById('faixa-vercomo');
  if (antiga) antiga.remove();
  if (!U || !U.verComo) return;
  const f = document.createElement('div');
  f.id = 'faixa-vercomo';
  f.setAttribute('role', 'status');
  f.innerHTML = `<span>👁 A ver como <b>${e(U.nome)}</b> (${e(U.username)}) · só leitura · iniciado por ${e(U.verComo.porNome)}</span><button class="p" id="vercomo-sair">Voltar ao meu utilizador</button>`;
  document.body.prepend(f);
  document.getElementById('vercomo-sair').onclick = async () => {
    await api('/api/suporte/ver-como', { method: 'DELETE' });
    location.reload();
  };
}

function ligarFerramentas() {
  // atenção: o handler não pode devolver `false` (cancelaria a digitação das outras teclas)
  if ($('#fe-q')) {
    $('#fe-q').onkeydown = ev => {
      if (ev.key === 'Enter') feA.pesquisar();
    };
  }
}
