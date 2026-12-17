/* build:4 */
/* =====================================================================
   ENVIAR POR E-MAIL a partir da ficha de um registo (todos os módulos).
   Cada ficha tem um botão  <button class="s" data-emf="orc">✉ Enviar por e-mail</button>  (o valor é o módulo: doc, nc, maq, rmm, sol, ge, orc, aut, dos).
   Ao clicar: lê o texto da ficha (rótulo + valor de cada campo), mostra as pessoas do cadastro que têm e-mail (Configurações › Pessoas)
   e põe o e-mail na fila pela conta que o módulo tem em Configurações › E-mail. Sem conta para o módulo, avisa e não envia.
   O botão pode indicar de onde ler com data-emf-raiz="seletor"; por defeito lê a janela (dialog) ou o cartão em que está.
   data-emf-destino="e-mail" (opcional): já vem escolhido como destinatário ao abrir, se for um e-mail válido — ex.: o «E-mail do
   cliente» na Orçamentação. Nunca impede de escolher mais gente ou de o tirar.
   ===================================================================== */

const EMF = { mod: '', pessoas: [], sel: [], sug: 0, titulo: '', itens: [], ligacao: '', pdf: null };
const EMF_MAX_PDF = 10 * 1024 * 1024;
/** HTML do botão «Enviar por e-mail» de uma ficha (mod = módulo; raiz = seletor do que se lê, por defeito a janela em que o botão está; fn = função própria que devolve {titulo, itens}; pdf = [endereço, nome do ficheiro] do PDF que pode seguir em anexo; destino = e-mail já escolhido como destinatário ao abrir, se for válido). */
const emfBt = (mod, raiz, fn, pdf, destino) => `<button type="button" class="s" data-emf="${mod}"${raiz ? ` data-emf-raiz="${raiz}"` : ''}${fn ? ` data-emf-fn="${fn}"` : ''}${pdf ? ` data-emf-pdf="${e(pdf[0])}" data-emf-pdfnome="${e(pdf[1])}"` : ''}${destino ? ` data-emf-destino="${e(destino)}"` : ''} title="Enviar esta ficha por e-mail a pessoas do cadastro">✉ Enviar por e-mail</button>`;
const emfTxt = s => String(s == null ? '' : s).replace(/\s+/g, ' ').trim();

/** Valor visível de um campo de formulário (lista = texto escolhido; caixa = Sim/Não). Ficheiros e palavras-passe nunca seguem. */
function emfValor(c) {
  if (c.type === 'file' || c.type === 'password' || c.type === 'hidden') return '';
  if (c.type === 'checkbox') return c.checked ? 'Sim' : 'Não';
  if (c.tagName === 'SELECT') return c.selectedIndex > 0 || c.value ? emfTxt(c.options[c.selectedIndex] && c.options[c.selectedIndex].text) : '';
  return String(c.value || '').trim();
}

/** Lê uma ficha: título (h2/h1) e a lista [rótulo, valor] dos campos, mais o texto corrido quando a ficha é só de leitura. */
function emfLer(raiz) {
  const tit = raiz.querySelector('h2, h1, h3');
  const itens = [];
  const sub = raiz.querySelector('.mn-cab .note');
  if (sub && emfTxt(sub.textContent)) itens.push(['Resumo', emfTxt(sub.textContent)]);
  raiz.querySelectorAll('label').forEach(l => {
    const c = l.querySelector('input, select, textarea');
    if (!c) return;
    const k = l.cloneNode(true);
    k.querySelectorAll('input, select, textarea, small, button').forEach(x => x.remove());
    const rot = emfTxt(k.textContent).replace(/\s*\*$/, '');
    const val = emfValor(c);
    if (rot && val) itens.push([rot, val]);
  });
  raiz.querySelectorAll('dt').forEach(dt => {
    const dd = dt.nextElementSibling;
    if (dd && dd.tagName === 'DD' && emfTxt(dt.textContent) && emfTxt(dd.textContent)) itens.push([emfTxt(dt.textContent), emfTxt(dd.textContent)]);
  });
  if (itens.length < 3) {
    const k = raiz.cloneNode(true);
    k.querySelectorAll('button, .dlg-close, script, style, input, select, textarea').forEach(x => x.remove());
    const t = emfTxt(k.textContent).slice(0, 1400);
    if (t) itens.push(['Conteúdo', t]);
  }
  return { titulo: tit ? emfTxt(tit.textContent) : emfTxt(document.title), itens };
}

const emfResumo = () => [EMF.titulo, ...EMF.itens.map(([k, v]) => k + ': ' + v)].join('\n');

/** Destinatários escolhidos: [{p: id da pessoa | 0, nome, email}]. Pessoas do cadastro e endereços escritos à mão ficam na mesma lista. */
const emfJaTem = email => EMF.sel.some(x => x.email === email);
function emfChips() {
  const d = document.getElementById('emf');
  if (!d) return;
  d.querySelector('#emf-chips').innerHTML = EMF.sel
    .map((x, i) => `<span class="emf-chip${x.p ? '' : ' avulso'}" title="${e(x.email)}">${e(x.nome || x.email)}<button type="button" data-emf-del="${i}" aria-label="Tirar ${e(x.email)}">×</button></span>`)
    .join('');
}
function emfAdd(x) {
  const email = x.email.trim().toLowerCase();
  if (!email || emfJaTem(email)) return false;
  EMF.sel.push({ p: x.p || 0, nome: x.nome || '', email });
  emfChips();
  return true;
}
const EMF_RE = /^[^\s@,;]+@[^\s@,;]+\.[^\s@,;]+$/;
/** Lista de sugestões por baixo do campo: pessoas que ainda não foram escolhidas e combinam com o texto. */
function emfSugerir() {
  const d = document.getElementById('emf'),
    q = emfTxt(d.querySelector('#emf-q').value).toLowerCase(),
    box = d.querySelector('#emf-sug');
  const L = EMF.pessoas.filter(p => !emfJaTem(p.email.toLowerCase()) && (!q || (p.nome + ' ' + p.setor + ' ' + p.email).toLowerCase().includes(q))).slice(0, 8);
  EMF.sug = 0;
  box.innerHTML =
    L.map((p, i) => `<div class="emf-s${i === 0 ? ' on' : ''}" role="option" data-emf-add="${p.id}"><b>${e(p.nome)}</b> <small>${e(p.email)}${p.setor ? ' · ' + e(p.setor) : ''}</small></div>`).join('') ||
    (q ? (EMF_RE.test(q) ? `<div class="emf-s on" data-emf-addx="1">Adicionar <b>${e(q)}</b></div>` : '<div class="note" style="padding:6px 8px">Ninguém com esse nome. Para outro endereço, escreva-o completo.</div>') : '<div class="note" style="padding:6px 8px">Todas as pessoas com e-mail já foram escolhidas.</div>');
  box.hidden = false;
}
/** Escolhe a sugestão marcada, ou (sem sugestão) o endereço escrito. */
function emfConfirmar() {
  const d = document.getElementById('emf'),
    inp = d.querySelector('#emf-q'),
    em = d.querySelector('#emf-em'),
    q = inp.value.trim().replace(/[,;]+$/, '');
  em.textContent = '';
  const s = d.querySelector('#emf-sug .emf-s.on[data-emf-add]');
  if (s) {
    const p = EMF.pessoas.find(x => x.id === +s.dataset.emfAdd);
    if (p) emfAdd({ p: p.id, nome: p.nome, email: p.email });
  } else if (q) {
    if (!EMF_RE.test(q)) return (em.textContent = '«' + q + '» não é um endereço de e-mail válido.');
    emfAdd({ email: q });
  } else return;
  inp.value = '';
  emfSugerir();
  inp.focus();
}

function emfDlg(html) {
  let d = document.getElementById('emf');
  if (!d) {
    d = document.createElement('dialog');
    d.id = 'emf';
    d.className = 'emf';
    document.body.appendChild(d);
  }
  d.innerHTML = '<button type="button" class="dlg-close" aria-label="Fechar" title="Fechar">×</button>' + html;
  d.querySelector('.dlg-close').onclick = () => d.close();
  if (!d.open) d.showModal();
  return d;
}

async function emfAbrir(mod, raiz, fn, pdf, destino) {
  const lido = fn && typeof window[fn] === 'function' ? window[fn]() : emfLer(raiz);
  Object.assign(EMF, { mod, titulo: lido.titulo, itens: lido.itens, ligacao: '', pdf: pdf || null, sel: [] });
  let r;
  try {
    r = await mnGet('/api/email/destinos?modulo=' + encodeURIComponent(mod));
  } catch (x) {
    return toast(x.message || String(x), 'erro');
  }
  if (!r.temConta) {
    return emfDlg('<h2 style="margin-top:0">Enviar por e-mail</h2><p>Este módulo ainda não tem uma conta de e-mail. Peça a um administrador para a escolher em <b>Configurações › E-mail › E-mail por módulo</b>.</p><div class="bar"><button class="s" data-emf-a="fechar">Fechar</button></div>');
  }
  EMF.pessoas = r.pessoas;
  const v = (destino || '').trim().toLowerCase();
  if (EMF_RE.test(v)) {
    const p = EMF.pessoas.find(x => x.email.toLowerCase() === v);
    emfAdd(p ? { p: p.id, nome: p.nome, email: p.email } : { email: v });
  }
  emfDlg(modelo('comum/emf', { anexo: pdf ? `<label class="ck emf-anx"><input type="checkbox" id="emf-pdf" checked> Anexar o PDF <b>${e(pdf[1])}</b></label>` : '<p class="note emf-anx">Esta ficha não tem PDF para anexar.</p>', de: 'Envia como ' + r.remetente + '. Escolha quem recebe:', assunto: EMF.titulo, titulo: EMF.titulo, resumo: emfResumo() }));
  emfChips();
  emfSugerir();
  document.getElementById('emf-q').focus();
}

document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-emf]');
  if (b) {
    ev.preventDefault();
    const raiz = (b.dataset.emfRaiz && document.querySelector(b.dataset.emfRaiz)) || b.closest('dialog') || b.closest('section, .mn-cartao, main') || document.body;
    emfAbrir(b.dataset.emf, raiz, b.dataset.emfFn, b.dataset.emfPdf ? [b.dataset.emfPdf, b.dataset.emfPdfnome || 'ficha.pdf'] : null, b.dataset.emfDestino);
    return;
  }
  const a = ev.target.closest('[data-emf-a]');
  if (!a) return;
  const d = document.getElementById('emf');
  if (a.dataset.emfA === 'fechar') return d.close();
  if (a.dataset.emfA === 'enviar') emfEnviar(d, a);
});

/** PDF -> base64 (para seguir no pedido). Falha com mensagem clara se o ficheiro for grande demais para um e-mail. */
async function emfLerPdf(url) {
  const r = await api(url);
  const blob = await r.blob();
  if (blob.size > EMF_MAX_PDF) throw new Error('O PDF tem ' + (blob.size / 1048576).toFixed(1).replace('.', ',') + ' MB e passa o limite de 10 MB. Desmarque «Anexar o PDF» ou envie-o por outra via.');
  return await new Promise((ok, mal) => {
    const f = new FileReader();
    f.onload = () => ok(String(f.result).split(',')[1] || '');
    f.onerror = () => mal(new Error('Não foi possível ler o PDF.'));
    f.readAsDataURL(blob);
  });
}

async function emfEnviar(d, a) {
  const em = d.querySelector('#emf-em');
  em.textContent = '';
  const pend = d.querySelector('#emf-q').value.trim();
  if (pend && EMF_RE.test(pend)) emfAdd({ email: pend }); // endereço escrito e ainda por confirmar
  const ids = EMF.sel.filter(x => x.p).map(x => x.p),
    extras = EMF.sel.filter(x => !x.p).map(x => x.email);
  if (!ids.length && !extras.length) return (em.textContent = 'Escolha pelo menos uma pessoa ou escreva um endereço de e-mail.');
  const ass = d.querySelector('#emf-ass').value.trim();
  if (!ass) return (em.textContent = 'Escreva o assunto.');
  a.disabled = true;
  try {
    const anexos = [];
    if (EMF.pdf && d.querySelector('#emf-pdf')?.checked) {
      em.textContent = 'A preparar o PDF…';
      anexos.push({ nome: EMF.pdf[1], dados: await emfLerPdf(EMF.pdf[0]) });
      em.textContent = '';
    }
    const r = await mnEnviar('POST', '/api/email/enviar', { modulo: EMF.mod, pessoas: ids, extras, anexos, assunto: ass, mensagem: d.querySelector('#emf-msg').value, titulo: EMF.titulo, itens: EMF.itens, ligacao: EMF.ligacao });
    d.close();
    toast(r.enfileirados === 1 ? 'E-mail em envio para 1 endereço.' : `E-mail em envio para ${r.enfileirados} endereços.`);
  } catch (x) {
    a.disabled = false;
    em.textContent = x.message || String(x);
  }
}

// campo «Para»: escrever filtra as pessoas; Enter, vírgula ou ponto e vírgula confirmam; setas escolhem; × tira
document.addEventListener('input', ev => {
  if (ev.target.id === 'emf-q') {
    if (/[,;]$/.test(ev.target.value)) return emfConfirmar();
    emfSugerir();
  }
});
document.addEventListener('focusin', ev => {
  if (ev.target.id === 'emf-q') emfSugerir();
});
document.addEventListener('keydown', ev => {
  if (ev.target.id !== 'emf-q') return;
  const box = document.getElementById('emf-sug'),
    L = [...box.querySelectorAll('.emf-s')];
  if (ev.key === 'Enter') {
    ev.preventDefault();
    emfConfirmar();
  } else if ((ev.key === 'ArrowDown' || ev.key === 'ArrowUp') && L.length) {
    ev.preventDefault();
    EMF.sug = (EMF.sug + (ev.key === 'ArrowDown' ? 1 : -1) + L.length) % L.length;
    L.forEach((x, i) => x.classList.toggle('on', i === EMF.sug));
    L[EMF.sug].scrollIntoView({ block: 'nearest' });
  } else if (ev.key === 'Backspace' && !ev.target.value && EMF.sel.length) {
    EMF.sel.pop();
    emfChips();
    emfSugerir();
  } else if (ev.key === 'Escape' && !box.hidden) {
    ev.preventDefault();
    ev.stopPropagation();
    box.hidden = true;
  }
}, true);
// as sugestões escolhem-se com o rato sem tirar o foco do campo
document.addEventListener('mousedown', ev => {
  const s = ev.target.closest('#emf-sug .emf-s');
  if (s) {
    ev.preventDefault();
    document.querySelectorAll('#emf-sug .emf-s').forEach(x => x.classList.toggle('on', x === s));
    emfConfirmar();
  }
  const x = ev.target.closest('[data-emf-del]');
  if (x) {
    ev.preventDefault();
    EMF.sel.splice(+x.dataset.emfDel, 1);
    emfChips();
    emfSugerir();
  }
});
document.addEventListener('click', ev => {
  const d = document.getElementById('emf');
  if (d && d.open && !ev.target.closest('#emf-para, #emf-sug')) d.querySelector('#emf-sug').hidden = true;
});
