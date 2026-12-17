/* build:264 */
/* =====================================================================
   CONFIGURAÇÃO — listas e textos que se alteram com frequência.
   Para acrescentar um tipo de documento, um estado ou uma periodicidade, é só mexer AQUI.
   ===================================================================== */

/** Versão do site carregada neste navegador (tem de bater com a do servidor; senão pede Ctrl+F5). */
const SGQ_VERSAO = '2026.49.1';

const TABS0 = [
  ['resumo', t('doc.aba.painel')],
  ['docs', 'Documentos'],
  ['req', 'Matriz de conformidade'],
  ['plan', 'Planeamento'],
  ['maq_pn', t('maq.aba.painel')],
  ['equ', 'Equipamentos'],
  ['maq_mt', 'Materiais'],
  ['cad', 'Cadastros'],
  ['maq_ad', t('maq.aba.admin')],
  ['rm_pn', t('rmm.aba.painel')],
  ['rm_eq', t('rmm.aba.lista')],
  ['rm_cal', t('rmm.aba.verificacoes')],
  ['rm_cr', t('rmm.aba.cadastros')],
  ['rm_rel', t('rmm.aba.relatorios')],
  ['rm_ad', t('rmm.aba.admin')],
  ['sol_pn', 'Painel'],
  ['sol_ce', 'Certificados'],
  ['sol_va', 'Validações'],
  ['sol_ep', 'EPS e habilitados'],
  ['sol_co', 'Dados a corrigir'],
  ['sol_rel', 'Relatórios'],
  ['sol_ad', 'Administração'],
  ['ge_pn', 'Painel'],
  ['ge_in', 'Indicadores'],
  ['ge_da', 'Dados de base'],
  ['ge_ev', 'Evolução e análise'],
  ['ge_ri', 'Riscos e oportunidades'],
  ['ge_rv', 'Revisão pela gestão'],
  ['ge_rel', 'Relatórios'],
  ['ge_ad', 'Administração'],
  ['orc_pn', 'Painel'],
  ['orc_lt', 'Orçamentos'],
  ['orc_pa', 'Parâmetros'],
  ['orc_ad', 'Administração'],
  ['aut_pn', 'Painel'],
  ['aut_in', 'Internas'],
  ['aut_ex', 'Externas'],
  ['aut_cf', 'Clientes e fornecedores'],
  ['aut_ef', 'Eficácia pendente'],
  ['aut_dc', 'Documentos'],
  ['aut_lc', 'Lacunas'],
  ['aut_rt', 'Roteiro'],
  ['aut_rq', 'Requisitos'],
  ['aut_rl', 'Relatórios'],
  ['aut_ad', 'Administração'],
  ['dos_lt', 'Dossiers'],
  ['dos_ad', 'Administração'],
  ['nc_pn', 'Painel'],
  ['nc_reg', 'Registos'],
  ['nc_ac', 'Ações'],
  ['nc_cu', 'Custos'],
  ['nc_cf', t('nc.aba.admin')],
  ['not', 'Notificações'],
  ['nor', 'Normas e prazos'],
  ['drel', 'Relatórios'],
  ['doc_ad', t('doc.aba.admin')],
  ['cfg', 'Configurações']
];

/** As 3 secções principais (ecrã inicial). [chave, nome, ícone, descrição, módulos de permissão, opções extra de permissão]. */
const SECOES = [
  ['doc', t('doc.nome'), '📁', t('doc.descricao'), ['docs', 'req', 'plan', 'nor', 'docrel'], ['excluirAnexos', 'docApagar', 'planApagar', 'docCriar', 'planCriar', 'docExportar']],
  ['nc', t('nc.nome'), '🛡️', t('nc.descricao'), ['nc', 'ncfec', 'nccfg'], ['ncImportar', 'ncApagar', 'ncCriar', 'ncExportar']],
  ['maq', t('maq.nome'), '🛠️', t('maq.descricao'), ['equ', 'eqeq', 'eqtp', 'eqmt', 'equn', 'eqrel'], ['eqApagarInterv', 'eqAjustarStock', 'eqEditarTempo', 'gerirEquipamentos', 'eqExportar']],
  ['rmm', t('rmm.nome'), '🖥️', t('rmm.descricao'), ['rmm', 'rmmcr', 'rmmadm'], ['rmmAnular', 'rmmCriar', 'rmmExportar']],
  ['sol', 'Soldadura', '🔥', 'Certificados de soldadores: prazos de validade e revalidação, EPS e habilitações, PDF, relatórios e alertas.', ['sol', 'solrel', 'soladm'], ['solApagar', 'solCriar', 'solExportar']],
  ['ge', 'Gestão Estratégica', '🎯', 'Indicadores e metas da qualidade, dados de base por responsável, evolução, riscos e oportunidades, revisão pela gestão e avisos.', ['ge', 'gerev', 'gerel', 'geadm'], ['geApagar', 'geCriar', 'geExportar', 'geDadosTodos']],
  ['orc', 'Orçamentação', '🧮', 'Orçamentos de fabrico e montagem: linhas com cálculo automático de custos e preços, especificação do cliente, documento do cliente, parâmetros e avisos de validade.', ['orc', 'orccus', 'orcadm'], ['orcApagar', 'orcCriar', 'orcExportar']],
  ['aut', 'Auditorias', '📋', 'Programa de auditorias internas, externas, de clientes e de fornecedores, com constatações, eficácia, documentos, lacunas, roteiro de certificações e requisitos.', ['aut', 'autrel', 'autadm'], ['autApagar', 'autCriar', 'autExportar']],
  ['dos', 'Dossiers', '🗂️', 'Dossiers de controlo de qualidade por obra: índice em português, inglês e francês, documentos de cada item e geração de um único PDF.', ['dos', 'dosadm'], ['dosApagar', 'dosCriar', 'dosExportar']]
];
const nomeSecao = k => (SECOES.find(s => s[0] === k) || [k, k])[1];
/** Abas de cada secção (a Configurações abre-se pelo menu do utilizador, e as Notificações pelo sino). */
const SEC_TABS = {
  doc: ['resumo', 'docs', 'req', 'plan', 'nor', 'drel', 'doc_ad'],
  nc: ['nc_pn', 'nc_reg', 'nc_ac', 'nc_cu', 'nc_cf'],
  maq: ['maq_pn', 'equ', 'maq_mt', 'cad', 'maq_ad'],
  rmm: ['rm_pn', 'rm_eq', 'rm_cal', 'rm_cr', 'rm_rel', 'rm_ad'],
  sol: ['sol_pn', 'sol_ce', 'sol_va', 'sol_ep', 'sol_co', 'sol_rel', 'sol_ad'],
  ge: ['ge_pn', 'ge_in', 'ge_da', 'ge_ev', 'ge_ri', 'ge_rv', 'ge_rel', 'ge_ad'],
  orc: ['orc_pn', 'orc_lt', 'orc_pa', 'orc_ad'],
  aut: ['aut_pn', 'aut_in', 'aut_ex', 'aut_cf', 'aut_ef', 'aut_dc', 'aut_lc', 'aut_rt', 'aut_rq', 'aut_rl', 'aut_ad'],
  dos: ['dos_lt', 'dos_ad']
};
/** Secção a que pertence cada aba (Configurações e Notificações não pertencem a nenhuma). */
const SEC_DA_ABA = { doc_ad: 'doc', maq_ad: 'maq', resumo: 'doc', nc_pn: 'nc', nc_reg: 'nc', nc_ac: 'nc', nc_cu: 'nc', nc_cf: 'nc', docs: 'doc', req: 'doc', plan: 'doc', nor: 'doc', equ: 'maq', maq_pn: 'maq', maq_mt: 'maq', cad: 'maq', rm_pn: 'rmm', rm_eq: 'rmm', rm_cal: 'rmm', rm_cr: 'rmm', rm_rel: 'rmm', rm_ad: 'rmm', sol_pn: 'sol', sol_ep: 'sol', sol_ce: 'sol', sol_va: 'sol', sol_co: 'sol', sol_rel: 'sol', sol_ad: 'sol', ge_pn: 'ge', ge_in: 'ge', ge_da: 'ge', ge_ev: 'ge', ge_ri: 'ge', ge_rv: 'ge', ge_rel: 'ge', ge_ad: 'ge', orc_pn: 'orc', orc_lt: 'orc', orc_pa: 'orc', orc_ad: 'orc', aut_pn: 'aut', aut_in: 'aut', aut_ex: 'aut', aut_cf: 'aut', aut_ef: 'aut', aut_dc: 'aut', aut_lc: 'aut', aut_rt: 'aut', aut_rq: 'aut', aut_rl: 'aut', aut_ad: 'aut', dos_lt: 'dos', dos_ad: 'dos' };

const PER = { mensal: 'Mensal', trimestral: 'Trimestral', semestral: 'Semestral', anual: 'Anual' };

const PER_TXT = {
  mensal: 'todos os meses',
  trimestral: 'de 3 em 3 meses',
  semestral: 'de 6 em 6 meses',
  anual: 'todos os anos'
};

const MESES = [
  'janeiro',
  'fevereiro',
  'março',
  'abril',
  'maio',
  'junho',
  'julho',
  'agosto',
  'setembro',
  'outubro',
  'novembro',
  'dezembro'
];

const TIPOS_DOC = [
  'Manual',
  'Política',
  'Procedimento (PGQ/PGA)',
  'Instrução de trabalho',
  'Plano',
  'Registo',
  'Impressos',
  'Documento externo'
];

// Estados possíveis de um documento (o primeiro valor aparece no filtro; «Obsoleto» não conta para a cobertura)
const ESTADOS_DOC = ['A criar', 'Rascunho', 'Em revisão', 'Em vigor', 'Obsoleto'];

// Tipos de tarefa
const TIPOS_TAREFA = [
  'Revisão de documento',
  'Auditoria interna',
  'Formação',
  'Calibração',
  'Ação corretiva',
  'Revisão pela gestão',
  'Outra'
];

// Estados de uma tarefa («Concluída» é usado também pelo servidor — não mude este nome)
const ESTADOS_TAREFA = ['Por iniciar', 'Em curso', 'Concluída'];
