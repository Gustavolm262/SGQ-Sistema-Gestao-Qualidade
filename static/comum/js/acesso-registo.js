/* build:1 */
/* =====================================================================
   ACESSO POR REGISTO — janela «🔒 Acesso» para restringir UM documento ou UMA NC a certos setores e utilizadores.
   O servidor é que aplica a regra (comum/acesso/registo.py); aqui só se escolhe quem. Quem grava entra sempre na lista.
   Usa-se com: acessoBotao(entidade, id) → HTML do botão; o clique em [data-acesso] abre a janela.
   ===================================================================== */
/** O botão «🔒 Acesso» (só para quem edita); `rest` põe-no em destaque quando o registo já está restrito. */
const acessoBotao = (entidade, id, rest, classe = 's') =>
  `<button type="button" class="${classe}" data-acesso="${e(entidade)}" data-id="${e(id)}" title="Quem pode ver este registo (por omissão, todos os que têm acesso ao módulo)">${rest ? '🔒 Acesso restrito' : '🔓 Acesso'}</button>`;
/** O cadeado que se mostra nas listas junto de um registo restrito. */
const acessoCadeado = rest => (rest ? ' <span class="acesso-cad" title="Acesso restrito: só vê quem está na lista">🔒</span>' : '');

async function acessoAbrir(entidade, id) {
  let d;
  try {
    d = await api('/api/acesso-registo?entidade=' + encodeURIComponent(entidade) + '&id=' + encodeURIComponent(id)).then(r => r.json());
  } catch (x) {
    return toast(x.message, 'erro');
  }
  let dlg = document.getElementById('dlg-acesso');
  if (!dlg) {
    dlg = document.createElement('dialog');
    dlg.id = 'dlg-acesso';
    document.body.appendChild(dlg);
  }
  const marcas = (lista, escolhidos, nome) =>
    lista.map(o => `<label class="acesso-op"><input type="checkbox" data-ac="${nome}" value="${o.id}"${escolhidos.includes(o.id) ? ' checked' : ''}> ${e(o.nome)}</label>`).join('') || '<p class="note">Nenhum.</p>';
  dlg.innerHTML = `<h2 style="margin-top:0">🔒 Quem pode ver este registo</h2>
<p class="note">Por omissão todos os que têm acesso ao módulo veem este registo. Marque setores e/ou utilizadores para o restringir: só eles (e os administradores) o passam a ver. <b>Você fica sempre na lista.</b> Para voltar ao normal, desmarque tudo e grave.</p>
<div class="acesso-cols"><div><h3>Setores</h3>${marcas(d.opcoesSetores, d.setores, 'setor')}</div><div><h3>Utilizadores</h3>${marcas(d.opcoesUtilizadores, d.utilizadores, 'utilizador')}</div></div>
<p class="note" id="ac-msg"></p>
<div class="bar"><button class="p" id="ac-g">Guardar</button><button class="s" id="ac-x">Cancelar</button></div>`;
  dlg.querySelector('#ac-x').onclick = () => dlg.close();
  dlg.querySelector('#ac-g').onclick = async () => {
    const ids = n => [...dlg.querySelectorAll(`[data-ac="${n}"]:checked`)].map(x => +x.value);
    try {
      const r = await jpost('/api/acesso-registo', 'PUT', { entidade, id, setores: ids('setor'), utilizadores: ids('utilizador') });
      dlg.close();
      toast(r.restrito ? 'Acesso restrito guardado.' : 'O registo voltou a ter acesso normal.');
      if (typeof ACESSO_APOS === 'function') ACESSO_APOS(entidade);
    } catch (x) {
      dlg.querySelector('#ac-msg').textContent = x.message;
    }
  };
  dlg.showModal();
}
document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-acesso]');
  if (b) acessoAbrir(b.dataset.acesso, b.dataset.id);
});
/** Depois de gravar: recarrega os dados do módulo para o cadeado e a visibilidade ficarem certos. */
function ACESSO_APOS(entidade) {
  if (entidade === 'documento') load();
  else if (entidade === 'nc' && typeof ncCarregar === 'function') ncCarregar().then(() => render());
}
