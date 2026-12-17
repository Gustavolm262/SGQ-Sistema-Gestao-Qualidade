/* build:5 */
/* =====================================================================
   GESTÃO ESTRATÉGICA › Indicadores — lista padrão (LP) + ficha com os 12 meses, gráfico e quadro anual.
   Os meses calculados a partir dos dados de base aparecem só para leitura; os outros preenchem-se aqui (PUT /api/ge/resultados).
   ===================================================================== */

const geSerieAno = i => geSerie(i) || { v: [], c: [], a: null, e: 's' };
const geResAnual = i => {
  const s = geSerieAno(i);
  return s.a == null ? '–' : geN(s.a) + (i.unidade ? ' ' + i.unidade : '');
};
/** O indicador tem resultado neste mês (0 = janeiro)? Igual a calculo.intervalo do servidor: M todos, T fim de trimestre, S fim de semestre, A dezembro. */
const geMesDevido = (monit, k) => monit === 'M' || (monit === 'T' && k % 3 === 2) || (monit === 'S' && k % 6 === 5) || (monit === 'A' && k === 11);
const geDataHora = s => (s ? s.slice(8, 10) + '/' + s.slice(5, 7) + '/' + s.slice(0, 4) + ' ' + s.slice(11, 16) : '');
/** Tabela do histórico de alterações dos indicadores (mais recentes primeiro). */
const geHistTabela = (L, comInd) =>
  L.length
    ? `<table class="ge-tab"><thead><tr><th>Quando</th>${comInd ? '<th>Indicador</th>' : ''}<th>Campo</th><th>Antes</th><th>Depois</th><th>Quem</th><th>Motivo</th></tr></thead><tbody>${L.map(h => `<tr><td>${e(geDataHora(h.em))}</td>${comInd ? `<td>${e(h.num + ' · ' + h.indicador)}</td>` : ''}<td>${e(h.campo)}</td><td>${e(h.antes || '—')}</td><td>${e(h.depois || '—')}</td><td>${e(h.por)}</td><td>${e(h.motivo || '')}</td></tr>`).join('')}</tbody></table>`
    : '<p class="note">Sem alterações registadas.</p>';
const geProcOpc = () => geS.d.processos.map(p => [String(p.id), p.nome]);

LP.criar({
  id: 'ge_in', pg: 'gein', nome: 'Gestao_Estrategica_indicadores', un: 'indicadores', un1: 'indicador', fixa: 'nome', busca: 'Pesquisar (nº, indicador ou processo…)',
  chave: x => x.id,
  base: () => (geS.d ? geS.d.indicadores.filter(i => i.ativo) : []),
  pesq: x => [x.num, x.nome, x.processo, x.resp].join(' '),
  linha: x => `data-ge="indAbrir" data-id="${x.id}"`,
  ordem: L => L.sort((a, b) => a.ordem - b.ordem || a.num - b.num),
  pilulas: [
    ['t', 'Todos', () => true],
    ['c', 'Cumprem', x => geSerieAno(x).e === 'c'],
    ['n', 'Não cumprem', x => geSerieAno(x).e === 'n'],
    ['s', 'Sem dados', x => geSerieAno(x).e === 's'],
    ['d', 'A definir', x => geSerieAno(x).e === 'd'],
    ['m', 'Os meus', x => x.meu]
  ],
  filtros: [
    { k: 'pr', todos: 'Todos os processos', opcoes: () => geProcOpc(), teste: (x, v) => String(x.processoId) === v },
    { k: 'rp', todos: 'Todos os responsáveis', opcoes: b => [...new Set(b.map(x => x.resp).filter(Boolean))].sort().map(r => [r, r]), teste: (x, v) => x.resp === v }
  ],
  colunas: (() => {
    const c = {
      num: { rot: 'Nº', v: x => x.num, cel: x => `<b>${e(x.num)}</b>` },
      nome: { rot: 'Indicador', v: x => x.nome, cel: x => `<b>${e(x.nome)}</b>${x.calculado ? '<small>calculado dos dados de base</small>' : ''}` },
      proc: { rot: 'Processo', v: x => x.processo, cel: x => e(x.processo) },
      resp: { rot: 'Responsável', v: x => x.resp, cel: x => (x.resp ? e(x.resp) : '<span class="note">sem responsável</span>') },
      meta: { rot: 'Meta', v: x => x.meta, cel: x => e(geMeta(x)) },
      monit: { rot: 'Monitorização', v: x => x.monit, cel: x => e(x.monit) },
      res: { rot: 'Resultado do ano', v: x => geSerieAno(x).a, cel: x => `<b>${e(geResAnual(x))}</b>` },
      est: { rot: 'Estado', v: x => geSerieAno(x).e, cel: x => geChip(geSerieAno(x).e) },
      tend: { rot: 'Tendência', v: x => x.tend, cel: x => (x.tend === 'melhora' ? '<span class="ge-ok">▲ melhora</span>' : x.tend === 'piora' ? '<span class="ge-ko">▼ piora</span>' : x.tend === 'igual' ? '→ igual' : '—') },
      sem: { rot: 'Semáforo', v: x => geSerieAno(x).sm || '', cel: x => geSemaforo(geSerieAno(x).sm) },
      tend3: { rot: 'Últimos meses', v: x => geSerieAno(x).t || '', cel: x => geTendMes(geSerieAno(x).t) },
      anx: { rot: 'Anexos', v: x => x.nAnexos, cel: x => (x.nAnexos ? '📎 ' + x.nAnexos : '') },
      acoes: { rot: 'Ações', acao: true, cel: x => `<button class="s" data-ge="indAbrir" data-id="${x.id}">${geEd() ? 'Resultados' : 'Ver'}</button>` }
    };
    GE_MESES.forEach((m, k) => (c['m' + k] = { rot: m, v: x => geSerieAno(x).v[k], cel: x => geN(geSerieAno(x).v[k]) }));
    return c;
  })(),
  defeito: ['num', 'nome', 'proc', 'resp', 'meta', 'res', 'est', 'sem', 'tend', 'anx', 'acoes']
});

function geIndicadores() {
  return modelo('estrategica/pagina', {
    cabecalho: geCab('Indicadores', `Resultados de ${geS.ano}. Clique num indicador para ver os meses, o gráfico e preencher os resultados.`, geSeletorAno()),
    corpo: geAvisoFecho() + LP.corpo('ge_in')
  });
}

/** Gráfico de linhas simples (SVG): série(s) em {nome, pts:[12 valores|null]}, linha da meta opcional. */
function geGrafico(series, meta, rotX, un) {
  const W = 760, H = 240, ml = 48, mr = 14, mt = 14, mb = 30;
  const vs = series.flatMap(s => s.pts).filter(v => v != null).concat(meta != null ? [meta] : []);
  if (!vs.length) return '<p class="ge-vazio">Ainda sem resultados para desenhar.</p>';
  // eixo com valores «redondos»: passo 1, 2, 2,5 ou 5 vezes uma potência de 10
  let lo = Math.min(...vs, 0), hi = Math.max(...vs);
  if (hi === lo) hi = lo + 1;
  const bruto = (hi - lo) / 4,
    pot = Math.pow(10, Math.floor(Math.log10(bruto))),
    passo = [1, 2, 2.5, 5, 10].map(m => m * pot).find(m => m >= bruto);
  lo = Math.floor(lo / passo) * passo;
  hi = Math.ceil(hi / passo) * passo;
  const n = rotX.length,
    x = i => ml + (n === 1 ? (W - ml - mr) / 2 : (i * (W - ml - mr)) / (n - 1)),
    y = v => mt + (H - mt - mb) * (1 - (v - lo) / (hi - lo));
  const cores = ['#2563eb', '#9ca3af', '#7c3aed', '#0d9488', '#db2777'];
  let o = `<svg class="ge-grf" viewBox="0 0 ${W} ${H}" role="img" aria-label="Gráfico de evolução">`;
  for (let v = lo; v <= hi + passo / 1000; v += passo) {
    o += `<line x1="${ml}" x2="${W - mr}" y1="${y(v)}" y2="${y(v)}" stroke="currentColor" opacity=".12"/><text x="${ml - 6}" y="${y(v) + 4}" text-anchor="end" font-size="11" fill="currentColor" opacity=".7">${geN(v)}</text>`;
  }
  rotX.forEach((r, i) => (o += `<text x="${x(i)}" y="${H - 10}" text-anchor="middle" font-size="11" fill="currentColor" opacity=".7">${e(r)}</text>`));
  if (meta != null) o += `<line x1="${ml}" x2="${W - mr}" y1="${y(meta)}" y2="${y(meta)}" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="6 4"/><text x="${W - mr}" y="${y(meta) - 4}" text-anchor="end" font-size="11" fill="#dc2626">meta ${geN(meta)}${e(un || '')}</text>`;
  series.forEach((s, k) => {
    const cor = s.cor || cores[k % cores.length];
    let d = '', ant = false;
    s.pts.forEach((v, i) => {
      if (v == null) return (ant = false);
      d += (ant ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(v).toFixed(1);
      ant = true;
    });
    o += `<path d="${d}" fill="none" stroke="${cor}" stroke-width="2.2"/>`;
    s.pts.forEach((v, i) => v != null && (o += `<circle cx="${x(i)}" cy="${y(v)}" r="3.4" fill="${cor}"><title>${e(s.nome)} · ${e(rotX[i])}: ${geN(v)}${e(un || '')}</title></circle>`));
  });
  o += '</svg>';
  if (series.length > 1) o += `<div class="ge-leg">${series.map((s, k) => `<span><b style="background:${s.cor || cores[k % cores.length]}"></b>${e(s.nome)}</span>`).join('')}</div>`;
  return o;
}

/** Ficha do indicador: meses, gráfico e quadro anual. */
geA.indAbrir = d => geFicha(+d.id);
function geFicha(id) {
  const i = geInd(id);
  if (!i) return;
  const s = geSerieAno(i),
    pode = geEd() && i.editavel && !geBloq();
  const meses = GE_MESES.map((m, k) => {
    const calc = !!s.c[k],
      v = s.v[k],
      devido = geMesDevido(i.monit, k);
    return `<label class="${calc ? 'calc' : ''}${devido ? '' : ' nao'}">${m}${calc ? ' <small>(calculado)</small>' : devido ? '' : ' <small>(sem resultado)</small>'}<input data-f="m${k}" inputmode="decimal" value="${e(geVal(v))}"${calc || !pode || !devido ? ' disabled' : ''}></label>`;
  }).join('');
  const anos = geS.d.anos
    .map(a => {
      const x = i.serie[String(a)];
      return `<tr><td><b>${a}</b></td><td>${x.a == null ? '–' : geN(x.a) + ' ' + e(i.unidade)}</td><td>${geChip(x.e)}</td></tr>`;
    })
    .join('');
  geDlg(
    `<h2>${e(i.num)} · ${e(i.nome)}</h2>
    <p class="note">${e(i.processo)} · responsável ${i.resp ? e(i.resp) : '—'} · meta ${e(geMeta(i))} · monitorização ${e(GE_FREQ[i.monit] || i.monit)}${i.formulaTxt ? `<br>Cálculo: ${e(i.formulaTxt)}` : ''}${i.nota ? `<br>${e(i.nota)}` : ''}</p>
    <div class="ge-resumo"><span>Resultado de ${geS.ano}: <b>${e(geResAnual(i))}</b></span>${geChip(s.e)}</div>
    <h4>Resultados de ${geS.ano}</h4><div id="ge-fi" class="ge-meses">${meses}</div>
    ${i.calculado ? '<p class="note">Os meses marcados «calculado» vêm dos dados de base (aba Dados de base) e não se editam aqui.</p>' : ''}
    <h4>Evolução</h4>${geGrafico([{ nome: String(geS.ano), pts: s.v }], i.sentido ? i.meta : null, GE_MESES, i.unidade && i.unidade.length < 4 ? i.unidade : '')}
    <h4>Por ano</h4><div class="ge-w"><table class="ge-tab"><thead><tr><th>Ano</th><th>Resultado</th><th>Estado</th></tr></thead><tbody>${anos}</tbody></table></div>
    ${geEd() && !i.editavel ? `<p class="note">Os resultados deste indicador são lançados por ${e(i.resp)}.</p>` : ''}
    ${geBloq() ? `<p class="note">🔒 O ano ${geS.ano} está fechado: só a administração altera os resultados.</p>` : ''}
    <h4>Anexos <span class="note">(evidências para as auditorias: PDF, imagens, Excel, Word, CSV)</span></h4><div id="ge-anx" class="ge-w"><p class="note">A carregar…</p></div>
    <h4>Alterações da meta e do cálculo</h4><div id="ge-hist-ind" class="ge-w"><p class="note">A carregar…</p></div>
    <div class="bar ge-fim"><span class="sp"></span><button class="s" data-ge="fechar">Fechar</button>${emfBt('ge')}${pode ? `<button class="p" data-ge="indGravar" data-id="${id}">Guardar resultados</button>` : ''}</div>`,
    'ge'
  );
  geAnexosCarregar(id);
  geGet('/api/ge/historico?ind=' + id)
    .then(r => {
      const b = $('#ge-hist-ind');
      if (b) b.innerHTML = geHistTabela(r.linhas, false);
    })
    .catch(() => {});
}
geA.indGravar = async d => {
  const i = geInd(+d.id),
    s = geSerieAno(i),
    meses = {};
  for (let k = 0; k < 12; k++) {
    if (s.c[k]) continue;
    const t = $('#ge-fi [data-f=m' + k + ']'),
      v = geNum(t.value);
    if (t.disabled) continue;
    if (Number.isNaN(v)) return toast(`«${GE_MESES[k]}»: escreva só um número.`, 'erro');
    if (t.value.trim() !== geVal(s.v[k])) meses[k] = v; // texto igual ao que estava = não mudou (o valor guardado pode ter mais casas do que as mostradas)
  }
  if (!Object.keys(meses).length) return toast('Nada para guardar.');
  // valores que parecem fora do normal (ex.: 582 quando os outros andam perto de 25): pede confirmação antes de gravar
  const sus = (await geEnviar('POST', '/api/ge/resultados/verificar', { indId: i.id, ano: geS.ano, valores: meses })).suspeitos || [];
  if (sus.length) {
    const txt = sus.map(x => `• ${GE_MESES[x.mes]}: ${geVal(x.valor)} ${x.motivo}.`).join('\n');
    if (!(await confirmar(`Há valores que parecem fora do normal:\n${txt}\n\nQuer mesmo guardar assim? (Pode ser um erro de digitação, por exemplo uma vírgula no sítio errado.)`, { perigo: false, ok: 'Guardar mesmo assim' }))) return;
  }
  await geEnviar('PUT', '/api/ge/resultados', { indId: i.id, ano: geS.ano, valores: meses });
  toast('Resultados guardados.');
  geFechar();
  await geCarregar();
};

// ---------------------------------------------------------------- anexos do indicador (evidências)
const geTam = n => (n >= 1048576 ? (n / 1048576).toFixed(1).replace('.', ',') + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB');
async function geAnexosCarregar(id) {
  const b = $('#ge-anx');
  if (!b) return;
  try {
    const L = (await geGet('/api/ge/anexos?ind=' + id)).anexos;
    b.innerHTML =
      (L.length
        ? `<table class="ge-tab ge-anx"><thead><tr><th>Ficheiro</th><th>Nota</th><th>Quando / quem</th><th>Tam.</th><th></th></tr></thead><tbody>${L.map(
            f => `<tr><td><a href="/api/ge/anexos/${f.id}" target="_blank" rel="noopener">${e(f.nome)}</a></td><td>${e(f.nota)}</td><td>${e(geDataHora(f.em))}<small>${e(f.por)}</small></td><td>${geTam(f.tamanho)}</td><td>${geApagar() ? `<button class="s perigo" data-ge="anxApagar" data-id="${f.id}" data-ind="${id}">Apagar</button>` : ''}</td></tr>`
          ).join('')}</tbody></table>`
        : '<p class="note">Ainda sem anexos.</p>') +
      (geEd() ? `<div class="f"><label>Nota (opcional)<input id="ge-anx-nota" maxlength="300" placeholder="Ex.: ata da reunião de março"></label><label>Ficheiro<input id="ge-anx-f" type="file"></label><button class="s" data-ge="anxEnviar" data-id="${id}">Anexar</button></div>` : '');
  } catch (x) {
    b.innerHTML = `<p class="bad">${e(x.message || String(x))}</p>`;
  }
}
geA.anxEnviar = async d => {
  const f = $('#ge-anx-f')?.files[0];
  if (!f) return toast('Escolha um ficheiro.', 'erro');
  if (f.size > 15 * 1024 * 1024) return toast('O ficheiro é demasiado grande (máximo 15 MB).', 'erro');
  const r = await api(`/api/ge/anexos?ind=${d.id}&nome=${encodeURIComponent(f.name)}&nota=${encodeURIComponent($('#ge-anx-nota').value)}`, { method: 'POST', body: f });
  if (r.ok === false) return;
  toast('Anexo guardado.');
  await geAnexosCarregar(+d.id);
  geCarregar(true);
};
geA.anxApagar = async d => {
  if (!(await confirmar('Apagar este anexo? Vai para a Reciclagem e pode ser restaurado.', { perigo: true, ok: 'Apagar' }))) return;
  await geEnviar('DELETE', '/api/ge/anexos/' + d.id);
  toast('Enviado para a Reciclagem.');
  await geAnexosCarregar(+d.ind);
  geCarregar(true);
};
