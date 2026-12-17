/* build:8 */
/* =====================================================================
   CONFIGURAÇÕES › AUDITORIA — registo de tudo o que foi criado, alterado ou apagado.
   ===================================================================== */

let AUD = null;

const AC = {
  criar: 'Criou',
  alterar: 'Alterou',
  eliminar: 'Apagou',
  apagar: 'Apagou',
  anexar: 'Anexou ficheiro',
  remover: 'Removeu ficheiro',
  comentar: 'Comentou',
  versao: 'Nova versão de ficheiro',
  restaurar: 'Restaurou versão de ficheiro',
  login: 'Iniciou sessão',
  logout: 'Terminou sessão',
  login_falhou: 'Login falhado',
  sessao_encerrada: 'Encerrou sessão de utilizador',
  login_desativado: 'Tentativa de login em conta desativada',
  senha: 'Alterou a palavra-passe',
  repor_senha: 'Repôs a palavra-passe',
  setup: 'Configuração inicial',
  alterar_massa: 'Alterou em massa',
  gerar: 'Gerou',
  executar: 'Executou',
  concluir: 'Concluiu',
  reiniciar: 'Reiniciou'
};

/** Texto da ação; «remover» depende do que foi removido (ficheiro ou comentário). Também corrige registos antigos. */
const acaoAud = a =>
  a.acao === 'restaurar' && (a.entidade === 'documento' || a.entidade === 'tarefa')
    ? 'Restaurou da Reciclagem'
    : a.acao === 'remover' && a.entidade === 'comentario'
    ? 'Apagou comentário'
    : a.entidade === 'backup'
      ? { criar: 'Criou cópia de segurança', eliminar: 'Apagou cópia de segurança', restaurar: 'Restaurou cópia de segurança', alterar: 'Alterou as cópias' }[a.acao] || a.acao
      : AC[a.acao] || a.acao;

const EN = {
  documento: 'Documento',
  tarefa: 'Tarefa',
  area: 'Área',
  pessoa: 'Pessoa',
  utilizador: 'Utilizador',
  ficheiro: 'Ficheiro',
  comentario: 'Comentário',
  aparencia: 'Aparência',
  sessao: 'Sessão',
  norma: 'Norma',
  requisito: 'Requisito',
  perfil: 'Perfil',
  alertas: 'Alertas',
  backup: 'Cópia de segurança',
  servidor: 'Servidor',
  listas: 'Listas',
  lixeira: 'Reciclagem',
  email: 'E-mail',
  equipamento: 'Equipamento',
  eq_tipo: 'Intervenção preventiva de equipamentos',
  eq_unidade: 'Unidade de medida',
  eq_fornecedor: 'Fornecedor',
  eq_material: 'Material',
  eq_intervencao: 'Intervenção em equipamento',
  importacao: 'Importação de Excel',
  relatorio: 'Relatório'
};

const LB = {
  cod: 'Código',
  titulo: 'Título',
  tipo: 'Tipo',
  responsavel: 'Responsável',
  versao: 'Versão',
  aprovacao: 'Aprovação',
  revisao: 'Revisão',
  estado: 'Estado',
  obrigacao: 'Obrigação',
  localizacao: 'Localização',
  requisitos: 'Requisitos',
  doc_cod: 'Documento',
  area: 'Setor',
  prazo: 'Prazo',
  nome: 'Nome',
  setor: 'Setor',
  ativo: 'Estado',
  extra: 'Campos adicionais',
  papel: 'Papel',
  pessoa: 'Pessoa',
  codigo: 'Ponto',
  edicao: 'Edição em vigor',
  prazos: 'Prazos',
  acao: 'O que fazer',
  nota: 'Nota',
  data_auto: 'Data da criação automática',
  notificar: 'Notificações',
  periodicidade: 'Periodicidade',
  dia_auto: 'Dia de criação automática',
  ausencia: 'Ausência',
  email: 'E-mail',
  cor: 'Cor'
};

/** Tabela da base de dados onde fica o registo (útil para encontrar a informação ou corrigir erros). */
function tabelaAud(a) {
  const t = {
    documento: 'documentos', tarefa: 'tarefas', area: 'areas', pessoa: 'pessoas', utilizador: 'utilizadores', comentario: 'tarefa_comentarios',
    sessao: 'sessoes', equipamento: 'equipamentos', eq_tipo: 'eq_tipos', eq_unidade: 'eq_unidades', eq_fornecedor: 'eq_fornecedores', eq_material: 'eq_materiais', eq_intervencao: 'eq_intervencoes', norma: 'normas', requisito: 'requisitos', perfil: 'perfis', lixeira: 'lixeira', alertas: 'meta', listas: 'meta', email: 'meta'
  }[a.entidade];
  if (a.entidade === 'ficheiro') return /^tarefa: /.test(a.ref || '') ? 'tarefa_ficheiros' : a.acao === 'versao' || a.acao === 'restaurar' ? 'ficheiro_versoes' : 'ficheiros';
  if (a.entidade === 'norma' && (a.acao === 'anexar' || a.acao === 'remover')) return 'normas_ficheiros';
  if (a.entidade === 'equipamento' && (a.acao === 'anexar' || a.acao === 'remover')) return 'eq_ficheiros';
  if (a.entidade === 'equipamento' && /Foto/.test(a.detalhe || '')) return 'eq_fotos';
  if (a.entidade === 'equipamento' && /Plano · /.test(a.detalhe || '')) return 'eq_plano';
  if (a.entidade === 'aparencia') return /logótipo/.test(a.detalhe || '') ? 'logotipo' : 'meta';
  if (a.acao === 'alterar_massa') return a.entidade === 'tarefa' ? 'tarefas' : 'documentos';
  return t || '';
}

/** Interpreta o detalhe de um registo: devolve {tipo:'difs'|'massa'|'campos'|'texto'|'vazio', ...}. */
function lerDetAud(a) {
  const d = a.detalhe || '';
  if (!d) return { tipo: 'vazio' };
  if (a.acao === 'alterar' || a.acao === 'alterar_massa') {
    try {
      const j = JSON.parse(d);
      if (a.acao === 'alterar_massa' && j && Array.isArray(j.itens)) return { tipo: 'massa', resumo: j.resumo || '', itens: j.itens };
      if (a.acao === 'alterar' && j && typeof j === 'object') return { tipo: 'difs', difs: Object.entries(j) };
    } catch (x) {
      /* texto simples */
    }
  }
  // «Campo: valor; Campo: valor» (criação e remoção)
  const partes = d.split('; ');
  if (partes.length && partes.every(t => /^[^:]{1,30}: .+/.test(t)) && partes.some(t => /^(Tipo|Área|Responsável|Prazo|Estado|Setor|E-mail|Versão|Revisão|Repete|Ausência|Perfil|Papel|Código|Equipamento|Quem|Verificações)/.test(t)))
    return { tipo: 'campos', campos: partes.map(t => [t.slice(0, t.indexOf(': ')), t.slice(t.indexOf(': ') + 2)]) };
  return { tipo: 'texto', texto: d };
}

const rotAud = k => LB[k] || k;

const valAud = (k, v) => (k === 'requisitos' ? `${v['+'].length ? '+ ' + e(v['+'].join(', ')) : ''} ${v['-'].length ? '− ' + e(v['-'].join(', ')) : ''}` : null);

/** Texto legível, em poucas linhas, do que mudou (para a lista). */
function detAud(a) {
  const r = lerDetAud(a);
  if (r.tipo === 'vazio') return '';
  if (r.tipo === 'massa') return `${e(r.resumo)} <span class="note">· ${r.itens.length} registo(s) — clique para ver quais</span>`;
  if (r.tipo === 'difs')
    return r.difs
      .map(([k, v]) => {
        const x = valAud(k, v);
        return x !== null ? `${rotAud(k)}: ${x}` : `${e(rotAud(k))}: <span class="note">${e(v[0]) || '∅'}</span> → ${e(v[1]) || '∅'}`;
      })
      .join('<br>');
  if (r.tipo === 'campos') return r.campos.map(([k, v]) => `${e(k)}: ${e(v)}`).join(' · ');
  return e(r.texto);
}

/** Janela com todos os pormenores de um registo de auditoria. */
function audDetalhe(a, aoFiltrar) {
  const r = lerDetAud(a);
  const linha = (k, v) => `<tr><th style="width:170px;text-align:left">${k}</th><td>${v}</td></tr>`;
  const d = r.tipo;
  let corpo = '';
  if (d === 'difs')
    corpo = `<h2>O que mudou</h2><div class="tw"><table><tr><th>Campo</th><th>Antes</th><th>Depois</th></tr>${r.difs
      .map(([k, v]) => {
        const x = valAud(k, v);
        return x !== null
          ? `<tr><td>${e(rotAud(k))}</td><td colspan="2">${x}</td></tr>`
          : `<tr><td>${e(rotAud(k))}</td><td>${e(v[0]) || '<span class="note">vazio</span>'}</td><td>${e(v[1]) || '<span class="note">vazio</span>'}</td></tr>`;
      })
      .join('')}</table></div>`;
  else if (d === 'massa')
    corpo = modelo('comum/aud-detalhe-2', { resumo: e(r.resumo) || '—', entidade: a.entidade === 'tarefa' ? 'Tarefas alteradas' : 'Documentos alterados', nItens: r.itens.length, itens: r.itens
      .map(([id, n]) => `<tr><td>${e(id)}</td><td>${e(n)}</td></tr>`)
      .join('') });
  else if (d === 'campos')
    corpo = `<h2>${a.acao === 'criar' ? 'Dados do registo criado' : a.acao === 'eliminar' ? 'Dados do registo apagado' : 'Dados'}</h2><div class="tw"><table>${r.campos.map(([k, v]) => linha(e(k), e(v))).join('')}</table></div>`;
  else if (d === 'texto') corpo = `<h2>Detalhe</h2><p style="margin-top:0;white-space:pre-wrap">${e(r.texto)}</p>`;
  $('#dlg').innerHTML = modelo('comum/aud-detalhe', { acao: e(acaoAud(a)), tipoRegisto: e(EN[a.entidade] || a.entidade), linha: linha('Data e hora', dt(a.quando)), linhaUtilizador: linha('Utilizador', e(a.utilizador)), linhaAcao: linha('Ação', e(acaoAud(a))), linhaTipo: linha('Tipo de registo', e(EN[a.entidade] || a.entidade)), tabelaAud: tabelaAud(a) ? linha('Tabela na base de dados', `<code>${e(tabelaAud(a))}</code>`) : '', ref: a.ref ? linha('Nome / referência', e(a.ref)) : '', eid: a.eid ? linha('Identificador (ID)', e(a.eid)) : '', linhaNumero: linha('N.º do registo de auditoria', a.id), corpo, botaoHistorico: a.eid ? '<button class="s" id="ad-hist" title="Mostra na lista todos os registos com este identificador">Ver histórico deste registo</button>' : '' });
  abrirDialogo();
  $('#ad-cx').onclick = () => $('#dlg').close();
  if ($('#ad-hist'))
    $('#ad-hist').onclick = () => {
      $('#dlg').close();
      aoFiltrar(a.eid);
    };
}
