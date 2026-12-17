/* build:53 */
/* =====================================================================
   CONFIGURAÇÕES › PERFIS, ALERTAS e CÓPIAS
   - Perfis: predefinições de permissões que se aplicam a um utilizador com um clique.
   - Alertas: quando e a quem o sistema avisa (lembretes de prazo, atrasos, limpeza).
   - Cópias: cópia de segurança agendada, cópia manual, descarregar, restaurar.
   ===================================================================== */

const NIVEL_TXT = { nada: 'Sem acesso', ver: 'Só consulta', editar: 'Pode editar' };
const MODS = [
  ['docs', 'Documentos'],
  ['req', 'Matriz de conformidade'],
  ['plan', 'Planeamento'],
  ['equ', 'Execuções, intervenções e matriz'],
  ['eqeq', 'Cadastro de equipamentos (planos, fotos e anexos)'],
  ['eqtp', 'Tipos de intervenção preventiva'],
  ['eqmt', 'Materiais'],
  ['equn', 'Unidades de medida'],
  ['eqrel', 'Relatórios (modelos de relatório e etiquetas de Máquinas)'],
  ['docrel', 'Relatórios da gestão documental'],
  ['nor', 'Normas e prazos'],
  ['nc', 'Não conformidades: registos, causas, ações e custos'],
  ['ncfec', 'Não conformidades: eficácia e fecho (fechar e arquivar registos)'],
  ['nccfg', 'Não conformidades: configuração (tipos, listas e campos)'],
  ['rmm', 'RMM: equipamentos, calibrações, plano e etiquetas'],
  ['rmmcr', 'RMM: critérios de aceitação'],
  ['rmmadm', 'RMM: administração (alertas, histórico, importação e acessos)'],
  ['sol', 'Soldadura: certificados, EPS, prazos e PDF'],
  ['solrel', 'Soldadura: relatórios'],
  ['soladm', 'Soldadura: administração (alertas e Reciclagem)'],
  ['ge', 'Gestão Estratégica: indicadores, dados de base e riscos'],
  ['gerev', 'Gestão Estratégica: revisão pela gestão'],
  ['gerel', 'Gestão Estratégica: relatórios'],
  ['geadm', 'Gestão Estratégica: administração (metas, cadastros, avisos e Reciclagem)'],
  ['orc', 'Orçamentação: orçamentos, linhas e documento do cliente'],
  ['orccus', 'Orçamentação: custos, margens e parâmetros de cálculo'],
  ['orcadm', 'Orçamentação: administração (avisos de validade e Reciclagem)'],
  ['aut', 'Auditorias: programa, constatações, eficácia, documentos, lacunas, roteiro e requisitos'],
  ['autrel', 'Auditorias: relatórios'],
  ['autadm', 'Auditorias: administração (avisos, textos e Reciclagem)'],
  ['dos', 'Dossiers: dossiers de qualidade por obra, índice e documentos'],
  ['dosadm', 'Dossiers: administração (modelo de índice e Reciclagem)']
];
const CFG_SEC = [
  ['pessoas', 'Pessoas'],
  ['utilizadores', 'Utilizadores (contas e palavras-passe)'],
  ['perfis', 'Perfis'],
  ['listas', 'Listas'],
  ['alertas', 'Alertas'],
  ['aparencia', 'Aparência'],
  ['auditoria', 'Auditoria'],
  ['lixeira', 'Reciclagem'],
  ['copias', 'Cópias de segurança'],
  ['email', 'E-mail (contas e envio)']
];
const CFG_SO_VER = ['auditoria']; // a Auditoria só se consulta
const EXTRAS_PERM = [
  ['excluirAnexos', 'Apagar anexos dos documentos'],
  ['docApagar', 'Documentos: apagar documentos (exige «Pode editar» nos Documentos)'],
  ['planApagar', 'Planeamento: apagar tarefas (exige «Pode editar» no Planeamento)'],
  ['ncApagar', 'Não conformidades: apagar registos (exige «Pode editar» nas não conformidades)'],
  ['docCriar', 'Documentos: criar documentos novos (exige «Pode editar» nos Documentos)'],
  ['planCriar', 'Planeamento: criar tarefas novas (exige «Pode editar» no Planeamento)'],
  ['ncCriar', 'Não conformidades: abrir registos novos (exige «Pode editar» nas não conformidades)'],
  ['rmmCriar', 'RMM: criar RMMs novos (exige «Pode editar» no RMM)'],
  ['solCriar', 'Soldadura: criar certificados novos (exige «Pode editar» na Soldadura)'],
  ['docExportar', 'Gestão documental: exportar para Excel e relatórios (basta «Só consulta»)'],
  ['eqExportar', 'Máquinas: exportar para Excel e relatórios (basta «Só consulta»)'],
  ['ncExportar', 'Não conformidades: exportar para Excel e relatórios (basta «Só consulta»)'],
  ['rmmExportar', 'RMM: exportar para Excel e PDF das fichas (basta «Só consulta»)'],
  ['solExportar', 'Soldadura: exportar para Excel, CSV e PDF das fichas (basta «Só consulta»)'],
  ['geCriar', 'Gestão Estratégica: criar riscos e oportunidades novos (exige «Pode editar» nos indicadores)'],
  ['geApagar', 'Gestão Estratégica: apagar riscos e oportunidades (exige «Pode editar» nos indicadores)'],
  ['geExportar', 'Gestão Estratégica: exportar para Excel e PDF da revisão pela gestão (basta «Só consulta»)'],
  ['geDadosTodos', 'Gestão Estratégica: preencher os dados de base de qualquer responsável (sem isto, só os seus; exige «Pode editar» nos indicadores)'],
  ['orcCriar', 'Orçamentação: criar orçamentos e revisões novos (exige «Pode editar» nos orçamentos)'],
  ['orcApagar', 'Orçamentação: apagar orçamentos (exige «Pode editar» nos orçamentos)'],
  ['orcExportar', 'Orçamentação: imprimir o documento do cliente e exportar (basta «Só consulta»)'],
  ['autCriar', 'Auditorias: criar registos novos (exige «Pode editar» nas Auditorias)'],
  ['autApagar', 'Auditorias: apagar registos (exige «Pode editar» nas Auditorias)'],
  ['autExportar', 'Auditorias: exportar as listas e o PDF do Painel (basta «Só consulta»)'],
  ['dosCriar', 'Dossiers: criar dossiers novos (exige «Pode editar» nos Dossiers)'],
  ['dosApagar', 'Dossiers: apagar dossiers e documentos (exige «Pode editar» nos Dossiers)'],
  ['dosExportar', 'Dossiers: gerar e descarregar o PDF do dossier (basta «Só consulta»)'],
  ['restaurarCopias', 'Restaurar cópias de segurança (substitui todos os dados)'],
  ['eqApagarInterv', 'Apagar intervenções já concluídas (exige «Pode editar» em Execuções)'],
  ['ncImportar', 'Não conformidades: importar registos de Excel ou do programa anterior (exige «Pode editar» nas não conformidades)'],
  ['rmmAnular', 'RMM: anular calibrações concluídas, forçar um padrão fora de validade, remover ficheiros e apagar equipamentos (exige «Pode editar» no RMM)'],
  ['solApagar', 'Soldadura: apagar certificados e remover PDF (exige «Pode editar» na Soldadura)'],
  ['solManterValido', 'Soldadura: marcar um certificado para continuar válido mesmo que outro, mais recente, cubra tudo o que ele qualifica (exige «Pode editar» na Soldadura)'],
  ['eqAjustarStock', 'Ajustar o stock dos materiais: contagem, inventário e correções (exige «Pode editar» em Execuções)'],
  ['eqEditarTempo', 'Máquinas: indicar ou corrigir o tempo das intervenções em horas e minutos (sem isto o tempo só conta sozinho; exige «Pode editar» em Execuções)'],
  ['gerirEquipamentos', 'Gestão completa de Máquinas (edita todos os cadastros e os avisos; exige «Pode editar» em Execuções)']
];
const RANK_N = { nada: 0, ver: 1, editar: 2 };
/** Cada «ação» extra pertence a um módulo e só aparece (e só vale) quando a pessoa pode EDITAR esse módulo. */
const EXTRA_MOD = { excluirAnexos: 'docs', docApagar: 'docs', planApagar: 'plan', ncImportar: 'nc', ncApagar: 'nc', eqApagarInterv: 'equ', eqAjustarStock: 'equ', eqEditarTempo: 'equ', gerirEquipamentos: 'equ', rmmAnular: 'rmm', solApagar: 'sol', solManterValido: 'sol', docCriar: 'docs', planCriar: 'plan', ncCriar: 'nc', rmmCriar: 'rmm', solCriar: 'sol', geCriar: 'ge', geApagar: 'ge', geDadosTodos: 'ge', docExportar: 'docs', eqExportar: 'equ', ncExportar: 'nc', rmmExportar: 'rmm', solExportar: 'sol', geExportar: 'ge', orcCriar: 'orc', orcApagar: 'orc', orcExportar: 'orc', autCriar: 'aut', autApagar: 'aut', autExportar: 'aut', dosCriar: 'dos', dosApagar: 'dos', dosExportar: 'dos' };
/** Estas ações só pedem «Só consulta» (não «Pode editar»). */
const EXTRA_VER = ['docExportar', 'eqExportar', 'ncExportar', 'rmmExportar', 'solExportar', 'geExportar', 'orcExportar', 'autExportar', 'dosExportar'];

/** A pessoa tem acesso a esta secção? (campo «secoes» do servidor; senão deduz-se dos módulos). */
const secaoLigada = (p, k) => {
  const def = SECOES.find(s => s[0] === k);
  return p?.secoes && k in p.secoes ? !!p.secoes[k] : def[4].some(m => (p?.modulos?.[m] || 'nada') !== 'nada');
};

/** Quadro de permissões: um painel por secção (Gestão documental, NC, Máquinas, RMM, Soldadura) que abre e recolhe (vem recolhido) e,
 *  no fim, o painel das Configurações. Dentro de cada secção estão TODOS os módulos e, por baixo de cada um, as suas ações; as ações
 *  ficam sempre visíveis e só se acinzentam quando o módulo não está em «Pode editar». «p» é {modulos, config, secoes, excluirAnexos…}.
 *  «limite» (opcional): permissões de quem está a editar; quem não é administrador não pode dar mais do que tem. */
function permCampos(p, desativar, limite) {
  const d = desativar ? ' disabled' : '';
  const extra = (k, off) => {
    const l = EXTRAS_PERM.find(x => x[0] === k)[1].replace(/\s*\(exige[^)]*\)/, ''); // o «exige…» já não é preciso: a ação só se liga com «Pode editar»
    return `<label class="perm-ac-i"><input type="checkbox" data-px="${k}" ${p?.[k] && !off ? 'checked' : ''}${d}${off ? ' disabled data-off="1"' : ''}${limite && !limite[k] && !p?.[k] ? ' disabled data-lim="1"' : ''}> ${l}</label>`;
  };
  const tabela = (titulo, lista, grupo, soVer) => {
    const m = { ...(p?.[grupo] || {}) };
    if (grupo === 'modulos' && m.equ && m.equ !== 'nada') ['eqeq', 'eqtp', 'eqmt', 'equn'].forEach(c => m[c] === undefined && (m[c] = 'ver')); // novos cadastros: quem acede a Máquinas pode ao menos consultar
    return `<table class="permt"><tr><th>${titulo}</th><th>Sem acesso</th><th>Só consulta</th><th>Pode editar</th></tr>
${lista
  .map(([k, l]) => {
    const acoes = grupo === 'modulos' ? Object.keys(EXTRA_MOD).filter(x => EXTRA_MOD[x] === k) : [];
    const edit = (m[k] || 'nada') === 'editar';
    const algum = (m[k] || 'nada') !== 'nada';
    const linhaModulo = `<tr class="perm-m" data-pm="${k}"><td>${l}</td>${['nada', 'ver', 'editar']
      .map(n => {
        if (n === 'editar' && soVer.includes(k)) return '<td class="note">—</td>';
        const acima = limite && RANK_N[n] > Math.max(RANK_N[limite[grupo]?.[k] || 'nada'], RANK_N[m[k] || 'nada']);
        return `<td><input type="radio" name="pm-${grupo}-${k}" value="${n}" ${(m[k] || 'nada') === n ? 'checked' : ''}${d}${acima ? ' disabled data-lim="1"' : ''} aria-label="${l}: ${NIVEL_TXT[n]}"></td>`;
      })
      .join('')}</tr>`;
    return linhaModulo + (acoes.length ? `<tr class="perm-ac${edit ? '' : ' perm-ac-off'}" data-pa="${k}"><td colspan="4"><span class="perm-ac-t">Ações em ${e(l)}</span>${acoes.map(x => extra(x, EXTRA_VER.includes(x) ? !algum : !edit)).join('')}</td></tr>` : '');
  })
  .join('')}</table>`;
  };
  const secs = SECOES.map(([k, nome, ico, desc, mods, extras]) => {
    const on = secaoLigada(p, k);
    return modelo('comum/perm-campos-2', { chave: k, on: on ? 'checked' : '', desativar: d, limite: limite && !limite.secoes?.[k] && !on ? ' disabled data-lim="1"' : '', ico, nome: e(nome), desc: e(desc), oculto: ' hidden', tabela: tabela('Módulos de ' + e(nome), MODS.filter(m => mods.includes(m[0])), 'modulos', ['req']), extras: `<div class="perm-tudo"><button type="button" class="s" data-pm-tudo="editar" data-sec="${k}">Marcar tudo: editar e todas as ações</button> <button type="button" class="s" data-pm-tudo="ver" data-sec="${k}">Tudo só consulta</button> <button type="button" class="s" data-pm-tudo="nada" data-sec="${k}">Limpar</button></div>` });
  }).join('');
  return modelo('comum/perm-campos', { secs, tabela: `<div class="perm-cfg">${tabela('Parte das Configurações', CFG_SEC, 'config', CFG_SO_VER)}</div>`, extra: extra('restaurarCopias', false) });
}

/** Recalcula, de uma vez, tudo o que depende de tudo: o que está bloqueado (secção sem acesso, limite de quem edita, administrador,
 *  só leitura), as ações acinzentadas (módulo fora de «Pode editar») e o resumo de cada painel. É a única que mexe em «disabled». */
function permAtualizar(raiz) {
  const dlg = document.getElementById('dlg');
  const trava = !!dlg && (dlg.classList.contains('ro') || (!!dlg.querySelector('#d3') && dlg.querySelector('#d3').value === 'admin'));
  const livre = i => !trava && i.dataset.lim !== '1';
  raiz.querySelectorAll('.permsec').forEach(sec => {
    const ck = sec.querySelector('input[data-sec-ck]');
    const ligada = !ck || ck.checked; // o painel das Configurações não tem caixa de secção
    sec.classList.toggle('perm-off', !ligada);
    if (ck) ck.disabled = trava || ck.dataset.lim === '1';
    let nMod = 0,
      nAc = 0;
    sec.querySelectorAll('input[type=radio]').forEach(r => (r.disabled = !ligada || !livre(r)));
    sec.querySelectorAll('tr.perm-m').forEach(tr => {
      const r = sec.querySelector(`input[name="${tr.querySelector('input[type=radio]')?.name}"]:checked`);
      if (r && r.value !== 'nada') nMod++;
    });
    sec.querySelectorAll('tr.perm-ac').forEach(tr => {
      const r = sec.querySelector(`input[name="pm-modulos-${tr.dataset.pa}"]:checked`);
      const edit = ligada && !!r && r.value === 'editar';
      const algum = ligada && !!r && r.value !== 'nada';
      tr.classList.toggle('perm-ac-off', !algum);
      tr.querySelectorAll('input[data-px]').forEach(i => {
        const vale = EXTRA_VER.includes(i.dataset.px) ? algum : edit;
        if (!vale) i.checked = false; // sem o nível pedido a ação não vale
        i.disabled = !vale || !livre(i);
        if (i.checked) nAc++;
      });
    });
    const res = sec.querySelector('.permsec-res');
    if (res) {
      res.textContent = !ligada ? 'Sem acesso' : sec.dataset.sbox === 'cfg' ? `${nMod} parte(s) com acesso` : `${nMod} módulo(s) · ${nAc} ação(ões)`;
      res.className = 'permsec-res ' + (!ligada ? 'r-n' : nMod ? 'r-ok' : 'r-av');
    }
  });
  const x = raiz.querySelector('.perm-extra input[data-px]');
  if (x) x.disabled = trava || x.dataset.lim === '1';
}
document.addEventListener('change', ev => {
  const r = ev.target.closest && ev.target.closest('input[data-sec-ck], input[type=radio][name^="pm-"], input[data-px]');
  if (r) permAtualizar(r.closest('#perms, #dlg') || document);
});
/** Abrir/recolher um painel de secção (clique no cabeçalho ou Enter/Espaço). Começam todos recolhidos. */
const permAbrir = (sec, abrir) => {
  const b = sec.querySelector('.permsec-b'),
    h = sec.querySelector('.permsec-h');
  b.hidden = abrir === undefined ? !b.hidden : !abrir;
  h.setAttribute('aria-expanded', String(!b.hidden));
  sec.classList.toggle('perm-aberta', !b.hidden);
};
document.addEventListener('click', ev => {
  const h = ev.target.closest && ev.target.closest('.permsec-h');
  if (h && !ev.target.closest('label, input, button')) permAbrir(h.closest('.permsec'));
});
document.addEventListener('keydown', ev => {
  const h = ev.target.classList && ev.target.classList.contains('permsec-h') ? ev.target : null;
  if (h && (ev.key === 'Enter' || ev.key === ' ')) {
    ev.preventDefault();
    permAbrir(h.closest('.permsec'));
  }
});
/** «Marcar tudo» / «Tudo só consulta» / «Limpar» de uma secção: põe os módulos no nível pedido e, em «editar», liga todas as ações. */
document.addEventListener('click', ev => {
  const b = ev.target.closest && ev.target.closest('[data-pm-tudo]');
  if (!b) return;
  const def = SECOES.find(s => s[0] === b.dataset.sec),
    sec = b.closest('.permsec'),
    ck = sec.querySelector('input[data-sec-ck]');
  if (ck && !ck.disabled) ck.checked = b.dataset.pmTudo !== 'nada';
  def[4].forEach(m => {
    const alvo = b.dataset.pmTudo === 'editar' && m === 'req' ? 'ver' : b.dataset.pmTudo; // a Matriz é só de consulta
    const r = sec.querySelector(`input[name="pm-modulos-${m}"][value="${alvo}"]`);
    if (r && r.dataset.lim !== '1') r.checked = true;
  });
  permAtualizar(sec.parentElement);
  sec.querySelectorAll('tr.perm-ac input[data-px]').forEach(i => !i.disabled && (i.checked = b.dataset.pmTudo === 'editar'));
  permAtualizar(sec.parentElement);
});
/** Busca de permissões: filtra módulos e ações pelo texto (ex.: «apagar», «importar», «anexos») e abre os painéis que têm resultados. */
document.addEventListener('input', ev => {
  const q = ev.target.closest && ev.target.closest('#pm-busca');
  if (!q) return;
  const t = q.value.trim().toLowerCase(),
    raiz = q.closest('#perms, #dlg') || document;
  raiz.querySelectorAll('.permsec').forEach(sec => {
    let alguma = false;
    const nomeSec = sec.querySelector('.permsec-h')?.textContent.toLowerCase() || '';
    sec.querySelectorAll('tr.perm-m').forEach(tr => {
      const ac = sec.querySelector(`tr.perm-ac[data-pa="${tr.dataset.pm}"]`);
      const casa = !t || nomeSec.includes(t) || tr.textContent.toLowerCase().includes(t) || (ac && ac.textContent.toLowerCase().includes(t));
      tr.style.display = casa ? '' : 'none';
      if (ac) ac.style.display = casa ? '' : 'none';
      alguma = alguma || casa;
    });
    sec.style.display = alguma || !t ? '' : 'none';
    if (t && alguma) permAbrir(sec, true);
  });
});

/** Marcar/desmarcar o acesso a uma secção: ao marcar, põe «Só consulta» onde não havia nada; ao desmarcar, tira tudo. */
document.addEventListener('change', ev => {
  const c = ev.target.closest && ev.target.closest('input[data-sec-ck]');
  if (!c) return;
  const def = SECOES.find(s => s[0] === c.dataset.secCk),
    sec = c.closest('.permsec');
  def[4].forEach(m => {
    const rs = [...sec.querySelectorAll(`input[name="pm-modulos-${m}"]`)];
    const marcado = rs.find(r => r.checked);
    const alvo = c.checked ? (marcado && marcado.value !== 'nada' ? marcado.value : 'ver') : 'nada';
    const r = rs.find(x => x.value === alvo && x.dataset.lim !== '1');
    if (r) r.checked = true;
  });
  if (!c.checked) sec.querySelectorAll('tr.perm-ac input[data-px]').forEach(i => (i.checked = false));
  permAtualizar(sec.parentElement);
  if (c.checked) permAbrir(sec, true); // ao dar acesso, mostra logo o que se pode ajustar
});

/** Lê o quadro de permissões do formulário aberto. */
function lerPerm(raiz) {
  const o = { modulos: {}, config: {}, secoes: {} };
  [['modulos', MODS], ['config', CFG_SEC]].forEach(([g, lista]) =>
    lista.forEach(([k]) => {
      const r = raiz.querySelector(`input[name="pm-${g}-${k}"]:checked`);
      o[g][k] = r ? r.value : 'nada';
    })
  );
  raiz.querySelectorAll('input[data-px]').forEach(c => (o[c.dataset.px] = c.checked));
  SECOES.forEach(([k, , , , mods, extras]) => {
    const ck = raiz.querySelector(`input[data-sec-ck="${k}"]`);
    o.secoes[k] = !!ck && ck.checked;
    if (!o.secoes[k]) {
      mods.forEach(m => (o.modulos[m] = 'nada'));
      extras.forEach(x => (o[x] = false));
    }
  });
  return o;
}

/** Preenche o quadro de permissões (ao aplicar um perfil). */
function pintarPerm(raiz, p) {
  [['modulos', MODS], ['config', CFG_SEC]].forEach(([g, lista]) =>
    lista.forEach(([k]) => {
      const r = raiz.querySelector(`input[name="pm-${g}-${k}"][value="${p[g]?.[k] || 'nada'}"]`);
      if (r && r.dataset.lim !== '1') r.checked = true;
    })
  );
  SECOES.forEach(([k]) => {
    const ck = raiz.querySelector(`input[data-sec-ck="${k}"]`);
    if (ck && ck.dataset.lim !== '1') ck.checked = secaoLigada(p, k);
  });
  permAtualizar(raiz); // liga as ações dos módulos que passaram a «Pode editar»
  raiz.querySelectorAll('input[data-px]').forEach(c => !c.disabled && (c.checked = !!p[c.dataset.px]));
  permAtualizar(raiz);
}

/** Resumo curto das permissões de um perfil, para a lista. */
const resumoPerm = p => {
  const cfg = CFG_SEC.filter(([k]) => (p.config?.[k] || 'nada') !== 'nada').map(([k, l]) => `${e(l.replace(/ \(.*\)/, ''))}: ${p.config[k] === 'editar' ? 'editar' : 'consulta'}`);
  const secs = SECOES.filter(([k]) => secaoLigada(p, k)).map(
    ([, nome, , , mods]) => `<b>${e(nome)}</b> — ` + MODS.filter(m => mods.includes(m[0])).map(([k, l]) => `${l}: <b>${NIVEL_TXT[p.modulos?.[k] || 'nada'].toLowerCase()}</b>`).join(' · ')
  );
  return (
    (secs.length ? secs.join('<br>') : '<span class="note">Sem acesso a nenhuma secção</span>') +
    `<br><span class="note">Configurações: ${cfg.length ? cfg.join('; ') : 'nenhuma'}</span>` +
    (EXTRAS_PERM.filter(([k]) => p[k]).length ? '<br><span class="note">Também: ' + EXTRAS_PERM.filter(([k]) => p[k]).map(([, l]) => e(l.replace(/ \(.*\)/, ''))).join('; ') + '</span>' : '')
  );
};

let acSec = 'pes'; // bloco visível em «Pessoas e acessos»

/** «Pessoas e acessos»: um bloco de cada vez (Pessoas, Utilizadores, Perfis), com a contagem em cada botão. */
function vAcessos() {
  const blocos = [];
  if (podeVerCfg('pessoas')) blocos.push(['pes', 'Pessoas', P.length]);
  if (podeVerCfg('utilizadores')) blocos.push(['usr', 'Utilizadores', UL === null ? '…' : UL.length]);
  if (podeVerCfg('perfis')) blocos.push(['per', 'Perfis', PF === null ? '…' : PF.length]);
  if (!blocos.some(b => b[0] === acSec)) acSec = blocos[0][0];
  const corpos = {}; // todos os blocos são «desenhados» para que os dados comecem a carregar; só o escolhido se mostra
  if (blocos.some(b => b[0] === 'pes')) corpos.pes = vPes();
  if (blocos.some(b => b[0] === 'usr')) corpos.usr = vUsr();
  if (blocos.some(b => b[0] === 'per')) corpos.per = vPerf();
  const corpo = corpos[acSec];
  return `<div class="seg" role="tablist" aria-label="Pessoas e acessos">${blocos.map(([k, l, n]) => `<button type="button" role="tab" aria-selected="${k === acSec}" data-acs="${k}">${l} <span class="n">${n}</span></button>`).join('')}</div>${corpo}`;
}

/** Liga o botão de bloco de «Pessoas e acessos» (a pesquisa, os filtros e as páginas são da lista padrão). */
function ligarAcessos() {
  document.querySelectorAll('[data-acs]').forEach(b => (b.onclick = () => {
    acSec = b.dataset.acs;
    render();
  }));
}

// ------------------------------------------------------------------ PERFIS
let PF = null;

/* Perfis: a lista padrão (LP) */
LP.criar({
  id: 'perfis',
  ensina: { titulo: 'Ainda não há perfis', texto: 'Um perfil junta permissões (ver ou editar cada módulo). Crie um perfil e atribua-o aos utilizadores em vez de configurar um a um.', novo: '#npf' },
  pg: 'per',
  nome: 'Perfis',
  un: 'perfis',
  un1: 'perfil',
  busca: 'Procurar perfil…',
  base: () => PF || [],
  chave: p => p.id,
  pesq: p => p.nome + ' ' + p.descricao,
  abrir: p => editPerfil(PF.indexOf(p)),
  acoes: () => (podeEditarCfg('perfis') ? '<button class="p" id="npf">Novo perfil</button>' : ''),
  vazio: () => 'Nenhum perfil encontrado.',
  pilulas: [['', 'Todos', () => true]],
  ordem: L => L.sort((a, b) => a.nome.localeCompare(b.nome, 'pt')),
  colunas: {
    nome: { rot: 'Perfil', v: p => p.nome, cel: p => `<b>${e(p.nome)}</b>` },
    descricao: { rot: 'Descrição', v: p => p.descricao || '', cel: p => e(p.descricao) || '—' },
    permissoes: { rot: 'Permissões', cel: p => resumoPerm(p.permissoes) }
  },
  defeito: ['nome', 'descricao', 'permissoes'],
  fixa: 'nome'
});
function vPerf() {
  if (PF === null) {
    api('/api/perfis')
      .then(r => r.json())
      .then(l => {
        PF = l;
        if (emCfg('per')) render();
      })
      .catch(x => {
        PF = [];
        setSt(x.message);
        if (emCfg('per')) render();
      });
    return '<p class="note">A carregar…</p>';
  }
  return modelo('comum/v-perf', { lista: LP.corpo('perfis') });
}

function editPerfil(i, pre) {
  dlgMod = 'cfg:perfis';
  window.dlgLarga = true;
  const p = pre ? { nome: pre.nome || '', descricao: pre.descricao || '', permissoes: pre.permissoes } : i < 0 ? { nome: '', descricao: '', permissoes: { modulos: { docs: 'ver', req: 'ver', plan: 'ver', equ: 'ver', nor: 'ver' }, config: {} } } : PF[i];
  $('#dlg').innerHTML = modelo('comum/edit-perfil', { titulo: i < 0 ? 'Novo perfil' : e(p.nome), campoNome: fld('Nome do perfil *', 'pf1', p.nome, 'text', 'w'), campoDescricao: fld('Descrição (opcional)', 'pf2', p.descricao, 'text', 'w'), permCampos: permCampos(p.permissoes, false), botaoApagar: i >= 0 ? '<button class="s" id="dl">Apagar perfil</button>' : '' });
  abrirDialogo();
  permAtualizar($('#dlg'));
  $('#cx').onclick = () => $('#dlg').close();
  $('#sv').onclick = async () => {
    try {
      await jpost(i < 0 ? '/api/perfis' : '/api/perfis/' + p.id, i < 0 ? 'POST' : 'PUT', {
        nome: $('#pf1').value.trim(),
        descricao: $('#pf2').value.trim(),
        permissoes: lerPerm($('#dlg'))
      });
      $('#dlg').close();
      PF = null;
      render();
      toast('Perfil guardado.', 'ok');
    } catch (x) {
      $('#em').textContent = x.message;
    }
  };
  if ($('#dl'))
    $('#dl').onclick = async () => {
      if (!(await confirmar(`Apagar o perfil «${p.nome}»? Os utilizadores que o usaram mantêm as permissões que já tinham.`, { ok: 'Apagar' }))) return;
      try {
        await api('/api/perfis/' + p.id, { method: 'DELETE' });
        $('#dlg').close();
        PF = null;
        render();
      } catch (x) {
        $('#em').textContent = x.message;
      }
    };
}

// ------------------------------------------------------------------ ALERTAS
let ALE = null;

/** Alertas: na Gestão documental são os das tarefas (como sempre); em Máquinas são os dos equipamentos; no ecrã inicial aparecem os dois. */
function vAle() {
  if (secao === 'maq') return vAleEq();
  return vAleDoc() + (secao === null && podeVer('equ') ? vAleEq() : '') + (secao === null ? vAleRmm() : '');
}

/** Alertas do RMM (os mesmos de RMM › Administração › Alertas e prazos), no ecrã inicial. Quem os pode ver/alterar é decidido pela permissão «administração do RMM», como no módulo. */
function vAleRmm() {
  if (!podeSecao('rmm') || !podeVer('rmmadm') || typeof rmAdAlertas !== 'function') return '';
  return `<div class="apar eqalerta">${aleModulo('rmm', 'RMM', 'Aqui estão todos os alertas do RMM: avisos de validade e de urgência e resumo diário nas Notificações. (Também estão em RMM › Administração.)')}${rmAdAlertas()}</div>`;
}

/** Cabeçalho que diz de que módulo são os alertas que se seguem (nome, cor do módulo e uma frase). */
const aleModulo = (sec, nome, texto) => `<div class="ale-mod" style="--c:${typeof corModulo === 'function' ? corModulo(sec) : 'var(--accent, #345f75)'}"><h2>${e(nome)}</h2><p class="note">${e(texto)}</p></div>`;

function vAleEq() {
  if (EQ === null) {
    carregarEqu().then(() => emCfg('ale') && render());
    return '<p class="note">A carregar os avisos dos equipamentos…</p>';
  }
  if (EQ.erro) return `<p class="bad">${e(EQ.erro)}</p>`;
  return `<div class="apar eqalerta">${aleModulo('maq', 'Máquinas', 'Aqui estão todos os alertas de Máquinas: intervenções preventivas a vencer ou em atraso, e o que fazer quando o stock de materiais não chega.')}${secao === null ? '' : '<p class="note">Define quando o sistema avisa as pessoas sobre os equipamentos. Os avisos aparecem no sino 🔔 e na aba Notificações. Vale para todos os utilizadores.</p>'}${eqCfgV(!eqPodeCfg())}</div>`;
}

function vAleDoc() {
  if (ALE === null) {
    api('/api/alertas')
      .then(r => r.json())
      .then(a => {
        ALE = a;
        if (emCfg('ale')) render();
      })
      .catch(x => {
        ALE = { lembretes: [], atraso: {}, erro: true };
        setSt(x.message);
        if (emCfg('ale')) render();
      });
    return '<p class="note">A carregar…</p>';
  }
  const a = ALE,
    at = a.atraso || {};
  return modelo('comum/v-ale-doc', { cabecalhoModulo: aleModulo('doc', 'Gestão documental', 'Aqui estão todos os alertas da Gestão documental: lembretes antes do prazo, tarefas em atraso e avisos de acontecimentos das tarefas.'), lembretes: (a.lembretes || []).map((d, k) => lembreteHtml(d, k)).join(''), acrescentarOff: (a.lembretes || []).length >= 6 ? ' disabled' : '', ativo: at.ativo ? 'checked' : '', repetirDias: at.repetirDias ?? 0, maxDias: at.maxDias ?? 60, avisarCriacao: a.avisarCriacao ? 'checked' : '', criacaoAutoDias: a.criacaoAutoDias ?? 60, manterDias: a.manterDias ?? 0 });
}

const lembreteHtml = (d, k) =>
  modelo('comum/lembrete-html', { dias: d, indice: k });

function lerAlertas() {
  const n = (id, v) => (Number.isFinite(+$(id).value) && $(id).value !== '' ? +$(id).value : v);
  return {
    lembretes: [...document.querySelectorAll('#lem input[data-lem]')].map(i => +i.value).filter(v => Number.isFinite(v)),
    atraso: { ativo: $('#at-on').checked, repetirDias: n('#at-rep', 0), maxDias: n('#at-max', 60) },
    avisarCriacao: $('#ev-cri').checked,
    avisarConclusao: true,
    avisarExclusao: true,
    criacaoAutoDias: n('#pe-dias', 60),
    manterDias: n('#li-dias', 0)
  };
}

function ligarAlertas() {
  if (!$('#ale')) return;
  const redesenhar = l => {
    ALE.lembretes = l;
    $('#lem').innerHTML = l.map((d, k) => lembreteHtml(d, k)).join('');
    $('#lem-add').disabled = l.length >= 6;
    ligarLem();
  };
  const atuais = () => [...document.querySelectorAll('#lem input[data-lem]')].map(i => +i.value);
  const ligarLem = () =>
    document.querySelectorAll('[data-lem-x]').forEach(b => (b.onclick = () => redesenhar(atuais().filter((_, k) => k !== +b.dataset.lemX))));
  ligarLem();
  $('#lem-add').onclick = () => redesenhar(atuais().concat([1]));
  $('#ale-sv').onclick = async () => {
    try {
      ALE = await jpost('/api/alertas', 'PUT', lerAlertas());
      toast('Alertas guardados.', 'ok');
      render();
    } catch (x) {
      $('#ale-m').textContent = x.message;
      $('#ale-m').className = 'bad';
    }
  };
  $('#ale-run').onclick = async () => {
    try {
      ALE = await jpost('/api/alertas', 'PUT', lerAlertas());
      const r = await jpost('/api/alertas/executar', 'POST', {});
      await carregarNot(false);
      $('#ale-m').className = 'ok';
      $('#ale-m').textContent = r.novos ? `Guardado. Foram criados ${r.novos} aviso(s) novo(s).` : 'Guardado. Não havia avisos novos a criar.';
    } catch (x) {
      $('#ale-m').className = 'bad';
      $('#ale-m').textContent = x.message;
    }
  };
}

/** Liga os ecrãs deste ficheiro. Chamada por bind() depois de cada render(). */
function ligarDefinicoes() {
  if ($('#npf')) $('#npf').onclick = () => editPerfil(-1);
  ligarAcessos();
  ligarAlertas();
  ligarCopias();
  ligarAtualizacao();
}
