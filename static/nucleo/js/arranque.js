/* build:3 */
/* =====================================================================
   ARRANQUE — ponto de entrada: verifica a sessão, carrega os dados e atualiza as notificações (carrega sempre em último lugar).
   ===================================================================== */

/** Arranque: confirma a sessão, carrega os dados e mostra o ecrã. */
async function iniciar() {
  await carregarAparencia();
  try {
    await carregarModelos(); // corpo das páginas (ficheiros .html de cada módulo)
    const j = await (await api('/api/sessao')).json();
    if (j.setup) return ecraSetup();
    if (!j.utilizador) return ecraLogin();
    U = j.utilizador;
    faixaVerComo();
    iniciarNavegacao();
    await load();
    avisoNovidades();
    avisoManutencao();
  } catch (x) {
    setSt(x.modelos ? x.message : 'Sem ligação ao servidor: ' + x.message);
  }
}

/* atualiza sozinho se outra pessoa gravar entretanto (e deteta sessão expirada) */
let arqTic = 0;
setInterval(async () => {
  if (!U || ocupado || $('#dlg').open) return;
  arqTic++;
  try {
    // só pergunta a «geração» dos dados (pedido minúsculo); recarrega tudo se mudou e, por segurança, de 60 em 60 s
    // (apanha o que se altere fora do servidor, como uma restauração de cópia). Falhando a pergunta, recarrega como antes.
    const g = await geracaoServidor();
    if (g === GER_DADOS && arqTic % 6) return;
  } catch (x) {
    if (x.status === 401) return;
  }
  try {
    const { j, p, n } = await buscar();
    if (j.vazio) return;
    if (
      j.versao !== S.versao ||
      JSON.stringify(p) !== JSON.stringify(P) ||
      JSON.stringify(n) !== JSON.stringify(NORMAS) ||
      JSON.stringify(j.areas || []) !== JSON.stringify(AREAS) ||
      JSON.stringify(j.setores || []) !== JSON.stringify(SETORES) ||
      JSON.stringify(j.listas || {}) !== JSON.stringify(LISTAS_ATUAIS())
    ) {
      P = p;
      AREAS = j.areas || [];
      SETORES = j.setores || [];
      aplicarListas(j.listas);
      aplicarNormas(n);
      if (fN && !N[fN]) fN = '';
      definirEstado(j);
      render();
    }
  } catch (x) {}
  try {
    const a = NN.nao + '/' + NN.lista.length;
    await carregarNot(tab === 'not');
    if (a !== NN.nao + '/' + NN.lista.length && !$('#dlg').open) render();
  } catch (x) {}
}, 10000);

iniciar();
