/* build:7 */
/* =====================================================================
   NÃO CONFORMIDADES E AÇÕES (NC) — estado, permissões, ajudas, comunicação com o servidor, janela e eventos.
   Os ecrãs estão noutros ficheiros desta pasta:
     nc-painel.js    Painel (números, anos, tipos, departamentos) e Custos
     nc-registos.js  Registos, Ações e Arquivo/Histórico (listas com filtros, colunas e cenários)
     nc-ficha.js     a ficha do registo (janela com as fases) e a impressão
     nc-config.js    Configuração (tipos, listas, campos) e importação
   Convenção: tudo o que é das NC começa por «nc» (ncS = estado, ncA = ações dos botões [data-nc],
   ncI = escrita em campos [data-nci], ncC = escolhas em listas [data-ncc]).
   ===================================================================== */

const ncS = {
  d: null, // dados do servidor: { config, registos, hoje, proximaRef }
  carregando: false,
  vista: '', // aba para a qual os dados já foram atualizados
  cfg: null, // rascunho da Configuração (cópia que se edita até gravar)
  cfgSub: 'tipos',
  imp: null, // importação em curso
  F: null, // registo aberto na ficha (cópia de trabalho)
  Fnovo: false,
  Fsec: '', // fase aberta na ficha
  Fsujo: false
};

// ---------------------------------------------------------------- permissões
const ncEd = () => podeEditar('nc');
const ncFec = () => podeEditar('ncfec'); // fases Eficácia e Fecho, fechar e arquivar
const ncCfgEd = () => podeEditar('nccfg');
const ncPodeImportar = () => !!U && ncEd() && (U.papel === 'admin' || !!U.permissoes?.ncImportar);

// ---------------------------------------------------------------- pequenas ajudas
const ncDecisoes = ['Eficaz', 'Não Eficaz'];
const ncCfg = () => ncS.d.config;
const ncN = v => (v == null || v === '' ? '' : String(v).replace('.', ','));
const ncNum = v => {
  v = String(v == null ? '' : v).trim().replace(',', '.');
  if (v === '') return null;
  const n = Number(v);
  return isNaN(n) ? null : n;
};
const ncEuro = v => (v ? Number(v).toLocaleString('pt-PT', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' €' : '—');
const ncAno = n => (/^\d{2}_/.test(n.ref) ? '20' + n.ref.slice(0, 2) : (n.dataAbertura || '').slice(0, 4));
const ncCor = { Aberta: 'warn', Atrasada: 'bad', Fechada: 'ok', 'Fechada fora do prazo': 'warn2', Histórico: 'mut', 'Concluída no prazo': 'ok', 'Concluída fora do prazo': 'warn2' };
const ncBadge = s => `<span class="nc-b nc-b-${ncCor[s] || 'mut'}">${e(s)}</span>`;
const ncPrazoTxt = d => (d == null ? '' : d === 0 ? 'hoje' : d < 0 ? 'há ' + -d + (d === -1 ? ' dia' : ' dias') : 'em ' + d + (d === 1 ? ' dia' : ' dias'));
const ncOpts = (arr, sel, vazio) =>
  (vazio != null ? `<option value="">${e(vazio)}</option>` : '') + arr.map(v => (Array.isArray(v) ? v : [v, v])).map(([v, t]) => `<option value="${e(v)}"${String(v) === String(sel) ? ' selected' : ''}>${e(t)}</option>`).join('');
/** Dias entre duas datas ISO (a − b). */
const ncDias = (a, b) => Math.round((new Date(a + 'T00:00:00') - new Date(b + 'T00:00:00')) / 86400000);
const ncPorRef = ref => ncS.d.registos.find(x => x.ref === ref);
/** Próxima ação por concluir (a de prazo mais próximo). */
const ncProxAcao = n => (n.acoes || []).filter(a => !a.conc && a.prazo).sort((a, b) => a.prazo.localeCompare(b.prazo))[0] || null;
const ncTipoAtivo = () => ncCfg().tipos.filter(t => t.ativo);
const ncCab = (titulo, sub, botoes) => modelo('nc/cabecalho', { titulo, sub: sub ? `<p class="note">${sub}</p>` : '', botoes: botoes || '' }); // modelo em nc/html/cabecalho.html

// ---------------------------------------------------------------- comunicação
const ncEnviar = (m, url, b) => jpost(url, m, b);
async function ncCarregar(silencioso) {
  ncS.carregando = true;
  try {
    // envia a assinatura dos dados que já tem: se nada mudou, o servidor responde só «igual» (não reenvia os registos todos)
    const d = await (await api('/api/nc/dados' + (ncS.d && ncS.d.sig ? '?sig=' + encodeURIComponent(ncS.d.sig) : ''))).json();
    if (d.igual) {
      ncS.carregando = false;
      if (!silencioso) render();
      return;
    }
    const mudou = !ncS.d || d.sig !== ncS.d.sig;
    ncS.d = d;
    ncS.carregando = false;
    if ((mudou || !silencioso) && !(ncS.F && $('#dlg').open)) render(); // não redesenha por baixo da ficha aberta
  } catch (x) {
    ncS.carregando = false;
    toast(x.message, 'erro');
  }
}
/** Troca (ou junta) um registo devolvido pelo servidor na lista local. */
function ncGuardarLocal(n) {
  const i = ncS.d.registos.findIndex(x => x.ref === n.ref);
  if (i >= 0) ncS.d.registos[i] = n;
  else ncS.d.registos.push(n);
}
async function ncRecarregar() {
  await ncCarregar();
}

// ---------------------------------------------------------------- aviso (só informa; «Entendi» fecha)
/** Janela de aviso com um texto de várias linhas (as linhas «• …» aparecem como lista). */
function ncAviso(titulo, texto) {
  const [intro, ...itens] = String(texto || '').split('\n').filter(Boolean);
  const d = document.createElement('dialog');
  d.className = 'cdlg nc-aviso-dlg';
  d.innerHTML = `<h3 style="margin:0 0 8px">${e(titulo)}</h3><p>${e(intro)}</p>${itens.length ? `<ul class="nc-falta">${itens.map(i => `<li>${e(i.replace(/^•\s*/, ''))}</li>`).join('')}</ul>` : ''}<div class="bar"><button type="button" class="p" data-ok>Entendi</button></div>`;
  document.body.appendChild(d);
  d.querySelector('[data-ok]').onclick = () => d.close();
  d.addEventListener('close', () => d.remove());
  d.showModal();
  d.querySelector('[data-ok]').focus();
}

// ---------------------------------------------------------------- janela
/** Mostra (ou atualiza) a janela das NC. «larga» = ficha do registo. */
function ncDlg(html, larga) {
  const d = $('#dlg');
  d.classList.remove('ro');
  d.classList.add('ncdlg');
  d.classList.toggle('ncw', !!larga);
  if (d.open) {
    const rolo = d.scrollTop;
    d.innerHTML = '<button type="button" class="dlg-close" aria-label="Fechar" title="Fechar">×</button>' + html;
    d.querySelector('.dlg-close').onclick = () => d.close();
    d.scrollTop = rolo;
    if (!ncEd() && ncS.F) d.querySelectorAll('input:not([type=hidden]), select, textarea').forEach(x => (x.disabled = true));
  } else {
    d.innerHTML = html;
    d.addEventListener('close', () => d.classList.remove('ncdlg', 'ncw'), { once: true });
    dlgMod = 'nc'; // quem só consulta vê a janela em modo de leitura
    abrirDialogo();
  }
  return d;
}
const ncFechar = () => {
  const d = $('#dlg');
  if (d.open) d.close();
};

// ---------------------------------------------------------------- eventos (uma só vez, para todo o módulo)
const ncA = {}; // ações: botões com data-nc="nome"
const ncI = {}; // escrita: campos com data-nci="nome"
const ncC = {}; // escolhas: listas/caixas com data-ncc="nome"
document.addEventListener('click', ev => {
  const t = ev.target.closest('[data-nc]');
  if (!t || !ncA[t.dataset.nc]) return;
  if (t.tagName === 'A' && !t.hasAttribute('download')) ev.preventDefault();
  Promise.resolve(ncA[t.dataset.nc](t.dataset, t, ev)).catch(x => toast(x.message || String(x), 'erro'));
});
document.addEventListener('input', ev => {
  const t = ev.target;
  if (t.dataset && t.dataset.nci && ncI[t.dataset.nci]) ncI[t.dataset.nci](t);
});
document.addEventListener('change', ev => {
  const t = ev.target;
  if (t.dataset && t.dataset.ncc && ncC[t.dataset.ncc]) Promise.resolve(ncC[t.dataset.ncc](t)).catch(x => toast(x.message || String(x), 'erro'));
});

// comparação de textos (acentos e números) usada pelas listas
const ncCmp = (a, b) => String(a).localeCompare(String(b), 'pt', { numeric: true, sensitivity: 'base' });

// ---------------------------------------------------------------- ecrã principal
const ncVistas = () => ({ nc_pn: ncPainel, nc_reg: ncRegV, nc_ac: ncAcV, nc_cu: ncCustosV, nc_cf: ncCfgV });
/** Chamado pelo ecrã principal (navegacao.js) para desenhar a aba das NC em que se está. */
function vNc() {
  if (!ncS.d) {
    if (!ncS.carregando) ncCarregar();
    return '<div class="nc-vazio">A carregar as não conformidades…</div>';
  }
  if (ncS.vista !== tab) {
    ncS.vista = tab;
    ncCarregar(true); // atualiza em segundo plano e só redesenha se algo mudou
  }
  return (ncVistas()[tab] || ncPainel)();
}
/** Ligações dos eventos de filtros e afins (chamado por bind() em navegacao.js). */
function ligarNc() {
  if (typeof ncLigarRegistos === 'function') ncLigarRegistos();
}
