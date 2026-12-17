/* build:29 */
/* =====================================================================
   AJUDA — botão «?» do cabeçalho (ajuda do ecrã em que se está + índice de tudo) e GUIA de primeiro acesso.
   - Cada tópico: resumo, o que se pode fazer, «como fazer» passo a passo e dicas. Para acrescentar ou corrigir
     um texto, é só mexer em AJUDA_TOPICOS (mais abaixo). O tópico mostrado ao abrir depende do ecrã (topicoAtual).
   - O guia (GUIA_PASSOS) percorre o programa com destaque nos elementos. Abre sozinho na primeira entrada de cada
     pessoa (fica guardado no servidor, em U.pref.guiaVisto) e pode ser repetido pelo «?» › «Guia do programa».
   ===================================================================== */

/* ---------------------------------------------------------------- AJUDA: ecrã e navegação */

let AJ = { id: 'inicio', q: '' };
let AJ_HIST = null; // histórico de versões (carregado uma vez ao abrir esse tópico)

/** Tópico que corresponde ao ecrã em que a pessoa está. */
function topicoAtual() {
  if (tab === 'capa') return 'inicio';
  if (tab === 'not') return 'notificacoes';
  if (tab === 'equ' || tab === 'cad' || tab === 'maq_mt') return 'equ-' + (EQS.sub || 'hoje');
  if (tab === 'cfg') return 'cfg-' + (cfgSub || 'pes');
  if (ehAdm()) return 'cfg-' + (subCfgAtual() || 'pes');
  if (tab === 'rm_cal') return 'rmm-cal';
  if (tab === 'rm_cr' || tab === 'rm_ad' || tab === 'rm_rel') return 'rmm-adm';
  if (tab === 'nc_cf') return 'nc-cfg';
  if (tab.startsWith('nc_')) return 'nc';
  if (tab.startsWith('rm_')) return 'rmm';
  if (tab.startsWith('sol_')) return 'sol-' + tab.slice(4);
  if (tab.startsWith('ge_')) return 'ge-' + tab.slice(3);
  if (tab === 'orc_lt') return typeof orcS !== 'undefined' && orcS.aberto ? 'orc-ficha' : 'orc-lt';
  if (tab.startsWith('orc_')) return 'orc-' + (tab === 'orc_pn' ? 'pn' : tab === 'orc_pa' ? 'pa' : 'ad');
  if (tab === 'aut_in' || tab === 'aut_ex' || tab === 'aut_cf') return 'aut-cls';
  if (tab.startsWith('aut_')) return 'aut-' + tab.slice(4);
  if (tab === 'dos_lt') return typeof dosS !== 'undefined' && dosS.aberto ? 'dos-ficha' : 'dos-lt';
  if (tab === 'dos_ad') return 'dos-ad';
  return tab;
}

const _ajVisivel = t => (!t.sec || podeSecao(t.sec)) && (!t.ver || t.ver());
const _ajTopico = id => AJUDA_TOPICOS.find(t => t.id === id) || AJUDA_TOPICOS[0];

/** Histórico de versões: vem do servidor (o mesmo para todos) e desenha-se dentro do tópico. */
function _ajHistorico() {
  const pintar = () => {
    const el = document.getElementById('aj-hist');
    if (!el) return;
    el.innerHTML = AJ_HIST.erro
      ? `<p class="bad">${e(AJ_HIST.erro)}</p>`
      : AJ_HIST.lista.map((v, i) => `<h3>Versão ${e(v.versao)}${i === 0 ? ' <span class="note">(atual)</span>' : ''} — ${e(v.titulo)}</h3><p class="note" style="margin:0 0 4px">${e(v.data || '')}</p><ul>${v.itens.map(x => `<li>${e(x)}</li>`).join('')}</ul>`).join('') || '<p class="note">Sem registos.</p>';
  };
  if (AJ_HIST) return setTimeout(pintar, 0);
  api('/api/novidades')
    .then(r => r.json())
    .then(x => {
      AJ_HIST = { lista: x.lista || [] };
      pintar();
    })
    .catch(x => {
      AJ_HIST = null;
      const el = document.getElementById('aj-hist');
      if (el) el.innerHTML = `<p class="bad">Não foi possível carregar o histórico: ${e(x.message || '')}</p>`;
    });
}

function _ajConteudo(t) {
  if (t.hist) {
    _ajHistorico();
    return `<h2>${e(t.t)}</h2><p class="aj-r">${t.r}</p><div id="aj-hist"><p class="note">A carregar…</p></div>`;
  }
  const lista = a => `<ul>${a.map(x => `<li>${x}</li>`).join('')}</ul>`;
  return `<h2>${e(t.t)}</h2>
<p class="aj-r">${t.r}</p>
${t.u && t.u.length ? `<h3>O que pode fazer aqui</h3>${lista(t.u)}` : ''}
${(t.c || []).map(([tit, passos]) => `<h3>Como: ${e(tit[0].toLowerCase() + tit.slice(1))}</h3><ol>${passos.map(p => `<li>${p}</li>`).join('')}</ol>`).join('')}
${t.d && t.d.length ? `<div class="aj-d"><b>Dicas</b>${lista(t.d)}</div>` : ''}`;
}

function _ajIndice() {
  const q = normT(AJ.q);
  const lista = AJUDA_TOPICOS.filter(_ajVisivel).filter(t => !q || normT([t.t, t.r, (t.u || []).join(' '), (t.c || []).map(c => c[0] + ' ' + c[1].join(' ')).join(' '), (t.d || []).join(' ')].join(' ').replace(/<[^>]+>/g, '')).includes(q));
  if (!lista.length) return '<p class="note" style="padding:6px 10px">Nada encontrado para «' + e(AJ.q) + '».</p>';
  return AJUDA_GRUPOS.map(([g, nome]) => {
    const L = lista.filter(t => t.g === g);
    return L.length ? `<div class="aj-g">${e(nome)}</div>${L.map(t => `<button type="button" class="aj-i${t.id === AJ.id ? ' on' : ''}" data-aj="${t.id}">${e(t.t)}</button>`).join('')}` : '';
  }).join('');
}

/** Destaca, no tópico aberto, o «Como…» que mais se parece com o título do formulário de onde se pediu a ajuda. */
function _ajFoco(titulo) {
  const ws = normT(titulo)
    .split(/[^a-z0-9]+/)
    .filter(w => w.length >= 4);
  const hs = [...document.querySelectorAll('#ajd .aj-cont h3')].filter(h => /^Como:/.test(h.textContent));
  let melhor = null,
    pts = 0;
  hs.forEach(h => {
    const t = normT(h.textContent),
      k = ws.filter(w => t.includes(w.slice(0, Math.max(4, w.length - 2)))).length;
    if (k > pts) [melhor, pts] = [h, k];
  });
  if (melhor) {
    melhor.classList.add('aj-foco');
    melhor.scrollIntoView({ block: 'start' });
  }
}

function _ajPintar() {
  const d = document.getElementById('ajd');
  if (!d) return;
  d.querySelector('.aj-idx').innerHTML = _ajIndice();
  d.querySelector('.aj-cont').innerHTML = _ajConteudo(_ajTopico(AJ.id));
  d.querySelector('.aj-cont').scrollTop = 0;
  if (AJ.foco) _ajFoco(AJ.foco);
}

/** Abre a ajuda no tópico do ecrã atual (ou no indicado). */
function abrirAjuda(id, foco) {
  let d = document.getElementById('ajd');
  if (!d) {
    d = document.createElement('dialog');
    d.id = 'ajd';
    d.className = 'ajd';
    d.innerHTML = modelo('nucleo/abrir-ajuda');
    document.body.appendChild(d);
    d.addEventListener('click', ev => {
      if (ev.target === d) return d.close();
      const b = ev.target.closest('[data-aj]');
      if (b) {
        AJ.id = b.dataset.aj;
        _ajPintar();
      }
    });
    d.querySelector('#aj-x').onclick = () => d.close();
    d.querySelector('#aj-guia').onclick = () => {
      d.close();
      iniciarGuia(true);
    };
    d.querySelector('#aj-q').oninput = ev => {
      AJ.q = ev.target.value;
      d.querySelector('.aj-idx').innerHTML = _ajIndice();
    };
  }
  const alvo = id || topicoAtual();
  AJ.id = AJUDA_TOPICOS.some(t => t.id === alvo && _ajVisivel(t)) ? alvo : (AJUDA_TOPICOS.find(_ajVisivel) || AJUDA_TOPICOS[0]).id;
  AJ.q = '';
  AJ.foco = foco || '';
  d.querySelector('#aj-q').value = '';
  _ajPintar();
  if (!d.open) d.showModal();
  d.querySelector('.aj-cont').focus();
}

// F1 abre a ajuda do ecrã atual
document.addEventListener('keydown', ev => {
  if (ev.key === 'F1' && U && !GUIA) {
    ev.preventDefault();
    const d = document.getElementById('ajd');
    if (!(d && d.open) && !document.querySelector('dialog[open]')) abrirAjuda();
  }
});

/* ---------------------------------------------------------------- «?» em cada formulário (janelas com campos) */
(() => {
  const dlg = document.getElementById('dlg');
  if (!dlg) return;
  const inserir = () => {
    if (!dlg.open && !dlg.innerHTML) return;
    if (dlg.querySelector('.dlg-aj')) return;
    const titulo = dlg.querySelector('h2, h3');
    if (!titulo || !dlg.querySelector('input:not([type=hidden]), select, textarea')) return;
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'dlg-aj';
    b.textContent = '?';
    b.title = 'Ajuda sobre este formulário';
    b.setAttribute('aria-label', 'Ajuda sobre este formulário');
    b.onclick = () => abrirAjuda(topicoAtual(), titulo.textContent);
    const x = dlg.querySelector('.dlg-close');
    if (x) x.insertAdjacentElement('afterend', b);
    else dlg.insertAdjacentElement('afterbegin', b);
  };
  new MutationObserver(inserir).observe(dlg, { childList: true });
})();
