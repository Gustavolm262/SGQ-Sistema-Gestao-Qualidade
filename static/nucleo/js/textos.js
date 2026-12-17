/* build:5 */
/* ======================================================================================================
   TEXTOS CENTRAIS — os nomes que o programa mostra em vários sítios ficam aqui, num só lugar.
   Para mudar um termo (por exemplo «RMM» para «Instrumento»), troca-se UMA linha em TERMO e o nome muda
   nos cartões, no menu, nas abas, na Auditoria e nos títulos que já usam t('…').
   Carrega ANTES de config.js. Regras:
     · t('chave')            → o texto (ex.: t('rmm.nome') → «RMM»)
     · t('chave', {x: 'a'})  → substitui {x} no texto
     · O que ainda não migrou continua escrito nos ficheiros; ao tocar num, passe-o para aqui.
   ====================================================================================================== */

/** Os termos de base. Os outros textos podem usá-los com {rmm}, {rmms}, {equip}… (ver TEXTO). */
const TERMO = {
  rmm: 'RMM', // singular: «o RMM»
  rmms: 'RMMs', // plural: «os RMMs»
  equip: 'equipamento', // usado no módulo Máquinas
  equips: 'equipamentos'
};

const TEXTO = {
  // ---- nomes dos módulos (ecrã inicial, menu, cabeçalho)
  'doc.nome': 'Gestão documental',
  'doc.cartao': 'Gestão Documental | SGQ',
  'nc.nome': 'Não Conformidades e Ações',
  'maq.nome': 'Máquinas',
  'rmm.nome': '{rmm}',
  'rmm.cartao': 'Equipamentos e {rmm}',
  'rmm.descricao': 'Recursos de monitorização e medição: verificações, validades, cadastros, relatórios e etiquetas.',
  'doc.descricao': 'Documentos, matriz de conformidade, planeamento, normas e prazos.',
  'maq.descricao': 'Equipamentos, planos de intervenção preventiva, materiais, intervenções e avarias.',
  'nc.descricao': 'Não conformidades, reclamações e ações de melhoria: registos, causas, ações, eficácia, fecho e custos.',
  'doc.aba.painel': 'Painel',
  'maq.aba.painel': 'Painel',
  'doc.aba.admin': 'Administração',
  'maq.aba.admin': 'Administração',
  'nc.aba.admin': 'Administração',
  // ---- abas do módulo RMM
  'rmm.aba.painel': 'Painel',
  'rmm.aba.lista': '{rmm}',
  'rmm.aba.verificacoes': 'Verificações',
  'rmm.aba.cadastros': 'Cadastros',
  'rmm.aba.relatorios': 'Relatórios',
  'rmm.aba.admin': 'Administração',
  // ---- frases do RMM usadas em mais de um sítio
  'rmm.carregar': 'A carregar o {rmm}…',
  'rmm.ver': 'Ver estes {rmms}',
  'rmm.auditoria': '{rmm}',
  // ---- ações comuns
  'btn.guardar': 'Guardar',
  'btn.cancelar': 'Cancelar',
  'btn.fechar': 'Fechar',
  'btn.apagar': 'Apagar',
  'btn.importar': 'Importar Excel',
  'btn.exportar': 'Exportar'
};

/** Devolve o texto da chave, com {termos} e {parâmetros} já substituídos. Chave desconhecida devolve a própria chave (aparece logo nos testes). */
function t(chave, extra) {
  const base = TEXTO[chave];
  if (base === undefined) return chave;
  const dic = Object.assign({}, TERMO, extra || {});
  return base.replace(/\{(\w+)\}/g, (m, k) => (dic[k] !== undefined ? dic[k] : m));
}
