/* build:1 */
'use strict';
/* CONFIGURAÇÕES › CÓPIAS e ATUALIZAÇÃO: cópia de segurança agendada/manual, descarregar, restaurar, e o ecrã de atualização do servidor.
   Parte de definicoes.js (que fica com Perfis e Alertas e chama ligarCopias()/ligarAtualizacao() em ligarDefinicoes()). Carrega logo a seguir a definicoes.js. */

// ------------------------------------------------------------------ CÓPIAS
let CP = null;

const tamanho = n => (n >= 1073741824 ? (n / 1073741824).toFixed(1) + ' GB' : n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB');

/** Carrega (uma vez) os dados de Backup e de Servidor/Atualização; as duas abas partilham o mesmo cache «CP». */
function cpCarregar() {
  api('/api/backup')
    .then(r => r.json())
    .then(async x => {
      try {
        x.srv = await (await api('/api/servidor')).json();
      } catch (er) {
        x.srv = null;
      }
      try {
        x.atu = U && U.papel === 'admin' ? (await (await api('/api/servidor/atualizacoes')).json()).lista : [];
      } catch (er) {
        x.atu = [];
      }
      CP = x;
      if (emCfg('cop') || emCfg('atu')) render();
    })
    .catch(x => {
      if (/bloqueada/.test(x.message)) {
        CP = null;
        U.manutencao = false;
        return render();
      }
      CP = { cfg: {}, copias: [], info: { log: [], erro: x.message } };
      setSt(x.message);
      if (emCfg('cop') || emCfg('atu')) render();
    });
}

/** Aba «Backup»: cópia automática, cópias existentes (descarregar, restaurar, apagar) e registo. */
function vCop() {
  if (CP === null) {
    cpCarregar();
    return '<p class="note">A carregar…</p>';
  }
  const c = CP.cfg,
    i = CP.info || {},
    pg = i.motor === 'PostgreSQL';
  const aviso = i.erro
    ? `<p class="bad">${e(i.erro)}</p>`
    : pg && !i.pgDump
      ? `<div class="aviso-pg"><p class="warn">O programa <b>pg_dump</b> não foi encontrado (o sistema procurou no PATH e em <code>C:\\Program Files\\PostgreSQL\\16\\bin</code>). Indique abaixo a pasta <b>bin</b> do PostgreSQL deste computador e guarde. Se o PostgreSQL não estiver instalado aqui, faça a cópia no servidor da base de dados (LEIA-ME.md, capítulo 8.6).</p>
 <div class="f"><label class="w">Pasta do PostgreSQL (onde está o pg_dump)<input id="cp-pg" value="${e(c.pastaPg || '')}" placeholder="ex.: C:\\Program Files\\PostgreSQL\\17\\bin"></label></div></div>`
      : '';
  return `<div class="apar" id="cop">
 <p class="note">Base de dados: <b>${e(i.motor || '')}</b> · pasta das cópias: <code>${e(i.pasta || '')}</code>${i.livre != null ? ' · espaço livre: ' + tamanho(i.livre) : ''}. Esta área é protegida (as cópias contêm todos os dados do sistema).</p>${aviso}
 <h2>Backup automático</h2>
 <div class="f1"><label><input type="checkbox" id="cp-on" ${c.ativo ? 'checked' : ''}> Fazer uma cópia por dia</label></div>
 <div class="f">
  <label>Hora da cópia diária (se o computador estiver desligado, faz-se ao ligar)<input type="time" id="cp-hora" value="${e(c.hora || '00:00')}"></label>
  <label>Cópias automáticas a guardar<input type="number" id="cp-n" min="1" max="365" value="${c.manter ?? 30}"></label>
  <label>Cópias «antes da atualização» a guardar<input type="number" id="cp-an" min="1" max="50" value="${c.manterAntes ?? 3}"></label>
  <label class="w">Segunda cópia numa pasta externa (disco de rede ou externo; deixe vazio para não usar)<input id="cp-ext" value="${e(c.pastaExtra || '')}" placeholder="ex.: D:\\Copias-SGQ ou \\\\servidor\\copias"></label>
  <label>Dias a guardar na pasta externa<input type="number" id="cp-dx" min="1" max="3650" value="${c.manterDiasExtra ?? 30}"></label>
 </div>
 <div class="bar"><button class="p" id="cp-sv">Guardar definições</button><span id="cp-m" class="note"></span></div>
 <h2>Cópias existentes</h2>
 <div class="bar"><button class="p" id="cp-agora"${pg && !i.pgDump ? ' disabled' : ''}>Fazer cópia agora</button><span class="sp"></span><span class="note">${CP.copias.length} cópia(s). As automáticas e as «antes da atualização» mais antigas são apagadas sozinhas (ficam as últimas N automáticas e as últimas «antes da atualização» que definiu acima); as manuais e as «antes do restauro» ficam até as apagar.</span></div>
 <div class="tw"><table><tr><th>Ficheiro</th><th>Tipo</th><th>Data</th><th>Tamanho</th><th></th></tr>${
   CP.copias
     .map(
       (x, k) =>
         `<tr><td>${e(x.nome)}</td><td>${e(x.tipo)}</td><td>${dt(x.em)}</td><td>${tamanho(x.tamanho)}</td><td class="acoes"><a class="s btn" href="/api/backup/${encodeURIComponent(x.nome)}" download>Descarregar</a>${x.config && U.papel === 'admin' ? ` <a class="s btn" href="/api/backup/${encodeURIComponent(x.nome)}/config" download title="config.ini guardado com esta cópia">config.ini</a>` : ''} <button type="button" class="s" data-rest="${k}">Restaurar…</button> <button type="button" class="s" data-capag="${k}">Apagar</button></td></tr>`
     )
     .join('') || '<tr><td colspan="5" class="note">Ainda não há cópias.</td></tr>'
 }</table></div>
 ${i.log && i.log.length ? `<h2>Registo recente (o mais recente em cima)</h2><pre class="logcp">${i.log.map(e).join('\n')}</pre>` : ''}</div>`;
}

/** Aba «Manutenção/Atualização»: aviso de atualização (suporte), servidor (reiniciar) e atualização do programa. */
function vAtu() {
  if (CP === null) {
    cpCarregar();
    return '<p class="note">A carregar…</p>';
  }
  return `<div class="apar" id="atu">${U.suporte ? avisoCard() : ''}${servidorCard(CP.srv, CP.atu) || '<p class="note">Sem informação do servidor.</p>'}</div>`;
}

/** Cartão «Servidor»: versão, ficheiros do site e botão de reinício (só administradores). */
function servidorCard(sv, atu) {
  if (!sv) return '';
  const velhos = (sv.ficheiros || []).filter(f => !f.ok);
  const cliente = typeof SGQ_VERSAO !== 'undefined' ? SGQ_VERSAO : '';
  const avisoF = velhos.length
    ? modelo('comum/servidor-card-3', { ficheirosVelhos: velhos.map(f => `<b>${e(f.f)}</b> (${f.tem === null ? 'em falta' : 'versão ' + f.tem + ', esperada ' + f.esperado})`).join(', ') })
    : '';
  const num = v => String(v || '').split('.').map(x => parseInt(x, 10) || 0);
  const maisNovo = (a, b) => {
    const A = num(a), B = num(b);
    for (let k = 0; k < 3; k++) if ((A[k] || 0) !== (B[k] || 0)) return (A[k] || 0) > (B[k] || 0);
    return false;
  };
  const noServidor = sv.versaoSite || sv.versao;
  const avisoV = cliente && cliente !== noServidor
    ? maisNovo(cliente, noServidor)
      ? modelo('comum/servidor-card-2', { cliente: e(cliente), noServidor: e(noServidor), pid: e(sv.pid), inicio: e(sv.inicio) })
      : `<p class="warn">Este navegador ainda tem a versão <b>${e(cliente)}</b> do site e o servidor está na <b>${e(noServidor)}</b>. Carregue em <b>Ctrl+F5</b>.</p>`
    : '';
  const adm = U && U.papel === 'admin';
  const porta = sv.porta || location.port,
    ligar = `<p class="note">Nome servidor: <b>${e(sv.nomeMaquina || location.hostname)}</b>, porta: <b>${e(porta)}</b></p>`;
  return modelo('comum/servidor-card', { versao: e(sv.versao), motor: e(sv.motor), python: e(sv.python), inicio: e(sv.inicio), supervisionado: sv.supervisionado ? ' · arranca sozinho se parar' : ' · sem arranque automático (o reinício abre um processo novo)', avisoF, avisoV, adm: adm ? '<button class="p perigo" id="sv-rei">Reiniciar servidor</button>' : '', dicaReiniciar: adm ? 'Útil depois de atualizar ficheiros. Quem estiver a usar o sistema perde a ligação por alguns segundos.' : 'Só os administradores podem reiniciar o servidor.', ligar, blocoAtualizar: adm ? atualizarBloco(atu || []) : '' });
}

/** Bloco «Atualizar o programa»: envia o .zip, verifica, mostra o que muda, aplica e permite reverter a última atualização. */
function atualizarBloco(atu) {
  return modelo('comum/atualizar-bloco', { atu: atu.length
     ? `<div class="tw"><table><tr><th>Data</th><th>Por</th><th>Versão</th><th>Ficheiros</th><th></th></tr>${atu
         .map(a => `<tr><td>${dt(a.em)}</td><td>${e(a.por)}</td><td>${e(a.de)} → ${e(a.para)}</td><td title="${e([...(a.ficheiros.criados || []).map(f => '+ ' + f), ...(a.ficheiros.substituidos || []).map(f => '~ ' + f), ...(a.ficheiros.removidos || []).map(f => '− ' + f)].join('\n'))}">${a.n}</td><td class="acoes">${a.estado === 'revertida-auto' ? '<span class="bad">revertida automaticamente</span>' : a.estado === 'pendente' ? '<span class="warn">a aguardar confirmação</span>' : a.revertida ? '<span class="note">revertida</span>' : a.podeReverter ? `<button class="s" data-sv-rev="${e(a.nome)}">Reverter</button>` : a.arquivada ? '<span class="note" title="Só a última atualização fica com cópia para restaurar; desta só se guarda o registo">só registo</span>' : ''}</td></tr>`)
         .join('')}</table></div>`
     : '<p class="note">Ainda não foram feitas atualizações por aqui.</p>' });
}

/** Janela simples (fora do #dlg) para os passos da atualização. */
function svJanela(html) {
  const d = document.createElement('dialog');
  d.className = 'cdlg';
  d.style.cssText = 'width:min(720px,88vw);max-height:min(80dvh,calc(100dvh - 56px));overflow:auto';
  d.innerHTML = html;
  document.body.appendChild(d);
  d.addEventListener('close', () => d.remove());
  d.showModal();
  d.scrollTop = 0; // abre sempre no topo (o foco no último botão não deve deixar o título escondido)
  return d;
}
const svFech = d => d.querySelector('[data-fechar]') && (d.querySelector('[data-fechar]').onclick = () => d.close());

/** Pede o reinício e diz para onde ir depois (o endereço muda ao ligar/desligar o HTTPS, por isso não se recarrega sozinho). */
async function svReiniciarPara(d, url) {
  try {
    await jpost('/api/servidor/reiniciar', 'POST', { confirmar: 'REINICIAR' });
  } catch (x) {
    return toast(x.message, 'erro');
  }
  d.innerHTML = `<p><b>A reiniciar o servidor…</b></p><p>Dentro de alguns segundos abra: <a href="${e(url)}">${e(url)}</a></p>`;
}

async function svPacote(f) {
  const m = $('#sv-zip-m');
  m.textContent = 'A verificar o pacote…';
  try {
    const r = await (await api('/api/servidor/atualizar/previsao', { method: 'POST', body: f })).json();
    m.textContent = '';
    const badge = { novo: 'ok', alterado: 'warn', igual: 'note', remover: 'bad' };
    // o que muda (alterado, novo, a remover) vem primeiro; os «sem alteração» ficam no fim (a ordem original mantém-se dentro de cada grupo)
    const ordem = l => [...l].sort((a, b) => ['alterado', 'novo', 'remover', 'igual'].indexOf(a.estado) - ['alterado', 'novo', 'remover', 'igual'].indexOf(b.estado));
    const d = svJanela(modelo('comum/sv-pacote-2', { versaoAtual: e(r.versaoAtual), versaoNova: e(r.versaoNova), erros: r.erros.map(x => `<p class="bad">✗ ${e(x)}</p>`).join(''), avisos: r.avisos.map(x => `<p class="warn">⚠ ${e(x)}</p>`).join(''), ordem: ordem(r.ficheiros).map(x => `<tr><td class="${badge[x.estado]}">${x.estado === 'igual' ? 'sem alteração' : x.estado}</td><td>${e(x.f)}</td><td>${tamanho(x.tam)}</td></tr>`).join(''), ignorados: r.ignorados.length ? `<details><summary class="note">${r.ignorados.length} ficheiro(s) do .zip ignorado(s)</summary><ul class="note">${r.ignorados.slice(0, 40).map(x => `<li>${e(x.f)} — ${e(x.motivo)}</li>`).join('')}</ul></details>` : '', versaoNovidade: e((r.novidade && r.novidade.versao) || r.versaoNova), tituloNovidade: e((r.novidade && r.novidade.titulo) || ''), textoNovidade: e(((r.novidade && r.novidade.itens) || []).join('\n')), podeAplicar: r.podeAplicar ? '' : ' disabled' }));
    svFech(d);
    d.querySelector('[data-ap]').onclick = async ev => {
      ev.target.disabled = true;
      d.querySelector('#sv-ap-m').textContent = '';
      try {
        const a = await jpost('/api/servidor/atualizar/aplicar', 'POST', { confirmar: 'APLICAR', token: r.token, copiaAntes: d.querySelector('#sv-cbd').checked, reiniciar: d.querySelector('#sv-auto').checked, versaoNome: d.querySelector('#sv-vn').value.trim(), titulo: d.querySelector('#sv-vt').value.trim(), itens: d.querySelector('#sv-vi').value.split('\n').map(x => x.trim()).filter(Boolean) });
        CP = null;
        if (a.reiniciando) {
          d.close();
          return svAguardarAtualizacao(a);
        }
        d.innerHTML = modelo('comum/sv-pacote', { ficheiros: a.ficheiros, versaoNova: e(a.versaoNova), copiaBD: a.copiaBD ? ` Cópia da base de dados: <code>${e(a.copiaBD)}</code>.` : '' });
        svFech(d);
        d.querySelector('[data-rei]').onclick = () => {
          d.close();
          reiniciarServidor(true);
        };
        d.addEventListener('close', () => emCfg('atu') && render());
      } catch (x) {
        d.querySelector('#sv-ap-m').textContent = x.message;
        ev.target.disabled = false;
      }
    };
  } catch (x) {
    m.textContent = '';
    toast(x.message, 'erro');
  }
  $('#sv-zip').value = '';
}

async function svReverter(nome) {
  if (!(await confirmar('Reverter esta atualização?\nOs ficheiros voltam à versão anterior (a base de dados não é alterada). Depois é preciso reiniciar o servidor.', { ok: 'Reverter' }))) return;
  try {
    const r = await jpost('/api/servidor/atualizar/reverter', 'POST', { confirmar: 'REVERTER', nome });
    CP = null;
    const d = svJanela(modelo('comum/sv-reverter', { versao: e(r.versao) }));
    svFech(d);
    d.querySelector('[data-rei]').onclick = () => {
      d.close();
      reiniciarServidor(true);
    };
    d.addEventListener('close', () => emCfg('atu') && render());
  } catch (x) {
    toast(x.message, 'erro');
  }
}

/** Depois de «Aplicar» com reinício automático: espera que o servidor volte, diz se a atualização ficou confirmada ou foi revertida sozinha, e recarrega. */
async function svAguardarAtualizacao(a) {
  const d = document.createElement('dialog');
  d.className = 'cdlg';
  d.innerHTML = `<p id="rei-m"><b>A atualizar para a versão ${e(a.versaoNova)}…</b><br>O servidor está a reiniciar. Esta janela acompanha o resultado.</p>`;
  document.body.appendChild(d);
  d.showModal();
  const t0 = Date.now();
  let caiu = false;
  const fim = (html, recarregar) => {
    d.querySelector('#rei-m').innerHTML = html;
    d.insertAdjacentHTML('beforeend', `<div class="bar"><button type="button" class="p" id="rei-x">${recarregar ? 'Recarregar a página' : 'Fechar'}</button></div>`);
    d.querySelector('#rei-x').onclick = () => (recarregar ? location.reload() : d.remove());
  };
  const sonda = async () => {
    let vivo = false;
    try {
      vivo = (await fetch('/api/aparencia', { cache: 'no-store' })).ok;
    } catch (x) {}
    if (!vivo) caiu = true;
    if (vivo && (caiu || Date.now() - t0 > 8000)) {
      try {
        const r = await (await fetch('/api/novidades', { cache: 'no-store' })).json();
        const u = r.ultima;
        if (u && u.estado === 'revertida-auto') return fim(`<b>A atualização não arrancou e foi desfeita automaticamente.</b><br>O programa voltou à versão ${e(u.de)}. Veja o motivo em Configurações › Diagnóstico.`, true);
        if (u && u.estado === 'pendente' && Date.now() - t0 < 60000) return setTimeout(sonda, 2000);
      } catch (x) {}
      return location.reload();
    }
    if (Date.now() - t0 > 150000) return fim('<b>O servidor não voltou a responder.</b><br>Use o <code>reiniciar-oculto.bat</code> no computador do servidor (se a atualização estiver com problema, será revertida sozinha ao fim de 3 arranques).');
    setTimeout(sonda, 1500);
  };
  setTimeout(sonda, 3000);
}

/** Pede o reinício, mostra uma janela de espera e recarrega a página quando o servidor volta a responder. */
async function reiniciarServidor(semConfirmar) {
  if (!semConfirmar && !(await confirmar('Reiniciar o servidor agora?\nQuem estiver a usar o sistema fica sem ligação por alguns segundos.', { ok: 'Reiniciar' }))) return;
  try {
    await jpost('/api/servidor/reiniciar', 'POST', { confirmar: 'REINICIAR' });
  } catch (x) {
    return toast(x.message, 'erro');
  }
  const d = document.createElement('dialog');
  d.className = 'cdlg';
  d.innerHTML = '<p id="rei-m"><b>A reiniciar o servidor…</b><br>Esta página recarrega sozinha quando ele voltar.</p>';
  document.body.appendChild(d);
  d.showModal();
  const t0 = Date.now();
  let caiu = false;
  const sonda = async () => {
    let vivo = false;
    try {
      vivo = (await fetch('/api/aparencia', { cache: 'no-store' })).ok;
    } catch (x) {}
    if (!vivo) caiu = true;
    if (vivo && (caiu || Date.now() - t0 > 6000)) return location.reload();
    if (Date.now() - t0 > 90000) {
      d.querySelector('#rei-m').innerHTML = '<b>O servidor não voltou a responder.</b><br>Use o <code>reiniciar-oculto.bat</code> no computador do servidor e depois carregue em Ctrl+F5.';
      d.insertAdjacentHTML('beforeend', '<div class="bar"><button type="button" class="s" id="rei-x">Fechar</button></div>');
      d.querySelector('#rei-x').onclick = () => d.remove();
      return;
    }
    setTimeout(sonda, 1500);
  };
  setTimeout(sonda, 2500);
}

function lerBackupForm() {
  return {
    ativo: $('#cp-on').checked,
    hora: $('#cp-hora').value || '00:00',
    manter: +$('#cp-n').value,
    manterAntes: +$('#cp-an').value,
    pastaExtra: $('#cp-ext').value.trim(),
    manterDiasExtra: +$('#cp-dx').value,
    pastaPg: $('#cp-pg') ? $('#cp-pg').value.trim() : (CP.cfg.pastaPg || '')
  };
}

function ligarAtualizacao() {
  if (!$('#atu')) return;
  if ($('#sv-rei')) $('#sv-rei').onclick = () => reiniciarServidor();
  if ($('#sv-zip')) $('#sv-zip').onchange = ev => ev.target.files[0] && svPacote(ev.target.files[0]);
  document.querySelectorAll('[data-sv-rev]').forEach(b => (b.onclick = () => svReverter(b.dataset.svRev)));
}

function ligarCopias() {
  if (!$('#cop')) return;
  const m = (t, cls) => {
    $('#cp-m').textContent = t;
    $('#cp-m').className = cls || 'note';
  };
  $('#cp-sv').onclick = async () => {
    try {
      CP = Object.assign(CP, await jpost('/api/backup', 'PUT', lerBackupForm()));
      toast('Definições das cópias guardadas.', 'ok');
      render();
    } catch (x) {
      m(x.message, 'bad');
    }
  };
  $('#cp-agora').onclick = async () => {
    $('#cp-agora').disabled = true;
    $('#cp-agora').textContent = 'A copiar…';
    try {
      const r = await jpost('/api/backup/agora', 'POST', {});
      toast('Cópia criada: ' + r.nome, 'ok');
    } catch (x) {
      toast(x.message, 'erro');
    }
    CP = null;
    render();
  };
  document.querySelectorAll('[data-capag]').forEach(
    b =>
      (b.onclick = async () => {
        const x = CP.copias[+b.dataset.capag];
        if (!(await confirmar(`Apagar a cópia «${x.nome}»? Esta ação não se desfaz.`, { ok: 'Apagar' }))) return;
        try {
          await api('/api/backup/' + encodeURIComponent(x.nome), { method: 'DELETE' });
          toast('Cópia apagada.', 'ok');
        } catch (er) {
          toast(er.message, 'erro');
        }
        CP = null;
        render();
      })
  );
  document.querySelectorAll('[data-rest]').forEach(b => (b.onclick = () => restaurarCopia(CP.copias[+b.dataset.rest])));
}

/** Restauro guiado: avisa do que acontece, pede para escrever RESTAURAR e só então avança. */
function restaurarCopia(x) {
  $('#dlg').innerHTML = modelo('comum/restaurar-copia', { data: dt(x.em), nome: e(x.nome), config: x.config && U.papel === 'admin' ? '<label style="display:block;margin:10px 0"><input type="checkbox" id="rs-cfg"> Restaurar também o <b>config.ini</b> guardado com esta cópia (para repor uma máquina inteira; o atual fica em config.ini.bak e só vale depois de reiniciar o servidor)</label>' : '' });
  abrirDialogo();
  $('#cx').onclick = () => $('#dlg').close();
  $('#rs1').oninput = () => ($('#rs-ok').disabled = $('#rs1').value.trim() !== 'RESTAURAR');
  $('#rs-ok').onclick = async () => {
    $('#rs-ok').disabled = true;
    $('#rs-ok').textContent = 'A restaurar…';
    try {
      const r = await jpost('/api/backup/restaurar', 'POST', { nome: x.nome, confirmar: 'RESTAURAR', restaurarConfig: !!($('#rs-cfg') && $('#rs-cfg').checked) });
      $('#dlg').close();
      toast('Cópia restaurada. Estado anterior guardado em ' + r.seguranca + (r.configRestaurada ? '. config.ini restaurado: reinicie o servidor' : '') + '. A recarregar…', 'ok');
      setTimeout(() => location.reload(), r.configRestaurada ? 4000 : 1800);
    } catch (er) {
      $('#em').textContent = er.message;
      $('#rs-ok').textContent = 'Restaurar agora';
      $('#rs-ok').disabled = false;
    }
  };
}
