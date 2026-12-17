/* build:1 */
/* =====================================================================
   DICAS «?» — um botão «?» ao lado do nome de cada campo que tem explicação neste dicionário.
   Como funciona: depois de cada desenho do ecrã (MutationObserver), procura os <label> cujo texto está no dicionário e põe-lhe um «?».
   Ao clicar (ou Enter), abre uma pequena janela com a explicação; fecha com Esc, outro clique ou outro «?».
   Chaves: 'rótulo' (vale em todo o programa) ou 'secao|rótulo' (só nessa secção: doc, maq, rmm, nc, sol, cfg), sempre em minúsculas e sem «*».
   Para dar dica a um campo novo basta acrescentar uma linha a DICAS; não é preciso mexer no formulário.
   ===================================================================== */
const DICAS = {
  // ---- gerais
  'código': 'Identificador curto e único do registo. Não pode repetir-se: se já existir, o programa avisa e diz onde.',
  'nome': 'Como a pessoa ou o item aparece nas listas e nos campos de escolha. Use sempre a mesma forma de escrever, para não criar duplicados.',
  'título': 'Descrição curta que se vê nas listas. Escreva o suficiente para o reconhecer sem abrir.',
  'observações': 'Notas livres. Não entram nos filtros automáticos; servem para contexto que ajude quem abrir isto mais tarde.',
  'notas': 'Texto livre para contexto. Fica guardado junto do registo.',
  'tipo': 'Classificação do registo. Aparece como filtro nas listas e nos relatórios.',
  'setor': 'Setor da empresa a que pertence. Serve para filtrar e para quem tem acesso só ao seu setor.',
  'data': 'Dia em que aconteceu ou em que passa a valer. Escreva dia/mês/ano ou escolha no calendário; anos fora de 1800–2200 são recusados.',
  'unidade': 'Unidade em que a quantidade é medida (un, l, kg, caixa…). Crie novas em Cadastros › Unidades.',
  'unidade de medida': 'Unidade em que o stock deste material é contado (un, l, kg…). Crie novas em Cadastros › Unidades.',
  'família': 'Grande grupo de classificação (ex.: Lubrificantes). Depois escolhe-se o grupo dentro dela.',
  'grupo': 'Subdivisão dentro da família (ex.: Óleos hidráulicos). Ajuda a filtrar e a somar consumos.',
  'grupo (dentro da família)': 'Subdivisão dentro da família escolhida (ex.: Óleos hidráulicos).',
  'executante': 'Quem fez o trabalho. Fica no histórico e nos relatórios.',
  'quem executa': 'Quem vai fazer ou fez o trabalho. Fica no histórico e nos relatórios.',
  'utilizador': 'Nome com que a pessoa entra no programa. Não se muda depois de criado.',
  'palavra-passe': 'Segredo de acesso. Use pelo menos 8 caracteres, misturando letras e números.',
  'palavra-passe (mínimo 8 caracteres)': 'Use pelo menos 8 caracteres, misturando letras e números. Não reutilize palavras-passe de outros sítios.',
  'nova palavra-passe (mínimo 8 caracteres)': 'Use pelo menos 8 caracteres, misturando letras e números. Se deixar em branco, a atual mantém-se.',
  'repetir palavra-passe': 'Escreva a mesma palavra-passe outra vez, para confirmar que não houve engano.',
  'repetir nova palavra-passe': 'Escreva a mesma palavra-passe outra vez, para confirmar que não houve engano.',
  'identificador (não muda depois)': 'Código curto e único (ex.: 27001). É por ele que o resto do programa liga a este registo, por isso não se pode mudar depois de criado.',
  'edição em vigor': 'A edição ou ano da norma que a empresa segue agora (ex.: ISO 9001:2015).',
  'nome da versão': 'Nome curto da versão (ex.: Rev. 3). Aparece no histórico do documento.',
  'motivo da nova versão': 'Porque se está a criar esta versão (o que mudou). Fica no histórico para auditorias.',
  'notas / motivo da alteração': 'Explique o que mudou e porquê. Fica registado na Auditoria.',
  'justificação': 'Explique porquê. Fica registada junto da decisão, para quem auditar mais tarde.',
  'se o registo já existir': 'O que fazer com linhas do ficheiro que já existem no programa: ignorar (não mexe), atualizar (substitui os dados) ou parar.',
  'para confirmar, escreva confirmo': 'Ação difícil de desfazer: escreva a palavra pedida para confirmar que não foi um clique por engano.',
  'avisar quando faltarem (dias, separados por vírgula; até 6)': 'Com quantos dias de antecedência avisar, por exemplo 30, 15, 7, 1. Cada número gera um aviso.',
  'repetir o aviso de atraso a cada (dias; 0 = uma só vez)': 'Quando algo já passou do prazo, repete o aviso de X em X dias. 0 avisa só uma vez.',
  'repetir o aviso a cada (dias; 0 = avisar só uma vez)': 'Quando algo já passou do prazo, repete o aviso de X em X dias. 0 avisa só uma vez.',
  'parar de avisar após (dias de atraso)': 'Depois de tantos dias de atraso o programa deixa de repetir o aviso (continua a aparecer em atraso nas listas).',
  'apagar notificações com mais de (dias; 0 = nunca apagar)': 'Limpa sozinho as notificações antigas para não acumularem. 0 mantém todas.',
  'apagar definitivamente após': 'Quanto tempo o que foi apagado fica na Reciclagem antes de desaparecer de vez.',
  'cópias automáticas a guardar': 'Quantas cópias de segurança diárias o servidor guarda; as mais antigas são apagadas.',
  'dias a guardar na pasta externa': 'Durante quantos dias as cópias enviadas para a pasta externa ficam lá antes de serem apagadas.',
  'manutenção dentro de (minutos)': 'Daqui a quantos minutos o sistema entra em manutenção. Até lá os utilizadores recebem um aviso para gravar o que estão a fazer.',
  'pasta do postgresql (onde está o pg_dump)': 'Pasta onde está instalado o PostgreSQL (a que contém o programa pg_dump). Necessária para as cópias de segurança.',
  // ---- RMM
  'rmm|código': 'O número ou sigla que está na etiqueta do instrumento. É por ele que as pessoas o procuram; tem de ser único.',
  'rmm|detentor (pessoa)': 'Quem tem o instrumento à sua guarda. Ao mudar de mãos, registe um movimento para ficar o histórico.',
  'rmm|padrão utilizado': 'O instrumento de referência (padrão) usado para verificar este. Tem de estar em dia e ser mais exato do que o verificado.',
  'rmm|critério de aceitação': 'Regra que diz se o resultado serve (ex.: erro máximo permitido). Escolha um critério já criado em Critérios.',
  'rmm|entidade (laboratório)': 'Laboratório ou empresa que fez a calibração externa, com o seu nome tal como está no certificado.',
  'rmm|nº do certificado': 'Número impresso no certificado de calibração. Ajuda a encontrar o documento numa auditoria.',
  'rmm|erro do padrão': 'Erro (desvio) do padrão indicado no seu certificado. Entra no cálculo do resultado da verificação.',
  'rmm|incerteza do padrão': 'Incerteza expandida do padrão, como vem no certificado. Entra no cálculo do resultado.',
  'rmm|incerteza do certificado (por defeito)': 'Incerteza que vem no certificado deste RMM. É usada por omissão nas verificações internas.',
  'rmm|resultado (sem leituras)': 'Use quando não há leituras para registar (ex.: verificação visual). Com leituras, o resultado é calculado sozinho.',
  'rmm|próxima verificação': 'Data limite da próxima verificação. Por omissão é a última mais a periodicidade, e pode ser corrigida aqui.',
  'rmm|análise de impacto nas medições anteriores': 'Se o resultado ficou fora do critério, avalie se as medições feitas desde a última verificação boa ainda são válidas (exigido pela ISO 9001, 7.1.5).',
  'rmm|ação tomada': 'O que foi feito perante um resultado fora do critério (ajuste, reparação, retirada de serviço…).',
  'rmm|avaliação feita ao certificado': 'Confirme que leu o certificado e que o resultado serve para o uso do instrumento.',
  'rmm|vermelho abaixo de (%)': 'Quando a percentagem do prazo que resta fica abaixo deste valor, o RMM aparece a vermelho (urgente).',
  'rmm|amarelo abaixo de (%) — a partir daí fica verde': 'Entre este valor e o vermelho o RMM aparece a amarelo (a vencer). Acima, fica a verde (em dia).',
  'rmm|amarelo: faltam até (dias) para a verificação vencer': 'Quantos dias antes do vencimento o RMM passa a amarelo (a vencer).',
  // ---- Máquinas
  'maq|código': 'Código do equipamento ou do material, único. Para materiais pode deixar a sugestão automática (1, 2, 3…).',
  'maq|stock mínimo (aviso)': 'Quando o stock desce até este valor, o material aparece em «stock baixo» e gera um aviso.',
  'maq|stock atual': 'Quantidade que existe agora. Depois de criado, altere o stock com entradas, ajustes e saídas para ficar o histórico.',
  'maq|custo unitário (€ por unidade)': 'Preço de uma unidade. Serve para calcular o custo dos materiais gastos em cada intervenção.',
  'maq|custo unitário (€ por unidade escolhida)': 'Preço de uma unidade da unidade escolhida (ex.: de uma caixa). Serve para calcular custos.',
  'maq|fornecedor': 'Quem vende este material. Só informativo; ajuda a saber a quem encomendar.',
  'maq|localização (onde está arrumado)': 'Prateleira ou armazém onde o material fica, para quem o vai buscar.',
  'maq|duração em min (se já está feita)': 'Se a intervenção já terminou, indique quantos minutos durou. Se deixar vazio, arranca um cronómetro.',
  'maq|o que aconteceu / o que foi feito': 'Descreva o problema e a solução em poucas palavras. Fica no histórico do equipamento.',
  'maq|quando o stock de um material não chega para a intervenção': 'Define o que acontece se faltar material: impedir o registo ou deixar passar e ficar o stock negativo assinalado.',
  'maq|próxima intervenção': 'Quando a próxima intervenção deve acontecer. Por omissão sai do plano de verificações.',
  // ---- Soldadura
  'sol|passes': 'Número de passes da soldadura que o certificado cobre (um ou vários). Entra no cruzamento com a EPS.',
  'sol|soldador (pessoa do cadastro)': 'Ligue o certificado a uma pessoa do cadastro, para os avisos e o histórico chegarem à pessoa certa.',
  'sol|data da execução': 'Dia em que o ensaio de qualificação foi feito. A validade conta a partir daqui.',
  'sol|nº do certificado': 'Número impresso no certificado do soldador. Ajuda a encontrar o documento numa auditoria.',
  // ---- NC
  'nc|fase': 'Em que etapa está o registo (abertura, análise, ações, fecho). Só se fecha quando as fases anteriores estão completas.',
  'nc|o que fazer': 'A ação a executar, escrita de forma que alguém a consiga fazer sem perguntar mais nada.'
};

/** Texto normalizado de um rótulo: minúsculas, sem «*», sem espaços a mais. */
const dicaChave = t => String(t || '').replace(/\*/g, '').replace(/\s+/g, ' ').trim().toLowerCase();
const dicaSecao = () => (typeof tab !== 'undefined' && tab === 'cfg' ? 'cfg' : typeof secao !== 'undefined' && secao ? secao : '');

/** Procura a dica de um rótulo: primeiro a da secção, depois a geral, e por fim sem o que vem entre parênteses. */
function dicaDe(texto) {
  const k = dicaChave(texto),
    s = dicaSecao(),
    k2 = k.replace(/\s*\(.*$/, '');
  return DICAS[s + '|' + k] || DICAS[k] || DICAS[s + '|' + k2] || DICAS[k2] || '';
}

/** Põe o «?» em cada <label> sem dica que tenha explicação no dicionário. */
function dicasLigar(raiz) {
  (raiz.matches && raiz.matches('label') ? [raiz] : [...(raiz.querySelectorAll ? raiz.querySelectorAll('label') : [])]).forEach(l => {
    if (l.querySelector('.dica') || l.closest('.sem-dica')) return;
    const no = [...l.childNodes].find(n => n.nodeType === 3 && n.textContent.trim());
    if (!no) return;
    const d = dicaDe(no.textContent);
    if (!d) return;
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'dica';
    b.textContent = '?';
    b.dataset.dica = d;
    b.setAttribute('aria-label', 'O que é «' + no.textContent.replace(/\*/g, '').trim() + '»?');
    no.after(b);
  });
}

let dicaTip = null;
function dicaFechar() {
  if (dicaTip) dicaTip.remove();
  dicaTip = null;
}
document.addEventListener(
  'click',
  ev => {
    const b = ev.target.closest('.dica');
    if (!b) return dicaTip && !ev.target.closest('.dica-tip') && dicaFechar();
    ev.preventDefault();
    ev.stopPropagation();
    const mesmo = dicaTip && dicaTip._b === b;
    dicaFechar();
    if (mesmo) return;
    const t = document.createElement('div');
    t.className = 'dica-tip';
    t.setAttribute('role', 'tooltip');
    t.textContent = b.dataset.dica;
    t._b = b;
    (b.closest('dialog') || document.body).appendChild(t); // dentro do diálogo, para ficar por cima dele
    const r = b.getBoundingClientRect(),
      w = Math.min(300, innerWidth - 16);
    t.style.width = w + 'px';
    t.style.left = Math.max(8, Math.min(r.left, innerWidth - w - 8)) + 'px';
    const h = t.offsetHeight;
    t.style.top = (r.bottom + 6 + h > innerHeight ? Math.max(8, r.top - h - 6) : r.bottom + 6) + 'px';
    dicaTip = t;
  },
  true
);
document.addEventListener('keydown', ev => ev.key === 'Escape' && dicaTip && (dicaFechar(), ev.stopPropagation()), true);

// depois de cada desenho do ecrã e de cada diálogo aberto
let dicaAgendada = false;
new MutationObserver(() => {
  if (dicaAgendada) return;
  dicaAgendada = true;
  requestAnimationFrame(() => {
    dicaAgendada = false;
    dicasLigar(document.body);
  });
}).observe(document.body, { childList: true, subtree: true });
