/* build:2 */
/* =====================================================================
   MODELOS HTML — o «corpo» das páginas vive em ficheiros .html (static/<módulo>/html/<nome>.html).
   O servidor entrega-os todos num só pedido (/modelos.json); aqui preenchem-se com os dados.

     modelo('nc/registos', { q: 'texto', chips: '<button…>' })   → texto HTML pronto a pôr no ecrã

   Marcadores dentro do .html:
     {{nome}}     valor com os caracteres especiais protegidos (<, >, &, aspas) — use para texto vindo de pessoas/dados
     {{{nome}}}   valor tal como vem (HTML já pronto: linhas de tabela, <option>, botões…)
     <!-- … -->   comentários: servem só para quem lê o ficheiro, não vão para o ecrã
   Marcador sem valor dá texto vazio (e um aviso na consola, para se notar o engano).
   ===================================================================== */
let MODELOS = {};

/** Pede os modelos ao servidor (chamado uma vez no arranque, antes de desenhar o primeiro ecrã). */
async function carregarModelos() {
  const r = await fetch('/modelos.json', { cache: 'no-store' });
  if (!r.ok) {
    // quase sempre: os ficheiros foram copiados à mão e o servidor (Python) ainda é o antigo, que não tem esta rota
    const x = new Error('Os ficheiros do programa foram atualizados, mas o servidor ainda está a correr a versão antiga. Reinicie-o: execute parar-sgi.bat, confirme no Gestor de Tarefas que não ficou nenhum python.exe a correr (se ficou, termine-o) e execute iniciar-sgi.bat. Depois carregue em Ctrl+F5.');
    x.modelos = true;
    throw x;
  }
  const bruto = await r.json();
  MODELOS = Object.fromEntries(Object.entries(bruto).map(([k, v]) => [k, v.replace(/<!--[\s\S]*?-->\s*/g, '')]));
}

/** Preenche o modelo «nome» (pasta do módulo/ficheiro, sem .html) com os dados. */
function modelo(nome, dados = {}) {
  const t = MODELOS[nome];
  if (t === undefined) throw new Error('Modelo de página em falta: ' + nome);
  return t.replace(/\{\{\{\s*([\w]+)\s*\}\}\}|\{\{\s*([\w]+)\s*\}\}/g, (m, cru, esc) => {
    const k = cru || esc,
      v = dados[k];
    if (v === undefined || v === null) {
      console.warn(`modelo «${nome}»: falta o valor «${k}»`);
      return '';
    }
    return cru ? String(v) : e(String(v));
  });
}
