/* build:1 */
/* =====================================================================
   PAGINAÇÃO — listas extensas em páginas de 10, 25 ou 50 itens (escolha guardada por utilizador).
   pgFatia(chave, lista, assinatura) devolve a página atual; pgBarra(chave, total) desenha os controlos.
   A «assinatura» descreve os filtros ativos: quando muda, volta-se à 1.ª página.
   ===================================================================== */
const PG_OPCOES = [10, 25, 50, 100];
// Documentos e Matriz de conformidade (Gestão documental) usam 20, 50 ou 100, com escolha própria (por omissão 20).
const PG_GQ = { docs: 1, mxr: 1, mxd: 1 },
  PG_OPCOES_GQ = [20, 50, 100];
const pgOpc = k => (PG_GQ[k] ? PG_OPCOES_GQ : PG_OPCOES);
const PG = {}; // chave → { p: página (0…), s: assinatura }

/** Itens por página escolhidos pelo utilizador (por omissão 25). */
const pgTam = k =>
  PG_GQ[k]
    ? U && U.pref && PG_OPCOES_GQ.includes(U.pref.porPaginaGq) ? U.pref.porPaginaGq : 20
    : U && U.pref && PG_OPCOES.includes(U.pref.porPagina) ? U.pref.porPagina : 25;

/** Devolve só os itens da página atual de «lista». */
function pgFatia(k, lista, sig) {
  const st = PG[k] || (PG[k] = { p: 0, s: '' });
  sig = String(sig === undefined ? '' : sig);
  if (st.s !== sig) {
    st.s = sig;
    st.p = 0;
  }
  const tam = pgTam(k),
    paginas = Math.max(1, Math.ceil(lista.length / tam));
  st.p = Math.max(0, Math.min(st.p, paginas - 1));
  return lista.slice(st.p * tam, (st.p + 1) * tam);
}

/** Controlos «Anterior / Página x de y / Seguinte» + «n por página». Sem lista maior que 10, não aparecem. */
function pgBarra(k, total) {
  if (total <= pgOpc(k)[0]) return '';
  const st = PG[k] || { p: 0 },
    tam = pgTam(k),
    paginas = Math.max(1, Math.ceil(total / tam));
  return modelo('nucleo/pg-barra', { chave: k, anteriorOff: st.p <= 0 ? ' disabled' : '', pagina: st.p + 1, paginas, total, seguinteOff: st.p >= paginas - 1 ? ' disabled' : '', pgOpc: pgOpc(k).map(n => `<option value="${n}"${n === tam ? ' selected' : ''}>${n} por página</option>`).join('') });
}

/** Redesenha a lista depois de mudar de página (equipamentos repintam só o corpo). */
function pgRepintar(k) {
  if (k === 'ncreg' && typeof ncRegRepintar === 'function') return ncRegRepintar();
  if (k === 'ncac' && typeof ncAcRepintar === 'function') return ncAcRepintar();
  if (k === 'rmcal' && typeof rmCalRepintar === 'function') return rmCalRepintar();
  if (k === 'rmeq' && typeof rmEqRepintar === 'function') return rmEqRepintar();
  if (/^eq/.test(k) && typeof eqRepintar === 'function') return eqRepintar();
  if (/^aud/.test(k) && typeof buscarAud === 'function') return buscarAud();
  render();
}

document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-pgk]');
  if (!b || b.disabled) return;
  const k = b.dataset.pgk;
  (PG[k] || (PG[k] = { p: 0, s: '' })).p += +b.dataset.d;
  if (k === 'aud') {
    AU.pagina = Math.max(0, (AU.pagina || 0) + +b.dataset.d);
    return buscarAud();
  }
  pgRepintar(k);
});
document.addEventListener('change', ev => {
  const s = ev.target.closest('[data-pgs]');
  if (!s) return;
  guardarPref(PG_GQ[s.dataset.pgs] ? { porPaginaGq: +s.value } : { porPagina: +s.value });
  Object.values(PG).forEach(x => (x.p = 0));
  if (typeof acPg !== 'undefined') Object.keys(acPg).forEach(k => (acPg[k] = 0));
  if (typeof AU !== 'undefined') AU.pagina = 0;
  if (s.dataset.pgs === 'aud') return buscarAud();
  render();
});
