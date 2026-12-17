"""O que mudou em cada versão (Configurações › Diagnóstico › Novidades). Acrescente uma entrada no TOPO a cada release, com a mesma VERSAO de versao.py (formato ano.entrega.release, ex.: 2026.27.2)."""

import ast
import datetime
import json
import re

MAXIMO_VERSOES = 30  # o histórico guarda só as últimas 30 versões/releases (ao acrescentar uma no topo, apague as mais antigas da lista)

NOVIDADES = [
    {"versao": "2026.49.1", "data": "2026-12-16", "titulo": "Documentos: os anexos só se leem ao abrir a ficha",
     "itens": ["A tela de Documentos deixou de trazer todos os anexos de todos os documentos sempre que é aberta — passa só a contagem (o 📎 que já aparecia). Os anexos em si (nome, versões…) só se leem ao abrir a ficha de um documento, o detalhe na Matriz de conformidade ou os documentos ligados a uma tarefa.",
               "Isto não muda o que se vê — só quando é lido. Serve para o módulo continuar rápido mesmo com muitos anexos no sistema (testado com 2 milhões: a tela de Documentos deixa de demorar perto de 1 minuto a abrir)."]},
    {"versao": "2026.48.15", "data": "2026-12-16", "titulo": "«Enviar por e-mail»: já vem com o e-mail do cliente escolhido",
     "itens": ["Na Orçamentação, ao clicar em «Enviar por e-mail» num orçamento que já tem o «E-mail do cliente» preenchido, esse e-mail já vem escolhido como destinatário — não é preciso escrevê-lo outra vez. Continua a dar para escolher mais gente, tirá-lo ou trocá-lo."]},
    {"versao": "2026.48.14", "data": "2026-12-16", "titulo": "Orçamentação: ajuste por componente na Decomposição do preço",
     "itens": ["O «Ajuste final» do Resumo de custos passa a ser por componente: na Decomposição do preço, cada linha (Preparação, Aquisição, Fabrico, Soldadura, Ligações, Desperdícios, Tratamento, Transporte, Montagem, Margem…) ganha o seu próprio campo de ajuste (+ acrescenta, − desconta), com o valor ajustado desse componente ao lado.",
               "Dá para ajustar uns componentes e deixar outros tal como estão (ex.: retirar a margem da Soldadura sem mexer no Fabrico). O «Total ajustado» (no topo, junto do Total) passa a somar os ajustes de todos os componentes. Continua só nesta tela: não muda o cálculo, não entra em nenhum relatório nem no documento do cliente.",
               "O antigo «Ajuste final» (um valor só) deixou de existir; quem tinha algum escrito tem de o refazer, agora componente a componente."]},
    {"versao": "2026.48.13", "data": "2026-12-16", "titulo": "Orçamentação: e-mail do cliente preenchido pelo histórico",
     "itens": ["Ao escrever o Cliente (na ficha ou ao criar um orçamento novo) com o mesmo nome de um orçamento anterior que já tenha e-mail, o campo «E-mail do cliente» preenche-se sozinho com esse e-mail (o do orçamento mais recente com esse Cliente) — sem distinguir maiúsculas ou espaços a mais.",
               "Nunca substitui um e-mail que já esteja escrito (à mão ou por este preenchimento automático): só entra em ação se o campo ainda estiver vazio. Continua totalmente editável depois de preenchido."]},
    {"versao": "2026.48.12", "data": "2026-12-16", "titulo": "Orçamentação: as casas de custo já mostram o valor logo a seguir a «Confirmar»",
     "itens": ["Corrigido: no Resumo de custos, ao preencher a calculadora de uma coluna (Fabrico, Soldadura…) e carregar em «Confirmar», a casa ficava a mostrar «0,00» — o valor tinha sido mesmo gravado, só não aparecia no ecrã — até se abrir a calculadora da coluna seguinte, altura em que afinal aparecia.",
               "A causa: ao fechar, a janela da calculadora devolve o foco à própria casa, e o código que atualiza os valores no ecrã evitava escrever por cima de uma casa com o foco (pensado para não atrapalhar quem está a escrever); como essa casa nunca se edita por digitação, deixou de se aplicar essa proteção a ela."]},
    {"versao": "2026.48.11", "data": "2026-12-16", "titulo": "Setores: visibilidade por módulo também na Gestão Estratégica, Orçamentação, Auditorias e RMM",
     "itens": ["A opção «Setor visível em…» (Configurações › Setores), que já filtrava quem aparece como responsável na Gestão documental, Máquinas e RMM, passa a valer também na Gestão Estratégica, na Orçamentação e nas Auditorias: cada setor ganha as caixas «Gestão Estratégica», «Orçamentação» e «Auditorias», marcadas por omissão.",
               "Nas listas de escolha de responsável desses três módulos (indicadores, dados de base e riscos da Gestão Estratégica; orçamentista da Orçamentação; responsável de cada registo das Auditorias) só aparecem pessoas de setores com acesso marcado — e o servidor recusa gravar um responsável fora disso, mesmo por fora do ecrã.",
               "No RMM, a marca «Visível no RMM» (já existia) passa a ser mesmo confirmada no servidor ao escolher o detentor do equipamento, o destino de um movimento ou o executante de uma verificação."]},
    {"versao": "2026.48.10", "data": "2026-12-15", "titulo": "Soldadura: opção «Manter válido» por certificado",
     "itens": ["Na ficha do certificado, nova opção «Manter válido mesmo que outro certificado (mais recente) cubra tudo o que este qualifica»: um certificado assim marcado nunca mais aparece como «Substituído por», mesmo que outro, mais recente, do mesmo soldador, cubra a mesma qualificação — útil quando a numeração é diferente e o certificado antigo continua válido por si.",
               "A opção fica guardada no certificado (não é recalculada) e passa para as novas versões; só se desmarca por quem a marcou de novo.",
               "Nova permissão extra «Soldadura: manter válido», em separado da permissão geral «Pode editar» da Soldadura: só quem a tem (ou um administrador) pode marcar ou desmarcar esta opção."]},
    {"versao": "2026.48.9", "data": "2026-12-15", "titulo": "Manutenção: nova aba «Ligação à base de dados» (só o suporte)",
     "itens": ["Manutenção ganha a aba «Ligação à base de dados», só para o utilizador suporte: mostra a ligação PostgreSQL em uso (ou SQLite local) e permite mudar o servidor, porta, nome da base, utilizador e senha — ou colar um URL direto.",
               "Tem um botão «Testar ligação» que confirma se os dados funcionam antes de gravar, e só depois deixa «Guardar e reiniciar» (que grava e reinicia o servidor, como já acontecia em Configurações › Cópias › Servidor). Também dá para voltar ao SQLite local se for preciso recuperar o acesso.",
               "Útil para trabalhar com mais do que uma base de dados (ex.: mudar o nome da base para apontar para outra), sem precisar de editar ficheiros no servidor à mão."]},
    {"versao": "2026.48.8", "data": "2026-12-15", "titulo": "Resumo de custos: grava ao escrever e «Ajuste final» ao Total",
     "itens": ["Corrigido: no Resumo de custos, um valor escrito num campo (descrição, quantidade…) só gravava quando se editava o campo seguinte; agora grava sozinho ao fim de uma pequena pausa a escrever, mesmo sem sair do campo.",
               "Resumo de custos: novo campo «Ajuste final», ao lado do Total, para acrescentar ou descontar um valor (ex.: −100 €) mantendo o cálculo tal como está. Só aparece nesta tela: não muda o Total nem entra no documento do cliente nem em nenhum relatório."]},
    {"versao": "2026.48.7", "data": "2026-12-15", "titulo": "Correção no Histórico de um registo e limpeza em Manutenção › Geral",
     "itens": ["Corrigido: o campo de pesquisa do «Histórico de um registo» (Manutenção › Ferramentas) não deixava digitar.",
               "Manutenção › Geral: retirado o botão «Verificar agora» da verificação da instalação (só servia com o programa aberto; o teste continua a correr sozinho depois de cada atualização)."]},
    {"versao": "2026.48.6", "data": "2026-12-15", "titulo": "Ferramentas do suporte: ver como utilizador, integridade, histórico de um registo",
     "itens": ["Manutenção › Geral: os cartões da saúde do sistema ganham cores (verde, âmbar, vermelho): backup com mais de 24 h fica âmbar e com mais de 48 h vermelho; espaço livre abaixo de 20% âmbar e de 10% vermelho; ligações à base de dados perto do limite. Uma frase por cima diz «Tudo em ordem» ou o que pede atenção.",
               "Nova sub-aba Manutenção › Ferramentas, com três ajudas: «Verificação de integridade» (só lê; encontra acessos órfãos, e-mails presos, ficheiros vazios, pessoas duplicadas ou com e-mail inválido… e corrige só o que é seguro); «Histórico de um registo» (quem criou, alterou e apagou, com «Restaurar» para o que está na Reciclagem); «Ver como outro utilizador» (abre o programa com as permissões dele, só leitura, com uma faixa para voltar; fica na Auditoria).",
               "Diagnóstico: botões «Copiar» (cada entrada) e «Copiar a lista», com a versão do programa, para colar numa mensagem ao suporte.",
               "O «Pacote para o suporte» passa a incluir a saúde do sistema, o tamanho de cada tabela, a verificação de integridade e os erros da semana (sem dados de pessoas nem senhas).",
               "Base de dados: botão «Guia em PDF» para consultar o guia das tabelas fora do programa."]},
    {"versao": "2026.48.5", "data": "2026-12-15", "titulo": "Manutenção › Base de dados: guia das tabelas e peso de cada uma",
     "itens": ["Nova sub-aba «Base de dados» em Configurações › Manutenção: lista todas as tabelas do banco, com o módulo, o que cada uma guarda, o número de linhas e o peso (dados, ficheiros/fotos, índices e total, com barra proporcional).",
               "Filtros por tipo (Principais, Ficheiros e fotos, Histórico, Listas e definições, Sistema); «Ver» abre o detalhe com a nota para o suporte e as colunas da tabela.",
               "Serve de guia para o suporte; um teste garante que toda tabela nova do programa tem descrição no guia."]},
    {"versao": "2026.48.4", "data": "2026-12-14", "titulo": "E-mail: campo «Para» com etiquetas, anexo em PDF e senhas cifradas",
     "itens": ["«Enviar por e-mail»: o campo «Para» sugere as pessoas com e-mail à medida que escreve; escolher uma pessoa ou digitar um endereço (Enter) sobe-o como etiqueta marcada, com × para tirar. Segue uma só mensagem para todos.",
               "Onde a ficha tem PDF (ficha do soldador, RMM, dossier) pode anexá-lo ao e-mail (até 10 MB). Depois de enviado, o anexo deixa de ocupar espaço na base.",
               "As senhas das contas de e-mail passam a ficar cifradas na base; a chave guarda-se à parte, em dados/chave_email.key (guarde-a junto com as cópias de segurança). As senhas antigas são cifradas sozinhas no arranque."]},
    {"versao": "2026.48.3", "data": "2026-12-14", "titulo": "Enviar por e-mail a partir da ficha de cada módulo",
     "itens": ["Nas fichas de Soldadura, Gestão Estratégica, Orçamentação, Auditorias, Dossiers, Não conformidades, Documentos e tarefas, RMM e Máquinas há o botão «✉ Enviar por e-mail».",
               "Escolhe-se quem recebe entre as pessoas do cadastro que têm e-mail preenchido (Configurações › Pessoas), com assunto e nota editáveis; o resumo da ficha segue no texto.",
               "O e-mail sai pela conta que o módulo tem em Configurações › E-mail; se o módulo não tem conta, o botão avisa e não envia. Fica registado na Auditoria."]},
    {"versao": "2026.48.2", "data": "2026-12-14", "titulo": "Listas vazias: o aviso já não fica sobreposto ao cabeçalho",
     "itens": ["Quando uma lista não tem registos (por exemplo, Configurações › E-mail sem contas), o aviso «Ainda não há…» e o botão aparecem inteiros por baixo do cabeçalho da tabela, sem texto cortado nem sobreposto."]},
    {"versao": "2026.48.1", "data": "2026-12-14", "titulo": "Configurações › E-mail: várias contas de e-mail e a conta de cada módulo",
     "itens": ["Nova aba «E-mail» em Configurações: cadastre contas de e-mail (SMTP) com nome, provedor (Gmail, Microsoft 365, UOL…), servidor, porta, segurança, utilizador, senha e remetente, e envie um e-mail de teste antes de guardar.",
               "Em «E-mail por módulo» escolhe-se a conta que cada módulo usa (por exemplo, Soldadura e Orçamentação com e-mails diferentes), ou uma só conta para todos. Módulo sem conta não envia e-mail.",
               "Os avisos automáticos da Soldadura, Gestão Estratégica, Orçamentação, Auditorias, RMM e Máquinas, e as tarefas do Planeamento, passam a seguir também por e-mail (para as pessoas com e-mail na ficha) quando o módulo tem conta.",
               "Nova permissão «E-mail (contas e envio)» nos perfis e contas; os administradores já a têm. A conta SMTP única que existia antes passa para a lista de contas."]},
    {"versao": "2026.47.9", "data": "2026-12-14", "titulo": "Resumo geral: cartões todos do mesmo tamanho e sem texto cortado",
     "itens": ["Os cartões de indicadores do Resumo geral têm agora a mesma largura e a mesma altura e dispõem-se em 4 por linha (4 + 4 + 3); nomes como «Orçamentação» ou «Intervenções preventivas» já não ficam cortados."]},
    {"versao": "2026.47.8", "data": "2026-12-14", "titulo": "Primeiro arranque mais rápido: o servidor reutiliza a ligação para os ficheiros do site",
     "itens": ["O servidor passou a usar HTTP/1.1 (ligação reutilizável): o navegador carrega os ~120 ficheiros do site pela mesma ligação, em vez de abrir uma nova por ficheiro. Na rede da empresa isto reduz a espera em branco antes do ecrã de entrada.",
               "Pedidos que alteram dados (guardar, apagar, entrar…) continuam a fechar a ligação no fim, por segurança. Ligações paradas fecham-se sozinhas ao fim de 30 segundos."]},
    {"versao": "2026.47.7", "data": "2026-12-14", "titulo": "Resumo geral com todos os módulos; botão «?» da importação no sítio certo",
     "itens": ["Resumo geral: novos cartões para Soldadura (certificados vencidos ou em atraso), Gestão Estratégica (indicadores que não cumprem a meta), Orçamentação (validade a acabar), Auditorias (auditorias e eficácia em atraso) e Dossiers (em preparação), só para quem tem acesso ao módulo.",
               "Importar do Excel (pessoas e outros cadastros): o botão «?» de ajuda ficava por cima do título; passou para o canto, ao lado do «×».",
               "Orçamentação › Resumo de custos: campos ligeiramente mais estreitos (sem cortar o valor) para caberem mais colunas no ecrã."]},
    {"versao": "2026.47.6", "data": "2026-12-14", "titulo": "Histórico de versões: guarda só as últimas 30",
     "itens": ["O histórico de versões (Configurações › Diagnóstico › Novidades e a ajuda) mostra apenas as 30 versões mais recentes; as mais antigas deixam de ser guardadas."]},
    {"versao": "2026.47.5", "data": "2026-12-14", "titulo": "Orçamentação: campos de custo já não ficam cortados e o Resumo de custos deixa de precisar de rolagem lateral",
     "itens": ["Resumo de custos: os campos de custo têm largura mínima igual em todas as colunas (valores como «0,00» já não aparecem cortados).",
               "As 21 colunas de custo estão em 4 grupos que se abrem e fecham com um clique: Material e fabrico, Tratamento/transporte/montagem, Acessórios e Margem/imprevistos. Um grupo fechado mostra só a soma por linha; por omissão só abre «Material e fabrico»."]},
    {"versao": "2026.47.4", "data": "2026-12-14", "titulo": "Ajuda e guia renovados: um tópico por aba em Soldadura, Gestão Estratégica, Orçamentação, Auditorias e Dossiers",
     "itens": ["Cada aba dos módulos novos tem agora o seu tópico de ajuda (o que pode fazer e o passo a passo); o botão «?» ou F1 abre logo o da aba em que está.",
               "Orçamentação: tópicos novos para a ficha do orçamento (linhas, calculadoras, documento do cliente, revisões e fecho) e para os Parâmetros, explicando cada grupo de valores.",
               "O guia do programa tem passos novos para Não conformidades, Soldadura, Gestão Estratégica, Orçamentação, Auditorias e Dossiers (só aparecem os módulos a que a pessoa tem acesso)."]},
    {"versao": "2026.47.3", "data": "2026-12-14", "titulo": "Orçamentação: calculadoras nas colunas de custo e documento do cliente renovado (acompanha o programa original nº 8)",
     "itens": ["Resumo de custos: clicar numa casa de custo abre a calculadora dessa coluna (preparação, aquisição, fabrico, soldadura, ligações, desperdícios, tratamento, transporte, montagem, acessórios, margem, imprevistos, negociação…). Mostra a conta, o preço unitário estimado e o efeito na linha; «Confirmar» grava, «Repor calculado» volta ao automático. Os números usados ficam guardados para reabrir.",
               "Documento do cliente: capa nova (desenho técnico da viga, cores mais sóbrias); «Mostrar itens por preencher» começa desligado; só aparecem linhas com valor; a coluna «Item» fica em branco e os capítulos são numerados em sequência.",
               "O campo «Contacto do cliente (A/C)» passa a «Identificação do cliente (A/C)»."]},
    {"versao": "2026.47.2", "data": "2026-12-14", "titulo": "Orçamentação: aviso quando os Parâmetros mudam depois de o orçamento fechar",
     "itens": ["Quando um orçamento passa a «Enviado», «Adjudicado» ou «Não adjudicado», guarda-se uma fotografia dos Parâmetros e do total dessa altura.",
               "Se os Parâmetros (preço do aço, custos horários, percentagens…) mudarem depois, a ficha mostra um aviso com o total de hoje e o total da altura, a lista marca o orçamento com ⚠ e o Painel avisa quantos estão assim.",
               "Os orçamentos que já estavam fechados ficam com a fotografia de hoje: só se avisa de mudanças daqui para a frente. Ao reabrir um orçamento, a fotografia é apagada."]},
    {"versao": "2026.47.1", "data": "2026-12-14", "titulo": "Orçamentação revista: revisões, fecho por estado, histórico, duplicar e mais rápida",
     "itens": ["Painel e % de adjudicação contam só a última revisão de cada Nº (uma obra com 3 revisões é um orçamento). Na lista há o filtro «Só a última de cada Nº».",
               "Ao criar uma nova revisão, a anterior passa a «Substituído» e deixa de gerar avisos de validade.",
               "Orçamento «Enviado», «Adjudicado», «Não adjudicado» ou «Substituído» fica fechado: só se muda o estado. Para o alterar, reabre-se (estado «Em elaboração», só quem pode criar orçamentos) ou cria-se uma nova revisão.",
               "Edição simultânea: o servidor passa a exigir sempre a versão; quem grava depois de outra pessoa recebe o aviso e a ficha é recarregada.",
               "Novo separador «Histórico»: quem mudou o quê, quando, com o valor de antes e de depois (margens e custos só para quem vê custos).",
               "«Duplicar»: copia o orçamento para um Nº novo (revisão 0).",
               "Linhas: botões ↑ ↓ para reordenar dentro do capítulo, confirmação ao apagar qualquer linha e limites realistas nas quantidades.",
               "A lista de orçamentos carrega mais depressa (lê todas as linhas numa só consulta)."]},
    {"versao": "2026.46.2", "data": "2026-12-14", "titulo": "Orçamentação: Painel clicável",
     "itens": ["No Painel, as linhas da tabela «Valores» abrem a lista de orçamentos nesse estado.",
               "As linhas da tabela «Por ano» abrem a lista desse ano, e o número de adjudicados abre os adjudicados desse ano."]},
    {"versao": "2026.46.1", "data": "2026-12-14", "titulo": "Soldadura revista: validade ao anular, validações na Reciclagem, histórico, anexos protegidos e EPS em lista; Dossiers: «+ Capítulo» visível",
     "itens": ["Anular a única validação externa de um certificado repõe o vencimento que ele tinha antes (o mesmo para a única validação interna).",
               "Apagar um certificado leva as validações e o histórico para a Reciclagem (já não ficam soltas na base) e ao restaurar voltam, com os seus anexos.",
               "Duas pessoas a editar o mesmo certificado: quem grava depois recebe um aviso e a ficha é recarregada, em vez de apagar a alteração da outra.",
               "Anexos: só PDF e imagens (e Word, Excel e PowerPoint em «Outros anexos»), conferidos pelo conteúdo, até 25 MB cada e 60 por certificado.",
               "Datas e textos: execução do ensaio ou última validação no futuro, validação anterior ao ensaio, textos longos demais e qualificação inválida são recusados com explicação. O relatório por período recusa datas inválidas.",
               "Histórico de alterações em cada certificado, com o valor de antes e de depois, quem e quando (inclui validações e anexos).",
               "EPS e habilitados e Dados a corrigir passam a lista padrão (pesquisa, filtros, colunas, exportar, paginação e coluna Ações). Clicar numa EPS abre-a com os soldadores habilitados.",
               "«Criar os avisos agora» avisa quando os avisos de hoje já foram criados e pergunta se quer criar de novo.",
               "Dossiers: «+ Capítulo» e «+ Item» levam até ao registo novo, com o cursor no nome."]},
    {"versao": "2026.45.7", "data": "2026-12-14", "titulo": "Dossiers: «+ Capítulo» e «+ Item» agora mostram o que acrescentaram",
     "itens": ["No modelo de índice (Administração) e na ficha do dossier, o capítulo ou item novo entra no fim da lista, que pode estar fora do ecrã e parecia que o botão não fazia nada. Agora a página desce até ele, o cursor fica no nome, ele fica em destaque e aparece um aviso."]},
    {"versao": "2026.45.6", "data": "2026-12-12", "titulo": "Soldadura: escolha de quem recebe os avisos como nos outros módulos",
     "itens": ["Em Soldadura › Administração › Alertas e prazos, «Quem recebe os avisos» deixa de ser uma grelha com todas as pessoas e passa a ter etiquetas com busca: escreva o nome, clique para adicionar e use o × para retirar."]},
    {"versao": "2026.45.5", "data": "2026-12-12", "titulo": "Auditorias: «Painel» com cartões clicáveis",
     "itens": ["A aba «Resumo» das Auditorias chama-se agora «Painel».", "Todos os cartões do Painel (atividades realizadas, sem evidência / atraso, NC, OM, PAC, OBS, clientes e fornecedores) abrem a lista certa, já com a vista e o filtro correspondentes e sem pesquisas antigas."]},
]


def _chave(v):
    """Ordem das versões. Formato atual AAAA.NN.R (ano, entrega, release); AAAA.NN conta como release 0; o formato antigo AAAA.MM.NN (mês ≤ 12) conta como AAAA.NN."""
    try:
        n = [int(x) for x in str(v).split(".")]
    except ValueError:
        return (0, 0, 0)
    if len(n) == 3 and n[1] <= 12:
        return (n[0], n[2], 0)
    return tuple((n + [0, 0, 0])[:3])


_RE_NOME = re.compile(r"^[0-9A-Za-z][0-9A-Za-z._-]{0,19}$")


def _meta_json(chave):
    from sgq.nucleo.bd_acesso import ligar
    try:
        c = ligar()
        try:
            r = c.execute("SELECT valor FROM meta WHERE chave=?", (chave,)).fetchone()
        finally:
            c.close()
        return r[0] if r else ""
    except Exception:
        return ""


def _edicoes():
    """Entradas escritas/editadas na janela de atualização (guardadas na base de dados): {versão: {titulo, itens, data, por}}."""
    try:
        d = json.loads(_meta_json("novidades_edicoes") or "{}")
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def versao_exibida():
    """Nome da versão mostrado a todos: o que o suporte escreveu ao atualizar, ou a VERSAO dos ficheiros."""
    from sgq.nucleo.versao import VERSAO
    return (_meta_json("versao_exibida") or "").strip() or VERSAO


def validar_entrada(versao, titulo, itens):
    versao = (versao or "").strip()
    if not _RE_NOME.match(versao):
        raise ValueError("Nome da versão inválido (use letras, números, ponto, hífen; até 20 caracteres; ex.: 2026.27.2).")
    titulo = " ".join(str(titulo or "").split())[:150]
    lista = [" ".join(str(x).split())[:500] for x in (itens or []) if str(x).strip()][:60]
    return versao, titulo, lista


def guardar_entrada(c, u, versao, titulo, itens, data=None):
    """Guarda (ou substitui) o texto «O que mudou» de uma versão. Usa a ligação «c» já aberta."""
    from sgq.nucleo.bd_acesso import _meta
    d = _edicoes()
    d[versao] = {"titulo": titulo, "itens": itens, "data": data or datetime.date.today().isoformat(), "por": u["username"]}
    _meta(c, "novidades_edicoes", json.dumps(d, ensure_ascii=False))


def definir_versao_exibida(c, versao, versao_ficheiros):
    """Só fica um nome «à mão» quando é diferente da VERSAO dos ficheiros; senão volta ao normal."""
    from sgq.nucleo.bd_acesso import _meta
    _meta(c, "versao_exibida", versao if versao != versao_ficheiros else "")


def remover_entrada(versao=""):
    """Numa reversão: tira o nome e o texto da versão que deixou de estar em uso."""
    from sgq.nucleo.bd_acesso import _meta, ligar
    c = ligar()
    try:
        with c:
            d = _edicoes()
            if versao and versao in d:
                del d[versao]
                _meta(c, "novidades_edicoes", json.dumps(d, ensure_ascii=False))
            _meta(c, "versao_exibida", "")
    finally:
        c.close()


def entrada_do_pacote(dados, versao):
    """Texto «O que mudou» que vem no novidades.py de um pacote (lido sem o executar). Devolve {versao, titulo, itens, data} ou None."""
    try:
        arvore = ast.parse(dados.decode("utf-8", "replace"))
        for no in arvore.body:
            if isinstance(no, ast.Assign) and any(getattr(t, "id", "") == "NOVIDADES" for t in no.targets):
                lista = ast.literal_eval(no.value)
                for e in lista:
                    if e.get("versao") == versao:
                        return {"versao": versao, "titulo": e.get("titulo", ""), "itens": list(e.get("itens", [])), "data": e.get("data", "")}
    except (SyntaxError, ValueError, AttributeError, TypeError):
        pass
    return None


def entrada_atual(versao):
    """O texto guardado para uma versão (editado ou do programa), se existir."""
    for n in novidades():
        if n["versao"] == versao:
            return n
    return None


def novidades(desde=""):
    """Entradas das versões posteriores a «desde» (todas se vazio), da mais recente para a mais antiga; as editadas na atualização substituem as do programa."""
    todas = {n["versao"]: n for n in NOVIDADES}
    for v, e in _edicoes().items():
        todas[v] = {"versao": v, "data": e.get("data", ""), "titulo": e.get("titulo", ""), "itens": list(e.get("itens", []))}
    lista = sorted(todas.values(), key=lambda n: _chave(n["versao"]), reverse=True)[:MAXIMO_VERSOES]  # só as últimas 30
    return [n for n in lista if not desde or _chave(n["versao"]) > _chave(desde)]
