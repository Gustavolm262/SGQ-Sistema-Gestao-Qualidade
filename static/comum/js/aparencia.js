/* build:16 */
/* =====================================================================
   APARÊNCIA — nome do sistema, subtítulo, logótipo, cor principal, cores por norma e limites do semáforo.
   O servidor guarda tudo (Configurações › Aparência) e este ficheiro aplica ao site.
   ===================================================================== */

let APAR = { titulo: 'Sistema Integrado de Gestão', subtitulo: 'Qualidade · Ambiente · Processos · Pessoas · Projetos', cor: '#2f5d73', menuCor: '#2f5d73', menuDestaque: '#f6c76b', corNormas: {}, semaforo: { vermelho: 40, amarelo: 80 }, semaforoEq: { amarelo: 30 }, logo: false, logoV: '' };
const COR_PADRAO = '#2f5d73';
// cores usadas nas normas que ainda não têm cor escolhida (por ordem)
const PALETA_NORMAS = ['#2f6f8f', '#8a5a9e', '#3f8f5f', '#c0792a', '#b04a6a', '#5b6dbf', '#7a8a2f', '#a0522d', '#2f8f8a', '#8f5a2f'];

/** Pede a aparência ao servidor (não precisa de sessão: o ecrã de entrada também a usa). */
async function carregarAparencia() {
  try {
    APAR = Object.assign(APAR, await (await fetch('/api/aparencia')).json());
  } catch (x) {}
  aplicarAparencia();
  mostrarVersao();
}

/** Se o navegador tem um site mais antigo/novo do que o servidor, avisa uma vez (a versão em si aparece no fundo do menu lateral). */
function mostrarVersao() {
  const v = APAR.versao;
  if (!v) return;
  if (typeof SGQ_VERSAO !== 'undefined' && SGQ_VERSAO !== (APAR.versaoSite || v) && !window.__avisoVer) {
    window.__avisoVer = 1;
    toast('O site carregado neste navegador (v' + SGQ_VERSAO + ') não é o do servidor (v' + (APAR.versaoSite || v) + '). Carregue em Ctrl+F5.', 'erro', 20000);
  }
}

/** Cor clara (mistura com branco) usada como cor principal no tema escuro. */
const misturar = (hex, p, alvo = 255) => {
  const n = parseInt(hex.slice(1), 16);
  return (
    '#' +
    [n >> 16, (n >> 8) & 255, n & 255]
      .map(c => Math.round(c + (alvo - c) * p).toString(16).padStart(2, '0'))
      .join('')
  );
};
/** Branco ou preto, conforme o que se lê melhor por cima da cor. */
const sobreCor = hex => {
  const n = parseInt(hex.slice(1), 16),
    l = 0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255);
  return l > 150 ? '#10181c' : '#ffffff';
};

/** Aplica nome, subtítulo, logótipo, ícone do separador e cor principal. */
function aplicarAparencia() {
  document.title = APAR.titulo;
  $('#tit').textContent = APAR.titulo;
  const sub = $('#sub');
  sub.textContent = APAR.subtitulo || '';
  sub.hidden = !APAR.subtitulo;
  const url = APAR.logo ? '/api/logo?v=' + encodeURIComponent(APAR.logoV) : '';
  const lg = $('#logo');
  lg.hidden = !url;
  if (url) lg.src = url;
  else lg.removeAttribute('src');
  $('#fav').href = url || 'data:,';
  let st = document.getElementById('tema-usr');
  if (!st) {
    st = document.createElement('style');
    st.id = 'tema-usr';
    document.head.appendChild(st);
  }
  // menu lateral e foto de fundo do ecrã inicial (valem para todos, com ou sem cor principal personalizada)
  const mc = /^#[0-9a-f]{6}$/i.test(APAR.menuCor) ? APAR.menuCor : '#2f5d73',
    md = /^#[0-9a-f]{6}$/i.test(APAR.menuDestaque) ? APAR.menuDestaque : '#f6c76b',
    menu = `:root{--menu:${mc};--menu-d:${md};--fundo-img:${APAR.fundo ? `url("/api/fundo?v=${encodeURIComponent(APAR.fundoV)}")` : 'none'}}`;
  document.body.classList.toggle('com-fundo', !!APAR.fundo);
  const c = (APAR.cor || COR_PADRAO).toLowerCase();
  if (c === COR_PADRAO) {
    st.textContent = menu;
    return;
  }
  const clara = misturar(c, 0.45);
  st.textContent = `${menu}
:root{--acc:${c};--onacc:${sobreCor(c)}}
@media (prefers-color-scheme: dark){:root:not([data-theme='light']){--acc:${clara};--onacc:#10181c}}
:root[data-theme='dark']{--acc:${clara};--onacc:#10181c}`;
}

/** Cor de uma norma: a escolhida em Configurações › Aparência ou, na falta dela, uma da paleta. */
const corNorma = id => APAR.corNormas?.[id] || PALETA_NORMAS[Math.max(0, NK().indexOf(id)) % PALETA_NORMAS.length];

/** Etiqueta de norma com a cor dessa norma. */
const tagNorma = (id, texto) =>
  `<span class="tag nt" style="--nc:${corNorma(id)}" title="${e(N[id] || id)}">${e(texto)}</span>`;

/** Classe de cor (bad, warn, ok) para uma percentagem, segundo os limites do semáforo. */
const semaforo = p => (p < APAR.semaforo.vermelho ? 'bad' : p < APAR.semaforo.amarelo ? 'warn' : 'ok');

/** Gestão documental › Administração › Aparência: as cores das normas (etiquetas dos documentos, cartões do Resumo e Matriz de conformidade) e o semáforo das percentagens. */
function vAparNormas() {
  return modelo('comum/v-apar-normas', {
    cores: NK().map(id => `<label><input type="color" data-cn="${e(id)}" value="${e(corNorma(id))}"> ${e(N[id])}</label>`).join('') || '<span class="note">Ainda não há normas.</span>',
    vermelho: APAR.semaforo.vermelho,
    amarelo: APAR.semaforo.amarelo
  });
}
/** Liga a aba «Aparência» da Gestão documental: escolher cores, repor as da paleta e guardar (só guarda as escolhidas à mão; as outras seguem a paleta). */
function ligarCoresNormas() {
  if (!$('#apn-sv')) return;
  const padrao = id => PALETA_NORMAS[Math.max(0, NK().indexOf(id)) % PALETA_NORMAS.length],
    marcar = () => ($('#apn-m').textContent = 'Alterações por guardar.');
  document.querySelectorAll('input[data-cn], #apn-v, #apn-a').forEach(i => (i.oninput = marcar));
  $('#apn-rp').onclick = () => {
    document.querySelectorAll('input[data-cn]').forEach(i => (i.value = padrao(i.dataset.cn)));
    marcar();
  };
  $('#apn-sv').onclick = async () => {
    const corNormas = {},
      semaforo = { vermelho: +$('#apn-v').value, amarelo: +$('#apn-a').value };
    document.querySelectorAll('input[data-cn]').forEach(i => {
      if (i.value.toLowerCase() !== padrao(i.dataset.cn).toLowerCase()) corNormas[i.dataset.cn] = i.value;
    });
    if (!(semaforo.vermelho >= 0 && semaforo.vermelho < semaforo.amarelo && semaforo.amarelo <= 100)) return toast('O limite do vermelho tem de ser menor que o do amarelo (entre 0 e 100).', 'erro');
    try {
      APAR = Object.assign(APAR, await (await api('/api/aparencia', { method: 'PUT', body: JSON.stringify({ titulo: APAR.titulo, subtitulo: APAR.subtitulo || '', cor: APAR.cor, menuCor: APAR.menuCor, menuDestaque: APAR.menuDestaque, corNormas, semaforo }) })).json());
      aplicarAparencia();
      render();
      toast('Aparência da Gestão documental guardada ✓', 'ok');
    } catch (x) {
      toast(x.message, 'erro');
    }
  };
}

/** Configurações › Aparência. */
function vApar() {
  const a = APAR,
    maq = secao === 'maq' || secao === null; // semáforo dos equipamentos: em Máquinas (e no ecrã inicial)
  return modelo('comum/v-apar', { campoNome: fld('Nome do sistema *', 'ap1', a.titulo), campoSubtitulo: fld('Subtítulo (opcional, aparece por baixo do nome)', 'ap2', a.subtitulo), corSistema: e(a.cor), logo: a.logo ? `<img src="/api/logo?v=${encodeURIComponent(a.logoV)}" alt="Logótipo atual">` : '<span class="note">Sem logótipo. Aparece no cabeçalho, no ecrã de entrada e como ícone do separador.</span>', botaoRemoverLogo: a.logo ? '<button type="button" class="s" id="aplr">Remover logótipo</button>' : '', corMenu: e(a.menuCor || '#2f5d73'), corDestaque: e(a.menuDestaque || '#f6c76b'), fundo: a.fundo ? `<img class="fundo-prev" src="/api/fundo?v=${encodeURIComponent(a.fundoV)}" alt="Foto de fundo atual">` : '<span class="note">Sem foto de fundo. Aparece no canto superior direito do ecrã inicial, esbatida para a esquerda.</span>', botaoRemoverFundo: a.fundo ? '<button type="button" class="s" id="apfr">Remover foto de fundo</button>' : '', maq: maq ? `<h2>Semáforo dos equipamentos</h2>
 <div class="f"><label>Amarelo: faltam até (dias) para a intervenção preventiva vencer<input type="number" id="ap6" min="1" max="365" value="${a.semaforoEq?.amarelo ?? 30}"></label></div>
 <p class="note"><span class="eqb eq-at">vermelho</span> = intervenção preventiva em atraso · <span class="eqb eq-br">amarelo</span> = vence dentro deste número de dias · <span class="eqb eq-ok">verde</span> = em dia. Define a janela «a vencer» da aba Hoje, dos Equipamentos e dos números do ecrã inicial.</p>` : '' });
}

/** Liga os campos de Configurações › Aparência. Chamada por bind() depois de cada render(). */
function ligarAparencia() {
  ligarCoresNormas();
  if (!$('#apsv')) return;
  $('#ap3r').onclick = () => ($('#ap3').value = COR_PADRAO);
  // cores do menu: aparecem logo ao escolher e ficam guardadas sozinhas (não é preciso «Guardar aparência»)
  const guardarMenu = async () => {
    APAR.menuCor = $('#apm1').value;
    APAR.menuDestaque = $('#apm2').value;
    aplicarAparencia();
    try {
      await api('/api/aparencia', { method: 'PUT', body: JSON.stringify({ titulo: APAR.titulo, subtitulo: APAR.subtitulo || '', cor: APAR.cor, menuCor: APAR.menuCor, menuDestaque: APAR.menuDestaque }) });
      toast('Cor do menu guardada ✓', 'ok');
    } catch (x) {
      toast(x.message, 'erro');
    }
  };
  ['apm1', 'apm2'].forEach(id => {
    $('#' + id).oninput = () => {
      APAR[id === 'apm1' ? 'menuCor' : 'menuDestaque'] = $('#' + id).value; // pré-visualização ao vivo
      aplicarAparencia();
    };
    $('#' + id).onchange = guardarMenu;
  });
  $('#apm1r').onclick = () => (($('#apm1').value = '#2f5d73'), guardarMenu());
  $('#apm2r').onclick = () => (($('#apm2').value = '#f6c76b'), guardarMenu());
  const enviar = async (url, opt) => {
    APAR = Object.assign(APAR, await (await api(url, opt)).json());
    aplicarAparencia();
    render();
  };
  $('#apsv').onclick = async () => {
    // só envia o que está no ecrã (o semáforo dos equipamentos só existe em Máquinas; as cores das normas e o semáforo das percentagens estão na Administração da Gestão documental)
    const corpo = { titulo: $('#ap1').value, subtitulo: $('#ap2').value, cor: $('#ap3').value, menuCor: $('#apm1').value, menuDestaque: $('#apm2').value };
    if ($('#ap6')) corpo.semaforoEq = { amarelo: +$('#ap6').value };
    try {
      if (corpo.semaforoEq && typeof EQS !== 'undefined') EQS.h = corpo.semaforoEq.amarelo;
      await enviar('/api/aparencia', { method: 'PUT', body: JSON.stringify(corpo) });
      toast('Aparência guardada ✓', 'ok');
    } catch (x) {
      toast(x.message, 'erro');
    }
  };
  $('#aplg').onchange = async ev => {
    const f = ev.target.files[0];
    if (!f) return;
    try {
      await enviar('/api/logo', { method: 'POST', body: f });
      toast('Logótipo atualizado ✓', 'ok');
    } catch (x) {
      toast(x.message, 'erro');
    }
  };
  $('#apfd').onchange = async ev => {
    const f = ev.target.files[0];
    if (!f) return;
    try {
      await enviar('/api/fundo', { method: 'POST', body: f });
      toast('Foto de fundo atualizada ✓', 'ok');
    } catch (x) {
      toast(x.message, 'erro');
    }
  };
  if ($('#apfr'))
    $('#apfr').onclick = async () => {
      try {
        await enviar('/api/fundo', { method: 'DELETE' });
      } catch (x) {
        toast(x.message, 'erro');
      }
    };
  if ($('#aplr'))
    $('#aplr').onclick = async () => {
      try {
        await enviar('/api/logo', { method: 'DELETE' });
      } catch (x) {
        toast(x.message, 'erro');
      }
    };
}
