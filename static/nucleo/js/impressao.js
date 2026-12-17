/* build:1 */
/* =====================================================================
   NÚCLEO › IMPRESSÃO — moldura comum das páginas de impressão / PDF (relatórios, registos, fichas).
   Todas têm o mesmo cabeçalho (logótipo + nome do sistema + título), o mesmo rodapé (data, utilizador, versão, página) e o mesmo tipo de letra.
   Uso:  imprimirPagina({ titulo: 'Registo NC 26_04', subtitulo: 'Estado: Aberta', corpo: '<h2>…</h2><table>…</table>', css: 'th{…}' });
   A moldura (HTML) está em nucleo/html/impressao.html; aqui só se monta e se manda imprimir.
   ===================================================================== */

/** HTML completo de uma página de impressão com a moldura comum.
 *  o = { titulo, subtitulo?, corpo (HTML), css? (CSS extra do documento), orientacao? ('portrait' por defeito ou 'landscape'), tituloJanela? } */
function paginaImpressao(o) {
  const ap = typeof APAR !== 'undefined' ? APAR : {},
    logo = ap.logo ? `<img src="${location.origin}/api/logo?v=${encodeURIComponent(ap.logoV || '')}" alt="">` : '';
  return modelo('nucleo/impressao', {
    tituloJanela: o.tituloJanela || o.titulo,
    organizacao: ap.titulo || '',
    logo,
    titulo: o.titulo,
    subtitulo: o.subtitulo || '',
    orientacao: o.orientacao === 'landscape' ? 'landscape' : 'portrait',
    css: o.css || '',
    corpo: o.corpo,
    rodape: 'Gerado em ' + new Date().toLocaleString('pt-PT', { dateStyle: 'short', timeStyle: 'short' }) + (typeof U !== 'undefined' && U ? ' por ' + U.nome : ''),
    versao: typeof SGQ_VERSAO !== 'undefined' ? SGQ_VERSAO : ''
  });
}

/** Imprime (ou guarda em PDF) uma página com a moldura comum, numa janela escondida da própria página (sem pop-ups). Mesmos parâmetros de paginaImpressao. */
function imprimirPagina(o) {
  const fr = document.createElement('iframe');
  fr.style.cssText = 'position:fixed;right:0;bottom:0;width:0;height:0;border:0';
  document.body.appendChild(fr);
  const d = fr.contentWindow.document;
  d.open();
  d.write(paginaImpressao(o));
  d.close();
  setTimeout(() => {
    try {
      fr.contentWindow.focus();
      fr.contentWindow.print();
    } finally {
      setTimeout(() => fr.remove(), 60000);
    }
  }, 400); // dá tempo ao logótipo para carregar
}
