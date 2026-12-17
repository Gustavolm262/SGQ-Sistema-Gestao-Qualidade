/* build:1 */
/* =====================================================================
   DADOS DE EXEMPLO — documentos e tarefas iniciais carregados só na primeira utilização (base de dados vazia).
   ===================================================================== */

/** Documentos e tarefas de exemplo para uma base de dados nova. */
function seed2() {
  const Q = (...ks) =>
    [
      ...new Set(
        ks.flatMap(k =>
          /^[A-Za-z0-9_]+-/.test(k) ? [k] : REQ.filter(r => r.n !== '1090' && r.c === k).map(r => r.id)
        )
      )
    ].filter(i => REQ.some(r => r.id === i));
  const L = [
    ['SGI-MAN-01', 'Manual do SGQ (âmbito e processos)', 'Manual', 1, ['4.3', '4.4', '5.3']],
    [
      'SGI-POL-01',
      'Política integrada (qualidade, ambiente, SST e segurança nuclear)',
      'Política',
      1,
      ['5.2', '5.1', '19443-5.1.3']
    ],
    ['SGI-REG-01', 'Análise de contexto e partes interessadas (incl. clima)', 'Registo', 0, ['4.1', '4.2']],
    ['SGI-REG-02', 'Matriz de riscos e oportunidades', 'Registo', 1, ['6.1']],
    ['SGI-PLN-01', 'Objetivos, metas e planeamento', 'Plano', 1, ['6.2']],
    ['SGI-PRO-01', 'Gestão de alterações', 'Procedimento', 0, ['6.3', '45001-8.1.3', '19443-8.5.6']],
    ['SGI-PRO-02', 'Controlo de informação documentada', 'Procedimento', 0, ['7.5', '1090-01']],
    ['SGI-PRO-03', 'Comunicação interna e externa', 'Procedimento', 0, ['7.4', '45001-5.4']],
    ['SGI-PRO-04', 'Auditorias internas (programa e relatórios)', 'Procedimento', 1, ['9.2']],
    ['SGI-PRO-05', 'Revisão pela gestão (atas)', 'Registo', 1, ['9.3']],
    [
      'SGI-PRO-06',
      'Não conformidades, incidentes e ações corretivas',
      'Procedimento',
      1,
      ['10.1', '10.2', '10.3', '9001-8.7', '19443-8.7', '1090-10']
    ],
    ['SGI-PRO-07', 'Indicadores e satisfação do cliente', 'Registo', 0, ['9.1']],
    ['SGI-RH-01', 'Plano de formação e registos de competência', 'Plano', 1, ['7.2', '7.3']],
    [
      'SGI-RH-02',
      'Acolhimento e sensibilização (cultura, ética, segurança, ambiente)',
      'Procedimento',
      0,
      ['7.3', '5.1', '45001-5.4', '19443-5.1.3']
    ],
    [
      'SGI-OPE-01',
      'Revisão de contrato e requisitos do cliente',
      'Procedimento',
      1,
      ['9001-8.2', '19443-8.2']
    ],
    [
      'SGI-OPE-02',
      'Avaliação e controlo de fornecedores e subcontratados',
      'Procedimento',
      1,
      ['9001-8.4', '19443-8.4', '1090-09', '8.1']
    ],
    [
      'SGI-OPE-03',
      'Planeamento do fabrico e planos de inspeção e ensaios',
      'Plano',
      1,
      ['9001-8.5', '19443-8.5', '1090-01', '1090-16']
    ],
    [
      'SGI-OPE-04',
      'Identificação e rastreabilidade de materiais (certificados)',
      'Procedimento',
      1,
      ['9001-8.5.2', '19443-8.5.2', '1090-06']
    ],
    ['SGI-OPE-05', 'Soldadura: WPS, WPQR e coordenação', 'Procedimento', 1, ['1090-03', '1090-04']],
    ['SGI-OPE-06', 'Qualificação de soldadores e operadores', 'Registo', 1, ['1090-05']],
    [
      'SGI-OPE-07',
      'Inspeção, ensaios e END (registos)',
      'Procedimento',
      1,
      ['1090-07', '9001-8.6', '19443-8.6', '19443-8.5.1.2']
    ],
    ['SGI-OPE-08', 'Proteção anticorrosão e tratamentos de superfície', 'Procedimento', 1, ['1090-11']],
    ['SGI-OPE-09', 'Montagem, parafusagem e tolerâncias', 'Procedimento', 1, ['1090-14', '1090-15']],
    [
      'SGI-OPE-10',
      'Libertação do produto, DoP e marcação CE',
      'Procedimento',
      1,
      ['1090-12', '9001-8.6', '19443-8.6']
    ],
    ['SGI-OPE-11', 'Classe de execução e dossiê ITT/ITC', 'Dossiê', 1, ['1090-02', '1090-13']],
    [
      'SGI-MET-01',
      'Plano de calibração e manutenção de equipamentos',
      'Plano',
      1,
      ['7.1', '9001-7.1.5', '19443-7.1.5.2', '19443-8.5.1.1', '1090-08']
    ],
    [
      'SGI-MET-02',
      'Infraestruturas e ambiente de trabalho',
      'Procedimento',
      0,
      ['7.1', '9001-7.1.4', '19443-7.1.4']
    ],
    [
      'SGI-CON-01',
      'Conhecimento organizacional e lições aprendidas',
      'Registo',
      0,
      ['9001-7.1.6', '19443-7.1.6']
    ],
    ['SGI-AMB-01', 'Aspetos ambientais e avaliação de impactes', 'Registo', 1, ['14001-6.1.2']],
    [
      'SGI-AMB-02',
      'Requisitos legais e outros (ambiente e SST)',
      'Registo',
      1,
      ['14001-6.1.3', '45001-6.1.3']
    ],
    [
      'SGI-AMB-03',
      'Controlo operacional ambiental (resíduos, químicos, ruído)',
      'Procedimento',
      1,
      ['14001-8.1']
    ],
    ['SGI-EME-01', 'Plano de emergência (ambiente e SST)', 'Plano', 1, ['14001-8.2', '45001-8.2']],
    ['SGI-AMB-04', 'Avaliação periódica do cumprimento legal', 'Registo', 1, ['14001-9.1', '45001-9.1']],
    ['SGI-SST-01', 'Identificação de perigos e avaliação de riscos SST', 'Registo', 1, ['45001-6.1.2']],
    ['SGI-SST-02', 'Consulta e participação dos trabalhadores', 'Procedimento', 1, ['45001-5.4']],
    ['SGI-SST-03', 'Investigação de incidentes e acidentes', 'Procedimento', 1, ['45001-10.2']],
    [
      'SGI-SST-04',
      'Plano de SST (EPI, máquinas, trabalho em altura, soldadura, empreiteiros)',
      'Plano',
      1,
      ['45001-8.1']
    ],
    ['SGI-NUC-01', 'Programa de cultura de segurança nuclear', 'Plano', 1, ['19443-5.1.3']],
    ['SGI-NUC-02', 'Itens contrafeitos, fraudulentos ou suspeitos (CFS)', 'Procedimento', 1, ['19443-8.1.1']],
    [
      'SGI-NUC-03',
      'Abordagem graduada e itens importantes para a segurança nuclear (ITNS)',
      'Procedimento',
      1,
      ['19443-ITNS']
    ],
    [
      'SGI-OPE-12',
      'Conceção e desenvolvimento (só se aplicável à vossa atividade)',
      'Procedimento',
      0,
      ['9001-8.3', '19443-8.3', '19443-8.3.4.1']
    ]
  ];
  const T = (tit, tipo, p) => ({
    id: 'T' + p,
    tit,
    tipo,
    doc: '',
    resp: '',
    prazo: add(p),
    est: 'Por iniciar'
  });
  return {
    v: 2,
    docs: L.map(([cod, tit, tipo, ob, ks]) => ({
      id: cod,
      cod,
      tit,
      tipo,
      resp: '',
      ver: '',
      apr: '',
      rev: '',
      est: 'A criar',
      loc: '',
      ob: ob ? 'Obrigatório' : 'Recomendado',
      reqs: Q(...ks),
      files: []
    })),
    tasks: [
      T('Carregar os documentos que já existem e passá-los a Em vigor', 'Outra', 14),
      T('Confirmar com o organismo certificador as datas de transição (9001, 14001, 19443)', 'Outra', 21),
      T('Análise de lacunas à ISO 9001:2026', 'Outra', 60),
      T('Análise de lacunas à ISO 14001:2026', 'Outra', 75),
      T('Auditoria interna anual', 'Auditoria interna', 120),
      T('Revisão pela gestão', 'Revisão pela gestão', 150),
      T(
        'Acompanhar a revisão da ISO 45001, da ISO 19443 e a migração da EN 1090 para o novo CPR',
        'Outra',
        180
      )
    ]
  };
}
