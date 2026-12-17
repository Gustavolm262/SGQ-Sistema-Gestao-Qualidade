/* build:1 */
/* =====================================================================
   MANUTENÇÃO › LIGAÇÃO À BASE DE DADOS — ver e mudar a ligação PostgreSQL em uso (ou voltar ao SQLite local), e trocar entre bases
   quando for preciso (ex.: duas bases separadas). Grava no config.ini (sgq/nucleo/config.py) e só entra em vigor ao reiniciar.
   O servidor (sgq/comum/acesso/manutencao.py, rotas /api/suporte/banco) só deixa o utilizador «suporte» ver ou mudar isto.
   Botões: data-lig="…".
   ===================================================================== */

let BC = null; // { url, host, porta, nome, utilizador, temSenha, motorAtivo } de GET /api/suporte/banco; null = por carregar
let BCmotor = null; // 'pg' | 'sq' — motor escolhido no formulário (por defeito, o que já está configurado)
let BCmanual = false; // true = campo único com o URL, em vez de servidor/porta/nome/utilizador/senha
let BCteste = null; // { ok, msg } do último «Testar ligação»; qualquer alteração ao formulário invalida-o (tem de testar de novo)
const [ligA] = mnRegistar('lig');

function vLig() {
  if (BC === null) {
    api('/api/suporte/banco')
      .then(r => r.json())
      .then(b => {
        BC = b;
        BCmotor = b.url || b.nome ? 'pg' : 'sq';
        BCmanual = !!b.url;
        if (emCfg('lig')) render();
      })
      .catch(x => {
        BC = { erro: x.message };
        if (emCfg('lig')) render();
      });
    return '<p class="note">A carregar…</p>';
  }
  if (BC.erro) return `<p class="bad">${e(BC.erro)}</p>`;
  const campos = `<div class="bar"><label>Nome do servidor <input id="lig-host" value="${e(BC.host)}" style="width:200px"></label><label>Porta <input id="lig-porta" value="${e(BC.porta)}" style="width:80px"></label></div>
    <div class="bar"><label>Nome da base de dados <input id="lig-nome" value="${e(BC.nome)}" style="width:220px"></label></div>
    <div class="bar"><label>Utilizador <input id="lig-utilizador" value="${e(BC.utilizador)}" style="width:160px"></label><label>Senha <input id="lig-senha" type="password" style="width:160px" placeholder="${BC.temSenha ? '(em branco mantém a atual)' : ''}"></label></div>`;
  const urlCampo = `<div class="bar"><label class="w">URL <input id="lig-url" value="${e(BC.url)}" style="width:100%" placeholder="postgresql://utilizador:senha@servidor:5432/nome"></label></div>`;
  return `<div class="apar">
    <p class="note">Em uso agora: <b>${e(BC.motorAtivo)}</b>${BC.motorAtivo === 'PostgreSQL' ? ` (${e(BC.host)}:${e(BC.porta)}/${e(BC.nome)})` : ''}</p>
    <p class="warn">Isto grava uma nova ligação, mas só entra em vigor ao reiniciar o servidor. Se os dados estiverem errados, o servidor pode não conseguir arrancar — use sempre «Testar ligação» antes de gravar.</p>
    <div class="subnav sub2" role="tablist"><button role="tab" aria-selected="${BCmotor === 'pg'}" data-lig="motor" data-v="pg">PostgreSQL</button><button role="tab" aria-selected="${BCmotor === 'sq'}" data-lig="motor" data-v="sq">SQLite local</button></div>
    ${
      BCmotor === 'sq'
        ? '<p class="note">Volta a usar o ficheiro de dados local (sem rede). Útil para testar ou para recuperar o acesso se a ligação ao PostgreSQL ficou mal configurada.</p>'
        : `<p><label class="ck"><input type="checkbox" id="lig-manual" ${BCmanual ? 'checked' : ''}> Escrever o URL direto, em vez de servidor/porta/nome/utilizador/senha</label></p>${BCmanual ? urlCampo : campos}`
    }
    <div class="bar"><button class="s" data-lig="testar">Testar ligação</button><span id="lig-msg">${
      BCteste ? `<span class="${BCteste.ok ? 'ok' : 'bad'}">${BCteste.ok ? '✔ Ligação feita com sucesso.' : '✖ ' + e(BCteste.msg)}</span>` : ''
    }</span></div>
    <div class="bar"><button class="p perigo" id="lig-guardar" data-lig="guardar"${BCteste && BCteste.ok ? '' : ' disabled'} title="${BCteste && BCteste.ok ? '' : 'Teste a ligação primeiro'}">Guardar e reiniciar</button></div>
  </div>`;
}

/** Os dados do formulário tal como estão a ser escritos (nunca inclui a senha em claro se o campo ficou em branco — isso o servidor resolve). */
function ligDados() {
  if (BCmotor === 'sq') return { sqlite: true };
  if (BCmanual) return { url: ($('#lig-url') || {}).value || '' };
  return { host: ($('#lig-host') || {}).value || '', porta: ($('#lig-porta') || {}).value || '', nome: ($('#lig-nome') || {}).value || '', utilizador: ($('#lig-utilizador') || {}).value || '', senha: ($('#lig-senha') || {}).value || '' };
}

ligA.motor = d => {
  BCmotor = d.v;
  BCteste = null;
  render();
};

ligA.testar = async () => {
  BCteste = null;
  const msg = $('#lig-msg');
  if (msg) msg.innerHTML = '<span class="note">A testar…</span>';
  try {
    await mnEnviar('POST', '/api/suporte/banco/testar', ligDados());
    BCteste = { ok: true };
  } catch (x) {
    BCteste = { ok: false, msg: x.message };
  }
  render();
};

ligA.guardar = async () => {
  if (!BCteste || !BCteste.ok) return;
  if (!(await confirmar('Vai gravar esta ligação e reiniciar o servidor agora. Quem estiver a usar o sistema perde a ligação por alguns segundos. Continuar?', { perigo: true, ok: 'Guardar e reiniciar' }))) return;
  try {
    await mnEnviar('POST', '/api/suporte/banco', ligDados());
    await mnEnviar('POST', '/api/servidor/reiniciar', { confirmar: 'REINICIAR' });
    toast('Ligação gravada. O servidor está a reiniciar…', 'ok');
  } catch (x) {
    toast(x.message, 'erro');
  }
};

/** Qualquer alteração a um campo da ligação invalida o teste anterior (tem de testar de novo antes de poder gravar). */
function ligarLigacaoBD() {
  document.querySelectorAll('#lig-host,#lig-porta,#lig-nome,#lig-utilizador,#lig-senha,#lig-url').forEach(el => {
    el.oninput = () => {
      if (BCteste) {
        BCteste = null;
        const b = $('#lig-guardar');
        if (b) {
          b.disabled = true;
          b.title = 'Teste a ligação primeiro';
        }
        const m = $('#lig-msg');
        if (m) m.innerHTML = '';
      }
    };
  });
  if ($('#lig-manual'))
    $('#lig-manual').onchange = ev => {
      BCmanual = ev.target.checked;
      BCteste = null;
      render();
    };
}
