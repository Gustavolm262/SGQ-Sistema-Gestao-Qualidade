/* build:9 */
/* =====================================================================
   MELHORIAS DE USO (valem para o programa todo, sem mexer em cada ecrã):
   · a página fica onde estava quando um ecrã é redesenhado (filtrar, mudar de página, guardar…)
   · ao abrir uma janela, o cursor vai para o primeiro campo; Enter num campo clica no único botão principal
   · aviso ao sair de uma janela com alterações por guardar
   · um clique duplo num botão principal não repete a ação
   · datas absurdas e ficheiros grandes/perigosos são recusados com uma frase clara
   ===================================================================== */

/* ---------- 1. a página fica onde estava ao redesenhar o mesmo ecrã ---------- */
(function () {
  const caixas = () => [...document.querySelectorAll('main .tw, main .rm-tw, main .rm-colsel')];
  const sinal = () => [typeof secao !== 'undefined' ? secao : '', tab, typeof cfgSub !== 'undefined' ? cfgSub : '', typeof manSub !== 'undefined' ? manSub : '', typeof acSec !== 'undefined' ? acSec : ''].join('|');
  const original = render;
  let ultimo = '';
  render = function () {
    const mesmo = ultimo === sinal(),
      main = document.querySelector('main'),
      pos = mesmo ? { y: window.scrollY, m: main ? main.scrollTop : 0, c: caixas().map(c => [c.scrollTop, c.scrollLeft]) } : null;
    const r = original.apply(this, arguments);
    ultimo = sinal();
    if (pos) {
      const repor = () => {
        window.scrollTo(0, pos.y);
        const m = document.querySelector('main');
        if (m && pos.m) m.scrollTop = pos.m;
        caixas().forEach((c, i) => {
          if (pos.c[i]) {
            c.scrollTop = pos.c[i][0];
            c.scrollLeft = pos.c[i][1];
          }
        });
      };
      repor();
      requestAnimationFrame(repor);
    }
    return r;
  };
})();

/* ---------- 2 e 3. janelas (#dlg): foco, Enter e alterações por guardar ---------- */
(function () {
  const dlg = document.getElementById('dlg');
  if (!dlg) return;
  const campos = () => [...dlg.querySelectorAll('input:not([type=file]):not([type=search]):not([type=hidden]):not([type=button]), select, textarea')];
  const foto = () => campos().map(x => (x.type === 'checkbox' || x.type === 'radio' ? (x.checked ? '1' : '0') : x.value)).join('\u0001');
  let snap = null;
  const editavel = () => dlg.open && !dlg.classList.contains('ro') && !!dlg.querySelector('button.p');
  const mudou = () => snap !== null && editavel() && foto() !== snap;
  const tirarFoto = () => (snap = editavel() ? foto() : null);

  const abriu = () => {
    setTimeout(() => {
      if (!dlg.open) return;
      tirarFoto();
      if (dlg.classList.contains('ro') || (window.matchMedia && matchMedia('(pointer: coarse)').matches)) return;
      const a = document.activeElement;
      if (a && dlg.contains(a) && !a.classList.contains('dlg-close') && a !== dlg) return; // já há um campo com o cursor
      const p = campos().find(x => !x.disabled && !x.readOnly && x.offsetParent !== null);
      if (p) p.focus({ preventScroll: true });
    }, 60);
  };
  new MutationObserver(() => {
    if (dlg.open) abriu();
    else snap = null;
  }).observe(dlg, { attributes: true, attributeFilter: ['open'] });
  new MutationObserver(ms => {
    // só conta se o conteúdo foi refeito (ex.: outro passo); o aviso de duplicado não conta
    const refeito = ms.some(m => [...m.addedNodes, ...m.removedNodes].some(n => !(n.classList && n.classList.contains('dup-aviso'))));
    if (dlg.open && refeito) setTimeout(tirarFoto, 80);
  }).observe(dlg, { childList: true });
  dlg.addEventListener('close', () => (snap = null));

  const sair = async acao => {
    if (await confirmar('Há alterações por guardar. Sair mesmo assim?', { ok: 'Sair sem guardar' })) {
      snap = null;
      acao();
    }
  };
  dlg.addEventListener('cancel', ev => {
    if (ev.target !== dlg) return; // o «cancel» de um campo de ficheiro (seletor fechado sem escolher) também sobe até aqui: não é Esc
    if (!mudou()) return;
    ev.preventDefault();
    sair(() => dlg.close());
  });
  document.addEventListener(
    'click',
    ev => {
      const b = ev.target.closest && ev.target.closest('#dlg button');
      if (!b || !mudou()) return;
      const cancela = b.classList.contains('dlg-close') || b.hasAttribute('data-fechar') || Object.values(b.dataset).some(v => /^(rl)?fechar$/.test(v)) || /^\s*(Cancelar|Fechar|Sair|Voltar)\s*$/.test(b.textContent); // data-rm="fechar" (RMM), data-eq="fechar" (Máquinas)…
      if (!cancela) return;
      ev.stopImmediatePropagation();
      ev.preventDefault();
      sair(() => b.click());
    },
    true
  );

  // Enter num campo de texto = clicar no único botão principal da janela
  dlg.addEventListener('keydown', ev => {
    if (ev.key !== 'Enter' || ev.shiftKey || ev.ctrlKey || ev.altKey || ev.isComposing || ev.defaultPrevented) return;
    const t = ev.target;
    if (!t || t.tagName !== 'INPUT' || !/^(text|number|date|email|password|tel|url|time|datetime-local)$/.test(t.type)) return;
    const ps = [...dlg.querySelectorAll('button.p')].filter(b => !b.disabled && b.offsetParent !== null);
    if (ps.length !== 1) return;
    ev.preventDefault();
    ps[0].click();
  });
})();

/* ---------- 14. clique duplo num botão principal não repete a ação ---------- */
document.addEventListener(
  'click',
  ev => {
    const b = ev.target.closest && ev.target.closest('button.p');
    if (!b) return;
    const agora = Date.now();
    if (b._ult && agora - b._ult < 700) {
      ev.stopImmediatePropagation();
      ev.preventDefault();
      return;
    }
    b._ult = agora;
  },
  true
);

/* ---------- 19. datas fora do intervalo razoável ---------- */
/* Só o ANO é validado (de 1800 a 2200). Um campo de data do navegador não deixa limpar só o ano, por isso, se o ano estiver fora, a data
   fica VAZIA (assim nada é gravado sem a pessoa a rever), o campo fica a vermelho e o aviso diz o dia e o mês que tinha escrito, para reescrever.
   A correção espera um instante, para não atrapalhar quem ainda está a escrever o ano (0002 → 0020 → 0202 → 2026). Enquanto o ano estiver
   fora, os programas não veem a alteração. */
document.addEventListener(
  'change',
  ev => {
    const t = ev.target;
    if (!t || t.tagName !== 'INPUT' || t.type !== 'date') return;
    clearTimeout(t._corrAno);
    const m = /^(\d+)-(\d{2})-(\d{2})$/.exec(t.value || '');
    if (!m || (+m[1] >= 1800 && +m[1] <= 2200)) {
      if (m && !t._interno) t.classList.remove('data-invalida'); // data válida escrita pela pessoa: o vermelho sai
      return;
    }
    ev.stopImmediatePropagation();
    t._corrAno = setTimeout(() => {
      const v = /^(\d+)-(\d{2})-(\d{2})$/.exec(t.value);
      if (!v || (+v[1] >= 1800 && +v[1] <= 2200)) return; // entretanto ficou válida (ou vazia)
      t.value = '';
      t._interno = true;
      t.dispatchEvent(new Event('change', { bubbles: true })); // o programa fica a saber que a data ficou vazia (e pode redesenhar o campo)
      t._interno = false;
      // se o programa redesenhou o campo, o vermelho e o foco vão para o novo
      const novo = t.isConnected ? t : (t.id && document.getElementById(t.id)) || document.querySelector(`input[type=date][data-lpc="${t.dataset.lpc}"][data-l="${t.dataset.l}"]`);
      if (novo) novo.classList.add('data-invalida');
      toast(`O ano ${+v[1]} está fora do intervalo aceite (de 1800 a 2200). A data ${v[3]}/${v[2]} ficou por preencher: escreva-a de novo com o ano certo.`, 'erro');
      if (novo) novo.focus();
    }, 700);
  },
  true
);

/* ---------- 20. ficheiros: tamanho e tipos perigosos, antes de enviar ---------- */
const FICHEIRO_MAX_MB = 200,
  FICHEIRO_PROIBIDOS = /\.(exe|bat|cmd|com|scr|msi|vbs|ps1|jar|dll)$/i;
document.addEventListener(
  'change',
  ev => {
    const t = ev.target;
    if (!t || t.tagName !== 'INPUT' || t.type !== 'file' || !t.files || !t.files.length) return;
    for (const f of t.files) {
      let m = '';
      if (FICHEIRO_PROIBIDOS.test(f.name)) m = `«${f.name}»: programas executáveis não são aceites como anexo.`;
      else if (f.size > FICHEIRO_MAX_MB * 1024 * 1024) m = `«${f.name}» tem ${Math.round(f.size / 1048576)} MB; o máximo é ${FICHEIRO_MAX_MB} MB.`;
      else if (f.size === 0) m = `«${f.name}» está vazio.`;
      if (m) {
        ev.stopImmediatePropagation();
        t.value = '';
        toast(m, 'erro');
        return;
      }
    }
  },
  true
);

/* ---------- 17. aviso de código ou nome parecido com um que já existe (só avisa; quem decide é a pessoa) ---------- */
(function () {
  const norm = s => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]/g, '');
  const semZeros = s => norm(s).replace(/^0+/, '');
  const FORMS = [
    { ctx: '#rm-fn, #rm-fd', cod: '[data-f=codigo]', nome: '[data-f=designacao]', lista: () => rmS.d.equipamentos.map(x => [x.codigo, x.designacao]), rot: 'RMM' },
    { ctx: '#dlg', quando: () => { const b = document.querySelector('#dlg [data-eq=svdados]'); return !!b && !b.dataset.x; }, cod: '#qe1', nome: '#qe2', lista: () => EQ.equipamentos.map(x => [x.cod, x.desc]), rot: 'equipamento' },
    { ctx: '#dlg', quando: () => /^Nova pessoa/.test((document.querySelector('#dlg h2') || {}).textContent || ''), cod: '#c5', nome: '#c1', lista: () => P.map(p => [p.codigo, p.nome]), rot: 'pessoa' }
  ];
  document.addEventListener('input', ev => {
    const t = ev.target;
    if (!t || !t.closest || !t.closest('#dlg')) return;
    for (const f of FORMS) {
      try {
        const raiz = document.querySelector(f.ctx);
        if (!raiz || (f.quando && !f.quando())) continue;
        const ci = raiz.querySelector(f.cod),
          ni = raiz.querySelector(f.nome);
        if (!ci || !ni || (t !== ci && t !== ni)) continue;
        const c = semZeros(ci.value),
          n = norm(ni.value),
          achados = f.lista().filter(([lc, ln]) => (c && semZeros(lc) === c) || (n.length >= 5 && (norm(ln) === n || (n.length >= 8 && (norm(ln).includes(n) || n.includes(norm(ln)) && norm(ln).length >= 8))))).slice(0, 3);
        let aviso = raiz.querySelector('.dup-aviso') || (raiz.classList.contains('f') ? raiz : ni.closest('.f') || raiz).nextElementSibling;
        if (!aviso || !aviso.classList || !aviso.classList.contains('dup-aviso')) {
          aviso = document.createElement('p');
          aviso.className = 'note warn dup-aviso';
          (ni.closest('.f') || raiz).after(aviso);
        }
        aviso.hidden = !achados.length;
        aviso.textContent = achados.length ? `⚠ Já existe ${f.rot === 'pessoa' ? 'uma pessoa' : 'um ' + f.rot} parecido: ${achados.map(([a, b]) => (a ? a + ' · ' : '') + b).join('; ')}. Confirme que não é duplicado.` : '';
      } catch (_) {
        /* a lista ainda não carregou: sem aviso */
      }
    }
  });
})();

/* ---------- 36. fotos grandes (JPEG de telemóvel) são reduzidas antes de subir como anexo ---------- */
(function () {
  const original = api,
    LIMITE = 1.5 * 1024 * 1024,
    MAX_PX = 2000;
  async function reduzir(f) {
    try {
      const bm = await createImageBitmap(f),
        k = Math.min(1, MAX_PX / Math.max(bm.width, bm.height)),
        cv = document.createElement('canvas');
      cv.width = Math.round(bm.width * k);
      cv.height = Math.round(bm.height * k);
      cv.getContext('2d').drawImage(bm, 0, 0, cv.width, cv.height);
      const b = await new Promise(r => cv.toBlob(r, 'image/jpeg', 0.85));
      return b && b.size < f.size ? b : f;
    } catch (_) {
      return f; // não foi possível reduzir: segue o original
    }
  }
  api = async function (url, opt) {
    if (opt && opt.method === 'POST' && typeof File !== 'undefined' && opt.body instanceof File && opt.body.type === 'image/jpeg' && opt.body.size > LIMITE && /^\/api\/(fundo|ficheiros|rmm\/ficheiros|equip|tarefa-ficheiros|normas-anexos)/.test(url)) {
      opt = { ...opt, body: await reduzir(opt.body) };
    }
    return original.call(this, url, opt);
  };
})();
