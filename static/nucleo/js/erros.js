/* build:3 */
/* =====================================================================
   ERROS COM A SOLUÇÃO — acrescenta «Como resolver: …» às mensagens de erro do servidor (chamado por api(), em dados.js).
   Cada regra é [teste, texto]: a primeira que servir ganha. Mensagens que já trazem a solução (Atualize…, Escolha…, Peça…) ficam como estão.
   ===================================================================== */
const ERRO_REGRAS = [
  [(s, m) => /\b(já existe|já existem|duplicad|repetid)/i.test(m), 'escolha outro código ou nome, ou procure o que já existe (na lista, limpe os filtros e pesquise) e abra esse registo em vez de criar outro.'],
  [(s, m) => /stock|insuficiente|saldo/i.test(m), 'registe primeiro uma entrada de stock do material ou reduza a quantidade pedida.'],
  [(s, m) => /obrigat|Falta um dado|não pode ficar vazi|é preciso indicar|indique/i.test(m), 'preencha os campos marcados com * e grave de novo.'],
  [(s, m) => /formato|inválid|não é um número|data/i.test(m) && s === 400, 'confira o valor escrito: datas como dia/mês/ano, números só com dígitos e o formato pedido no campo (passe o rato no «?», se existir).'],
  [(s, m) => /demasiado grande|tamanho|limite/i.test(m), 'use um ficheiro mais pequeno (ou divida-o em partes) e tente de novo.'],
  [(s, m) => /manuten/i.test(m) && s === 503, 'aguarde uns minutos: o administrador está a fazer uma operação de manutenção.'],
  [(s) => s === 401, 'a sessão terminou. Inicie sessão outra vez (o que estava a escrever e não gravou pode ter-se perdido).'],
  [(s) => s === 403, 'peça ao administrador para dar acesso a este módulo ou ação (Configurações › Pessoas e acessos › Perfis).'],
  [(s) => s === 404, 'o registo pode ter sido apagado por outra pessoa. Atualize a página (Ctrl+F5) e procure-o na lista ou na Reciclagem.'],
  [(s) => s === 409, 'outra pessoa pode ter alterado o mesmo registo agora mesmo. Atualize a lista, confira o estado atual e repita a ação.'],
  [(s) => s === 413, 'use um ficheiro mais pequeno e tente de novo.'],
  [(s) => s >= 500, 'tente de novo; se repetir, avise o administrador (Configurações › Manutenção › Diagnóstico mostra o detalhe).']
];
const ERRO_JA_TEM_SOLUCAO = /(Atualize|Escolha outro|Peça|Tente de novo|Inicie sessão|Como resolver|Ctrl\+F5|Indique a palavra-passe)/i;

/** A mensagem pronta a mostrar: o que o servidor disse + «Como resolver». `status` é o código HTTP (0 = sem resposta do servidor). */
function mensagemComSolucao(status, msg) {
  msg = String(msg || '').trim();
  if (!msg || ERRO_JA_TEM_SOLUCAO.test(msg)) return msg;
  const r = ERRO_REGRAS.find(([t]) => t(status, msg));
  if (!r) return msg;
  return msg.replace(/\.?$/, '.') + ' Como resolver: ' + r[1];
}
/** Quando nem chega ao servidor (rede em baixo, servidor desligado). */
const erroDeRede = () => 'Não foi possível falar com o servidor. Como resolver: confira a ligação à rede e se o servidor está ligado; depois atualize a página (Ctrl+F5).';

/* Erros das janelas como aviso no canto do ecrã (em baixo, à esquerda), igual aos outros avisos.
   As janelas escrevem o erro num <p class="bad"> dentro do formulário; aqui apanha-se esse texto, mostra-se como aviso e limpa-se o parágrafo
   (o aviso fica por cima da janela e não obriga a rolar até ao fim do formulário). Não é preciso mexer em cada janela. */
(() => {
  const mostrar = el => {
    const t = (el.textContent || '').trim();
    if (!t || !el.closest('dialog')) return;
    el.textContent = '';
    toast(t, 'erro', Math.min(20000, 6000 + t.length * 60));
  };
  new MutationObserver(ms => {
    const vistos = new Set();
    ms.forEach(m => {
      const n = m.target.nodeType === 1 ? m.target : m.target.parentElement;
      const el = n && n.closest && n.closest('p.bad, div.bad, span.bad');
      if (el && !vistos.has(el)) {
        vistos.add(el);
        mostrar(el);
      }
    });
  }).observe(document.documentElement, { subtree: true, childList: true, characterData: true });
})();
