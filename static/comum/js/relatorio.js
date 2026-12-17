/* build:1 */
/* Relatório da revisão pela gestão (ISO 9001, 9.3): o servidor calcula os números do período; aqui desenha-se o relatório,
   com campos de texto editáveis para a reunião, e permite imprimir / guardar em PDF ou descarregar em Word. Só administradores. */
let REL = null;

const relBotao = () => (U && U.papel === 'admin' ? '<button class="s" id="rel-abrir" title="Gera um relatório com os dados do sistema para a reunião de revisão pela gestão">📄 Relatório da revisão pela gestão</button>' : '');

function ligarRelatorio() {
  const b = $('#rel-abrir');
  if (b) b.onclick = relAbrir;
}

function relAbrir() {
  const y = new Date().getFullYear();
  REL = { de: y + '-01-01', ate: today, dados: null };
  const dlg = $('#dlg');
  dlg.innerHTML = '';
  dlg.classList.add('rel');
  dlg.onclose = () => {
    dlg.classList.remove('rel');
    REL = null;
  };
  abrirDialogo();
  relDesenhar();
  relCarregar();
}

function relDesenhar() {
  const dlg = $('#dlg');
  dlg.querySelector('.dlg-close')?.remove();
  dlg.innerHTML = modelo('comum/rel-desenhar', { de: e(REL.de), ate: e(REL.ate), dados: REL.dados ? '' : 'disabled', conteudo: REL.dados ? relHtml(REL.dados) : '<p class="note">A calcular…</p>' });
  dlg.insertAdjacentHTML('afterbegin', '<button type="button" class="dlg-close rel-no-print" aria-label="Fechar" title="Fechar">×</button>');
  dlg.querySelector('.dlg-close').onclick = () => dlg.close();
  $('#rel-atual').onclick = () => {
    REL.de = $('#rel-de').value || REL.de;
    REL.ate = $('#rel-ate').value || REL.ate;
    relCarregar();
  };
  if (REL.dados) {
    $('#rel-imp').onclick = relImprimir;
    $('#rel-word').onclick = relWord;
  }
}

async function relCarregar() {
  try {
    REL.dados = await (await api(`/api/relatorio/revisao?de=${encodeURIComponent(REL.de)}&ate=${encodeURIComponent(REL.ate)}`)).json();
    REL.de = REL.dados.de;
    REL.ate = REL.dados.ate;
    relDesenhar();
  } catch (x) {
    toast(x.message, 'erro');
  }
}

const relN = o => Object.entries(o || {}).sort((a, b) => b[1] - a[1]);
const relPct = (a, b) => (b ? Math.round((100 * a) / b) + '%' : '—');
const relTab = (cab, linhas, vazio) =>
  linhas.length
    ? `<table><thead><tr>${cab.map(c => `<th>${c}</th>`).join('')}</tr></thead><tbody>${linhas.map(l => `<tr>${l.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`
    : `<p class="note">${vazio}</p>`;
const relCaixa = (tit, dica) => `<h3>${tit}</h3><div class="rel-caixa" contenteditable="true" data-ph="${e(dica)}"></div>`;

function relHtml(d) {
  const t = d.tarefas,
    o = d.documentos,
    f = x => (x ? fmt(x) : '—');
  const ativ = Object.entries(d.atividade || {})
    .map(([ent, acc]) => [e(ent), Object.entries(acc).map(([a, n]) => `${e(a)}: ${n}`).join(' · ')]);
  const totAtiv = Object.values(d.atividade || {}).reduce((s, a) => s + Object.values(a).reduce((x, y) => x + y, 0), 0);
  return modelo('comum/rel-html', { logo: APAR.logo ? `<img class="rel-logo" src="${location.origin}/api/logo?v=${encodeURIComponent(APAR.logoV || '')}" alt="">` : '', organizacao: e(d.organizacao), subtitulo: d.subtitulo ? ' · ' + e(d.subtitulo) : '', de: f(d.de), ate: f(d.ate), hoje: f(d.hoje), geradoPor: e(d.geradoPor), relCaixa: relCaixa('2. Estado das ações de revisões anteriores', 'Ações decididas na última revisão e se foram concluídas.'), caixaContexto: relCaixa('3. Alterações no contexto, nas partes interessadas, riscos e oportunidades', 'Questões externas e internas que mudaram; requisitos legais; riscos e oportunidades.'), total: t.total, totalPeriodo: t.noPeriodo.total, relPct: relPct(t.noPeriodo.concluidas, t.noPeriodo.total), emAtraso: t.emAtraso ? 'bad' : '', atrasoTotal: t.emAtraso, porEstadoTarefas: relN(t.porEstado).map(([k, n]) => `${e(k)} <b>${n}</b>`).join(' · ') || '—', criadasNoPeriodo: t.criadasNoPeriodo, concluidasNoPeriodo: t.concluidasNoPeriodo, relTab: relTab(['Setor', 'Total', 'Concluídas', 'Em atraso', '% concluídas'], t.porArea.map(a => [e(a.area), a.total, a.concluidas, a.atraso ? `<span class="bad">${a.atraso}</span>` : '0', relPct(a.concluidas, a.total)]), 'Nenhuma tarefa com prazo neste período.'), notaAtrasoMostradas: t.emAtraso > t.atrasoLista.length ? `; mostradas as ${t.atrasoLista.length} mais antigas` : '', tabelaAtrasadas: relTab(['Tarefa', 'Setor', 'Responsável', 'Prazo', 'Dias'], t.atrasoLista.map(x => [e(x.tit), e(x.area || '—'), e(x.resp || '—'), f(x.prazo), x.dias]), 'Sem tarefas em atraso.'), atrasoPorPessoa: t.atrasoPorPessoa.length ? `<h4>Atrasos por responsável</h4>${relTab(['Responsável', 'Tarefas em atraso'], t.atrasoPorPessoa.map(x => [e(x.nome), x.n]), '')}` : '', nProximas: t.proximas.length, tabelaProximas: relTab(['Tarefa', 'Setor', 'Responsável', 'Prazo'], t.proximas.map(x => [e(x.tit), e(x.area || '—'), e(x.resp || '—'), f(x.prazo)]), 'Nada com prazo nos próximos 30 dias.'), totalDocumentos: o.total, criadosNoPeriodo: o.criadosNoPeriodo, alteradosNoPeriodo: o.alteradosNoPeriodo, revisaoEmAtrasoTotal: o.revisaoEmAtrasoTotal ? 'bad' : '', revisaoAtrasoTotal: o.revisaoEmAtrasoTotal, porEstadoDocumentos: relN(o.porEstado).map(([k, n]) => `${e(k)} <b>${n}</b>`).join(' · ') || '—', semResponsavel: o.semResponsavel, semRevisao: o.semRevisao, tabelaTipos: relTab(['Tipo de documento', 'Quantidade'], o.porTipo.map(x => [e(x.tipo), x.n]), ''), tabelaRevisaoAtraso: relTab(['Código', 'Título', 'Responsável', 'Revisão prevista'], o.revisaoEmAtraso.map(x => [e(x.cod), e(x.tit), e(x.resp || '—'), f(x.revisao)]), 'Nenhum documento com revisão em atraso.'), revisaoProximaTotal: o.revisaoProximaTotal, tabelaRevisaoProxima: relTab(['Código', 'Título', 'Responsável', 'Revisão prevista'], o.revisaoProxima.map(x => [e(x.cod), e(x.tit), e(x.resp || '—'), f(x.revisao)]), 'Nenhuma revisão prevista nos próximos 90 dias.'), tabelaNormas: relTab(['Norma', 'Requisitos', 'Com documento', '%', 'Sem documento'], d.normas.map(n => [e(n.nome + (n.edicao ? ' (' + n.edicao + ')' : '')), n.requisitos, n.cobertos, relPct(n.cobertos, n.requisitos), n.semDocumentoTotal ? `<span class="${n.semDocumentoTotal ? 'bad' : ''}">${n.semDocumentoTotal}</span>` : '0']), 'Sem normas registadas.'), requisitosSemDocumento: d.normas.some(n => n.semDocumentoTotal) ? `<h4>Requisitos sem documento</h4>${relTab(['Norma', 'Requisito'], d.normas.flatMap(n => n.semDocumento.map(r => [e(n.nome), e(r.codigo + ' – ' + r.titulo)])), '')}${d.normas.some(n => n.semDocumentoTotal > n.semDocumento.length) ? '<p class="note">Lista limitada a 25 requisitos por norma.</p>' : ''}` : '', totAtiv: totAtiv ? relTab(['Área', 'Ações registadas'], ativ, '') : '<p class="note">Sem atividade registada no período.</p>', caixaNaoConformidades: relCaixa('8. Não conformidades, ações corretivas e melhoria contínua', 'Resumo das não conformidades e da eficácia das ações corretivas.'), caixaAuditorias: relCaixa('9. Resultados de auditorias, satisfação dos clientes e desempenho dos fornecedores', 'Auditorias internas e externas, reclamações, avaliação de fornecedores.'), caixaRecursos: relCaixa('10. Adequação dos recursos', 'Pessoas, infraestruturas, formação, equipamentos.'), caixaMelhorias: relCaixa('11. Oportunidades de melhoria', ''), caixaDecisoes: relCaixa('12. Decisões e ações (o quê, quem, quando)', 'Decisões da gestão, responsáveis e prazos.'), caixaConclusao: relCaixa('13. Conclusão sobre a adequação e a eficácia do sistema', '') });
}

function relImprimir() {
  document.body.classList.add('imprime-rel');
  const fim = () => {
    document.body.classList.remove('imprime-rel');
    window.removeEventListener('afterprint', fim);
  };
  window.addEventListener('afterprint', fim);
  window.print();
}

function relWord() {
  const css = 'body{font-family:Calibri,Arial,sans-serif;font-size:11pt}table{border-collapse:collapse;width:100%;margin:6px 0}th,td{border:1px solid #999;padding:4px 6px;text-align:left;vertical-align:top;font-size:10pt}th{background:#e8eef1}h1{font-size:20pt}h3{font-size:13pt;margin-top:16pt;border-bottom:1px solid #999}h4{font-size:11pt;margin-bottom:2pt}.rel-tiles div{display:inline-block;margin-right:18pt}.rel-tiles b{font-size:16pt;display:block}.bad{color:#b00020}.note{color:#666}.rel-caixa{border:1px dashed #999;min-height:40pt;padding:4pt}.rel-linha{min-height:14pt}';
  const doc = $('#rel-doc').cloneNode(true);
  doc.querySelectorAll('[contenteditable]').forEach(x => x.removeAttribute('contenteditable'));
  doc.querySelectorAll('.rel-logo').forEach(x => x.remove()); // o Word não vai buscar o logótipo ao servidor
  const html = modelo('comum/rel-word', { css, innerHTML: doc.innerHTML });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob(['﻿', html], { type: 'application/msword' }));
  a.download = `Revisao-pela-gestao_${REL.dados.de}_${REL.dados.ate}.doc`;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => {
    URL.revokeObjectURL(a.href);
    a.remove();
  }, 1000);
}
