/* build:6 */
/* =====================================================================
   QR POR EQUIPAMENTO / RMM — EXPERIÊNCIA ISOLADA (fácil de retirar).
   O que faz: (1) põe um botão «▦ QR» na ficha de cada equipamento (Máquinas) e de cada RMM; (2) o botão mostra um código QR que
   aponta para este programa (…/#qr=equip:12); (3) quem lê o QR com o telemóvel, depois de entrar, cai direto na ficha desse equipamento
   (onde estão «Registar intervenção», o plano, etc.). Usa o gerador de QR que já existe em codigos.js.
   COMO RETIRAR: apague este ficheiro e a sua linha <script> em index.html. Nada mais depende dele (os botões são acrescentados daqui,
   não estão nos modelos das fichas) e o servidor não foi tocado.
   ===================================================================== */
// Endereço da ligação: o NOME DO COMPUTADOR onde corre o servidor (ex.: http://SERVIDOR-SGQ:8080), que é o que os outros aparelhos da rede
// conseguem abrir; «localhost» só funcionaria no próprio servidor. A porta e o http/https são os do endereço em uso.
let QR_PC = '';
const QR_LIG = (tipo, id) => `${location.protocol}//${QR_PC || location.hostname}${location.port ? ':' + location.port : ''}${location.pathname}#qr=${tipo}:${id}`;
/** O valor «#qr=tipo:id» (campo «lig_qr» dos relatórios) passa a endereço completo, com o nome do computador. */
const qrLigDe = valor => `${location.protocol}//${QR_PC || location.hostname}${location.port ? ':' + location.port : ''}${location.pathname}${valor}`;
async function qrNomePc() {
  try {
    QR_PC = ((await (await fetch('/api/sessao')).json()).computador || '').trim();
  } catch (x) {}
}

qrNomePc(); // já tem o nome do computador quando um relatório com «lig_qr» for desenhado

// ---- 1) abrir a ficha quando o programa é aberto por um QR (o endereço traz #qr=tipo:id)
const QR_PEND = /^#qr=(equip|rmm):(\d+)$/.exec(location.hash || '');
if (QR_PEND) history.replaceState(null, '', location.pathname + location.search); // limpa o endereço (a navegação usa o # para as secções)

async function qrAbrir(tipo, id) {
  if (tipo === 'equip') {
    if (!podeSecao('maq')) return toast('Não tem acesso ao módulo Máquinas.', 'erro');
    entrarSecao('maq', true);
    tab = 'equ';
    EQS.sub = 'eq';
    render();
    if (!EQ || EQ.erro) await carregarEqu();
    if (!eqEq(id)) return toast('Este equipamento já não existe (o QR pode ser de um equipamento apagado).', 'erro');
    eqAbrir(id);
  } else {
    if (!podeSecao('rmm')) return toast('Não tem acesso ao módulo RMM.', 'erro');
    entrarSecao('rmm', true);
    tab = 'rm_eq';
    render();
    try {
      await rmA.eqAbrir({ id });
    } catch (x) {
      toast('Este RMM já não existe (o QR pode ser de um RMM apagado).', 'erro');
    }
  }
}
if (QR_PEND) {
  let tentativas = 0,
    calmos = 0,
    abertas = 0;
  const esp = setInterval(async () => {
    // espera pelo início de sessão e pelo carregamento dos dados (a pessoa pode ainda estar no ecrã de entrada)
    if (++tentativas > 600) return clearInterval(esp); // desiste ao fim de ~5 min
    if (!U || ocupado || typeof S === 'undefined' || !S || !document.querySelector('#app')) return (calmos = 0);
    if (++calmos < 4) return; // só depois de ~2 s sem pedidos em curso: o carregamento inicial redesenha o ecrã e fecharia a ficha
    if (document.querySelector('dialog[open]')) return clearInterval(esp); // a ficha já está aberta: feito
    if (++abertas > 4) return clearInterval(esp); // tentou 4 vezes: desiste (a pessoa abre a ficha à mão)
    try {
      await qrAbrir(QR_PEND[1], +QR_PEND[2]); // se um redesenho tardio a fechar, a próxima volta tenta de novo
    } catch (x) {
      toast(x.message, 'erro');
      clearInterval(esp);
    }
  }, 500);
}

// ---- 2) o botão «▦ QR» nas fichas
function qrBotoes() {
  const d = document.getElementById('dlg');
  if (!d || !d.open || d.querySelector('.qr-btn')) return;
  const rel = d.querySelector('[data-eq="rel"][data-x]'); // ficha de equipamento (Máquinas)
  if (rel) return rel.insertAdjacentHTML('afterend', `<button type="button" class="s qr-btn" data-qr="equip" data-id="${rel.dataset.x}" title="Código QR deste equipamento: ao ler, abre esta ficha">▦ QR</button>`);
  const pdf = d.querySelector('.rm-fim a[href*="/api/rmm/equipamentos/"]'); // ficha de RMM
  const m = pdf && /equipamentos\/(\d+)\/ficha\.pdf/.exec(pdf.getAttribute('href'));
  if (m) pdf.insertAdjacentHTML('afterend', `<button type="button" class="s qr-btn" data-qr="rmm" data-id="${m[1]}" title="Código QR deste RMM: ao ler, abre esta ficha">▦ QR</button>`);
}
let qrAgendado = false;
new MutationObserver(() => {
  if (qrAgendado) return;
  qrAgendado = true;
  requestAnimationFrame(() => {
    qrAgendado = false;
    qrBotoes();
  });
}).observe(document.body, { childList: true, subtree: true });

/** Etiqueta simples (usada quando ainda não há nenhuma etiqueta desenhada nos Relatórios). */
function qrImprimirSimples(url, r) {
  const f = document.createElement('iframe');
  f.style.cssText = 'position:fixed;width:0;height:0;border:0;left:-99px';
  f.srcdoc = `<html><body style="font-family:Arial,sans-serif;text-align:center;margin:12mm"><div style="display:inline-block;border:1px solid #000;padding:6mm 8mm"><div style="width:42mm;height:42mm;margin:0 auto">${qrSvg(url, 160, 160)}</div><div style="font-size:16pt;font-weight:700;margin-top:3mm">${e(r.cod)}</div><div style="font-size:10pt;max-width:60mm">${e(r.desc)}</div></div></body></html>`;
  f.onload = () => {
    f.contentWindow.focus();
    f.contentWindow.print();
    setTimeout(() => f.remove(), 2000);
  };
  document.body.appendChild(f);
}

// ---- 3) a janela com o código
function qrRotulo(tipo, id) {
  if (tipo === 'equip') {
    const m = typeof eqEq === 'function' && EQ ? eqEq(id) : null;
    return m ? { cod: m.cod, desc: m.desc } : { cod: '#' + id, desc: '' };
  }
  const x = typeof rmS !== 'undefined' && rmS.d ? rmS.d.equipamentos.find(z => z.id === id) : null;
  return x ? { cod: x.codigo, desc: x.designacao } : { cod: '#' + id, desc: '' };
}
async function qrJanela(tipo, id) {
  await qrNomePc();
  const url = QR_LIG(tipo, id),
    r = qrRotulo(tipo, id);
  let dlg = document.getElementById('dlg-qr');
  if (!dlg) {
    dlg = document.createElement('dialog');
    dlg.id = 'dlg-qr';
    document.body.appendChild(dlg);
  }
  dlg.innerHTML = `<h2 style="margin-top:0">▦ QR · ${e(r.cod)}</h2><p class="note">${e(r.desc)}</p>
<div class="qr-caixa">${qrSvg(url, 240, 240)}</div>
<p class="note qr-url">${e(url)}</p>
<p class="note">Ao ler este código com o telemóvel, abre-se o programa neste endereço (nome do computador do servidor): o telemóvel tem de estar na mesma rede e a pessoa tem de iniciar sessão.</p>
<div class="bar"><button class="p" id="qr-imp">Imprimir etiqueta</button><button class="s" id="qr-cp">Copiar ligação</button><button class="s" id="qr-x">Fechar</button></div>`;
  dlg.querySelector('#qr-x').onclick = () => dlg.close();
  dlg.querySelector('#qr-cp').onclick = () => navigator.clipboard.writeText(url).then(() => toast('Ligação copiada.'), () => toast('Não foi possível copiar.', 'erro'));
  dlg.querySelector('#qr-imp').onclick = async () => {
    // 1.º: as etiquetas que a equipa desenhou (Relatórios › etiquetas, com o QR «Ligação ao programa»); sem nenhuma, usa a etiqueta simples
    dlg.close();
    let usou = false;
    try {
      usou = await rptImprimirSel(tipo === 'rmm' ? 'rmm' : 'maq', tipo === 'rmm' ? 'rmm_equip' : 'equipamentos', [id], 'etiqueta');
    } catch (x) {}
    if (!usou) qrImprimirSimples(url, r);
  };
  dlg.showModal();
}
document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-qr]');
  if (b) qrJanela(b.dataset.qr, +b.dataset.id);
});

// ---- 4) «▦ Ler QR»: lê um QR com a câmara (ou um código escrito/colado, ou de um leitor USB) e abre a ficha
// INTERRUPTOR: o leitor de QR está guardado mas desligado (decisão de 2026-12-02). Para voltar a oferecer o botão «▦ Ler QR»
// nas listas de RMM e de equipamentos, basta pôr true (ou ligar a uma definição no futuro). Tudo o resto do leitor continua aqui.
let QR_LEITOR_ATIVO = false;
const qrLeitorBotao = () => !QR_LEITOR_ATIVO ? '' : '<button class="s" data-qrl="1" title="Ler o QR de uma etiqueta com a câmara e abrir a ficha">▦ Ler QR</button>';
/** O que o código diz: {tipo, id} (ligação do programa), {tipo, cod} (código «SGQ:R:…» / «SGQ:E:…») ou null. */
function qrInterpretar(texto) {
  const t = String(texto || '').trim();
  let m = /#qr=(equip|rmm):(\d+)/.exec(t);
  if (m) return { tipo: m[1], id: +m[2] };
  m = /^SGQ:([RE]):(.+)$/.exec(t);
  if (m) return { tipo: m[1] === 'R' ? 'rmm' : 'equip', cod: m[2].trim() };
  return null;
}
async function qrAbrirCodigo(texto) {
  const r = qrInterpretar(texto);
  if (!r) return toast('Este código não é de um equipamento nem de um RMM do SGQ.', 'erro');
  let id = r.id;
  if (id == null) {
    if (r.tipo === 'rmm') {
      const g = await rmGet('/api/rmm/dados');
      id = (g.equipamentos.find(x => x.codigo === r.cod) || {}).id;
    } else {
      if (!EQ || EQ.erro) await carregarEqu();
      id = ((EQ && EQ.equipamentos) || []).find(x => x.cod === r.cod)?.id;
    }
    if (id == null) return toast('Não encontrei «' + r.cod + '». Pode ter sido apagado.', 'erro');
  }
  await qrAbrir(r.tipo, id);
}
let QRL = null;
function qrLerParar() {
  if (QRL) {
    QRL.parar = true;
    QRL.stream && QRL.stream.getTracks().forEach(t => t.stop());
    QRL = null;
  }
  const c = document.getElementById('qrl-cam');
  if (c) c.innerHTML = '';
}
/** Porque é que a câmara pode não estar disponível, em linguagem simples. */
function qrCamaraMotivo() {
  if (!window.isSecureContext) return 'O navegador só deixa usar a câmara dentro de uma página https (ou no próprio computador). Este endereço é http, por isso a câmara fica bloqueada.';
  if (!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia)) return 'Este navegador não deixa a página usar a câmara.';
  if (!('BarcodeDetector' in window)) return 'Este navegador não sabe ler códigos QR dentro da página (acontece, por exemplo, no Safari do iPhone).';
  return '';
}
function qrLeitor() {
  let dlg = document.getElementById('dlg-qrl');
  if (!dlg) {
    dlg = document.createElement('dialog');
    dlg.id = 'dlg-qrl';
    document.body.appendChild(dlg);
  }
  const motivo = qrCamaraMotivo(),
    foto = 'BarcodeDetector' in window;
  dlg.innerHTML = `<h2 style="margin-top:0">▦ Ler QR</h2>
<p class="note">Aponte a câmara ao QR da etiqueta: a ficha abre sozinha.</p>
<div id="qrl-cam" class="qr-caixa"></div>
<div class="bar" style="margin:8px 0">${motivo ? '' : '<button class="p" id="qrl-ligar">📷 Usar a câmara</button>'}${foto ? '<label class="s so-toque">📸 Fotografar o QR<input type="file" accept="image/*" capture="environment" id="qrl-foto" hidden></label>' : ''}</div>
${motivo ? `<p class="note" id="qrl-motivo">${e(motivo)} Pode usar a câmara normal do telemóvel: ao ler o QR, abre-se o programa na ficha.</p>` : ''}
<label class="w">Ou escreva/cole o código (também serve um leitor USB ou Bluetooth)<input id="qrl-txt" autocomplete="off" placeholder="http://…#qr=… ou SGQ:R:código"></label>
<div class="bar"><button class="p" id="qrl-ok">Abrir</button><button class="s" id="qrl-x">Fechar</button></div>`;
  const fecha = () => {
    qrLerParar();
    dlg.close();
  };
  const abrir = async v => {
    if (!v) return;
    fecha();
    try {
      await qrAbrirCodigo(v);
    } catch (x) {
      toast(x.message || String(x), 'erro');
    }
  };
  dlg.querySelector('#qrl-x').onclick = fecha;
  dlg.addEventListener('close', qrLerParar, { once: true });
  dlg.querySelector('#qrl-ok').onclick = () => abrir(dlg.querySelector('#qrl-txt').value.trim());
  dlg.querySelector('#qrl-txt').addEventListener('keydown', ev => ev.key === 'Enter' && (ev.preventDefault(), abrir(ev.target.value.trim())));
  const ligar = dlg.querySelector('#qrl-ligar');
  if (ligar)
    ligar.onclick = async () => {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } }),
          v = document.createElement('video');
        v.srcObject = stream;
        v.setAttribute('playsinline', '');
        v.style.cssText = 'width:100%;max-height:300px;border-radius:8px;background:#000';
        const caixa = dlg.querySelector('#qrl-cam');
        caixa.innerHTML = '';
        caixa.appendChild(v);
        await v.play();
        QRL = { stream, parar: false };
        const cam = QRL,
          det = new BarcodeDetector({ formats: ['qr_code'] });
        const volta = async () => {
          if (cam.parar) return;
          try {
            const r = await det.detect(v);
            if (r.length) return abrir(r[0].rawValue);
          } catch (x) {}
          setTimeout(volta, 300);
        };
        volta();
      } catch (x) {
        dlg.querySelector('#qrl-cam').innerHTML = `<p class="bad">Não foi possível usar a câmara: ${e(x.message)}. Verifique se deu permissão ao navegador.</p>`;
      }
    };
  const fo = dlg.querySelector('#qrl-foto');
  if (fo)
    fo.onchange = async () => {
      const f = fo.files && fo.files[0];
      if (!f) return;
      try {
        const r = await new BarcodeDetector({ formats: ['qr_code'] }).detect(await createImageBitmap(f));
        if (r.length) return abrir(r[0].rawValue);
        toast('Não consegui ler um QR nessa foto. Tente de mais perto e com boa luz.', 'erro');
      } catch (x) {
        toast('Não foi possível ler a foto: ' + (x.message || x), 'erro');
      }
    };
  dlg.showModal();
  setTimeout(() => dlg.querySelector('#qrl-txt').focus(), 50);
}
document.addEventListener('click', ev => {
  if (QR_LEITOR_ATIVO && ev.target.closest('[data-qrl]')) qrLeitor();
});
