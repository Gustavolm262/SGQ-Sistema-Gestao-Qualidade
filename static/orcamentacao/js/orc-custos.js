/* build:6 */
/* =====================================================================
   ORÇAMENTAÇÃO › separadores da ficha: Especificação do cliente, Resumo de custos e Documento do cliente.
   O Resumo de custos só existe para quem tem acesso ao módulo «orccus» (custos, margens e parâmetros); o Documento do cliente nunca mostra custos nem margens.
   ===================================================================== */

// ---------------------------------------------------------------- Especificação do cliente
orcC.sp = t => orcMudar(o => ((o.sp = o.sp || {}), (o.sp[t.dataset.k] = t.value)), false);
function orcEspCampo([k, l, t, ls]) {
  const o = orcS.o,
    hdr = k[0] === '@',
    kk = hdr ? k.slice(1) : k,
    v = (hdr ? o[kk] : (o.sp || {})[kk]) ?? '',
    a = `data-orcc="${hdr ? 'hdr' : 'sp'}" data-k="${kk}"`,
    dis = orcEdF() ? '' : ' disabled',
    op = (os, cur) => os.map(y => `<option${y === cur ? ' selected' : ''}>${e(y)}</option>`).join('');
  let x;
  if (t === 'yn') x = `<select ${a}${dis}>${op(['', 'Sim', 'Não'], v)}</select>`;
  else if (t === 'exc') x = `<select ${a}${dis}>${op(['EXC1', 'EXC2', 'EXC3', 'EXC4'], v)}</select>`;
  else if (t === 'sel') x = `<select ${a}${dis}>${op(['', ...ls], v)}</select>`;
  else if (t === 'ta') x = `<textarea ${a} rows="3"${dis}>${e(v)}</textarea>`;
  else x = `<input ${a} type="${t === 'n' ? 'number' : t === 'date' ? 'date' : 'text'}"${t === 'n' ? ' step="any"' : ''} value="${e(v)}"${dis}>`;
  return `<label${t === 'ta' ? ' class="w"' : ''}>${e(l)}${x}</label>`;
}
function orcEspV() {
  const o = orcS.o,
    m2 = c => o.lines.filter(l => l.tipo === 'rev' && l.cap === c).reduce((a, l) => a + ((o.calc.linhas[l.id] || {}).q || 0), 0);
  const grupos = orcS.est.spec.map(([t, fs]) => `<section class="mn-cartao"><h3>${e(t)}</h3><div class="f orc-f">${fs.map(orcEspCampo).join('')}</div></section>`).join('');
  const kpis = `<div class="mn-k"><b>${mnN(o.calc.C.kg)} kg</b><span>Total da estrutura</span></div><div class="mn-k"><b>${mnN(m2('Cobertura'))} m²</b><span>Cobertura</span></div><div class="mn-k"><b>${mnN(m2('Fachada'))} m²</b><span>Revestimento (fachada)</span></div>`;
  return modelo('orcamentacao/especificacao', { nota: 'Imp. 721.01 — dados recolhidos junto do cliente. Os campos de identificação e a classe de execução são os mesmos do separador «Orçamento».', grupos, kpis });
}

// ---------------------------------------------------------------- Resumo de custos
const orcApoio = x => (orcS.par && orcS.par.apoio && orcS.par.apoio[x]) || {};
const orcApoioF = x => (orcApoio(x).f ?? (orcS.est.apoio[x] || [])[1]) || '';
const orcApoioN = x => (orcApoio(x).n ?? (orcS.est.apoio[x] || [])[2]) || '';
orcC.ov = t =>
  orcMudar(o => {
    const l = o.lines.find(x => x.id === +t.dataset.id);
    if (!l) return;
    l.ov = l.ov || {};
    if (t.value === '') delete l.ov[t.dataset.k];
    else l.ov[t.dataset.k] = +t.value;
    if (!Object.keys(l.ov).length) delete l.ov;
  }, false);
/** Ajuste de um componente (Preparação, Fabrico, Soldadura…) na Decomposição do preço: cada um tem o seu, independente dos outros. */
orcC.ajusteCampo = t =>
  orcMudar(o => {
    o.ajustes = { ...(o.ajustes || {}) };
    if (t.value === '' || +t.value === 0) delete o.ajustes[t.dataset.k];
    else o.ajustes[t.dataset.k] = +t.value;
  }, false);
orcC.apoio = async t => {
  const [k, f] = t.dataset.k.split('|');
  const ap = { ...(orcS.par.apoio || {}) };
  ap[k] = { f: orcApoioF(k), n: orcApoioN(k), ...ap[k], [f]: t.value };
  orcS.par = await mnEnviar('PUT', '/api/orc/parametros', { apoio: ap });
  toast('Folha de apoio guardada.');
};
/** Grupos de colunas de custo (cada um abre/fecha; fechado, mostra só a soma por linha). Só as colunas que existem em est.lbl entram. */
const ORC_GRUPOS = [
  ['mat', 'Material e fabrico', ['prep', 'aq', 'fab', 'sold', 'lig', 'desp']],
  ['mon', 'Tratamento, transporte e montagem', ['trat', 'transp', 'mont']],
  ['ace', 'Acessórios', ['outros', 'rem', 'ladroes', 'lumieiras', 'conectores', 'consumiveis', 'chumbadouros', 'remos', 'tarugos']],
  ['mrg', 'Margem e imprevistos', ['mg', 'imp', 'ng']]
];
const orcGrAberto = g => (orcS.cusG || { mat: true })[g];
orcA.cusG = d => {
  orcS.cusG = { ...(orcS.cusG || { mat: true }), [d.k]: !orcGrAberto(d.k) };
  render();
};
function orcCusV() {
  if (!orcVerCus()) return '<div class="mn-vazio">Sem acesso aos custos.</div>';
  if (!orcS.par) return '<div class="mn-vazio">A carregar…</div>';
  const o = orcS.o,
    L = orcS.est.lbl,
    ed = orcEdF() && orcEdCus(),
    tip = x => e(orcApoioF(x));
  const grupos = ORC_GRUPOS.map(([g, nome, ks]) => [g, nome, ks.filter(x => x in L)]).filter(x => x[2].length),
    colsVis = grupos.flatMap(([g, , ks]) => (orcGrAberto(g) ? ks : [])),
    nc = 3 + colsVis.length + grupos.filter(x => !orcGrAberto(x[0])).length + 3;
  const botao = (g, nome, ab) => `<button type="button" class="orc-gb" data-orc="cusG" data-k="${g}" aria-expanded="${ab}" title="${ab ? 'Fechar' : 'Abrir'} o grupo «${e(nome)}»">${ab ? '▾' : '▸'} ${e(nome)}</button>`;
  const banda = `<tr class="orc-banda"><th colspan="3"></th>${grupos.map(([g, nome, ks]) => `<th colspan="${orcGrAberto(g) ? ks.length : 1}" class="orc-gh">${botao(g, nome, orcGrAberto(g))}</th>`).join('')}<th colspan="3"></th></tr>`;
  const colunas = `<th>Descrição / ponto / item</th><th>Un.</th><th class="n">Qtd.</th>${grupos.map(([g, , ks]) => (orcGrAberto(g) ? ks.map(x => `<th class="n" title="${tip(x)}">${e(L[x])}<br><small>€/un</small></th>`).join('') : '<th class="n">Soma<br><small>€/un</small></th>')).join('')}<th class="n" title="${tip('pu')}">Preço/un</th><th class="n" title="${tip('tot')}">Total</th><th></th>`;
  let corpo = '';
  orcS.est.caps.forEach((c, ci) => {
    const ls = o.lines.filter(l => l.cap === c);
    corpo += `<tr class="mn-cap"><td colspan="${nc - 2}">${ci + 1}. ${e(c)}</td><td class="n" data-orcv="cap:${e(c)}" data-orcf="eur"></td><td></td></tr>`;
    ls.forEach(l => {
      const k = o.calc.linhas[l.id] || { c: {} },
        a = `data-orcc="lin" data-id="${l.id}" data-k`;
      const mi = `<select ${a}="map"${orcEdF() ? '' : ' disabled'}><option value="">Item do mapa…</option>${(orcS.est.mapa[c] || []).map((it, ii) => `<option value="${ci + 1}.${ii + 1}"${`${ci + 1}.${ii + 1}` === l.map ? ' selected' : ''}>${ci + 1}.${ii + 1} ${e(it.slice(0, 50))}</option>`).join('')}</select>`;
      corpo += `<tr><td style="min-width:240px"><input ${a}="desc" placeholder="Descrição do artigo" value="${e(l.desc)}"${orcEdF() ? '' : ' disabled'}><div class="orc-mn" style="margin-top:4px">${mi}</div></td>
        <td style="min-width:90px">${orcUnSel(l)}</td><td class="orc-q">${k.ro ? `<div class="n" data-orcv="l:${l.id}:q"></div>` : orcLi(l, 'qtd', l.qtd, { type: 'number' })}</td>
        ${grupos.map(([g, , ks]) => (orcGrAberto(g) ? ks.map(x => {
          const v = x in k.c ? k.c[x] : k[x],
            edt = l.ov && l.ov[x] != null;
          return `<td><input type="text" readonly data-orc="calc" data-id="${l.id}" data-k="${x}" data-orcv="l:${l.id}:c:${x}" data-orcf="c4" class="orc-cc ${edt ? 'ed' : ''}" title="${ed ? 'Clique para abrir a calculadora' : ''}" value="${orcF4(v)}"${ed ? '' : ' disabled'}></td>`;
        }).join('') : `<td class="n orc-soma" data-orcv="l:${l.id}:g:${g}" data-orcf="n4" title="Soma do grupo (abra-o para ver e alterar cada coluna)"></td>`)).join('')}
        <td class="n"><b data-orcv="l:${l.id}:pu"></b></td><td class="n"><b data-orcv="l:${l.id}:tot"></b></td>
        <td>${orcEdF() ? `<button class="x" data-orc="delLinha" data-id="${l.id}" title="Apagar a linha">×</button>` : ''}</td></tr>`;
    });
    if (orcEdF())
      corpo += `<tr><td colspan="${nc}"><div class="orc-add"><select data-orcc="addItem" style="width:auto;min-width:280px"><option value="">+ Adicionar item do mapa em ${e(c)}…</option>${(orcS.est.mapa[c] || []).map((it, ii) => `<option value="${ci + 1}.${ii + 1}">${ci + 1}.${ii + 1} ${e(it)}</option>`).join('')}</select><button class="s" data-orc="addLivre" data-c="${e(c)}">+ Linha livre</button></div></td></tr>`;
  });
  corpo += `<tr class="mn-tot"><td colspan="${nc - 2}" style="text-align:right">Total (sem IVA)</td><td class="n" data-orcv="T" data-orcf="eur"></td><td></td></tr>`;
  corpo += `<tr class="mn-tot"><td colspan="${nc - 2}" style="text-align:right" title="Soma dos ajustes de cada componente, na Decomposição do preço (mais abaixo nesta página).">Total ajustado (só aqui)</td><td class="n" data-orcv="Taj" data-orcf="eur"></td><td></td></tr>`;
  const ajs = o.ajustes || {};
  const decomposicao =
    Object.entries(L).map(([k, v]) => `<tr><td>${e(v)}</td><td class="n" data-orcv="tt:${k}" data-orcf="eur"></td><td class="n"><input type="number" step="any" style="width:100px;text-align:right" data-orcc="ajusteCampo" data-k="${k}" value="${ajs[k] ? e(ajs[k]) : ''}" placeholder="0,00" title="Ajuste deste componente (+ acrescenta, − desconta). Só aqui: não muda o cálculo nem entra em nenhum relatório ou no documento do cliente."${ed ? '' : ' disabled'}></td><td class="n"><b data-orcv="tta:${k}" data-orcf="eur"></b></td><td class="n" data-orcv="ttp:${k}" data-orcf="pct"></td><td><div style="height:8px;background:var(--ok-v,#16a34a);width:0" data-orcv="ttp:${k}" data-orcf="w"></div></td></tr>`).join('') +
    `<tr class="mn-tot"><td>Total</td><td class="n" data-orcv="somaTt" data-orcf="eur"></td><td class="n" data-orcv="somaAj" data-orcf="eur"></td><td class="n" data-orcv="somaTtAj" data-orcf="eur"></td><td></td><td></td></tr>`;
  const apoio = [...Object.keys(L), 'qtd', 'pu', 'tot']
    .map(x => {
      const nome = L[x] || (orcS.est.apoio[x] || [x])[0] || x;
      return `<tr><td><b>${e(nome)}</b></td><td><textarea rows="3" data-orcc="apoio" data-k="${x}|f"${orcEdCus() ? '' : ' disabled'}>${e(orcApoioF(x))}</textarea></td><td><textarea rows="3" data-orcc="apoio" data-k="${x}|n"${orcEdCus() ? '' : ' disabled'}>${e(orcApoioN(x))}</textarea></td><td class="n">${x in L ? `<span data-orcv="tt:${x}" data-orcf="eur"></span>` : x === 'tot' ? '<span data-orcv="T" data-orcf="eur"></span>' : ''}</td></tr>`;
    })
    .join('');
  const ajuda = `<ol><li>Cada linha pertence a um <b>ponto da proposta</b> (Estrutura Principal, Cobertura, …). Use «+ Linha livre» no ponto pretendido, ou mude o ponto/item de uma linha nos seletores por baixo da descrição.</li><li>Escreva descrição, unidade e quantidade. Nas colunas de custo, <b>clique na casa</b> para abrir a <b>calculadora</b> dessa coluna: preencha os valores, veja o resultado e carregue em Confirmar — a casa fica preenchida (a laranja). Também pode escrever o valor diretamente dentro da calculadora; «Repor calculado» volta ao valor automático.</li><li>Margem, imprevistos e negociação calculam-se sozinhos.</li><li>Passe o rato sobre o título de uma coluna, ou veja a <b>Folha de apoio</b> no fim desta página, para saber como cada valor é calculado.</li><li>Na <b>Decomposição do preço</b> (mais abaixo), cada componente (Preparação, Fabrico, Soldadura…) tem o seu próprio <b>Ajuste</b> (+ acrescenta, − desconta): pode ajustar uns e deixar outros tal como estão. Só aparece aqui — não muda o cálculo nem entra em nenhum relatório ou no documento do cliente.</li></ol><p class="note">As linhas são as mesmas do separador «Orçamento» e do documento do cliente.${orcEdCus() ? '' : ' Só consulta: para alterar os valores é preciso o acesso «Orçamentação: custos, margens e parâmetros» com «Pode editar».'}</p>`;
  return modelo('orcamentacao/custos', { ajuda, colunas: banda + '<tr>' + colunas + '</tr>', corpo, decomposicao, apoio });
}

// ---------------------------------------------------------------- Documento do cliente
const ORC_RODAPE = 'EMPRESA EXEMPLO, S.A. · Rua Exemplo, 1 · 0000-000 Cidade · T. +351 200 000 000 · geral@empresa-exemplo.pt';
const ORC_SECS = [['capa', 'Capa'], ['carta', 'Carta de apresentação'], ['prop', 'Mapa de trabalhos'], ['vazios', 'Mostrar itens por preencher'], ['cond', 'Notas, condições e aceitação']];
const orcSec = o => Object.assign({ capa: true, carta: true, prop: true, cond: true, vazios: false }, o.sec || {});
const orcPrazo = o => (o.prazoSem ? o.prazoSem + (o.prazoSem === 1 ? ' semana' : ' semanas') + ' após adjudicação' : '');
const orcEmail = o => `Assunto: Orçamento (EMPRESA EXEMPLO) - ${o.num} (${o.obra})\n\nEx.mo Sr./Ex.ma Sra. ${o.contacto || ''},\n\nEm resposta ao vosso pedido, envio o orçamento da EMPRESA EXEMPLO para a empreitada “${o.obra}” (${o.num}).\nEstou à disposição para quaisquer esclarecimentos.\n\nCom os melhores cumprimentos,\n${o.por}\nEMPRESA EXEMPLO · T. +351 249 570 020 · geral@empresa-exemplo.pt`;
orcC.sec = t => orcMudar(o => (o.sec = { ...orcSec(o), [t.dataset.k]: t.checked }), false);
orcC.img = t => {
  const f = t.files[0];
  if (!f) return;
  const r = new FileReader();
  r.onload = () => {
    const im = new Image();
    im.onload = () => {
      const k = Math.min(1, 1400 / im.width),
        c = document.createElement('canvas');
      c.width = im.width * k;
      c.height = im.height * k;
      c.getContext('2d').drawImage(im, 0, 0, c.width, c.height);
      const url = c.toDataURL('image/jpeg', 0.82);
      orcMudar(o => {
        orcS.imgMudou = true;
        o.img = url;
      }, true);
    };
    im.onerror = () => toast('Não foi possível ler essa imagem.', 'erro');
    im.src = r.result;
  };
  r.readAsDataURL(f);
};
orcA.rmImg = () =>
  orcMudar(o => {
    orcS.imgMudou = true;
    o.img = '';
  }, true);
orcA.copiarEmail = async () => {
  try {
    await navigator.clipboard.writeText(orcEmail(orcS.o));
    toast('E-mail copiado.');
  } catch (_) {
    const t = $('#orc-email');
    t.select();
    toast('Selecione e copie o texto (Ctrl+C).');
  }
};
function orcDocV() {
  const o = orcS.o,
    sc = orcSec(o),
    ed = orcEdF();
  const opcoes = ORC_SECS.map(([k, t]) => `<label class="ck"><input type="checkbox" data-orcc="sec" data-k="${k}"${sc[k] ? ' checked' : ''}${ed ? '' : ' disabled'}> ${t}</label>`).join('');
  const imagem = `<input type="file" accept="image/*" data-orcc="img"${ed ? '' : ' disabled'}> ${o.img ? `<img src="${o.img}" alt="" style="height:60px;vertical-align:middle;margin-left:8px">${ed ? ' <button class="s" data-orc="rmImg">Remover imagem</button>' : ''}` : ''}`;
  const email = `<textarea id="orc-email" class="orc-email" rows="7" readonly>${e(orcEmail(o))}</textarea><p class="note">${o.email ? 'Para: ' + e(o.email) : 'Preencha o e-mail do cliente no separador «Orçamento».'} <button class="s" data-orc="copiarEmail">Copiar e-mail</button></p>`;
  return modelo('orcamentacao/documento', { opcoes, imagem, email, botoes: '<button class="p" data-orc="preVer">Pré-visualizar' + (orcExp() ? ' e imprimir' : '') + '</button>' });
}
orcA.preVer = () => mnDlg(modelo('orcamentacao/proposta', { paginas: orcProposta(orcS.o) }), 'orc');
orcA.imprimir = () => {
  if (!orcExp()) return toast('Sem permissão para imprimir. Peça ao administrador para ativar «Orçamentação: imprimir o documento do cliente e exportar».', 'erro');
  relImprimir();
};
/** O documento do cliente: capa, carta, mapa de trabalhos, condições e aceitação. Só tem preços unitários e totais. */
function orcProposta(o) {
  const calc = o.calc,
    L = o.lines,
    sc = orcSec(o),
    E = orcS.est,
    d = mnData(o.data),
    val = mnData(calc.validade),
    ref = e(o.num) + (o.rev ? ' · Rev. ' + o.rev : ''),
    T = calc.T,
    C = calc.C,
    k = l => calc.linhas[l.id] || { q: 0, pu: 0, tot: 0 };
  const ft = `<div class="ft"><div>${e(ORC_RODAPE)} · Orçamento ${e(o.num)}${o.rev ? ' Rev. ' + o.rev : ''}</div></div>`;
  const lg = '<div class="lg"><svg width="32" height="32" viewBox="0 0 34 34"><path d="M2 2h30v8H12v6h16v8H12v10H2z" fill="currentColor"/></svg>EMPRESA EXEMPLO</div>';
  const viga = '<svg viewBox="0 0 640 330" fill="none" stroke="#a89279" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"><line x1="40" y1="296" x2="600" y2="296" stroke="#d6c9b8"/><rect x="150" y="92" width="12" height="204" fill="#efe6d8"/><rect x="478" y="92" width="12" height="204" fill="#efe6d8"/><rect x="138" y="296" width="36" height="6" fill="#e4d8c6"/><rect x="466" y="296" width="36" height="6" fill="#e4d8c6"/><path d="M150 96 L320 44 L490 96"/><path d="M162 108 L320 60 L478 108" stroke-opacity=".6"/><line x1="162" y1="120" x2="478" y2="120"/><path d="M162 120 L200 81 L240 120 L280 56 L320 120 L360 56 L400 120 L440 81 L478 120" stroke-width="1.2"/><path d="M162 282 L478 132" stroke-dasharray="5 6" stroke-opacity=".5"/><path d="M478 282 L162 132" stroke-dasharray="5 6" stroke-opacity=".5"/><path d="M150 318 H490 M150 312 V324 M490 312 V324" stroke="#cdbfae" stroke-width="1"/></svg>';
  let h = '';
  if (sc.capa)
    h += `<section class="pg cv"><div class="cb">${lg}<span>ORÇAMENTO ${ref}</span></div><div class="cvm"><small>ORÇAMENTO DE FABRICO E MONTAGEM · ESTRUTURAS METÁLICAS</small><h1>${e(o.obra) || 'Estrutura metálica'}</h1><div>${e(o.local)}</div></div><div class="ci">${o.img ? `<img src="${o.img}" alt="">` : viga}</div><div class="cvb"><div class="cvf"><div><small>Cliente</small><b>${e(o.cliente)}</b></div><div><small>Orçamento</small><b>${ref}</b></div><div><small>Data</small><b>${d}</b></div><div><small>Orçamentista</small><b>${e(o.por)}</b></div></div>${ft}</div></section>`;
  if (sc.carta)
    h += `<section class="pg">${lg}<p style="margin-top:34px;text-align:right">Cidade, ${d}</p><p><b>${e(o.cliente)}</b>${o.contacto ? `<br>A/C ${e(o.contacto)}` : ''}</p>
      <p><b>Assunto:</b> Orçamento ${e(o.num)} — ${e(o.obra)}${o.local ? ' (' + e(o.local) + ')' : ''}</p><p>Excelentíssimos Senhores,</p>
      <p>Temos o prazer de enviar o nosso orçamento de fabrico e montagem para o vosso projeto de estrutura metálica${o.obra ? ' “' + e(o.obra) + '”' : ''}.</p>${o.desc ? `<p>${e(o.desc).replace(/\n/g, '<br>')}</p>` : ''}
      <div class="sum"><div><small>Proposta sem IVA</small><b>${mnEur(T)}</b></div><div><small>Âmbito</small><b>${[C.kg ? mnN(C.kg) + ' kg' : '', C.m2 ? mnN(C.m2) + ' m²' : ''].filter(Boolean).join(' · ') || '—'}</b></div><div><small>Validade da proposta</small><b>${val}</b></div></div>
      ${orcPrazo(o) ? `<p><b>Prazo de execução:</b> ${e(orcPrazo(o))}.</p>` : ''}<p>Desejamos-lhe uma boa receção e permanecemos à sua disposição para mais informações.</p><p style="margin-top:22px">Com os melhores cumprimentos,<br><b>${e(o.por)}</b><br>EMPRESA EXEMPLO</p>${ft}</section>`;
  if (sc.prop) {
    const lk = {};
    L.forEach(l => (lk[l.map || ''] = lk[l.map || ''] || []).push(l));
    const padrao = Object.values(E.desc);
    const tem = l => k(l).tot > 0; // só entram no mapa as linhas com valor
    const row = (nm, l, sub) => {
      const x = l && k(l),
        ok = l && x.q;
      return `<tr><td></td><td>${nm}${sub && l && l.desc && !padrao.includes(l.desc) ? `<br><small style="color:#666">${e(l.desc).replace(/\n/g, '<br>')}</small>` : ''}</td><td>${l ? e(l.un) : ''}</td><td class="n">${ok ? mnN(x.q) : ''}</td><td class="n">${ok ? mnN(x.pu) : ''}</td><td class="n">${ok ? mnN(x.tot) : ''}</td></tr>`;
    };
    h += `<section class="pg"><h2>Mapa de trabalhos</h2><table><thead><tr><th style="width:44px">Item</th><th>Designação dos trabalhos</th><th style="width:44px">Un.</th><th class="n">Quant.</th><th class="n">Preço un.</th><th class="n">Total</th></tr></thead><tbody>`;
    let nCap = 0; // os capítulos sem nada a mostrar não contam: a numeração é seguida
    E.caps.forEach((c, ci) => {
      let b = '',
        st = 0;
      const itens = E.mapa[c] || [];
      itens.forEach((it, ii) => {
        const ls = (lk[`${ci + 1}.${ii + 1}`] || []).filter(tem);
        if (ls.length)
          ls.forEach(l => {
            st += k(l).tot;
            b += row(e(it), l, 1);
          });
        else if (sc.vazios) b += row(e(it), null);
      });
      (lk[''] || [])
        .filter(l => l.cap === c && tem(l))
        .forEach(l => {
          st += k(l).tot;
          b += row(e(l.desc).replace(/\n/g, '<br>'), l, 0);
        });
      if (b) h += `<tr class="cap"><td>${++nCap}</td><td colspan="4">${e(c.toUpperCase())}</td><td class="n">${st ? mnN(st) + ' €' : ''}</td></tr>` + b;
    });
    h += `<tr class="cap"><td colspan="5" style="text-align:right">TOTAL (sem IVA)</td><td class="n" style="font-size:14px">${mnEur(T)}</td></tr></tbody></table><p style="color:#666;font-size:11px">Os valores indicados não incluem IVA, que será acrescido à taxa legal em vigor.</p>${ft}</section>`;
  }
  if (sc.cond) {
    const linhas = [['Validade da proposta', `${val} (${o.valid} dias)`], ['Prazo de execução', orcPrazo(o)], ['Condições de pagamento', o.pag], ['Classe de execução', o.exc + ' (EN 1090)']].filter(r => r[1]);
    h += `<section class="pg"><h2>Condições comerciais</h2><table>${linhas.map(r => `<tr><td style="width:190px;color:#666">${r[0]}</td><td><b>${e(r[1])}</b></td></tr>`).join('')}</table>
      <h2>Notas</h2><ol style="padding-left:18px;margin:0">${E.notas.map(x => `<li>${e(x.replace('EXC2', o.exc))}</li>`).join('')}${(o.extra || '').split('\n').filter(x => x.trim()).map(x => `<li>${e(x)}</li>`).join('')}</ol>
      <h2>Condições de execução</h2><ol style="padding-left:18px;margin:0">${E.cond.map(x => `<li>${e(x)}</li>`).join('')}</ol><p style="font-size:11px;color:#555">Processo de produção com documentação de acordo com a norma NP EN 1090, classe ${e(o.exc)}, disponível para consulta durante 3 anos.</p>
      <h2>Aceitação da proposta</h2><p>Declaramos aceitar o presente orçamento ${ref} nas condições indicadas.</p><div class="sig"><div>Pela EMPRESA EXEMPLO — ${e(o.por)}</div><div>Pelo Cliente — nome, data, assinatura e carimbo</div></div>${ft}</section>`;
  }
  return h || '<p class="note">Escolha pelo menos uma parte do documento.</p>';
}
