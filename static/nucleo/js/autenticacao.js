/* build:4 */
/* =====================================================================
   AUTENTICAÇÃO — ecrã de entrada, criação do primeiro administrador e alteração de palavra-passe.
   ===================================================================== */

/** Ecrã simples (entrada / primeiro administrador). */
function telaAuth(titulo, corpo) {
  $('#nav').innerHTML = '';
  $('#us').innerHTML = '';
  $('#app').innerHTML = `<div class="login">${marcaLogin()}<h2 style="margin-top:0">${titulo}</h2>${corpo}</div>`;
  verSenhas();
}

/** Ecrã de entrada (utilizador e palavra-passe). */
function ecraLogin(msg) {
  document.body.classList.remove('com-lat', 'lat-aberta');
  EQ = null; // os equipamentos do utilizador anterior não ficam em memória
  if (typeof aplicarTema === 'function') aplicarTema();
  if ($('#dlg').open) $('#dlg').close();
  telaAuth(
    'Iniciar sessão',
    modelo('nucleo/ecra-login', { mensagem: e(msg || '') })
  );
  setSt('');
  $('#lu').focus();
  $('#lf').onsubmit = async ev => {
    ev.preventDefault();
    try {
      const j = await jpost('/api/login', 'POST', { username: $('#lu').value.trim(), senha: $('#lp').value });
      U = j.utilizador;
      iniciarNavegacao();
      await load();
    } catch (x) {
      $('#lm').textContent = x.message;
      $('#lp').value = '';
    }
  };
}

/** Ecrã de primeira utilização: cria o administrador. */
function ecraSetup() {
  telaAuth(
    'Configuração inicial',
    modelo('nucleo/ecra-setup')
  );
  $('#lf').onsubmit = async ev => {
    ev.preventDefault();
    if ($('#lp').value !== $('#lp2').value) {
      $('#lm').textContent = 'As palavras-passe não coincidem.';
      return;
    }
    try {
      const j = await jpost('/api/setup', 'POST', {
        nome: $('#sn').value.trim(),
        username: $('#lu').value.trim(),
        senha: $('#lp').value
      });
      U = j.utilizador;
      iniciarNavegacao();
      await load();
    } catch (x) {
      $('#lm').textContent = x.message;
    }
  };
}

/** Janela de alterar a palavra-passe (só administradores). */
function editSenha() {
  $('#dlg').innerHTML =
    modelo('nucleo/edit-senha');
  abrirDialogo();
  $('#cx').onclick = () => $('#dlg').close();
  $('#sv').onclick = async () => {
    if ($('#s2').value !== $('#s3').value) {
      $('#em').textContent = 'As palavras-passe novas não coincidem.';
      return;
    }
    try {
      await jpost('/api/senha', 'POST', { atual: $('#s1').value, nova: $('#s2').value });
      $('#dlg').close();
      setSt('Palavra-passe alterada');
    } catch (x) {
      $('#em').textContent = x.message;
    }
  };
}

/** Logótipo e nome do sistema no topo dos ecrãs de entrada. */
const marcaLogin = () =>
  `<div class="login-marca">${APAR.logo ? `<img src="/api/logo?v=${encodeURIComponent(APAR.logoV)}" alt="">` : ''}<b>${e(APAR.titulo)}</b></div>`;

/** Põe um botão «👁» ao lado de cada campo de palavra-passe para a mostrar ou esconder. */
function verSenhas() {
  document.querySelectorAll('.login input[type=password]').forEach(inp => {
    const w = document.createElement('span');
    w.className = 'pw';
    inp.before(w);
    w.append(inp);
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'ver';
    b.title = 'Mostrar ou esconder a palavra-passe';
    b.setAttribute('aria-label', 'Mostrar ou esconder a palavra-passe');
    b.textContent = '👁';
    b.onclick = () => {
      inp.type = inp.type === 'password' ? 'text' : 'password';
      inp.focus();
    };
    w.append(b);
  });
}
