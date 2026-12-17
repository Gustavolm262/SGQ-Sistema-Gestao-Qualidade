/* build:7 */
/* =====================================================================
   PAINEL DE MÁQUINAS — a primeira aba do módulo: o que está em atraso, o que vence, o que está em curso,
   stock negativo e avarias. Usa os dados que a aba Equipamentos já carrega (EQ), sem pedidos novos ao servidor.
   Cada cartão e cada linha leva ao sítio certo (eqFazer, ação «pn»).
   ===================================================================== */

/** Cartão numérico clicável. cls: ok | warn | bad | acc. */
const eqPnCartao = (n, rot, cls, alvo, dica) => `<button type="button" class="mq-k mq-k-${cls}" data-eq="pn" data-x="${alvo}" title="${e(dica)}"><b>${n}</b><span>${e(rot)}</span></button>`;

/** Lista de linhas (ou mensagem). Cada linha: [id da máquina, título, nota, selo HTML]. */
function eqPnLista(linhas, vazio, max) {
  if (!linhas.length) return `<div class="mq-ok">✔ ${e(vazio)}</div>`;
  const h = linhas.slice(0, max).map(([id, tit, nota, selo]) => `<button type="button" class="mq-l" data-eq="pn" data-x="eq" data-id="${id}"><span class="mq-lt"><b>${e(tit)}</b><small>${e(nota)}</small></span>${selo}</button>`).join('');
  return `<div class="mq-lista">${h}</div>${linhas.length > max ? `<p class="note">A mostrar ${max} de ${linhas.length}. Veja todas em <a href="#" data-eq="pn" data-x="at">Execuções</a>.</p>` : ''}`;
}

/** Barras horizontais [rótulo, valor]; a maior ocupa a largura toda. */
function eqPnBarras(pares, vazio) {
  if (!pares.length) return `<div class="mq-ok">✔ ${e(vazio)}</div>`;
  const mx = Math.max(...pares.map(p => p[1]));
  return `<div class="mq-barras">${pares.map(([r, v]) => `<div class="mq-b"><span>${e(r)}</span><i style="--w:${Math.round((v * 100) / mx)}%"></i><b>${v}</b></div>`).join('')}</div>`;
}

function eqPainelV() {
  const ativas = EQ.equipamentos.filter(m => m.ativo),
    hoje = eqHoje(),
    dias = EQS.h || 30;
  // intervenções preventivas de todas as máquinas ativas, cada uma com a sua situação
  const linhas = ativas.flatMap(m => eqLinhas(m).map(y => ({ m, ...y })));
  const atr = linhas.filter(y => y.s === 'at').sort((a, b) => a.dd - b.dd),
    hj = linhas.filter(y => y.s === 'hj'),
    br = linhas.filter(y => y.s === 'br' || y.s === 'hj').sort((a, b) => a.dd - b.dd),
    sd = linhas.filter(y => y.s === 'sd'),
    abertas = EQ.intervencoes.filter(i => !i.t1),
    mes = hoje.slice(0, 7),
    feitasMes = EQ.intervencoes.filter(i => i.t1 && i.dia.startsWith(mes)),
    // stock negativo; do mais negativo para o menos
    baixo = EQ.materiais.filter(eqAbaixo).sort((a, b) => a.qtd - b.qtd);
  const dif = d => eqDif(d); // dias até uma data (negativo = passou)
  const selo = y => eqBd(y.s, eqDd(y.dd));
  const cartoes = [
    eqPnCartao(atr.length, 'Intervenções preventivas em atraso', atr.length ? 'bad' : 'ok', 'at', 'Ver as intervenções preventivas em atraso'),
    eqPnCartao(hj.length, 'Para hoje', hj.length ? 'warn' : 'ok', 'hj', 'Ver só o que vence hoje'),
    eqPnCartao(br.length - hj.length, 'A vencer em ' + dias + ' dias', 'acc', 'br', 'Ver o que vence em breve'),
    eqPnCartao(abertas.length, 'Intervenções em curso', abertas.length ? 'warn' : 'ok', 'br', 'Ver as intervenções em curso'),
    eqPnCartao(baixo.length, 'Materiais com stock negativo', baixo.length ? 'bad' : 'ok', 'stock', 'Ver os materiais'),
    eqPnCartao(feitasMes.length, 'Concluídas este mês', 'acc', 'br', 'Ver as execuções'),
    eqPnCartao(ativas.length, 'Máquinas ativas', 'acc', 'equ', 'Ver as máquinas')
  ].join('');
  const emCurso = abertas.length
    ? `<div class="mq-curso"><b>Em curso agora:</b> ${abertas.map(i => `<button type="button" class="mq-chip" data-eq="pn" data-x="eq" data-id="${i.eq}">${i.x ? eqBd(i.tp === 'Avaria' ? 'at' : 'br', i.tp) + ' ' : ''}${e(eqRef(eqEq(i.eq)))} <small>${e(i.quem) || '—'}, ${eqFm(eqTrab(i))}${i.pz ? ' · ⏸' : ''}</small></button>`).join('')}</div>`
    : '';
  // avarias e reparações dos últimos 90 dias, por máquina
  const lim = eqIso(new Date(Date.now() - 90 * 864e5)),
    por = {};
  EQ.intervencoes.filter(i => i.x && ['Avaria', 'Reparação'].includes(i.tp) && i.dia >= lim).forEach(i => (por[i.eq] = (por[i.eq] || 0) + 1));
  const avarias = Object.entries(por)
    .map(([id, n]) => [eqRef(eqEq(+id)), n])
    .sort((a, b) => b[1] - a[1] || eqNat(a[0], b[0]))
    .slice(0, 8);
  // concluídas por mês (6 meses)
  const meses = [];
  for (let k = 5; k >= 0; k--) {
    const dt = new Date(+mes.slice(0, 4), +mes.slice(5) - 1 - k, 1),
      d = eqIso(dt).slice(0, 7);
    meses.push([d.slice(5) + '/' + d.slice(0, 4), EQ.intervencoes.filter(i => i.t1 && i.dia.startsWith(d)).length]);
  }
  const stock = baixo.length
    ? `<div class="mq-lista">${baixo.slice(0, 8).map(m => `<button type="button" class="mq-l" data-eq="pn" data-x="stock"><span class="mq-lt"><b>${e(m.nome)}</b><small><b>Stock negativo</b></small></span><span class="eqb eq-at">${eqNum(m.qtd)} ${e(eqUnRot(m.unId))}</span></button>`).join('')}</div>${baixo.length > 8 ? `<p class="note">A mostrar 8 de ${baixo.length}.</p>` : ''}`
    : `<div class="mq-ok">✔ Nenhum material com stock negativo.</div>`;
  const mxm = Math.max(1, ...meses.map(m => m[1]));
  return modelo('maquinas/painel', {
    hoje: e(fmt(hoje)),
    cartoes,
    emCurso,
    dias,
    atraso: eqPnLista(atr.map(y => [y.m.id, eqRef(y.m), y.t + ' · devia ser feita em ' + fmt(y.nx), selo(y)]), 'Nenhuma intervenção preventiva em atraso.', 8),
    breve: eqPnLista(br.map(y => [y.m.id, eqRef(y.m), y.t + ' · ' + fmt(y.nx), selo(y)]), 'Nada a vencer neste período.', 8),
    stock,
    avarias: eqPnBarras(avarias, 'Sem avarias nem reparações neste período.'),
    meses: `<div class="mq-meses">${meses.map(([r, n]) => `<div class="mq-m"><b>${n}</b><i style="--h:${Math.round((n * 100) / mxm)}%"></i><span>${e(r)}</span></div>`).join('')}</div>${sd.length ? `<p class="note">${sd.length} intervenção(ões) preventiva(s) sem data da última execução (não entram nas contagens de atraso).</p>` : ''}`
  });
}

/** Ação dos cartões e linhas do painel: abre o ecrã certo, já com o filtro aplicado. */
function eqPnIr(alvo, id) {
  if (alvo === 'eq' && id) return eqAbrir(id);
  if (alvo === 'stock') {
    if (eqTemMat()) {
      EQS.sub = 'mat';
      LP.est.mat.p = 'baixo'; // lista só os materiais com stock negativo
      EQS.cms = 'lista';
      return irParaAba('maq_mt');
    }
    return toast('Não tem acesso aos materiais.', 'info');
  }
  EQS.sub = 'hoje';
  EQS.hs = alvo === 'at' || alvo === 'hj' ? alvo : '';
  irParaAba('equ');
}
