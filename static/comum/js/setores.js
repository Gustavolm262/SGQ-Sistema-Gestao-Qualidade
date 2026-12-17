/* build:10 */
/* =====================================================================
   CONFIGURAÇÕES › SETORES — cadastro único dos setores (antes havia também «Áreas»). Cada setor tem nome, cor e estado, e diz em que secções aparece.
   Usa-se nas pessoas, nas tarefas do Planeamento, nos equipamentos e em «Quem executa» das intervenções.
   ===================================================================== */

/** Setores para escolher (na tarefa, no equipamento…): os ativos que aparecem nessa secção ('doc', 'maq' ou 'rmm') + o que o registo já tem, mesmo inativo. */
const areasParaEscolha = (atual, sec) => AREAS.filter(a => a.nome === atual || (a.ativo && (!sec || a['vis' + sec[0].toUpperCase() + sec.slice(1)] !== false))).map(a => a.nome);

LP.criar({
  id: 'setores',
  ensina: { titulo: 'Ainda não há setores', texto: 'Os setores organizam pessoas, equipamentos e documentos (ex.: Soldadura, Qualidade). Crie o primeiro para os poder escolher nos formulários.', novo: '#ns' },
  pg: 'setores',
  nome: 'Setores',
  un: 'setores',
  un1: 'setor',
  busca: 'Pesquisar setor…',
  base: () => SETORES,
  chave: s => s.id,
  pesq: s => s.nome,
  abrir: s => editSetor(SETORES.indexOf(s)),
  acoes: () => `${podeEditarCfg('pessoas') ? '<button class="p" id="ns">Novo setor</button>' : ''}${botaoImportar('areas')}`,
  pilulas: [['', 'Todos', () => true], ['a', 'Ativos', s => s.ativo], ['i', 'Inativos', s => !s.ativo]],
  ordem: L => L.sort((a, b) => a.nome.localeCompare(b.nome, 'pt')),
  colunas: {
    nome: { rot: 'Setor', v: s => s.nome, cel: s => e(s.nome) },
    cor: { rot: 'Cor', cel: s => tagArea(s.nome).replace(/>[^<]*<\/span>$/, '>' + (s.cor ? e(s.cor) : 'cor do sistema') + '</span>') },
    pessoas: { rot: 'Pessoas', v: s => s.pessoas || 0, cel: s => s.pessoas || 0 },
    tarefas: { rot: 'Tarefas', v: s => s.emUso || 0, cel: s => s.emUso || 0 },
    equip: { rot: 'Equipamentos', v: s => s.equip || 0, cel: s => s.equip || 0 },
    vis: { rot: 'Visível em', cel: s => `<span class="note">${[s.visDoc && 'Gestão documental', s.visMaq && 'Máquinas', s.visRmm && 'RMM', s.visEst && 'Gestão Estratégica', s.visOrc && 'Orçamentação', s.visAud && 'Auditorias', s.visSol && 'Soldadura'].filter(Boolean).join(', ') || '—'}</span>` },
    ativo: { rot: 'Estado', v: s => (s.ativo ? 'Ativo' : 'Inativo'), cel: s => `<span class="${s.ativo ? 'ok' : 'note'}">${s.ativo ? 'Ativo' : 'Inativo'}</span>` }
  },
  defeito: ['nome', 'cor', 'pessoas', 'tarefas', 'equip', 'vis', 'ativo'],
  fixa: 'nome'
});

/** Desenha a lista de Setores. */
function vSet() {
  return modelo('comum/v-set', { resumo: `${SETORES.length} setores, ${SETORES.filter(s => s.ativo).length} ativos. Escolha o setor de cada pessoa em Pessoas e acessos; os setores ativos aparecem nas tarefas e nos equipamentos.`, lista: LP.corpo('setores') });
}

/** Formulário de criar/editar um setor. */
function editSetor(i) {
  dlgMod = 'cfg:pessoas';
  const s = i < 0 ? { nome: '', ativo: true, pessoas: 0, cor: '', emUso: 0, equip: 0, visDoc: true, visMaq: true, visRmm: true, visEst: true, visOrc: true, visAud: true, visSol: false } : SETORES[i];
  $('#dlg').innerHTML = modelo('comum/edit-setor', { titulo: i < 0 ? 'Novo setor' : e(s.nome), campoNome: fld('Nome do setor *', 'st1', s.nome, 'text', 'w'), cor: e(s.cor || APAR.cor), corSistema: s.cor ? '' : 'checked', campoEstado: sel('Estado', 'st2', s.ativo ? '1' : '0', [['1', 'Ativo'], ['0', 'Inativo']]), visibilidades: [['st3', s.visDoc, 'Gestão documental', 'Responsáveis e pessoas dos documentos'], ['st4', s.visMaq, 'Máquinas', '«Quem executa» e responsável do equipamento'], ['st5', s.visRmm, 'RMM', 'Detentor, destino de movimentos e executante das verificações'], ['st9', s.visEst, 'Gestão Estratégica', 'Responsável de indicadores, dados de base e riscos'], ['st10', s.visOrc, 'Orçamentação', 'Orçamentista'], ['st11', s.visAud, 'Auditorias', 'Responsável do programa, constatações, eficácia e lacunas'], ['st8', s.visSol, 'Soldadura', 'Setor dos soldadores: as pessoas deste setor passam a ter «Nº de soldador» e podem ser ligadas aos certificados']].map(([id, on, t, d]) => `<label class="vis3-i"><input type="checkbox" id="${id}" ${on ? 'checked' : ''}><span><b>${t}</b><small>${d}</small></span></label>`).join(''), uso: i < 0 ? '' : `<p class="note">${s.pessoas || 0} pessoa(s), ${s.emUso || 0} tarefa(s) e ${s.equip || 0} equipamento(s) neste setor. Se mudar o nome, tudo acompanha.</p>`, botaoApagar: i >= 0 ? '<button class="s" id="dl">Apagar</button>' : '' });
  abrirDialogo();
  $('#cx').onclick = () => $('#dlg').close();
  $('#st6').oninput = () => ($('#st7').checked = false);
  $('#sv').onclick = async () => {
    const nome = $('#st1').value.trim();
    if (!nome) {
      $('#em').textContent = 'Indique o nome do setor.';
      return;
    }
    try {
      await jpost(i < 0 ? '/api/setores' : '/api/setores/' + s.id, i < 0 ? 'POST' : 'PUT', { nome, ativo: $('#st2').value === '1', cor: $('#st7').checked ? '' : $('#st6').value, visDoc: $('#st3').checked, visMaq: $('#st4').checked, visRmm: $('#st5').checked, visEst: $('#st9').checked, visOrc: $('#st10').checked, visAud: $('#st11').checked, visSol: $('#st8').checked });
      $('#dlg').close();
      await load();
    } catch (x) {
      $('#em').textContent = x.message;
    }
  };
  if ($('#dl'))
    $('#dl').onclick = async () => {
      if (!(await confirmar('Apagar o setor «' + s.nome + '»? As pessoas ficam sem setor (um setor em uso em tarefas ou equipamentos não se apaga). Se só quer deixar de o usar, ponha-o Inativo.', { ok: 'Apagar' }))) return;
      try {
        await api('/api/setores/' + s.id, { method: 'DELETE' });
        $('#dlg').close();
        await load();
      } catch (x) {
        $('#em').textContent = x.message;
      }
    };
}
