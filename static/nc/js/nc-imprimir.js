/* build:1 */
/* =====================================================================
   NC — impressão da ficha (PDF pelo navegador).
   (continuação de nc-ficha.js; carrega logo a seguir, na mesma ordem em que o código já estava)
   ===================================================================== */
// ---------------------------------------------------------------- impressão (PDF pelo navegador)
ncA.fImprimir = () => {
  const F = ncS.F,
    n = ncPorRef(F.ref) || F,
    val = (x, v) => {
      const [t] = x.t.split(':');
      return Array.isArray(v) ? v.join(', ') : t === 'd' && v ? fmt(v) : t === 'n' ? ncN(v) : v || '';
    };
  const bloco = s => {
    const g = ncCfg().seccoesLista[s] || '';
    if (!g) {
      const f = ncCamposVis(s).filter(x => !ncVazio(F[x.k]) || x.o);
      return f.length ? `<h2>${e(s)}</h2><table>${f.map(x => `<tr><th>${e(x.l)}</th><td>${e(val(x, F[x.k])).replace(/\n/g, '<br>') || '—'}</td></tr>`).join('')}</table>` : '';
    }
    const L = F[g === 'causa' ? 'causas' : 'acoes'] || [],
      cs = ncCamposVis(s, g);
    return `<h2>${e(s)}</h2>${L.length ? `<table><tr>${cs.map(x => `<th>${e(x.l)}</th>`).join('')}</tr>${L.map(l => `<tr>${cs.map(x => `<td>${e(val(x, l[x.k]))}</td>`).join('')}</tr>`).join('')}</table>` : '<p>—</p>'}`;
  };
  imprimirPagina({ titulo: 'Registo ' + F.ref + ' — ' + F.tipo, subtitulo: 'Não conformidades e ações', corpo: modelo('nc/ficha-impressao', { estado: (n.c || {}).e || 'Novo', custo: ncEuro((n.c || {}).custo), blocos: ncFases().map(bloco).join('') }) });
};
