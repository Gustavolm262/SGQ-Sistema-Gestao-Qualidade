/* build:12 */
/* =====================================================================
   MENU LATERAL E ÍCONES — barra à esquerda (Início, Favoritos, atalhos para Orçamentação e Dossiers, Configurações e a ligação ao MIRA),
   botão ☰ do cabeçalho (fecha/abre; em ecrãs pequenos o menu aparece por cima) e os ícones dos módulos.
   O desenho do ecrã inicial está em capa.js.
   ===================================================================== */

/** Endereço do MIRA (Gestão de Fábrica). Abre noutro separador. */
const MIRA_URL = 'https://mira-systems.ddns.net/MIRA.Factory/?module_app=MNF';

const ICONES = {
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  sino: '<path d="M6 16v-5a6 6 0 0 1 12 0v5l1.5 2h-15z"/><path d="M10 21h4"/>',
  ajuda: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 .9-1 1.7"/><path d="M12 17h.01"/>',
  utilizador: '<circle cx="12" cy="8" r="3.5"/><path d="M5 20c0-3.6 3.1-6 7-6s7 2.4 7 6"/>',
  baixo: '<path d="M6 9l6 6 6-6"/>',
  inicio: '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/>',
  estrela: '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
  config: '<path d="M9.6 3.9c.1-.5.6-.9 1.1-.9h2.6c.5 0 1 .4 1.1.9l.2 1.3c.1.4.3.7.6.9l.2.1c.3.2.7.3 1.1.1l1.2-.5c.5-.2 1 0 1.4.5l1.3 2.2c.3.5.1 1.1-.3 1.4l-1 .8c-.3.2-.4.6-.4 1v.3c0 .4.1.8.4 1l1 .8c.4.4.5.9.3 1.4l-1.3 2.3c-.3.5-.9.7-1.4.5l-1.2-.5c-.4-.1-.8-.1-1.1.1l-.2.1c-.3.2-.5.5-.6.9l-.2 1.3c-.1.5-.6.9-1.1.9h-2.6c-.5 0-1-.4-1.1-.9l-.2-1.3c-.1-.4-.3-.7-.6-.9l-.2-.1c-.3-.2-.7-.3-1.1-.1l-1.2.5c-.5.2-1.1 0-1.4-.5L3.4 15c-.3-.5-.1-1 .3-1.4l1-.8c.3-.2.4-.6.4-1v-.3c0-.4-.1-.8-.4-1l-1-.8c-.4-.4-.5-.9-.3-1.4l1.3-2.3c.3-.5.9-.7 1.4-.5l1.2.5c.4.1.8.1 1.1-.1l.2-.1c.3-.2.5-.5.6-.9z"/><circle cx="12" cy="12" r="3"/>',
  fabrica: '<path d="M3 21V11l6 4v-4l6 4V5h4v16z"/><path d="M8 21v-3M12 21v-3M16 21v-3"/>',
  externo: '<path d="M14 4h6v6"/><path d="M20 4l-9 9"/><path d="M18 14v6H4V6h6"/>',
  seta: '<path d="M12 5v13"/><path d="M6 13l6 6 6-6"/>',
  doc: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/><path d="M9 12h6M9 16h6"/>',
  calculadora: '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8"/><path d="M8 11h2M12 11h2M8 15h2M12 15h2M8 18h8"/>',
  dossier: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M8 13h8M8 16h5"/>',
  alvo: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/><path d="M12 12l7-7"/>',
  escudo: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
  auditoria: '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4h6v3H9z"/><path d="M9 13l2 2 4-4"/>',
  maquina: '<path d="M3 21h10M8 21v-4"/><circle cx="8" cy="15" r="2"/><path d="M9.4 13.6L15 8"/><circle cx="16.5" cy="6.5" r="2"/><path d="M18 7.9l1.7 2.7M18.6 5.4l2.6-.8"/>',
  medicao: '<path d="M3 17L17 3l4 4L7 21z"/><path d="M7 13l2 2M10 10l2 2M13 7l2 2"/>',
  pessoas: '<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3.5 2.7-6 6-6s6 2.5 6 6"/><circle cx="17" cy="9" r="2.4"/><path d="M16 14.2c3 .1 5 2.2 5 5.3"/>',
  folha: '<path d="M5 19C5 10 10 5 20 4c0 10-5 16-13 16"/><path d="M5 19c3-5 6-8 10-10"/>',
  calendario: '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M8 3v4M16 3v4M3.5 10h17"/><path d="M8 14h.01M12 14h.01M16 14h.01M8 17.5h.01M12 17.5h.01"/>',
  alerta: '<path d="M12 7v6"/><path d="M12 17h.01"/>',
  grafico: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  historico: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l3 2"/>',
  chama: '<path d="M12 3c1 3 4 4.5 4 8a4 4 0 0 1-8 0c0-1.5.6-2.5 1.5-3.5C9.5 9.5 11 8 12 3z"/><path d="M4 21h16"/>',
  grua: '<path d="M5 21V4h3l12 4H8"/><path d="M5 21h6"/><path d="M17 8v6"/><rect x="15" y="14" width="4" height="3"/>'
};
/** Ícone em SVG (herda a cor do texto). */
const ic = (nome, t = 22) => `<svg viewBox="0 0 24 24" width="${t}" height="${t}" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONES[nome] || ''}</svg>`;

/* ---------- favoritos (módulos e abas): guardados no servidor, por utilizador ---------- */
/** Chaves: «doc», «maq», «rmm» (módulos) e «t:docs», «t:rm_eq»… (abas). */
const favoritos = () => (U && U.pref && Array.isArray(U.pref.favoritos) ? U.pref.favoritos : []);
const ehFavorito = k => favoritos().includes(k);
function alternarFavorito(k) {
  const f = favoritos().slice(),
    i = f.indexOf(k);
  if (i >= 0) f.splice(i, 1);
  else f.push(k);
  guardarPref({ favoritos: f });
}

/* ---------- barra lateral ---------- */
const ecraPequeno = () => window.matchMedia && matchMedia('(max-width: 800px)').matches;
const fecharLateral = () => document.body.classList.remove('lat-aberta');

function desenharLateral() {
  const l = document.getElementById('lat-itens');
  if (!l || !U) return;
  document.body.classList.add('com-lat');
  const item = (id, ico, txt, on) => `<button type="button" class="lat-i${on ? ' on' : ''}" data-l="${id}" title="${e(txt)}"${on ? ' aria-current="page"' : ''}>${ic(ico)}<span class="lat-t">${e(txt)}</span></button>`;
  const noInicio = tab === 'capa';
  l.innerHTML =
    item('ini', 'inicio', 'Início', noInicio && !capaFav) +
    item('fav', 'estrela', 'Favoritos', noInicio && capaFav) +
    (podeSecao('orc') && podeVer('orc') ? item('orc', 'calculadora', 'Orçamentação', secao === 'orc') : '') +
    (podeSecao('dos') && podeVer('dos') ? item('dos', 'dossier', 'Dossiers', secao === 'dos') : '') +
    (podeCfg() ? item('cfg', 'config', 'Configurações', tab === 'cfg') : '') +
    modelo('nucleo/desenhar-lateral-2', { MIRA_URL, ic: ic('fabrica'), iconeExterno: ic('externo', 16) });
  const ver = (typeof APAR !== 'undefined' && APAR.versao) || (typeof SGQ_VERSAO !== 'undefined' && SGQ_VERSAO) || '';
  l.insertAdjacentHTML('beforeend', modelo('nucleo/desenhar-lateral', { ver: e(ver), ic: ic('historico', 20), versaoCurta: e(ver.split('.').slice(-2).join('.')) }));
  l.querySelectorAll('[data-l]').forEach(
    b =>
      (b.onclick = () => {
        fecharLateral();
        if (b.dataset.l === 'ini') {
          capaFav = false;
          entrarSecao(null);
        } else if (b.dataset.l === 'ver') {
          if (typeof abrirAjuda === 'function') abrirAjuda('versoes');
          else abrirSobre();
        } else if (b.dataset.l === 'fav') {
          entrarSecao(null);
          capaFav = true;
          render();
        } else if (b.dataset.l === 'orc' || b.dataset.l === 'dos') {
          capaFav = false;
          entrarSecao(b.dataset.l);
        } else {
          abrirCfg();
          render();
        }
      })
  );
  const mira = l.querySelector('.lat-mira');
  if (mira) mira.onclick = fecharLateral;
}

(() => {
  const bs = ['lat-b', 'lat-b2'].map(i => document.getElementById(i)).filter(Boolean),
    fundo = document.getElementById('lat-fundo');
  if (!bs.length) return;
  bs.forEach(b => (b.innerHTML = ic('menu', 24)));
  const guardada = (() => {
    try {
      return localStorage.getItem('sgq-lat-fina');
    } catch (x) {
      return null;
    }
  })();
  // computadores com ecrã estreito começam com o menu só de ícones (a escolha de cada pessoa fica guardada)
  document.body.classList.toggle('lat-fina', guardada === null ? window.innerWidth < 1100 : guardada === '1');
  const alternar = () => {
    if (ecraPequeno()) document.body.classList.toggle('lat-aberta');
    else {
      const fina = document.body.classList.toggle('lat-fina');
      try {
        localStorage.setItem('sgq-lat-fina', fina ? '1' : '0');
      } catch (x) {}
    }
  };
  bs.forEach(b => (b.onclick = alternar));
  if (fundo) fundo.onclick = fecharLateral;
  document.addEventListener('keydown', ev => ev.key === 'Escape' && document.body.classList.contains('lat-aberta') && fecharLateral());
})();
