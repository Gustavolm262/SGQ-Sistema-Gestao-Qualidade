/* build:1 */
/* =====================================================================
   GESTÃO DOCUMENTAL › VERSÕES e CONFIRMAÇÃO DE LEITURA (dentro da ficha do documento)
   - Histórico: cada gravação do documento guarda uma fotografia dos dados; escolhem-se duas e vê-se o que mudou.
   - Leitura: se o documento «exige confirmação de leitura», cada pessoa confirma a versão em vigor; quem edita vê quem já leu.
   ===================================================================== */

const DV = { id: '', lista: [], a: 0, b: 0 };
const DV_ROT = { cod: 'Código', titulo: 'Título', tipo: 'Tipo', versao: 'Versão', aprovacao: 'Aprovação', revisao: 'Próxima revisão', estado: 'Estado', obrigacao: 'Obrigação', localizacao: 'Localização', responsavel: 'Responsável', leitura: 'Confirmação de leitura' };

/** Secção para a ficha do documento (i < 0 = documento novo: só a opção de exigir leitura). */
function docVerSecao(d, i) {
  const ed = podeEditar('docs');
  const opc = ed ? `<div class="f1"><label><input type="checkbox" id="alei"${d.lei ? ' checked' : ''}> Exige confirmação de leitura (cada pessoa confirma a versão em vigor)</label></div>` : '';
  return i < 0
    ? `<h2>Leitura</h2>${opc || '<p class="note">—</p>'}`
    : `<h2>Versões e leitura</h2>${opc}<div id="dv-leitura" class="note">A carregar…</div>
 <div class="bar"><button class="s" type="button" data-dv="hist">Ver histórico de versões</button></div><div id="dv-box"></div>`;
}

const dvReq = id => {
  const r = typeof REQ !== 'undefined' ? REQ.find(x => x.id === id) : null;
  return r ? `${typeof N !== 'undefined' && N[r.n] ? N[r.n] + ' ' : ''}${r.c}` : id;
};

/** Carrega a confirmação de leitura e liga os botões (chamada ao abrir a ficha). */
async function docVerLigar(d, i) {
  DV.id = d.id;
  DV.lista = [];
  if (i < 0) return;
  const el = $('#dv-leitura');
  try {
    const r = await (await api('/api/docver/leituras?id=' + encodeURIComponent(d.id))).json();
    if (!$('#dv-leitura') || DV.id !== d.id) return;
    const ed = podeEditar('docs');
    let h = '';
    if (!r.lei) h = '<span class="note">Este documento não exige confirmação de leitura.</span>';
    else {
      h = r.euLi
        ? `<span class="ok">✔ Já confirmou a leitura da versão <b>${e(r.versao || '—')}</b>.</span>`
        : `<button class="p" type="button" data-dv="ler">✔ Li e compreendi a versão ${e(r.versao || '—')}</button>`;
      if (ed)
        h += `<p class="note" style="margin:6px 0 2px">Versão <b>${e(r.versao || '—')}</b>: ${r.lidos.length} leram${r.pendentes.length ? `, ${r.pendentes.length} por ler` : ''}.</p>${
          r.lidos.length ? `<div>${r.lidos.map(x => `<span class="tag ok" title="${dt(x.em)}">${e(x.nome)}</span>`).join(' ')}</div>` : ''
        }${r.pendentes.length ? `<div style="margin-top:4px">${r.pendentes.map(x => `<span class="tag" title="Ainda não confirmou">${e(x)}</span>`).join(' ')}</div>` : ''}`;
    }
    el.className = '';
    el.innerHTML = h;
  } catch (x) {
    if (el) {
      el.className = 'bad';
      el.textContent = x.message;
    }
  }
}

function dvDif(A, B) {
  const linhas = [];
  Object.keys(DV_ROT).forEach(k => {
    const x = A.dados[k] ?? '',
      y = B.dados[k] ?? '';
    if (x !== y) linhas.push(`<tr><td>${DV_ROT[k]}</td><td>${e(x) || '—'}</td><td>${e(y) || '—'}</td></tr>`);
  });
  const ra = new Set(A.dados.requisitos || []),
    rb = new Set(B.dados.requisitos || []);
  const mais = [...rb].filter(x => !ra.has(x)),
    menos = [...ra].filter(x => !rb.has(x));
  if (mais.length || menos.length)
    linhas.push(`<tr><td>Requisitos</td><td>${menos.length ? menos.map(x => '− ' + e(dvReq(x))).join('<br>') : '—'}</td><td>${mais.length ? mais.map(x => '+ ' + e(dvReq(x))).join('<br>') : '—'}</td></tr>`);
  return linhas.length
    ? `<table class="eqtf"><tr><th>Campo</th><th>Registo ${A.num}${A.versao ? ' (v' + e(A.versao) + ')' : ''}</th><th>Registo ${B.num}${B.versao ? ' (v' + e(B.versao) + ')' : ''}</th></tr>${linhas.join('')}</table>`
    : '<p class="note">Sem diferenças entre estes dois registos.</p>';
}

function dvPintar() {
  const box = $('#dv-box');
  if (!box) return;
  const L = DV.lista;
  if (!L.length) {
    box.innerHTML = '<p class="note">Ainda sem histórico: o primeiro registo é criado na próxima vez que o documento for guardado com alterações.</p>';
    return;
  }
  const op = v => L.map(x => `<option value="${x.num}"${x.num === v ? ' selected' : ''}>Registo ${x.num}${x.versao ? ' · v' + e(x.versao) : ''} · ${dt(x.em)}</option>`).join('');
  const A = L.find(x => x.num === DV.a) || L[L.length - 1],
    B = L.find(x => x.num === DV.b) || L[0];
  box.innerHTML = `<div class="tw" style="max-height:220px;overflow:auto"><table class="eqtf"><tr><th>#</th><th>Versão</th><th>Quando</th><th>Quem</th><th>O que mudou</th></tr>${L.map(
    x => `<tr><td>${x.num}</td><td>${e(x.versao) || '—'}</td><td>${dt(x.em)}</td><td>${e(x.por) || '—'}</td><td>${e(x.nota)}</td></tr>`
  ).join('')}</table></div>
 ${L.length > 1 ? `<div class="bar" style="margin-top:8px"><b>Comparar</b><select data-dv="a" aria-label="Registo de partida">${op(A.num)}</select><span>com</span><select data-dv="b" aria-label="Registo a comparar">${op(B.num)}</select></div>${dvDif(A, B)}` : ''}`;
}

document.addEventListener('click', async ev => {
  const t = ev.target.closest && ev.target.closest('button[data-dv]');
  if (!t) return;
  if (t.dataset.dv === 'hist') {
    const box = $('#dv-box');
    if (box.dataset.aberto) {
      box.dataset.aberto = '';
      box.innerHTML = '';
      return;
    }
    box.dataset.aberto = '1';
    box.innerHTML = '<p class="note">A carregar…</p>';
    try {
      DV.lista = (await (await api('/api/docver/versoes?id=' + encodeURIComponent(DV.id))).json()).versoes;
      DV.b = DV.lista.length ? DV.lista[0].num : 0;
      DV.a = DV.lista.length > 1 ? DV.lista[1].num : DV.b;
      dvPintar();
    } catch (x) {
      box.innerHTML = `<p class="bad">${e(x.message)}</p>`;
    }
  } else if (t.dataset.dv === 'ler') {
    t.disabled = true;
    try {
      await jpost('/api/docver/ler', 'POST', { id: DV.id });
      toast('Leitura confirmada.', 'ok');
      docVerLigar({ id: DV.id }, 0);
    } catch (x) {
      toast(x.message, 'erro');
      t.disabled = false;
    }
  }
});

document.addEventListener('change', ev => {
  const s = ev.target.closest && ev.target.closest('select[data-dv]');
  if (!s) return;
  DV[s.dataset.dv] = +s.value;
  dvPintar();
});
