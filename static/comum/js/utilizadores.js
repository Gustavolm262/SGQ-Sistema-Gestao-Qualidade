/* build:5 */
/* =====================================================================
   CONFIGURAÇÕES › UTILIZADORES — contas de acesso e permissões (só administradores).
   ===================================================================== */

let UL = null;

/* Utilizadores: a lista padrão (LP) */
LP.criar({
  id: 'utilizadores',
  ensina: { titulo: 'Ainda não há utilizadores', texto: 'Um utilizador é quem entra no programa, ligado a uma pessoa e a um perfil de acessos. Crie o primeiro para dar acesso a alguém.', novo: '#nu' },
  pg: 'usr',
  nome: 'Utilizadores',
  un: 'utilizadores',
  un1: 'utilizador',
  busca: 'Procurar por utilizador ou pessoa…',
  base: () => UL || [],
  chave: u => u.id,
  pesq: u => [u.username, u.pessoa, u.criadoPor].join(' '),
  abrir: u => editUser(UL.indexOf(u)),
  acoes: () => (podeEditarCfg('utilizadores') ? '<button class="p" id="nu">Novo utilizador</button> ' : '') + '<button class="s" id="nrel" title="Quem pode o quê: matriz de utilizadores e permissões, com exportação para Excel">Relatório de acessos</button>',
  vazio: () => 'Nenhum utilizador encontrado.',
  pilulas: [['', 'Todos', () => true], ['adm', 'Administradores', u => u.papel === 'admin'], ['uti', 'Utilizadores', u => u.papel !== 'admin'], ['ati', 'Ativos', u => u.ativo], ['des', 'Desativados', u => !u.ativo]],
  ordem: L => L.sort((a, b) => a.username.localeCompare(b.username, 'pt')),
  colunas: {
    username: { rot: 'Utilizador', v: u => u.username, cel: u => e(u.username) },
    pessoa: { rot: 'Pessoa', v: u => u.pessoa || '', cel: u => e(u.pessoa) || '—' },
    papel: { rot: 'Papel', v: u => u.papel, cel: u => (u.papel === 'admin' ? 'Administrador' : 'Utilizador') },
    ativo: { rot: 'Estado', v: u => (u.ativo ? 'Ativo' : 'Desativado'), cel: u => `<span class="${u.ativo ? 'ok' : 'bad'}">${u.ativo ? 'Ativo' : 'Desativado'}</span>` },
    ultimo: { rot: 'Último acesso', v: u => u.ultimoLogin || '', cel: u => dt(u.ultimoLogin) || '—' },
    criadoPor: { rot: 'Criado por', v: u => u.criadoPor || '', cel: u => e(u.criadoPor) || '—' }
  },
  defeito: ['username', 'pessoa', 'papel', 'ativo', 'ultimo', 'criadoPor'],
  fixa: 'username'
});

/** Desenha a lista de Utilizadores. */
function vUsr() {
  if (UL === null) {
    api('/api/perfis')
      .then(r => r.json())
      .then(l => (PF = l))
      .catch(() => (PF = PF || []));
    api('/api/utilizadores')
      .then(r => r.json())
      .then(l => {
        UL = l;
        if (emCfg('usr')) render();
      })
      .catch(x => {
        UL = [];
        setSt(x.message);
        if (emCfg('usr')) render();
      });
    return '<p class="note">A carregar…</p>';
  }
  return modelo('comum/v-usr', { lista: LP.corpo('utilizadores') });
}

/** Formulário de criar/editar um utilizador, com permissões e palavra-passe. */
function editUser(i, copiaDe) {
  dlgMod = 'cfg:utilizadores';
  window.dlgLarga = true;
  const u = copiaDe
    ? { username: '', pessoaId: null, papel: 'utilizador', ativo: true, permissoes: JSON.parse(JSON.stringify(copiaDe.permissoes || {})) } // «Duplicar»: o mesmo acesso, sem nome nem pessoa
    : i < 0
      ? {
          username: '',
          pessoaId: null,
          papel: 'utilizador',
          ativo: true,
          permissoes: { modulos: { docs: 'editar', req: 'ver', plan: 'editar', equ: 'ver', nor: 'ver' }, config: {} }
        }
      : UL[i];
  const usadas = new Set(UL.filter((x, k) => k !== i && x.pessoaId).map(x => x.pessoaId));
  const op = [['', '— nenhuma —']].concat(
    P.filter(p => (p.ativo && !usadas.has(p.id)) || p.id === u.pessoaId).map(p => [
      String(p.id),
      p.nome + (p.setor ? ' · ' + p.setor : '')
    ])
  );
  $('#dlg').innerHTML =
    modelo('comum/edit-user', { titulo: i < 0 ? 'Novo utilizador' : e(u.username), username: e(u.username), nomeOff: i < 0 ? '' : 'disabled', campoPessoa: sel('Pessoa', 'd2', u.pessoaId ? String(u.pessoaId) : '', op), campoPapel: sel('Papel', 'd3', u.papel, U.papel === 'admin' ? [['utilizador', 'Utilizador'], ['admin', 'Administrador']] : [['utilizador', 'Utilizador']]), campoEstado: i < 0
     ? ''
     : sel('Estado', 'd4', u.ativo ? '1' : '0', [
         ['1', 'Ativo'],
         ['0', 'Desativado']
       ]), rotuloSenha: i < 0 ? 'Palavra-passe * (mínimo 8 caracteres)' : 'Nova palavra-passe (deixe vazio para manter)', escolhaPerfil: (PF || []).length ? sel('Aplicar um perfil (copia as permissões; pode ajustar a seguir)', 'pfsel', '', [['', '— escolher perfil —']].concat((PF || []).map(p => [String(p.id), p.nome]))) : '', permCampos: permCampos(u.permissoes, u.papel === 'admin', U.papel === 'admin' ? null : U.permissoes) });
  abrirDialogo();
  $('#cx').onclick = () => $('#dlg').close();
  if (copiaDe) $('#dlg h2').insertAdjacentHTML('afterend', `<p class="note">Novo utilizador com as mesmas permissões de «${e(copiaDe.username)}». Escolha o nome, a pessoa e a palavra-passe.</p>`);
  if (i >= 0 && !copiaDe) {
    // atalhos para quem tem várias pessoas com a mesma função
    if (podeEditarCfg('utilizadores')) $('#cx').insertAdjacentHTML('afterend', ' <button type="button" class="s" id="dup" title="Cria um novo utilizador com estas mesmas permissões">Duplicar utilizador</button>');
    if (podeEditarCfg('perfis')) $('#cx').insertAdjacentHTML('afterend', ' <button type="button" class="s" id="mkperf" title="Guarda estas permissões como um perfil, para aplicar a outros utilizadores">Criar perfil com estas permissões</button>');
    if ($('#dup')) $('#dup').onclick = () => ($('#dlg').close(), editUser(-1, { username: u.username, permissoes: lerPerm($('#perms')) }));
    if ($('#mkperf')) $('#mkperf').onclick = () => ($('#dlg').close(), editPerfil(-1, { nome: 'Perfil de ' + u.username, descricao: '', permissoes: lerPerm($('#perms')) }));
  }
  const bloquearPerm = () => {
    const adm = $('#d3').value === 'admin',
      ro = $('#dlg').classList.contains('ro');
    if ($('#pfsel')) $('#pfsel').disabled = adm || ro;
    permAtualizar($('#perms')); // bloqueios, ações acinzentadas e resumos dos painéis
  };
  $('#d3').onchange = bloquearPerm;
  bloquearPerm();
  if (i >= 0 && String(u.username).toLowerCase() === 'suporte' && U && !U.suporte) {
    // a conta do suporte só o próprio suporte a altera (o servidor também recusa)
    $('#dlg').querySelectorAll('input, select, textarea').forEach(x => (x.disabled = true));
    $('#sv').disabled = true;
    $('#dlg h2').insertAdjacentHTML('afterend', '<p class="note">A conta do suporte (palavra-passe, estado e permissões) só pode ser alterada pelo próprio suporte.</p>');
  }
  if ($('#pfsel'))
    $('#pfsel').onchange = () => {
      const p = (PF || []).find(x => String(x.id) === $('#pfsel').value);
      if (p) {
        pintarPerm($('#perms'), p.permissoes);
        toast('Permissões do perfil «' + p.nome + '» aplicadas. Guarde para confirmar.', 'info');
      }
    };
  $('#sv').onclick = async () => {
    const b = {
      pessoaId: $('#d2').value ? +$('#d2').value : null,
      papel: $('#d3').value,
      permissoes: lerPerm($('#perms'))
    };
    if (i < 0) {
      b.username = $('#d1').value.trim();
      b.senha = $('#d5').value;
    } else {
      b.ativo = $('#d4').value === '1';
      if ($('#d5').value) b.senha = $('#d5').value;
    }
    try {
      await jpost(i < 0 ? '/api/utilizadores' : '/api/utilizadores/' + u.id, i < 0 ? 'POST' : 'PUT', b);
      $('#dlg').close();
      UL = null;
      await load();
    } catch (x) {
      $('#em').textContent = x.message;
    }
  };
}
