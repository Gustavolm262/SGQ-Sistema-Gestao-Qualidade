/* build:8 */
/* =====================================================================
   NC — Configuração: tipos de registo, listas de opções, campos (ordem, obrigatório, em que tipos aparecem, campos novos) e importação.
   A configuração edita-se num rascunho (ncS.cfg) e só vai para o servidor ao clicar em «Guardar configuração».
   Quem não tem «Pode editar» em Configuração vê tudo mas não altera; a importação exige a opção «importar registos».
   ===================================================================== */

ncS.cfgSec = ''; // fase mostrada na lista de campos ('' = todas)
ncS.cfgLista = 'ident';
ncS.cfgSujo = false;
const ncCopia = o => JSON.parse(JSON.stringify(o));
const ncRasc = () => ncS.cfg || (ncS.cfg = ncCopia({ tipos: ncCfg().tipos, listas: ncCfg().listas, campos: ncCfg().campos }));
const ncSubs = () => [['tipos', 'Tipos de registo'], ['listas', 'Listas de opções'], ['campos', 'Campos e fases'], ...(ncPodeImportar() ? [['importar', 'Importar registos']] : []), ...(podeVerCfg('lixeira') ? [['lixeira', 'Reciclagem']] : [])];

function ncCfgV() {
  const sub = ncSubs().some(s => s[0] === ncS.cfgSub) ? ncS.cfgSub : 'tipos';
  const ed = ncCfgEd(),
    barra = ed && sub !== 'importar' && sub !== 'lixeira' ? `<button class="s" data-nc="cfgDescartar"${ncS.cfgSujo ? '' : ' disabled'}>Descartar alterações</button><button class="p" data-nc="cfgGravar"${ncS.cfgSujo ? '' : ' disabled'}>Guardar configuração</button>` : '';
  const corpo = sub === 'tipos' ? ncCfgTipos() : sub === 'listas' ? ncCfgListas() : sub === 'campos' ? ncCfgCampos() : sub === 'lixeira' ? vLix() : ncImpV();
  return modelo('nc/cfg', {
    cabecalho: ncCab('Administração', 'Tipos de registo, listas de opções, campos das fichas e Reciclagem (registos apagados, que se podem restaurar). As alterações valem para todos os utilizadores.', barra),
    abas: ncSubs().map(([k, t]) => `<button role="tab" aria-selected="${k === sub}" data-nc="cfgSub" data-k="${k}">${t}</button>`).join(''),
    aviso: !ed && sub !== 'importar' && sub !== 'lixeira' ? '<p class="nc-aviso">🔒 Só tem acesso de consulta à configuração.</p>' : '',
    corpo
  });
}
ncA.cfgSub = d => {
  ncS.cfgSub = d.k;
  if (d.k === 'lixeira') (LX_SEC = 'nc'), (LIX = null); // a Reciclagem volta a pedir os dados ao servidor, só das NC
  render();
};
const ncMarcar = () => {
  if (!ncS.cfgSujo) {
    ncS.cfgSujo = true;
    document.querySelectorAll('[data-nc=cfgGravar],[data-nc=cfgDescartar]').forEach(b => (b.disabled = false));
  }
};
ncA.cfgDescartar = async () => {
  if (!(await confirmar('Descartar as alterações que ainda não guardou?', { ok: 'Descartar' }))) return;
  ncS.cfg = null;
  ncS.cfgSujo = false;
  render();
};
ncA.cfgGravar = async () => {
  const R = ncRasc();
  if (R.campos.some(x => !String(x.l || '').trim())) return toast('Todos os campos precisam de um nome.', 'erro');
  for (const [k, vals] of Object.entries(R.listas)) {
    const rep = ncRepetidas(vals);
    if (rep.size) {
      ncS.cfgLista = k;
      render();
      return toast(`Há opções repetidas em «${ncCfg().nomesListas[k]}»: tire ou mude o nome das que estão a vermelho.`, 'erro');
    }
    R.listas[k] = vals.map(v => String(v).trim()).filter(Boolean); // linhas por preencher não se guardam
  }
  const corpo = {
    tipos: R.tipos.map(t => ({ id: t.id ?? null, nome: t.nome, categoria: t.categoria, ativo: t.ativo })),
    listas: R.listas,
    campos: R.campos.map(x => ({ id: x.id ?? null, l: x.l, o: x.o, tp: x.tp, t: x.t, s: x.s }))
  };
  const r = await ncEnviar('PUT', '/api/nc/config', corpo);
  ncS.d.config = r.config;
  ncS.cfg = null;
  ncS.cfgSujo = false;
  toast('Configuração guardada.', 'ok');
  ncCarregar(true);
  render();
};

// ---------------------------------------------------------------- tipos
function ncCfgTipos() {
  const R = ncRasc(),
    d = ncCfgEd() ? '' : ' disabled',
    cats = Object.entries(ncCfg().categorias);
  const linha = (t, i) => `<tr><td><input data-nci="cTipo" data-i="${i}" data-k="nome" value="${e(t.nome)}" maxlength="60" aria-label="Nome do tipo"${d}></td><td><select data-nci="cTipo" data-i="${i}" data-k="categoria" aria-label="Categoria"${t.id != null ? ' disabled' : d}>${ncOpts(cats, t.categoria)}</select></td><td><input type="checkbox" data-nci="cTipo" data-i="${i}" data-k="ativo"${t.ativo ? ' checked' : ''} aria-label="Ativo"${d}></td><td>${t.usos || 0}</td><td>${d || (t.usos && t.id != null) ? '' : `<button class="s" data-nc="cTipoDel" data-i="${i}" title="Remover este tipo">🗑</button>`}</td></tr>`;
  return modelo('nc/cfg-tipos', {
    linhas: R.tipos.map(linha).join(''),
    novo: d ? '' : '<div class="bar"><button class="s" data-nc="cTipoAdd">＋ Novo tipo de registo</button></div>'
  });
}
ncI.cTipo = t => {
  const x = ncRasc().tipos[+t.dataset.i],
    k = t.dataset.k,
    antes = x.nome;
  x[k] = t.type === 'checkbox' ? t.checked : t.value;
  if (k === 'nome' && x.id != null)
    // os campos limitados a este tipo acompanham o novo nome
    ncRasc().campos.forEach(c => (c.tp = c.tp.map(n => (n === antes ? x.nome : n))));
  ncMarcar();
};
/** Mostra e põe o cursor no campo indicado (o botão de criar está por cima da lista, por isso o item novo, no fim, é levado à vista). */
const ncVerNovo = (seletor, valor) => {
  // espera o fim do redesenho: o render() repõe a rolagem anterior e anularia o efeito se fosse imediato
  setTimeout(() => {
    const todos = [...document.querySelectorAll(seletor)].filter(i => valor === undefined || i.value === valor),
      novo = todos[todos.length - 1];
    if (novo) (novo.scrollIntoView({ block: 'center' }), novo.focus({ preventScroll: true }));
  }, 80);
};
ncA.cTipoAdd = () => {
  if (ncRasc().tipos.some(t => !String(t.nome).trim())) return ncVerNovo('input[data-nci=cTipo][data-k=nome]'); // já há um tipo por preencher
  ncRasc().tipos.push({ id: null, nome: '', categoria: 'nc', ativo: true, usos: 0 });
  ncMarcar();
  render();
  ncVerNovo('input[data-nci=cTipo][data-k=nome]');
};
ncA.cTipoDel = d => {
  const R = ncRasc(),
    t = R.tipos[+d.i];
  R.tipos.splice(+d.i, 1);
  R.campos.forEach(c => (c.tp = c.tp.filter(n => n !== t.nome)));
  ncMarcar();
  render();
};

// ---------------------------------------------------------------- listas
const NC_LISTA_MAX = 200; // o servidor também limita a 200 opções por lista
const ncNorm = v => String(v || '').trim().toLowerCase();
/** Opções repetidas (sem contar maiúsculas/minúsculas nem espaços): devolve o conjunto das que aparecem mais de uma vez. */
const ncRepetidas = vals => {
  const vistas = new Set(),
    rep = new Set();
  vals.forEach(v => {
    const n = ncNorm(v);
    if (n) (vistas.has(n) ? rep : vistas).add(n);
  });
  return rep;
};
const ncUsoTxt = n => (n ? `<b>${n}</b> registo${n === 1 ? '' : 's'}` : '<span class="nc-sem">sem uso</span>');

function ncCfgListas() {
  const R = ncRasc(),
    nomes = ncCfg().nomesListas,
    l = nomes[ncS.cfgLista] ? ncS.cfgLista : Object.keys(nomes)[0],
    ed = ncCfgEd(),
    vals = R.listas[l] || [],
    usos = (ncCfg().usosListas || {})[l] || {},
    rep = ncRepetidas(vals),
    n = vals.length;
  const botoes = i =>
    ed
      ? `<button class="s" data-nc="cLinhaMov" data-l="${l}" data-i="${i}" data-d="-1" title="Subir" aria-label="Subir"${i === 0 ? ' disabled' : ''}>▲</button><button class="s" data-nc="cLinhaMov" data-l="${l}" data-i="${i}" data-d="1" title="Descer" aria-label="Descer"${i === n - 1 ? ' disabled' : ''}>▼</button><button class="s" data-nc="cLinhaDel" data-l="${l}" data-i="${i}" title="Tirar a opção" aria-label="Tirar a opção">✕</button>`
      : '';
  return modelo('nc/cfg-listas', {
    opcoesLista: ncOpts(Object.entries(nomes), l),
    nOpcoes: n === 1 ? '1 opção' : n + ' opções',
    linhas: vals.length
      ? vals.map((v, i) => modelo('nc/cfg-lista-linha', { posicao: i + 1, valor: v, lista: l, indice: i, desativar: ed ? '' : ' disabled', classe: rep.has(ncNorm(v)) ? ' nc-dup' : '', uso: ncUsoTxt(usos[v] || 0), botoes: botoes(i) })).join('')
      : '<p class="note">Esta lista ainda não tem opções.</p>',
    acrescentar: ed ? `<button class="s" data-nc="cLinhaAdd" data-l="${l}"${n >= NC_LISTA_MAX ? ' disabled' : ''}>+ Acrescentar opção</button>${n >= NC_LISTA_MAX ? ` <span class="note">Máximo de ${NC_LISTA_MAX} opções.</span>` : ''}` : ''
  });
}
ncC.cfgLista = t => {
  ncS.cfgLista = t.value;
  render();
};
/** Ao escrever numa opção: guarda no rascunho e assinala já as repetidas e o n.º de registos que a usam. */
ncI.cLinha = t => {
  const l = t.dataset.l,
    vals = ncRasc().listas[l],
    usos = (ncCfg().usosListas || {})[l] || {};
  vals[+t.dataset.i] = t.value;
  ncMarcar();
  const rep = ncRepetidas(vals);
  document.querySelectorAll('.nc-lrow .nc-lin').forEach((inp, k) => {
    inp.classList.toggle('nc-dup', rep.has(ncNorm(vals[k])));
    const uso = inp.parentNode.querySelector('.nc-luso');
    if (uso) uso.innerHTML = ncUsoTxt(usos[vals[k]] || 0);
  });
};
ncA.cLinhaMov = d => {
  const v = ncRasc().listas[d.l],
    i = +d.i,
    j = i + +d.d;
  if (j < 0 || j >= v.length) return;
  [v[i], v[j]] = [v[j], v[i]];
  ncMarcar();
  render();
};
ncA.cLinhaDel = async d => {
  const v = ncRasc().listas[d.l],
    i = +d.i,
    n = ((ncCfg().usosListas || {})[d.l] || {})[v[i]] || 0;
  if (n && !(await confirmar(`A opção «${v[i]}» está em uso em ${n} registo${n === 1 ? '' : 's'}. Se a tirar, esses registos mantêm o valor, mas deixa de se poder escolher. Tirar mesmo? (Só vale depois de guardar a configuração.)`, { ok: 'Tirar' }))) return;
  v.splice(i, 1);
  ncMarcar();
  render();
};
ncA.cLinhaAdd = d => {
  const v = ncRasc().listas[d.l];
  if (v.length >= NC_LISTA_MAX) return toast(`Máximo de ${NC_LISTA_MAX} opções por lista.`, 'erro');
  if (v.some(x => !String(x).trim())) return ncVerNovo('.nc-lrow .nc-lin'); // já há uma linha por preencher
  v.push('');
  ncMarcar();
  render();
  ncVerNovo('.nc-lrow .nc-lin');
};

// ---------------------------------------------------------------- campos
function ncCfgCampos() {
  const R = ncRasc(),
    d = ncCfgEd() ? '' : ' disabled',
    fases = ncCfg().seccoes,
    lista = R.campos.map((x, i) => [x, i]).filter(([x]) => !ncS.cfgSec || x.s === ncS.cfgSec),
    tipos = R.tipos.filter(t => t.nome);
  const tp = (x, i) => tipos.map(t => `<label class="nc-ck" title="${e(t.nome)}"><input type="checkbox" data-ncc="cCampoTp" data-i="${i}" data-n="${e(t.nome)}"${!x.tp.length || x.tp.includes(t.nome) ? ' checked' : ''}${d || (!x.g && ['ref', 'tipo'].includes(x.k) ? ' disabled' : '')}> ${e(t.nome)}</label>`).join('');
  const linha = ([x, i]) => `<tr><td class="nc-mov">${d ? '' : `<button class="s" data-nc="cCampoMov" data-i="${i}" data-d="-1" title="Subir" aria-label="Subir">▲</button><button class="s" data-nc="cCampoMov" data-i="${i}" data-d="1" title="Descer" aria-label="Descer">▼</button>`}</td><td><input data-nci="cCampo" data-i="${i}" data-k="l" value="${e(x.l)}" maxlength="80" aria-label="Nome do campo"${d}></td><td>${e(x.s)}${x.g ? `<div class="note">${x.g === 'causa' ? 'em cada causa' : 'em cada ação'}</div>` : ''}</td><td class="note">${e({ t: 'Texto', a: 'Texto longo', d: 'Data', n: 'Número' }[x.t] || (x.t.startsWith('s:') ? 'Escolha numa lista' : x.t.startsWith('m:') ? 'Várias escolhas' : x.t))}</td><td><input type="checkbox" data-nci="cCampo" data-i="${i}" data-k="o"${x.o ? ' checked' : ''} aria-label="Obrigatório"${d}></td><td class="nc-tps">${tp(x, i)}</td><td>${!x.sis && !d ? `<button class="s" data-nc="cCampoDel" data-i="${i}" title="Apagar este campo (apaga também o que foi escrito nele)">🗑</button>` : ''}</td></tr>`;
  return modelo('nc/cfg-campos', {
    opcoesFase: ncOpts(fases, ncS.cfgSec, 'Todas as fases'),
    linhas: lista.map(linha).join(''),
    novo: d ? '' : modelo('nc/cfg-campo-novo', {
      opcoesTipo: ncOpts([['t', 'Texto'], ['a', 'Texto longo'], ['d', 'Data'], ['n', 'Número']], 't'),
      opcoesFase: ncOpts(fases.filter(f => !ncCfg().seccoesLista[f]), 'Identificação')
    })
  });
}
ncC.cfgSec = t => {
  ncS.cfgSec = t.value;
  render();
};
ncI.cCampo = t => {
  const x = ncRasc().campos[+t.dataset.i];
  x[t.dataset.k] = t.type === 'checkbox' ? t.checked : t.value;
  ncMarcar();
};
ncC.cCampoTp = t => {
  const x = ncRasc().campos[+t.dataset.i],
    nomes = ncRasc().tipos.filter(y => y.nome).map(y => y.nome),
    atual = x.tp.length ? x.tp : nomes,
    novo = t.checked ? [...new Set([...atual, t.dataset.n])] : atual.filter(n => n !== t.dataset.n);
  if (!novo.length) {
    t.checked = true;
    return toast('O campo tem de aparecer em pelo menos um tipo de registo.', 'erro');
  }
  x.tp = novo.length === nomes.length ? [] : nomes.filter(n => novo.includes(n));
  ncMarcar();
};
ncA.cCampoMov = d => {
  const R = ncRasc(),
    i = +d.i,
    s = R.campos[i].s,
    passo = +d.d;
  let j = i + passo;
  while (j >= 0 && j < R.campos.length && R.campos[j].s !== s) j += passo; // só troca com vizinhos da mesma fase
  if (j < 0 || j >= R.campos.length) return;
  [R.campos[i], R.campos[j]] = [R.campos[j], R.campos[i]];
  ncMarcar();
  render();
};
ncA.cCampoDel = async d => {
  if (!(await confirmar('Apagar este campo? O que foi escrito nele nos registos também se apaga (só depois de guardar a configuração).', { ok: 'Apagar' }))) return;
  ncRasc().campos.splice(+d.i, 1);
  ncMarcar();
  render();
};
ncA.cCampoAdd = () => {
  const nome = $('#nc-cn').value.trim();
  if (!nome) return toast('Indique o nome do novo campo.', 'erro');
  const fase = $('#nc-cs').value;
  ncRasc().campos.push({ id: null, k: '', l: nome, t: $('#nc-ct').value, s: fase, g: '', o: false, sis: false, tp: [] });
  if (ncS.cfgSec && ncS.cfgSec !== fase) ncS.cfgSec = fase; // mostra a fase do campo novo, para ele se ver logo
  ncMarcar();
  render();
  ncVerNovo('input[data-nci=cCampo][data-k=l]', nome);
  toast('Campo «' + nome + '» criado (ainda por guardar).', 'ok');
};

// ---------------------------------------------------------------- importação
function ncImpV() {
  const I = ncS.imp,
    p = I && I.previa;
  const botaoTodos = p && p.existentes ? `<button class="s perigo" data-nc="impFazer" data-modo="todos" title="Os registos que já existem são substituídos pelos do ficheiro">Importar todos (substitui ${p.existentes} existentes)</button>` : '';
  return modelo('nc/cfg-importar', {
    estado: (I && I.ocupado ? '<p class="note">A ler o ficheiro…</p>' : '') + (I && I.erro ? `<p class="nc-aviso">${e(I.erro)}</p>` : ''),
    previa: p
      ? modelo('nc/cfg-importar-previa', {
          nome: I.nome,
          total: p.total,
          novos: p.novos,
          existentes: p.existentes,
          porTipo: Object.entries(p.porTipo).map(([t, n]) => `<b>${e(t)}</b> ${n}`).join(' · ') || '—',
          tiposNovos: p.tiposNovos.length ? ` Tipos que vão ser criados: <b>${p.tiposNovos.map(e).join(', ')}</b>.` : '',
          configuracao: p.comConfiguracao ? ' O ficheiro traz também a configuração (listas e campos), que será juntada à atual.' : '',
          exemplos: p.exemplo.map(x => `<tr><td class="nc-cod">${e(x.ref)}</td><td>${e(x.tipo)}</td><td>${e(x.descricao)}</td></tr>`).join(''),
          soNovos: p.novos ? '' : ' disabled',
          botaoTodos
        })
      : '',
    feito: I && I.feito ? `<div class="nc-ok">✔ Importação concluída: ${I.feito.criados} registo(s) criado(s)${I.feito.atualizados ? `, ${I.feito.atualizados} atualizado(s)` : ''}${I.feito.ignorados ? `, ${I.feito.ignorados} ignorado(s) por já existirem` : ''}.${I.feito.datasCorrigidas ? ` ${I.feito.datasCorrigidas} data(s) do ficheiro eram inválidas (por exemplo, 31 de setembro) e foram corrigidas para o último dia do mês ou apagadas.` : ''}${I.feito.decisoesAjustadas ? ` ${I.feito.decisoesAjustadas} decisão(ões) de eficácia fora de «Eficaz / Não Eficaz» foram ajustadas (o texto original ficou na justificação).` : ''}</div>` : ''
  });
}
ncC.impFicheiro = async t => {
  const f = t.files[0];
  if (!f) return;
  ncS.imp = { nome: f.name, ficheiro: f, ocupado: true };
  render();
  try {
    ncS.imp.previa = await (await api('/api/nc/importar/previa', { method: 'POST', body: f })).json();
  } catch (x) {
    ncS.imp.erro = x.message;
  }
  ncS.imp.ocupado = false;
  render();
};
ncA.impCancelar = () => {
  ncS.imp = null;
  render();
};
ncA.impFazer = async d => {
  const I = ncS.imp,
    todos = d.modo === 'todos';
  if (todos && !(await confirmar('Os registos que já existem serão substituídos pelos do ficheiro. Continuar?', { ok: 'Substituir' }))) return;
  I.ocupado = true;
  render();
  try {
    I.feito = await (await api('/api/nc/importar?modo=' + d.modo, { method: 'POST', body: I.ficheiro })).json();
    I.previa = null;
    ncS.cfg = null;
    ncS.cfgSujo = false;
    await ncCarregar(true);
  } catch (x) {
    I.erro = x.message;
  }
  I.ocupado = false;
  render();
};
