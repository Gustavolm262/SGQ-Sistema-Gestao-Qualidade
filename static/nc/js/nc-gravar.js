/* build:1 */
/* =====================================================================
   NC — gravar, fechar e arquivar o registo; apagar com confirmação.
   (continuação de nc-ficha.js; carrega logo a seguir, na mesma ordem em que o código já estava)
   ===================================================================== */
// ---------------------------------------------------------------- gravar, fechar, arquivar
/** Campos obrigatórios por preencher nas fases mínimas para abrir um registo (exigidos só ao criar). */
function ncFaltaMinimo() {
  const F = ncS.F,
    falta = [];
  NC_MIN_ABRIR.forEach(s => ncCamposVis(s).filter(x => x.o).forEach(x => ncVazio(F[x.k]) && falta.push(x.l)));
  return falta;
}
async function ncGravar() {
  const F = ncS.F,
    falta = ncS.Fnovo ? ncFaltaMinimo() : []; // nos registos já criados (por exemplo, importados) só se mostra o que falta; não se bloqueia
  if (falta.length) {
    toast('Preencha os campos obrigatórios (*): ' + falta.join(', ') + '.', 'erro');
    return null;
  }
  const corpo = { ...F };
  delete corpo.c;
  const n = ncS.Fnovo ? await ncEnviar('POST', '/api/nc/registos', corpo) : await ncEnviar('PUT', '/api/nc/registos/' + encodeURIComponent(F.ref), corpo);
  ncGuardarLocal(n);
  ncS.F = JSON.parse(JSON.stringify(n));
  ncS.Fnovo = false;
  ncS.Fsujo = false;
  ncS.FHist = null;
  return n;
}
ncA.fGravar = async () => {
  const novo = ncS.Fnovo,
    n = await ncGravar();
  if (!n) return;
  toast(novo ? 'Registo ' + n.ref + ' criado.' : 'Registo guardado.', 'ok');
  ncFechar(); // Guardar fecha a ficha
  ncCarregar(true); // atualiza a próxima referência (e a lista)
};
ncA.fFechar = async () => {
  const n = await ncGravar();
  if (!n) return;
  const falta = ncEmFalta();
  if (falta.length) {
    ncFichaDesenhar(); // a ficha ficou gravada; o fecho está bloqueado até se preencher o que falta
    return ncAviso('Fecho bloqueado', `Não é possível fechar o registo ${n.ref}. Falta preencher:\n` + falta.map(f => '• ' + f).join('\n'));
  }
  let r;
  try {
    r = await ncEnviar('POST', `/api/nc/registos/${encodeURIComponent(n.ref)}/fechar`, {});
  } catch (x) {
    if (x.status !== 409) throw x;
    ncFichaDesenhar();
    return ncAviso('Fecho bloqueado', x.message);
  }
  ncGuardarLocal(r);
  ncS.F = JSON.parse(JSON.stringify(r));
  ncS.FHist = null;
  toast('Registo ' + r.ref + ' fechado.', 'ok');
  ncFichaDesenhar();
};
ncA.fArquivar = async d => {
  const arq = d.a === '1';
  if (!(await confirmar(arq ? 'Arquivar este registo? Sai das listas e dos números (pode ser desarquivado).' : 'Desarquivar este registo?', { ok: arq ? 'Arquivar' : 'Desarquivar', perigo: false }))) return;
  const r = await ncEnviar('POST', `/api/nc/registos/${encodeURIComponent(ncS.F.ref)}/arquivar`, { arquivada: arq });
  ncGuardarLocal(r);
  ncS.F = JSON.parse(JSON.stringify(r));
  toast(arq ? 'Registo arquivado.' : 'Registo desarquivado.', 'ok');
  ncFichaDesenhar();
};

// ---------------------------------------------------------------- apagar (com confirmação proporcional ao que se perde)
const NC_NIVEL_TXT = {
  simples: 'Este registo ainda só tem os dados de identificação.',
  atencao: 'Atenção: este registo já tem trabalho feito.',
  critico: 'Cuidado: este registo está fechado ou já tem a eficácia decidida.'
};
/** Janela de confirmação: mostra o que se perde; se houver trabalho feito, só deixa apagar depois de escrever a referência. Devolve a referência escrita ('' se não era pedida) ou null se cancelou. */
function ncConfirmarApagar(im) {
  return new Promise(res => {
    const d = document.createElement('dialog');
    d.className = 'cdlg nc-apdlg';
    const semFecho = im.exigeFecho && !ncFec();
    d.innerHTML = modelo('nc/apagar-conf', {
      ref: im.ref,
      tipo: im.tipo,
      classeNivel: im.nivel,
      nivelTxt: NC_NIVEL_TXT[im.nivel] || '',
      motivos: im.motivos.length ? `<ul class="nc-ap-l">${im.motivos.map(m => `<li>${e(m)}</li>`).join('')}</ul>` : '',
      aviso: semFecho ? '<p class="nc-aviso">🔒 Só quem tem acesso a «Eficácia e fecho» pode apagar um registo fechado ou com a eficácia decidida.</p>' : '',
      pedido: im.pedeReferencia && !semFecho ? `<label class="nc-ap-ref">Para confirmar, escreva a referência <b>${e(im.ref)}</b><input id="nc-ap-in" autocomplete="off" spellcheck="false" placeholder="${e(im.ref)}"></label>` : ''
    });
    document.body.appendChild(d);
    const ok = d.querySelector('[data-ok]'),
      inp = d.querySelector('#nc-ap-in');
    let r = null;
    const confere = () => (ok.disabled = semFecho || (!!inp && inp.value.trim().toLowerCase() !== im.ref.toLowerCase()));
    confere();
    if (inp) inp.oninput = confere;
    ok.onclick = () => {
      r = inp ? inp.value.trim() : '';
      d.close();
    };
    d.querySelector('[data-no]').onclick = () => d.close();
    d.addEventListener('close', () => {
      d.remove();
      res(r);
    });
    d.showModal();
    (inp || d.querySelector('[data-no]')).focus();
  });
}
ncA.fApagar = async () => {
  const ref = ncS.F && ncS.F.ref;
  if (!ref) return;
  let im;
  try {
    im = await (await api('/api/nc/registos/' + encodeURIComponent(ref) + '/impacto')).json();
  } catch (x) {
    return toast(x.message, 'erro');
  }
  const conf = await ncConfirmarApagar(im);
  if (conf === null) return;
  try {
    await api('/api/nc/registos/' + encodeURIComponent(ref) + '?confirmar=' + encodeURIComponent(conf), { method: 'DELETE' });
  } catch (x) {
    return ncAviso('Não foi possível apagar', x.message);
  }
  ncS.d.registos = ncS.d.registos.filter(x => x.ref !== ref);
  ncS.F = null;
  ncS.Fsujo = false;
  if ($('#dlg').open) $('#dlg').close();
  toast('Registo ' + ref + ' enviado para a Reciclagem (Administração › Reciclagem).', 'ok');
  render();
};
