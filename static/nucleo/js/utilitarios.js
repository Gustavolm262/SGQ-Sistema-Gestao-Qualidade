/* build:6 */
/* =====================================================================
   UTILITÁRIOS — pequenas funções usadas em todo o lado (datas, texto seguro, janelas, campos de formulário).
   ===================================================================== */

const $ = s => document.querySelector(s);

/** Módulo a que pertence a janela que vai abrir («docs», «plan»…). Se o utilizador só consulta esse módulo, a janela abre em modo de consulta. */
let dlgMod = '';

/** Abre a janela (diálogo) de edição e põe o botão de fechar. */
function abrirDialogo() {
  const dlg = $('#dlg');
  const soLer = !!dlgMod && (dlgMod.startsWith('cfg:') ? !podeEditarCfg(dlgMod.slice(4)) : typeof podeEditar === 'function' && !podeEditar(dlgMod));
  dlgMod = '';
  dlg.classList.toggle('ro', soLer);
  dlg.classList.toggle('dlg-larga', !!window.dlgLarga); // janelas largas (utilizador, perfil): quem abre põe «dlgLarga = true» antes
  window.dlgLarga = false;
  dlg.insertAdjacentHTML(
    'afterbegin',
    '<button type="button" class="dlg-close" aria-label="Fechar documento" title="Fechar">×</button>'
  );
  dlg.querySelector('.dlg-close').onclick = () => dlg.close();
  dlg.showModal();
  melhorarFicheiros(dlg);
  if (soLer) {
    dlg.querySelectorAll('input:not([type=hidden]), select, textarea').forEach(x => (x.disabled = true));
    dlg.querySelector('h2')?.insertAdjacentHTML('afterend', '<p class="ro-aviso">🔒 Só tem acesso de consulta: pode ver, mas não alterar.</p>');
  }
}

/** Torna um texto seguro para colocar em HTML (evita que < > & " partam a página). */
const e = s =>
  String(s == null ? '' : s).replace(
    /[&<>"]/g,
    c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]
  );

/** Data de hoje + n dias, no formato AAAA-MM-DD. */
const add = n => {
  const d = new Date();
  d.setDate(d.getDate() + n);
  return d.toISOString().slice(0, 10);
};

/** Data de hoje (AAAA-MM-DD). */
const today = add(0);

// Planeamento: calendário ou lista; mês mostrado (AAAA-MM)
let ST = { t: '', erro: false };
/** Estado da ligação: «Ligado…» pinta o ponto verde do cabeçalho; erros e confirmações aparecem como aviso (toast). */
const setSt = t => {
  t = t || '';
  if (/^Ligado/.test(t)) ST = { t, erro: false };
  else if (/^(Sem liga|ERRO)/.test(t)) {
    ST = { t, erro: true };
    toast(t, 'erro');
  } else if (/^Guardado/.test(t)) toast('Guardado ✓', 'ok', 1800);
  else if (t) toast(t, 'ok');
  const x = document.getElementById('st');
  if (x) {
    x.className = 'dot ' + (ST.erro ? 'bad' : 'ok');
    x.title = ST.t || 'A ligar…';
  }
};

/** Converte AAAA-MM-DD em DD/MM/AAAA. */
const fmt = s => (s ? s.split('-').reverse().join('/') : '—');

/** Texto sem acentos e em minúsculas, para pesquisas. */
const normT = s =>
  String(s == null ? '' : s)
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase();

/** Campo de texto de formulário (rótulo + input). */
const fld = (l, id, v, t = 'text', w = '') =>
  `<label class="${w}">${l}<input id="${id}" type="${t}" value="${e(v)}"></label>`;

/** Campo de escolha de formulário (rótulo + lista). */
const sel = (l, id, v, o, w = '') =>
  `<label class="${w}">${l}<select id="${id}">${o.map(x => `<option value="${e(x[0])}"${x[0] === v ? ' selected' : ''}>${e(x[1])}</option>`).join('')}</select></label>`;

/** Transforma uma lista de textos em opções [valor, texto] para sel(). */
const so = a => a.map(x => [x, x]);

/** Formata data e hora do servidor para mostrar (pt-PT). */
const dt = s =>
  s
    ? new Date(s.replace(' ', 'T') + 'Z').toLocaleString('pt-PT', { dateStyle: 'short', timeStyle: 'short' })
    : '';

/** Linha «Criado por… / Última alteração por…» que aparece no fundo dos formulários. */
const aud = x => {
  const a = [];
  if (x.criadoPor) a.push(`Criado por <b>${e(x.criadoPor)}</b> em ${dt(x.criadoEm)}`);
  if (x.altPor) a.push(`Última alteração por <b>${e(x.altPor)}</b> em ${dt(x.altEm)}`);
  return a.join(' · ') || 'Sem registo de autor (criado antes de existir login).';
};

/** Avisos curtos no canto do ecrã (substituem as caixas alert do navegador). Ficam por cima das janelas abertas. */
function toast(msg, tipo = 'info', ms) {
  let c = document.getElementById('toasts');
  if (!c) {
    c = document.createElement('div');
    c.id = 'toasts';
    c.setAttribute('role', 'status');
    c.setAttribute('aria-live', 'polite');
    if ('popover' in c) c.popover = 'manual';
    document.body.appendChild(c);
  }
  const t = document.createElement('div');
  t.className = 'toast ' + tipo;
  t.textContent = String(msg);
  t.title = 'Clique para fechar';
  t.onclick = () => t.remove();
  c.appendChild(t);
  try {
    if ('popover' in c) {
      c.hidePopover();
      c.showPopover(); // volta a pôr o contentor por cima de uma janela que tenha sido aberta depois
    }
  } catch (x) {}
  setTimeout(() => t.remove(), ms || (tipo === 'erro' ? 9000 : 4500));
}
window.alert = m => toast(m, /^(erro|não|nao|sem liga|falh|indique|escolha|só )/i.test(String(m)) ? 'erro' : 'info');

/** Confirmação dentro do sistema (substitui a caixa confirm do navegador, que pode ser silenciada). Devolve uma Promise<boolean>. */
function confirmar(msg, o = {}) {
  return new Promise(res => {
    const d = document.createElement('dialog');
    d.className = 'cdlg';
    d.innerHTML = modelo('nucleo/confirmar', { texto: e(msg).replace(/\n/g, '<br>'), classePerigo: o.perigo === false ? '' : ' perigo', rotuloOk: e(o.ok || 'Confirmar') });
    document.body.appendChild(d);
    let r = false;
    d.querySelector('[data-ok]').onclick = () => {
      r = true;
      d.close();
    };
    d.querySelector('[data-no]').onclick = () => d.close();
    d.addEventListener('close', () => {
      d.remove();
      res(r);
    });
    d.showModal();
    d.querySelector('[data-no]').focus();
  });
}

/** Ícone pelo tipo de ficheiro (pelo nome). */
const icoFicheiro = nome => {
  const x = String(nome || '').toLowerCase().split('.').pop();
  return (
    { pdf: '📕', doc: '📝', docx: '📝', xls: '📊', xlsx: '📊', csv: '📊', ppt: '📽️', pptx: '📽️', png: '🖼️', jpg: '🖼️', jpeg: '🖼️', gif: '🖼️', webp: '🖼️', zip: '🗜️', txt: '📄' }[x] || '📎'
  );
};

/** Troca os botões «Escolher ficheiros» do navegador por uma área onde se pode largar ficheiros (ou clicar). */
function melhorarFicheiros(raiz) {
  (raiz || document).querySelectorAll('input[type=file]:not([data-dz])').forEach(inp => {
    inp.dataset.dz = '1';
    inp.hidden = true;
    const z = document.createElement('div');
    z.className = 'drop';
    z.tabIndex = 0;
    z.setAttribute('role', 'button');
    if (inp.closest('.norma-upload') || inp.dataset.mini) {
      z.classList.add('drop-mini'); // versão compacta (tabela das normas; anexos das fichas com data-mini="texto")
      z.title = 'Arraste o ficheiro para aqui ou clique para escolher';
      z.innerHTML = `<span class="drop-i">⬆</span><span>${inp.dataset.mini ? e(inp.dataset.mini) : 'Arraste ou clique'}</span>`;
    } else z.innerHTML = `<span class="drop-i">⬆</span><b>Arraste ${inp.multiple ? 'ficheiros' : 'o ficheiro'} para aqui</b><span>ou clique para escolher</span>`;
    inp.after(z);
    // mostra o que foi escolhido (o ficheiro só segue quando se guarda o formulário, e sem isto parecia que «não entrava nada»).
    // Com data-acumula (vários ficheiros enviados ao guardar) cada escolha ou arrastar ACRESCENTA aos anteriores, e cada um tem o seu «×».
    const html0 = z.innerHTML,
      acumula = inp.multiple && inp.dataset.acumula !== undefined;
    let acc = [];
    const kb = f => (f.size >= 1048576 ? (f.size / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(f.size / 1024)) + ' KB'),
      fixar = () => {
        const dt = new DataTransfer();
        acc.forEach(f => dt.items.add(f));
        inp.files = dt.files; // não dispara «change»
      },
      pinta = () => {
        z.classList.toggle('cheio', !!acc.length);
        if (!acc.length) return (z.innerHTML = html0);
        z.innerHTML = `<span class="drop-i">✔</span><b>${acc.length === 1 ? 'Um ficheiro escolhido' : acc.length + ' ficheiros escolhidos'}</b>` +
          `<span class="dz-l">${acc.map((f, i) => `<span class="dz-f"><span>${e(f.name)} <small>${kb(f)}</small></span><button type="button" class="dz-x" data-dzx="${i}" title="Tirar este ficheiro" aria-label="Tirar ${e(f.name)}">×</button></span>`).join('')}</span>` +
          '<span class="note">seguem ao guardar · clique ou arraste para juntar mais</span>';
      };
    if (acumula)
      z.addEventListener('click', ev => {
        const x = ev.target.closest('[data-dzx]');
        if (!x) return;
        ev.stopPropagation();
        acc.splice(+x.dataset.dzx, 1);
        fixar();
        pinta();
      });
    if (!z.classList.contains('drop-mini'))
      inp.addEventListener('change', () => {
        const fs = [...inp.files];
        if (acumula) {
          fs.forEach(f => {
            if (!acc.some(g => g.name === f.name && g.size === f.size && g.lastModified === f.lastModified)) acc.push(f);
          });
          fixar();
          return pinta();
        }
        z.classList.toggle('cheio', !!fs.length);
        if (!fs.length) return (z.innerHTML = html0);
        z.innerHTML = `<span class="drop-i">✔</span><b>${fs.length === 1 ? e(fs[0].name) : fs.length + ' ficheiros escolhidos'}</b>` +
          (fs.length === 1 ? `<span>${kb(fs[0])} · seguirá ao guardar</span>` : `<span>${e(fs.slice(0, 4).map(f => f.name).join(', '))}${fs.length > 4 ? '…' : ''} · seguirão ao guardar</span>`) +
          '<span class="note">clique para trocar</span>';
      });
    z.onclick = ev => {
      if (ev.target.closest('[data-dzx]')) return; // o «×» só tira o ficheiro: não abre o seletor
      inp.click();
    };
    z.onkeydown = ev => {
      if (ev.key === 'Enter' || ev.key === ' ') {
        ev.preventDefault();
        inp.click();
      }
    };
    ['dragenter', 'dragover'].forEach(n =>
      z.addEventListener(n, ev => {
        ev.preventDefault();
        z.classList.add('sobre');
      })
    );
    ['dragleave', 'drop'].forEach(n => z.addEventListener(n, () => z.classList.remove('sobre')));
    z.addEventListener('drop', ev => {
      ev.preventDefault();
      const fs = [...(ev.dataTransfer?.files || [])];
      if (!fs.length) return;
      const dt = new DataTransfer();
      (inp.multiple ? fs : fs.slice(0, 1)).forEach(f => dt.items.add(f));
      inp.files = dt.files;
      inp.dispatchEvent(new Event('change', { bubbles: true }));
    });
  });
}
