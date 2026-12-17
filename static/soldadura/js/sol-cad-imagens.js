/* build:3 */
/* Soldadura › Administração › Cadastro de imagens.
   As imagens (o desenho da posição e do tipo de soldadura) existem aqui uma só vez e cada certificado liga-se às que usa
   (ficha do certificado › Qualificação). Servem também de filtro nas listas de certificados, como o número de processo. */
const solImgNome = n => String(n || '').replace(/\.[^.]+$/, '');
const solImgUrl = (id, mini) => '/api/sol/imagens/' + id + (mini ? '?mini=1' : '');
const solImgTam = b => (b >= 1048576 ? (b / 1048576).toFixed(1).replace('.', ',') + ' MB' : Math.max(1, Math.round(b / 1024)) + ' KB');

LP.criar({
  id: 'sol_im', pg: 'solim', nome: 'Soldadura_cadastro_imagens', un: 'imagens', un1: 'imagem', fixa: 'nome', busca: 'Pesquisar (nome ou descrição da imagem…)',
  chave: x => x.id,
  pesq: x => solPesq(x.nome, x.desc, x.por),
  linha: x => `data-sol="imEd" data-id="${x.id}"`,
  base: () => (solS.d && solS.d.imagens) || [],
  ordem: L => L.sort((a, b) => a.nome.localeCompare(b.nome, 'pt', { numeric: true })),
  pilulas: [
    ['t', 'Todas', () => true],
    ['u', 'Em uso', x => x.uso > 0],
    ['s', 'Sem uso', x => !x.uso]
  ],
  colunas: {
    img: { rot: 'Imagem', v: x => x.nome, cel: x => `<img class="sol-cth sol-cth-g" loading="lazy" src="${solImgUrl(x.id, true)}" alt="${e(x.nome)}">` },
    nome: { rot: 'Nome', v: x => x.nome, cel: x => `<b>${e(solImgNome(x.nome))}</b><small>${e(x.nome)}</small>` },
    desc: { rot: 'Descrição', v: x => x.desc, cel: x => e(x.desc || '') },
    uso: { rot: 'Certificados que a usam', v: x => x.uso, cel: x => (x.uso ? x.uso : '<span class="note">nenhum</span>') },
    tam: { rot: 'Tamanho', v: x => x.tamanho, cel: x => solImgTam(x.tamanho) },
    reg: { rot: 'Adicionada', v: x => x.em, cel: x => `${fmt(x.em)}<small>${e(x.por)}</small>` },
    acoes: {
      rot: 'Ações',
      acao: true,
      cel: x => `<a class="s" href="${solImgUrl(x.id)}" target="_blank" rel="noopener">Ver</a>${solEd() ? ` <button class="s" data-sol="imEd" data-id="${x.id}">Editar</button>` : ''}${solApagar() ? ` <button class="s perigo" data-sol="imApagar" data-id="${x.id}">Apagar</button>` : ''}`
    }
  },
  defeito: ['img', 'nome', 'desc', 'uso', 'tam', 'reg', 'acoes']
});

/** Corpo da aba «Cadastro de imagens» (chamado por solAdmin). */
function solAdImagens() {
  if (!solS.d) {
    if (!solS.carregando) solCarregar();
    return '<div class="sol-vazio">A carregar…</div>';
  }
  return LP.corpo('sol_im');
}
/** «Adicionar imagem»: escolhe-se o ficheiro, dá-se o nome (e, se quiser, uma descrição) e a imagem entra no cadastro. */
solA.imNova = () => {
  solDlg(
    `<h2>Adicionar imagem ao cadastro</h2>
    <div class="f" id="sol-fin"><label class="w">Imagem *<input type="file" id="sol-im-f" accept="image/png,image/jpeg,image/gif,image/webp,image/bmp" data-solc="imFic"></label>
    <div class="sol-imgv" id="sol-im-pv"><span class="note">A pré-visualização aparece aqui.</span></div>
    <label class="w">Nome *<input data-f="nome" autocomplete="off" placeholder="Ex.: EPS 40 - Canto multipasse PB"></label>
    <label class="w">Descrição<input data-f="desc" autocomplete="off" placeholder="Opcional"></label></div>
    <p class="note">PNG, JPG, GIF, WebP ou BMP, até 10 MB. O nome é o que aparece nas listas e no filtro «Todas as imagens».</p>
    <div class="bar sol-fim"><button class="p" data-sol="imNovaOk">Adicionar</button><span class="sp"></span><button class="s" data-sol="fechar">Cancelar</button></div>`
  );
};
solC.imFic = t => {
  const f = t.files[0],
    pv = $('#sol-im-pv'),
    nome = document.querySelector('#sol-fin [data-f=nome]');
  if (!f) {
    pv.innerHTML = '<span class="note">A pré-visualização aparece aqui.</span>';
    return;
  }
  pv.innerHTML = `<img alt="" src="${URL.createObjectURL(f)}">`;
  if (!nome.value.trim()) nome.value = f.name.replace(/\.[^.]+$/, ''); // sugere o nome do ficheiro; pode mudar-se
};
solA.imNovaOk = async () => {
  const f = $('#sol-im-f').files[0],
    o = solLer('#sol-fin');
  if (!f) throw new Error('Escolha a imagem.');
  if (!o.nome.trim()) throw new Error('Indique o nome da imagem.');
  if (f.size > 10 * 1048576) throw new Error('A imagem é grande demais (máximo 10 MB).');
  await api('/api/sol/imagens?nome=' + encodeURIComponent(o.nome.trim()) + '&tipo=' + encodeURIComponent(f.type || '') + '&desc=' + encodeURIComponent(o.desc || ''), { method: 'POST', body: f });
  toast('Imagem «' + o.nome.trim() + '» adicionada ao cadastro.', 'ok');
  solFechar();
  await solRecarregar();
};
solA.imEd = d => {
  const x = solS.d.imagens.find(z => z.id === +d.id);
  if (!x) return;
  const ed = solEd();
  solDlg(
    `<h2>Imagem do cadastro</h2>
    <div class="sol-imgv"><a href="${solImgUrl(x.id)}" target="_blank" rel="noopener" title="Abrir em tamanho real"><img src="${solImgUrl(x.id)}" alt="${e(x.nome)}"></a></div>
    <div class="f" id="sol-fim"><label class="w">Nome *<input data-f="nome" value="${e(x.nome)}"${ed ? '' : ' disabled'}></label>
    <label class="w">Descrição<input data-f="desc" value="${e(x.desc)}" placeholder="Ex.: Canto, multipasse, posição PB"${ed ? '' : ' disabled'}></label></div>
    <p class="note">${x.uso ? 'Usada por ' + x.uso + ' certificado' + (x.uso === 1 ? '' : 's') + '.' : 'Nenhum certificado usa esta imagem.'} Adicionada em ${e(fmt(x.em))} por ${e(x.por)} · ${solImgTam(x.tamanho)}.</p>
    <div class="bar sol-fim">${ed ? `<button class="p" data-sol="imGuardar" data-id="${x.id}">Guardar</button>` : ''}${solApagar() ? `<button class="s perigo" data-sol="imApagar" data-id="${x.id}">Apagar</button>` : ''}<span class="sp"></span><button class="s" data-sol="fechar">Fechar</button></div>`
  );
};
solA.imGuardar = async d => {
  const o = solLer('#sol-fim');
  await solEnviar('PUT', '/api/sol/imagens/' + d.id, o);
  toast('Imagem guardada.', 'ok');
  solFechar();
  await solRecarregar();
};
solA.imApagar = async d => {
  const x = solS.d.imagens.find(z => z.id === +d.id);
  if (!x) return;
  if (x.uso) throw new Error('A imagem «' + x.nome + '» está em uso por ' + x.uso + ' certificado' + (x.uso === 1 ? '' : 's') + '. Retire-a desses certificados antes de a apagar.');
  if (!(await confirmar('Apagar a imagem «' + x.nome + '»? Vai para a Reciclagem e pode ser restaurada.', { ok: 'Apagar' }))) return;
  await api('/api/sol/imagens/' + x.id, { method: 'DELETE' });
  toast('Imagem enviada para a Reciclagem.', 'ok');
  solFechar();
  await solRecarregar();
};
