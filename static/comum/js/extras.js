/* build:27 */
/* =====================================================================
   EXTRAS — cor dos setores, tema e tamanho da letra, listas editáveis,
   lixeira, e-mail e auditoria com filtros e páginas.
   ===================================================================== */

// ------------------------------------------------------------------ COR DAS ÁREAS
/** Cor própria do setor (vazio = usa a cor do sistema). */
const corArea = nome => ((AREAS.find(a => a.nome === nome) || {}).cor || '');
/** Etiqueta colorida do setor; sem cor própria, usa a cor do sistema. */
const tagArea = nome =>
  nome ? `<span class="tag nt" style="--nc:${corArea(nome) || APAR.cor}" title="Setor: ${e(nome)}">${e(nome)}</span>` : '';

// ------------------------------------------------------------------ TEMA (por utilizador)
const TEMAS = [['claro', 'claro'], ['escuro', 'escuro']];
/** Tema em uso: o escolhido; sem escolha, o do computador (só há claro ou escuro). */
const tema = () =>
  U && U.pref && ['claro', 'escuro'].includes(U.pref.tema) ? U.pref.tema : window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches ? 'escuro' : 'claro';
function aplicarTema() {
  const r = document.documentElement,
    t = tema();
  r.setAttribute('data-theme', t === 'escuro' ? 'dark' : 'light');
  if (typeof aplicarAparencia === 'function') aplicarAparencia();
}
const proximo = (lista, atual) => lista[(lista.findIndex(x => x[0] === atual) + 1) % lista.length][0];

// ------------------------------------------------------------------ LISTAS EDITÁVEIS
const LISTAS_ROT = { tiposDoc: 'Tipos de documento', estadosDoc: 'Estados de documento', tiposTarefa: 'Tipos de tarefa', estadosTarefa: 'Estados de tarefa' };
const LISTAS_DEST = { tiposDoc: TIPOS_DOC, estadosDoc: ESTADOS_DOC, tiposTarefa: TIPOS_TAREFA, estadosTarefa: ESTADOS_TAREFA };
const LISTAS_ATUAIS = () => Object.fromEntries(Object.keys(LISTAS_DEST).map(k => [k, LISTAS_DEST[k].slice()]));
/** Copia as listas vindas do servidor para as listas que o resto do programa usa. */
function aplicarListas(l) {
  if (!l) return;
  Object.keys(LISTAS_DEST).forEach(k => {
    if (Array.isArray(l[k]) && l[k].length) LISTAS_DEST[k].splice(0, LISTAS_DEST[k].length, ...l[k]);
  });
}

let LIS = null;
function vLis() {
  if (LIS === null) {
    api('/api/listas')
      .then(r => r.json())
      .then(x => {
        LIS = x;
        if (emCfg('lis')) render();
      })
      .catch(x => {
        LIS = { listas: {}, usos: {}, fixas: {}, erro: x.message };
        if (emCfg('lis')) render();
      });
    return '<p class="note">A carregar…</p>';
  }
  const bloco = k => {
    const fx = (LIS.fixas || {})[k] || [],
      us = (LIS.usos || {})[k] || {};
    return modelo('comum/v-lis-2', { chave: k, LISTAS_ROT: LISTAS_ROT[k], linhas: ((LIS.listas || {})[k] || []).map(v => linhaLista(v, fx.includes(v), us[v] || 0)).join('') });
  };
  return modelo('comum/v-lis', { keys: Object.keys(LISTAS_ROT).map(bloco).join('') });
}
const linhaLista = (v, fixo, n) =>
  modelo('comum/linha-lista', { texto: e(v), fixo: fixo ? ' readonly' : '', usos: n, cadeadoOuApagar: fixo ? '<span title="Usado pelo programa">🔒</span>' : '<button type="button" class="s ico-x" data-lx title="Tirar">✕</button>' });

function ligarListas() {
  if (!$('#lis')) return;
  const ligar = () => {
    document.querySelectorAll('#lis .lrow').forEach(r => {
      const x = r.querySelector('[data-lx]'),
        up = r.querySelector('[data-lup]'),
        dn = r.querySelector('[data-ldn]');
      if (x)
        x.onclick = async () => {
          const n = +r.querySelector('.lrn').textContent;
          if (n && !(await confirmar(`«${r.dataset.orig}» está em uso em ${n} registo(s). Se o tirar da lista, esses registos mantêm o valor mas deixa de poder escolhê-lo. Tirar mesmo?`, { ok: 'Tirar' }))) return;
          r.remove();
        };
      up.onclick = () => r.previousElementSibling && r.parentNode.insertBefore(r, r.previousElementSibling);
      dn.onclick = () => r.nextElementSibling && r.parentNode.insertBefore(r.nextElementSibling, r);
    });
  };
  ligar();
  document.querySelectorAll('[data-ladd]').forEach(b => {
    b.onclick = () => {
      const box = b.closest('.lcard').querySelector('.lrows');
      box.insertAdjacentHTML('beforeend', linhaLista('', false, 0).replace('data-orig=""', 'data-orig="" data-novo="1"'));
      ligar();
      box.lastElementChild.querySelector('input').focus();
    };
  });
  const ler = () => {
    const listas = {},
      renomear = {};
    document.querySelectorAll('#lis .lcard').forEach(c => {
      const k = c.dataset.lk;
      listas[k] = [];
      renomear[k] = {};
      c.querySelectorAll('.lrow').forEach(r => {
        const v = r.querySelector('input').value.trim();
        if (!v) return;
        listas[k].push(v);
        if (r.dataset.orig && r.dataset.orig !== v) renomear[k][r.dataset.orig] = v;
      });
    });
    return { listas, renomear };
  };
  $('#lis-sv').onclick = async () => {
    try {
      const r = await jpost('/api/listas', 'PUT', ler());
      LIS = r;
      aplicarListas(r.listas);
      await load();
      toast('Listas guardadas ✓', 'ok');
    } catch (x) {
      $('#lis-m').className = 'bad';
      $('#lis-m').textContent = x.message;
    }
  };
  $('#lis-rs').onclick = async () => {
    if (!(await confirmar('Repor os valores de origem das quatro listas? Os registos que usam valores novos mantêm o que têm.', { ok: 'Repor' }))) return;
    try {
      const r = await jpost('/api/listas', 'PUT', { listas: {} });
      LIS = r;
      aplicarListas(r.listas);
      await load();
    } catch (x) {
      $('#lis-m').className = 'bad';
      $('#lis-m').textContent = x.message;
    }
  };
}

// ------------------------------------------------------------------ LIXEIRA
let LIX = null,
  LX_TAM = 300; // quantos itens da Reciclagem se pedem ao servidor (sobe de 300 em 300 com «Carregar mais»)
/** Secção escolhida no filtro da Reciclagem: '' (todas), 'doc', 'maq' ou 'rmm'. Abre com a secção em que se está. */
let LX_SEC = '';
let lixRestaurarLote = null; // definida por ligarReciclagem() a cada desenho
document.addEventListener('click', ev => {
  if (ev.target.closest('#lx-rl') && lixRestaurarLote) lixRestaurarLote();
});
const LX_ENT = {
  nc_registo: 'Registo de Não Conformidades',
  documento: 'Documento', tarefa: 'Tarefa', equipamento: 'Equipamento', eq_tipo: 'Intervenção preventiva', eq_intervencao: 'Intervenção',
  eq_ficheiro: 'Anexo de equipamento', eq_mov_ficheiro: 'Anexo de movimento de stock', eq_mov: 'Movimento de stock', eq_foto: 'Foto de equipamento', eq_interv_foto: 'Foto de intervenção',
  tarefa_ficheiro: 'Anexo de tarefa', tarefa_comentario: 'Comentário de tarefa', norma_ficheiro: 'Anexo de norma',
  doc_ficheiro: 'Anexo de documento', doc_versao: 'Versão anterior de documento', material: 'Material', eq_grupo: 'Família de materiais',
  eq_familia: 'Grupo de materiais', eq_unidade: 'Unidade', eq_fornecedor: 'Fornecedor', relatorio: 'Relatório', norma: 'Norma', requisito: 'Requisito',
  pessoa: 'Pessoa', setor: 'Setor', area: 'Setor (antiga área)', perfil: 'Perfil',
  rmm_equipamento: 'RMM', rmm_calibracao: 'Verificação (rascunho)', rmm_ficheiro: 'Anexo de RMM', rmm_foto: 'Foto de RMM', rmm_tipo: 'Tipo de RMM', rmm_grupo: 'Família de RMM', rmm_familia: 'Grupo de RMM', rmm_criterio: 'Critério de aceitação',
  sol_certificado: 'Certificado de soldador', sol_ficheiro: 'PDF de certificado de soldador', sol_eps: 'EPS (soldadura)', sol_imagem: 'Imagem do cadastro (soldadura)',
  ge_item: 'Risco ou oportunidade (Gestão Estratégica)', ge_objetivo: 'Objetivo da qualidade (Gestão Estratégica)',
  ge_resultado: 'Resultado de indicador', ge_dado: 'Dado de base', ge_dado_def: 'Cadastro de dado de base', ge_indicador: 'Indicador', ge_processo: 'Processo (Gestão Estratégica)', ge_revisao: 'Revisão pela gestão', ge_config: 'Configuração da Gestão Estratégica', ge_ligacoes: 'Ligação de responsáveis às Pessoas',
  orc_orcamento: 'Orçamento (Orçamentação)', orc_parametros: 'Parâmetros da Orçamentação', orc_config: 'Configuração da Orçamentação',
  aut_programa: 'Auditoria do programa', aut_constatacao: 'Constatação (Auditorias)', aut_eficacia: 'Verificação de eficácia (Auditorias)', aut_documento: 'Documento do dossiê de auditorias', aut_lacuna: 'Lacuna (Auditorias)', aut_roteiro: 'Tarefa do roteiro (Auditorias)', aut_requisito: 'Requisito (Auditorias)', aut_fonte: 'Fonte de aspetos e perigos (Auditorias)',
  ge_anexo: 'Anexo de indicador (Gestão Estratégica)', ge_fecho: 'Fecho do ano (Gestão Estratégica)', dos_dossier: 'Dossier de qualidade', dos_ficheiro: 'Documento de dossier de qualidade', dos_modelo: 'Modelo de índice dos dossiers'
};
let LX_MSG = ''; // mensagem a mostrar depois de redesenhar a Reciclagem (ex.: itens que não foi possível restaurar)
/** Texto do que está guardado num item da Reciclagem (anexos, comentários, prazo…). */
const lixDet = i => {
const n = i.info || {},
  p = [];
if (n.ficheiros) p.push(`${n.ficheiros} anexo(s)${n.bytes ? ' · ' + tamanho(n.bytes) : ''}`);
if (n.comentarios) p.push(`${n.comentarios} comentário(s)`);
if (n.prazo) p.push('prazo ' + fmt(n.prazo));
if (n.plano) p.push(`${n.plano} intervenção(ões) preventiva(s) no plano`);
if (n.foto) p.push('com foto');
if (n.min) p.push(n.min);
return p.join(' · ') || '—';
};
/* A Reciclagem usa a lista padrão (LP): as caixas de seleção servem para «Restaurar selecionados»; Ver, Restaurar e Apagar ficam em cada linha. */
LP.criar({
  id: 'lix',
  ensina: { titulo: 'A Reciclagem está vazia', texto: 'Tudo o que se apaga fica aqui durante um tempo e pode ser restaurado. Por agora ninguém apagou nada.' },
  pg: 'lix',
  nome: 'Reciclagem',
  un: 'itens',
  un1: 'item',
  busca: 'Pesquisar (título, tipo, quem apagou…)',
  base: () => (LIX && LIX.itens) || [],
  chave: i => i.id,
  pesq: i => [LX_ENT[i.entidade] || i.entidade, i.titulo, lixDet(i), i.por].join(' '),
  abrir: i => lixeiraVer(i.id),
  aoPintar: () => ligarReciclagem(), // as linhas foram redesenhadas (pesquisa): volta a ligar Ver, Restaurar e Apagar
  selExtra: () => '<button class="p" id="lx-rl">Restaurar selecionados</button>',
  vazio: () => 'A Reciclagem está vazia.',
  pilulas: [['', 'Todos', () => true]],
  filtros: [{ k: 'tipo', todos: 'Todos os tipos', opcoes: b => [...new Set(b.map(i => i.entidade))].map(k => [k, LX_ENT[k] || k]).sort((a, z) => a[1].localeCompare(z[1], 'pt')), teste: (i, v) => i.entidade === v }],
  ordem: L => L.sort((a, b) => String(b.em).localeCompare(String(a.em))),
  semExp: ['acoes'],
  colunas: {
    tipo: { rot: 'Tipo', v: i => LX_ENT[i.entidade] || i.entidade, cel: i => e(LX_ENT[i.entidade] || i.entidade) },
    titulo: { rot: 'Título', v: i => i.titulo, cel: i => e(i.titulo) },
    conteudo: { rot: 'Conteúdo', cel: i => `<span class="note">${e(lixDet(i))}</span>` },
    por: { rot: 'Apagado por', v: i => i.por, cel: i => e(i.por) },
    em: { rot: 'Quando', v: i => i.em, cel: i => dt(i.em) },
    acoes: { rot: '', acao: true, cel: i => `<span style="white-space:nowrap"><button class="s" data-lv="${i.id}">Ver</button> <button class="s" data-lr="${i.id}">Restaurar</button> <button class="s" data-ld="${i.id}">Apagar</button></span>` }
  },
  defeito: ['tipo', 'titulo', 'conteudo', 'por', 'em', 'acoes'],
  fixa: 'titulo'
});
function vLix() {
  if (ehAdm()) LX_SEC = ADM_ABAS[tab]; // na Administração de um módulo a Reciclagem é só desse módulo
  else if (lixDoRmm()) LX_SEC = 'rmm';
  else if (lixDoNc()) LX_SEC = 'nc';
  else if (lixDoSol()) LX_SEC = 'sol';
  else if (lixDoGe()) LX_SEC = 'ge';
  else if (lixDoOrc()) LX_SEC = 'orc';
  else if (lixDoAut()) LX_SEC = 'aut';
  else if (lixDoDosX()) LX_SEC = 'dos';
  if (LIX === null) {
    api('/api/lixeira?tam=' + (LX_TAM || 300) + (LX_SEC ? '&secao=' + LX_SEC : ''))
      .then(r => r.json())
      .then(x => {
        LIX = x;
        if (emCfg('lix')) render();
      })
      .catch(x => {
        LIX = { dias: 30, itens: [], erro: x.message };
        if (emCfg('lix')) render();
      });
    return '<p class="note">A carregar…</p>';
  }
  const L = LIX.itens || [];
  const msgGuardada = LX_MSG;
  LX_MSG = '';
  const nomeSec = LX_SEC ? nomeSecao(LX_SEC) : '';
  return modelo('comum/v-lix', { seletorSeccao: ehAdm() || lixDoRmm() || lixDoNc() || lixDoSol() || lixDoGe() || lixDoOrc() || lixDoAut() || lixDoDosX() ? '' : `<select id="lx-sec" aria-label="Secção">${[['', 'Todas as secções'], ['doc', 'Gestão documental'], ['maq', 'Máquinas'], ['rmm', 'RMM'], ['nc', 'Não Conformidades'], ['sol', 'Soldadura'], ['ge', 'Gestão Estratégica'], ['orc', 'Orçamentação'], ['aut', 'Auditorias'], ['dos', 'Dossiers']].map(([v, l]) => `<option value="${v}"${LX_SEC === v ? ' selected' : ''}>${l}</option>`).join('')}</select>`, nItens: L.length, dias: LIX.dias, botoesRestaurar: `<button class="s" id="lx-vz"${L.length ? '' : ' disabled title="Não há nada para esvaziar neste filtro"'}>Esvaziar${nomeSec ? ' · ' + e(nomeSec) : ' lixeira'}</button>`, lista: LP.corpo('lix') + LP.mais('lix', LIX.temMais, L.length, LIX.total), msgGuardada });
}
function ligarReciclagem() {
  const rec = () => {
    LIX = null;
    render();
  };
  if ($('#lx-sec'))
    $('#lx-sec').onchange = () => {
      LX_SEC = $('#lx-sec').value;
      rec();
    };
  document.querySelectorAll('[data-lr]').forEach(
    b =>
      (b.onclick = async () => {
        try {
          await jpost('/api/lixeira/' + b.dataset.lr + '/restaurar', 'POST');
          toast('Restaurado ✓', 'ok');
          LIX = null;
          EQ = null;
          if (typeof rmS !== 'undefined') (rmS.d = null), (rmS.cal = null); // o RMM volta a pedir os dados
        if (typeof solS !== 'undefined') solS.d = null; // a Soldadura também
        if (typeof geS !== 'undefined') geS.d = null; // a Gestão Estratégica também
        if (typeof orcS !== 'undefined') orcS.d = null; // a Orçamentação também
        if (typeof autS !== 'undefined') autS.d = null; // as Auditorias também
        if (typeof dosS !== 'undefined') dosS.d = null; // os Dossiers também
        if (typeof ncS !== 'undefined') ncS.d = null; // as Não Conformidades também
          await load();
        } catch (x) {
          $('#lx-m').textContent = x.message;
        }
      })
  );
  document.querySelectorAll('[data-ld]').forEach(
    b =>
      (b.onclick = async () => {
        if (!(await confirmar('Apagar definitivamente? Não será possível recuperar.', { ok: 'Apagar' }))) return;
        try {
          await api('/api/lixeira/' + b.dataset.ld, { method: 'DELETE' });
          rec();
        } catch (x) {
          $('#lx-m').textContent = x.message;
        }
      })
  );
  // restauro em lote: a seleção é a da lista padrão
  const marcados = () => [...LP.est.lix.sel].map(Number);
  // o botão «Restaurar selecionados» só aparece com linhas selecionadas (por isso o clique é tratado no documento, em baixo)
  lixRestaurarLote = async () => {
      const ids = marcados();
      if (!ids.length) return;
      if (!(await confirmar(`Restaurar ${ids.length} item(ns) da Reciclagem, com os anexos e comentários?`, { ok: 'Restaurar', perigo: false }))) return;
      try {
        const r = await jpost('/api/lixeira/restaurar', 'POST', { ids });
        LIX = null;
        EQ = null;
        if (typeof rmS !== 'undefined') (rmS.d = null), (rmS.cal = null); // o RMM volta a pedir os dados
        if (typeof solS !== 'undefined') solS.d = null; // a Soldadura também
        if (typeof geS !== 'undefined') geS.d = null; // a Gestão Estratégica também
        if (typeof orcS !== 'undefined') orcS.d = null; // a Orçamentação também
        if (typeof autS !== 'undefined') autS.d = null; // as Auditorias também
        if (typeof dosS !== 'undefined') dosS.d = null; // os Dossiers também
        if (typeof ncS !== 'undefined') ncS.d = null; // as Não Conformidades também
        if (r.erros.length) LX_MSG = `${r.restaurados} restaurado(s). Não foi possível restaurar ${r.erros.length}:<br>${r.erros.map(x => `• ${e(x.titulo)} — ${e(x.msg)}`).join('<br>')}`;
        await load();
        if (r.erros.length) toast(`${r.restaurados} restaurado(s), ${r.erros.length} com problema.`);
        else toast(`${r.restaurados} restaurado(s) ✓`, 'ok');
      } catch (x) {
        $('#lx-m').textContent = x.message;
      }
    };
  // pré-visualização do que está guardado antes de restaurar
  document.querySelectorAll('[data-lv]').forEach(b => (b.onclick = () => lixeiraVer(+b.dataset.lv)));
  if ($('#lx-vz'))
    $('#lx-vz').onclick = async () => {
      if (!(await confirmar('Esvaziar a Reciclagem' + (LX_SEC ? ' (' + nomeSecao(LX_SEC) + ')' : '') + '? Todos os itens listados serão apagados definitivamente.', { ok: 'Esvaziar' }))) return;
      try {
        await api('/api/lixeira' + (LX_SEC ? '?secao=' + LX_SEC : ''), { method: 'DELETE' });
        rec();
      } catch (x) {
        $('#lx-m').textContent = x.message;
      }
    };
  if ($('#lx-sv'))
    $('#lx-sv').onclick = async () => {
      try {
        LIX = await jpost('/api/lixeira', 'PUT', { dias: +$('#lx-dias').value });
        toast('Guardado ✓', 'ok');
        render();
      } catch (x) {
        $('#lx-m').textContent = x.message;
      }
    };
}

// ------------------------------------------------------------------ AUDITORIA (filtros, datas e páginas)
/** Segunda e domingo da semana atual (AAAA-MM-DD): a Auditoria mostra por defeito só esta semana. */
function semanaAtual() {
  const h = new Date(),
    seg = new Date(h.getFullYear(), h.getMonth(), h.getDate() - ((h.getDay() + 6) % 7)),
    dom = new Date(seg.getFullYear(), seg.getMonth(), seg.getDate() + 6),
    f = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  return [f(seg), f(dom)];
}
const AUD_SECOES = [['', 'Todas as secções'], ['doc', t('doc.nome')], ['nc', t('nc.nome')], ['maq', t('maq.nome')], ['rmm', t('rmm.auditoria')], ['sol', 'Soldadura'], ['ge', 'Gestão Estratégica'], ['orc', 'Orçamentação'], ['aut', 'Auditorias'], ['dos', 'Dossiers'], ['geral', 'Geral (contas, pessoas, sistema)']];
const AU = { q: '', secao: '', utilizador: '', entidade: '', acao: '', de: semanaAtual()[0], ate: semanaAtual()[1], pagina: 0 };
let audSec = 'reg', // «Registo» ou «Sessões ativas» (só administradores)
  SES = null;

/** Descrição curta do navegador/sistema a partir do «User-Agent». */
function dispositivo(ua) {
  ua = ua || '';
  const nav = /Edg\//.test(ua) ? 'Edge' : /OPR\/|Opera/.test(ua) ? 'Opera' : /Firefox\//.test(ua) ? 'Firefox' : /Chrome\//.test(ua) ? 'Chrome' : /Safari\//.test(ua) ? 'Safari' : '';
  const so = /Windows/.test(ua) ? 'Windows' : /Android/.test(ua) ? 'Android' : /iPhone|iPad/.test(ua) ? 'iOS' : /Mac OS X/.test(ua) ? 'macOS' : /Linux/.test(ua) ? 'Linux' : '';
  return [nav, so].filter(Boolean).join(' · ') || '—';
}

const sesOnline = s => Date.now() - new Date(String(s.ultimoUso).replace(' ', 'T')).getTime() < 5 * 60000; // atividade nos últimos 5 minutos
LP.criar({
  id: 'ses',
  pg: 'ses',
  nome: 'Sessoes',
  un: 'sessões',
  un1: 'sessão',
  busca: 'Pesquisar (utilizador, pessoa, endereço, dispositivo)…',
  base: () => SES || [],
  chave: s => s.id,
  pesq: s => [s.utilizador, s.pessoa, s.ip, dispositivo(s.agente)].join(' '),
  vazio: () => 'Nenhuma sessão ativa.',
  aoPintar: () => ligarSessoes(),
  pilulas: [['', 'Todas', () => true], ['on', 'Online agora', sesOnline], ['off', 'Inativas', s => !sesOnline(s)]],
  semExp: ['acao'],
  ordem: L => L.sort((a, b) => String(b.ultimoUso).localeCompare(String(a.ultimoUso))),
  colunas: {
    estado: { rot: 'Estado', v: s => (sesOnline(s) ? 0 : 1), cel: s => (sesOnline(s) ? '<span class="ok">● online</span>' : '<span class="note">○ inativa</span>') },
    utilizador: { rot: 'Utilizador', v: s => s.utilizador, cel: s => e(s.utilizador) },
    pessoa: { rot: 'Pessoa', v: s => s.pessoa || '', cel: s => e(s.pessoa) || '—' },
    ip: { rot: 'Endereço IP', v: s => s.ip || '', cel: s => e(s.ip) || '—' },
    disp: { rot: 'Dispositivo', v: s => dispositivo(s.agente), cel: s => `<span title="${e(s.agente)}">${e(dispositivo(s.agente))}</span>` },
    inicio: { rot: 'Início', v: s => s.inicio, cel: s => dt(s.inicio) },
    uso: { rot: 'Última atividade', v: s => s.ultimoUso, cel: s => dt(s.ultimoUso) },
    acao: { rot: '', acao: true, cel: s => (s.atual ? '<span class="tag">esta sessão</span>' : `<button class="s" data-se="${e(s.id)}">Encerrar</button>`) }
  },
  defeito: ['estado', 'utilizador', 'pessoa', 'ip', 'disp', 'inicio', 'uso', 'acao'],
  fixa: 'utilizador'
});
function vSes() {
  if (SES === null) {
    api('/api/sessoes')
      .then(r => r.json())
      .then(x => {
        SES = x;
        if (emCfg('ses')) render();
      })
      .catch(x => {
        SES = [];
        setSt(x.message);
        if (emCfg('ses')) render();
      });
    return '<p class="note">A carregar…</p>';
  }
  const us = [...new Map(SES.map(s => [s.utilizadorId, s.utilizador])).entries()];
  return modelo('comum/v-ses', { nSessoes: SES.length, nOnline: SES.filter(sesOnline).length, opcoesUtilizador: us.map(([id, n]) => `<option value="${id}">${e(n)}</option>`).join(''), lista: LP.corpo('ses') });
}

function ligarSessoes() {
  document.querySelectorAll('[data-se]').forEach(
    b =>
      (b.onclick = async () => {
        try {
          await api('/api/sessoes/' + b.dataset.se, { method: 'DELETE' });
          SES = null;
          render();
        } catch (x) {
          $('#se-m').textContent = x.message;
        }
      })
  );
  if ($('#se-todas'))
    $('#se-todas').onclick = async () => {
      const nome = $('#se-u').selectedOptions[0].textContent;
      if (!(await confirmar(`Encerrar todas as sessões de «${nome}»? (A sua própria sessão não é encerrada.)`, { ok: 'Encerrar' }))) return;
      try {
        await api('/api/sessoes?utilizador=' + $('#se-u').value, { method: 'DELETE' });
        SES = null;
        render();
      } catch (x) {
        $('#se-m').textContent = x.message;
      }
    };
  if ($('#se-in'))
    $('#se-in').onclick = async () => {
      if (!(await confirmar('Encerrar as sessões sem atividade há mais de 1 hora? (A sua não é encerrada. Quem ainda estiver a usar o programa não é afetado.)', { ok: 'Limpar' }))) return;
      try {
        const r = await (await api('/api/sessoes?inativas=1', { method: 'DELETE' })).json();
        toast(r.encerradas ? r.encerradas + ' sessão(ões) encerrada(s).' : 'Não há sessões inativas há mais de 1 hora.', 'ok');
        SES = null;
        render();
      } catch (x) {
        $('#se-m').textContent = x.message;
      }
    };
  if ($('#se-ra'))
    $('#se-ra').onclick = () => {
      SES = null;
      render();
    };
}

const nomeSecaoAud = k => (AUD_SECOES.find(x => x[0] === k) || [k, k])[1].replace(/ \(.*\)/, '');

function vAud() {
  const adm = U.papel === 'admin';
  if (!adm) audSec = 'reg';
  const seg = ''; // as sessões ativas passaram para Configurações › Manutenção › Sessões
  if (audSec === 'ses') return seg + vSes();
  return seg + modelo('comum/v-aud', { pesquisa: e(AU.q), opcoesSeccao: AUD_SECOES.map(([v, l]) => `<option value="${v}"${AU.secao === v ? ' selected' : ''}>${l}</option>`).join(''), de: e(AU.de), ate: e(AU.ate) });
}
async function buscarAud() {
  const box = $('#aud-res');
  if (!box) return;
  const qs = new URLSearchParams(Object.assign({ tam: pgTam() }, AU));
  try {
    const r = await (await api('/api/auditoria?' + qs)).json();
    if (!$('#aud-res')) return;
    AU.pagina = r.pagina;
    PG.aud = { p: r.pagina, s: '' };
    const opt = (id, lista, atual, nome) => {
      $(id).innerHTML = $(id).options[0].outerHTML + lista.map(v => `<option value="${e(v)}"${v === atual ? ' selected' : ''}>${e(nome(v))}</option>`).join('');
    };
    opt('#au-u', r.utilizadores, AU.utilizador, v => v);
    opt('#au-e', r.entidades, AU.entidade, v => EN[v] || v);
    opt('#au-a', r.acoes, AU.acao, v => AC[v] || v);
    box.innerHTML = modelo('comum/buscar-aud', { total: r.total, paginaTexto: r.total ? ` · página ${r.pagina + 1} de ${r.paginas}` : '', linhas: r.itens.map((a, n) => `<tr class="c lp-lk" data-ad="${n}" title="Clique para ver todos os pormenores"><td>${dt(a.quando)}</td><td>${e(a.utilizador)}</td><td class="note">${e((AUD_SECOES.find(x => x[0] === a.secao) || [])[1] ? nomeSecaoAud(a.secao) : '—')}</td><td>${e(acaoAud(a))}</td><td>${e(EN[a.entidade] || a.entidade)}${a.ref ? ' · ' + e(a.ref) : ''}${a.eid ? ` <span class="note">(ID ${e(a.eid)})</span>` : ''}</td><td class="note">${tabelaAud(a) ? `<code>${e(tabelaAud(a))}</code>` : '—'}</td><td>${detAud(a)}</td></tr>`).join('') || '<tr><td colspan="7" class="note">Nenhum registo com estes filtros.</td></tr>', pgBarra: pgBarra('aud', r.total) });
    LP.ajustar();
    box.querySelectorAll('tr[data-ad]').forEach(
      tr => (tr.onclick = () => audDetalhe(r.itens[+tr.dataset.ad], q => ((AU.q = q), (AU.de = AU.ate = ''), (AU.pagina = 0), $('#au-q') && ($('#au-q').value = q), $('#au-de') && ($('#au-de').value = $('#au-ate').value = ''), buscarAud())))
    );
  } catch (x) {
    box.innerHTML = `<p class="bad">${e(x.message)}</p>`;
  }
}
function ligarAuditoria() {
  document.querySelectorAll('[data-aus]').forEach(
    b =>
      (b.onclick = () => {
        audSec = b.dataset.aus;
        SES = null;
        render();
      })
  );
  ligarSessoes();
  if (!$('#aud-f')) return;
  let t;
  const mudou = () => {
    AU.pagina = 0;
    buscarAud();
  };
  $('#au-q').oninput = () => {
    AU.q = $('#au-q').value;
    clearTimeout(t);
    t = setTimeout(mudou, 300);
  };
  [['#au-s', 'secao'], ['#au-u', 'utilizador'], ['#au-e', 'entidade'], ['#au-a', 'acao'], ['#au-de', 'de'], ['#au-ate', 'ate']].forEach(([id, k]) => {
    $(id).onchange = () => {
      AU[k] = $(id).value;
      if (k === 'secao') AU.entidade = ''; // os tipos de registo disponíveis dependem da secção
      mudou();
    };
  });
  $('#au-lm').onclick = () => {
    const [de, ate] = semanaAtual();
    Object.assign(AU, { q: '', utilizador: '', entidade: '', acao: '', de, ate, pagina: 0 }); // a secção escolhida mantém-se
    $('#au-q').value = '';
    $('#au-de').value = de;
    $('#au-ate').value = ate;
    mudou();
  };
  $('#aup').onclick = buscarAud;
  buscarAud();
}

/** Liga os ecrãs deste ficheiro. Chamada por bind() depois de cada render(). */
function ligarExtras() {
  ligarListas();
  ligarReciclagem();
  ligarAuditoria();
}

/** Janela com o conteúdo de um item da Reciclagem (campos, anexos que se podem abrir, comentários). */
async function lixeiraVer(id) {
  let d;
  try {
    d = await (await api('/api/lixeira/' + id)).json();
  } catch (x) {
    $('#lx-m').textContent = x.message;
    return;
  }
  const podeRest = podeEditarCfg('lixeira');
  $('#dlg').innerHTML = modelo('comum/lixeira-ver', { titulo: e(d.titulo), tipoRegisto: e(LX_ENT[d.entidade] || 'Registo'), por: e(d.por), data: dt(d.em), campos: d.campos.map(([k, v]) => `<tr><th style="width:170px;text-align:left">${e(k)}</th><td>${e(v)}</td></tr>`).join(''), nFicheiros: d.ficheiros.length, ficheiros: d.ficheiros
     .map(
       f =>
         `<div class="fv"><span class="fic">${icoFicheiro(f.nome)}</span> <a href="/api/lixeira/${d.id}/ficheiro/${f.n}" data-prev="1" data-nome="${e(f.nome)}" target="_blank" rel="noopener">${e(f.nome)}</a> <span class="note">${tamanho(f.tamanho)}${f.versoes ? ' · ' + f.versoes + ' versão(ões) antiga(s)' : ''}${previsivel(f.nome) ? '' : ' · este tipo só se descarrega depois de restaurar'}</span></div>`
     )
     .join('') || '<span class="note">Sem anexos.</span>', nComentarios: d.comentarios.length, comentarios: d.comentarios.map(c => `<div class="lx-com"><b>${e(c.nome)}</b> <span class="note">${dt(c.em)}</span><br>${e(c.texto)}</div>`).join('') || '<span class="note">Sem comentários.</span>', podeRest: podeRest ? '<button class="p" id="lv-rs">Restaurar</button>' : '' });
  abrirDialogo();
  $('#lv-cx').onclick = () => $('#dlg').close();
  if ($('#lv-rs'))
    $('#lv-rs').onclick = async () => {
      try {
        await jpost('/api/lixeira/' + id + '/restaurar', 'POST');
        $('#dlg').close();
        toast('Restaurado ✓', 'ok');
        LIX = null;
        EQ = null;
        if (typeof rmS !== 'undefined') (rmS.d = null), (rmS.cal = null); // o RMM volta a pedir os dados
        if (typeof solS !== 'undefined') solS.d = null; // a Soldadura também
        if (typeof geS !== 'undefined') geS.d = null; // a Gestão Estratégica também
        if (typeof orcS !== 'undefined') orcS.d = null; // a Orçamentação também
        if (typeof autS !== 'undefined') autS.d = null; // as Auditorias também
        if (typeof dosS !== 'undefined') dosS.d = null; // os Dossiers também
        if (typeof ncS !== 'undefined') ncS.d = null; // as Não Conformidades também
        await load();
      } catch (x) {
        $('#lv-m').textContent = x.message;
      }
    };
}

/* ---------- edição em lote: o valor de cada campo só fica ativo depois de marcar a caixa dessa linha ---------- */
function loteSync(it) {
  const on = !!(it.querySelector('.lote-on') || {}).checked;
  it.querySelectorAll('.lote-val input, .lote-val select, .lote-val textarea').forEach(x => (x.disabled = !on));
  it.classList.toggle('lote-off', !on);
}
document.addEventListener('change', ev => {
  if (ev.target.classList && ev.target.classList.contains('lote-on')) loteSync(ev.target.closest('.lote-it'));
});
new MutationObserver(() =>
  document.querySelectorAll('.lote-it:not([data-ls])').forEach(it => {
    it.dataset.ls = '1';
    loteSync(it);
  })
).observe(document.documentElement, { childList: true, subtree: true });

document.addEventListener('click', ev => {
  if (!ev.target.closest('[data-lpmais="lix"]')) return;
  LX_TAM += 300;
  LIX = null;
  render();
});
