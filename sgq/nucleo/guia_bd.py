"""Guia da base de dados para o suporte (Manutenção › Base de dados): o que cada tabela guarda e quanto pesa.

As descrições estão aqui (em português, para o suporte) e os tamanhos vêm do próprio PostgreSQL. Cada tabela tem:
(módulo, categoria, o que guarda, nota para o suporte).
Categorias: principal (registos do dia a dia), ficheiros (guarda os bytes de PDFs/fotos/anexos), historico (o que mudou e quando),
config (listas e definições), sistema (sessões, fila de e-mail, definições internas).
Um teste confere que TODAS as tabelas existentes têm descrição: quem criar uma tabela nova tem de a descrever aqui."""

CATEGORIAS = {
    "principal": "Principais",
    "ficheiros": "Ficheiros e fotos",
    "historico": "Histórico",
    "config": "Listas e definições",
    "sistema": "Sistema",
}

# módulo (nome mostrado) por esquema do PostgreSQL
MODULOS = {
    "auditorias": "Auditorias",
    "comum": "Sistema (comum)",
    "documental": "Documentos e Planeamento",
    "dossiers": "Dossiers",
    "estrategica": "Gestão Estratégica",
    "maquinas": "Máquinas",
    "nc": "Não conformidades",
    "orcamentacao": "Orçamentação",
    "rmm": "RMM",
    "soldadura": "Soldadura",
}

T = {
    # ------------------------------------------------------------------ Sistema (comum)
    "comum.utilizadores": ("principal", "Contas de acesso ao programa: nome de utilizador, perfil (admin ou utilizador), se está ativa, último login e preferências. A palavra-passe está só como hash (não se consegue ler).", "Para desativar alguém, use Configurações › Utilizadores (não apague a linha). A conta «suporte» é a da Manutenção."),
    "comum.pessoas": ("principal", "Cadastro de pessoas da empresa: nome, setor, cargo, e-mail, código, ausências e substituto, nº de soldador. É a base de quem aparece em «responsável», nos avisos e no «Enviar por e-mail».", "O e-mail da pessoa é o que o programa usa para os avisos por e-mail."),
    "comum.utilizador_permissoes": ("config", "O que cada utilizador pode ver e fazer: módulos, secções de Configurações e extras. Uma linha por utilizador.", "Se alguém «não vê» um módulo, o motivo está aqui ou no perfil."),
    "comum.perfis": ("config", "Perfis de permissões reutilizáveis (conjuntos de módulos e secções) que se atribuem a utilizadores.", ""),
    "comum.setores": ("config", "Lista de setores da empresa e em que módulos cada um tem visibilidade.", ""),
    "comum.areas": ("config", "Lista de áreas (usada nas Máquinas e nas tarefas).", ""),
    "comum.sessoes": ("sistema", "Sessões abertas no programa (quem entrou, de que IP e dispositivo, quando foi a última atividade). Só o hash do token fica guardado.", "Pode ser esvaziada sem perda de dados: obriga todos a entrar de novo. Também em Manutenção › Sessões."),
    "comum.auditoria": ("historico", "Registo de auditoria do programa: quem fez o quê e quando (criar, editar, apagar, enviar e-mail, alterar configurações), com o detalhe das alterações.", "É o primeiro sítio a consultar quando alguém pergunta «quem mudou isto?»."),
    "comum.acesso_registo": ("config", "Restrições de acesso a um registo específico (por utilizador ou setor). Um registo sem linhas aqui é de acesso normal.", ""),
    "comum.lixeira": ("sistema", "Reciclagem: cópia dos registos apagados (com o conteúdo em JSON) para poderem ser restaurados.", "É aqui que se recupera algo apagado por engano (Configurações › Reciclagem)."),
    "comum.importacoes": ("historico", "Registo das importações de Excel/CSV (quem importou, que ficheiro, que registos criou), para se poderem desfazer.", ""),
    "comum.meta": ("sistema", "Definições internas do programa em pares chave/valor: versão do esquema, backup, alertas, aparência, contas e atribuição de e-mail (senhas cifradas), palavra-passe da Manutenção, etc.", "Não editar à mão. Contém, por exemplo, «email_contas» (com as senhas cifradas) e «manutencao_senha»."),
    "comum.notificacoes": ("principal", "Avisos do programa (prazos de tarefas, alertas de Soldadura, RMM, Máquinas, etc.), com o texto, o responsável e o tipo.", ""),
    "comum.notificacoes_lidas": ("sistema", "Que utilizador já leu que aviso (para o contador de não lidos).", ""),
    "comum.fila_email": ("sistema", "Fila de e-mails: o que está por enviar, o que já foi enviado e os erros (conta usada, módulo, tentativas). Os PDFs anexados ficam aqui só até o envio terminar.", "Se um e-mail não chega, veja aqui o erro. A aba Configurações › E-mail também mostra o resumo."),
    "comum.biblioteca_imagens": ("ficheiros", "Biblioteca de imagens reutilizáveis (por exemplo, as usadas nos relatórios).", ""),
    "comum.logotipo": ("ficheiros", "O logotipo da empresa (uma imagem) usado no ecrã e nos PDFs.", ""),
    "comum.cenarios_colunas": ("config", "Cenários de colunas guardados pelos utilizadores nas listas («⚙ Colunas»).", ""),
    "comum.eq_relatorios": ("config", "Modelos de relatórios/etiquetas desenhados no programa (nome, tamanho, definição), por módulo.", ""),
    # ------------------------------------------------------------------ Documentos e Planeamento
    "documental.documentos": ("principal", "Lista de documentos do sistema de gestão: código, título, tipo, responsável, versão, estado, aprovação e revisão.", ""),
    "documental.doc_versoes": ("historico", "Versões anteriores dos documentos (cópia dos dados em cada alteração de versão).", ""),
    "documental.doc_leituras": ("historico", "Registo de quem leu que versão de um documento (leitura obrigatória).", ""),
    "documental.documento_requisito": ("config", "Ligação entre documentos e requisitos das normas (qual documento cumpre qual requisito).", ""),
    "documental.ficheiros": ("ficheiros", "Ficheiros anexados aos documentos (PDF, Word, etc.). Os bytes do ficheiro estão na coluna «conteudo».", "Costuma ser uma das tabelas mais pesadas."),
    "documental.ficheiro_versoes": ("ficheiros", "Versões anteriores dos ficheiros anexados aos documentos.", "Cresce com cada substituição de ficheiro."),
    "documental.normas": ("config", "As normas e referenciais (ISO 9001, 14001, 45001, etc.): nome, edição e prazos.", ""),
    "documental.normas_ficheiros": ("ficheiros", "Ficheiros das normas (PDF das normas carregados no programa).", ""),
    "documental.requisitos": ("config", "Requisitos de cada norma (cláusulas), usados para ligar documentos e auditorias.", ""),
    "documental.tarefas": ("principal", "Tarefas do Planeamento: título, tipo, responsável, prazo, estado, periodicidade (tarefas automáticas) e série.", ""),
    "documental.tarefa_comentarios": ("historico", "Comentários escritos nas tarefas.", ""),
    "documental.tarefa_ficheiros": ("ficheiros", "Ficheiros anexados às tarefas.", ""),
    # ------------------------------------------------------------------ Não conformidades
    "nc.nc_registos": ("principal", "Os registos de não conformidade (e reclamações, ações, etc.): referência, tipo, obra, descrição, correção, eficácia, custos, fecho e campos extra.", "Uma linha por registo. As causas e ações ficam nas tabelas «nc_causas» e «nc_acoes»."),
    "nc.nc_causas": ("principal", "Causas analisadas de cada registo (os 6M: material, máquina, método, meio ambiente, medição, mão de obra): descrição, colaborador e campos extra.", ""),
    "nc.nc_acoes": ("principal", "Ações corretivas de cada registo: descrição, custo, responsável, prazo e conclusão.", ""),
    "nc.nc_historico": ("historico", "Histórico de alterações de cada registo de NC (quando, quem, o quê).", ""),
    "nc.nc_registo_dep": ("config", "Departamentos associados a cada registo de NC.", ""),
    "nc.nc_tipos": ("config", "Tipos de registo (não conformidade, reclamação, auditoria, etc.) e a categoria de cada um.", ""),
    "nc.nc_campos": ("config", "Campos configuráveis do formulário de NC (chave, rótulo, tipo, secção, obrigatório, ordem).", ""),
    "nc.nc_campo_tipos": ("config", "Em que tipos de registo cada campo configurável aparece.", ""),
    "nc.nc_listas": ("config", "Listas de valores usadas nos campos de NC (opções de escolha).", ""),
    # ------------------------------------------------------------------ Máquinas
    "maquinas.equipamentos": ("principal", "Equipamentos/máquinas da empresa: código, descrição, marca, série, localização, responsável, grupo e família.", ""),
    "maquinas.eq_intervencoes": ("principal", "Intervenções de manutenção feitas nos equipamentos: tipo, descrição, quem fez, início/fim, tempo, materiais usados e checklist.", ""),
    "maquinas.eq_plano": ("principal", "Plano de manutenção: que verificação se faz em cada equipamento, de quanto em quanto tempo e quando foi a última.", ""),
    "maquinas.eq_verif_hist": ("historico", "Histórico de verificações do plano (texto, data, origem).", ""),
    "maquinas.eq_interv_edicoes": ("historico", "Histórico de edições de cada intervenção (o que foi mudado, quando e por quem).", ""),
    "maquinas.eq_interv_fotos": ("ficheiros", "Fotos tiradas nas intervenções.", ""),
    "maquinas.eq_fotos": ("ficheiros", "A foto principal de cada equipamento.", ""),
    "maquinas.eq_ficheiros": ("ficheiros", "Ficheiros anexados aos equipamentos (manuais, certificados, etc.).", ""),
    "maquinas.eq_materiais": ("principal", "Materiais e peças em stock: código, nome, quantidade, unidade, custo, fornecedor, localização e mínimo.", ""),
    "maquinas.eq_mov": ("historico", "Movimentos de stock (entradas, saídas, estornos) com saldo, custo, motivo e documento.", "O saldo de cada material resulta destes movimentos."),
    "maquinas.eq_mov_ficheiros": ("ficheiros", "Ficheiros anexados aos movimentos de stock (guias, faturas).", ""),
    "maquinas.eq_mat_conv": ("config", "Conversões entre unidades de um material (fator).", ""),
    "maquinas.eq_mat_hab": ("config", "Materiais habituais de cada equipamento e verificação (quantidade e unidade).", ""),
    "maquinas.eq_fornecedores": ("config", "Fornecedores de materiais: nome, NIF, contactos e morada.", ""),
    "maquinas.eq_unidades": ("config", "Unidades de medida (nome e sigla).", ""),
    "maquinas.eq_tipos": ("config", "Tipos de verificação do plano de manutenção.", ""),
    "maquinas.eq_grupos": ("config", "Grupos de materiais (stock).", ""),
    "maquinas.eq_familias": ("config", "Famílias de materiais (dentro de um grupo).", ""),
    "maquinas.eq_egrupos": ("config", "Grupos de equipamentos (Cadastros › Famílias e grupos de equipamentos).", ""),
    "maquinas.eq_efamilias": ("config", "Famílias de equipamentos (dentro de um grupo de equipamentos).", ""),
    "maquinas.eq_avisos": ("sistema", "Marca os avisos de manutenção já enviados, para não repetir o mesmo aviso. Limpa-se sozinha ao fim de 500 dias.", ""),
    # ------------------------------------------------------------------ RMM
    "rmm.rmm_equipamentos": ("principal", "Os RMM (equipamentos de medição e monitorização): código, designação, tipo, marca, modelo, nº de série, detentor, localização, periodicidade, padrão e estado.", ""),
    "rmm.rmm_calibracoes": ("principal", "Calibrações e verificações de cada RMM: data, resultado, próxima, padrão usado, critério, certificado, executante e estado (concluída/anulada).", ""),
    "rmm.rmm_leituras": ("principal", "Pontos medidos em cada calibração: valor do padrão, valor do RMM, erro, incerteza, limite e resultado.", ""),
    "rmm.rmm_movimentos": ("historico", "Movimentos de cada RMM (entregas, devoluções, mudanças de detentor ou de local).", ""),
    "rmm.rmm_criterios": ("config", "Critérios de aceitação das calibrações (valor, unidade, regra, versão e validade).", ""),
    "rmm.rmm_tipos": ("config", "Tipos de RMM (paquímetro, manómetro, etc.) e periodicidade e instruções de cada um.", ""),
    "rmm.rmm_grupos": ("config", "Grupos de RMM.", ""),
    "rmm.rmm_familias": ("config", "Famílias de RMM (dentro de um grupo).", ""),
    "rmm.rmm_ficheiros": ("ficheiros", "Ficheiros dos RMM e das calibrações (certificados de calibração em PDF).", "Costuma pesar bastante."),
    "rmm.rmm_fotos": ("ficheiros", "A foto de cada RMM.", ""),
    # ------------------------------------------------------------------ Soldadura
    "soldadura.sol_certificados": ("principal", "Certificados de soldadores: soldador, processo, junta, posições, vencimento, validações e prazos. Cada alteração cria uma nova versão (o «grupo» liga as versões do mesmo certificado).", "A linha com «atual» verdadeiro é a versão em vigor."),
    "soldadura.sol_validacoes": ("principal", "Validações semestrais dos certificados (data, validade até, quem, entidade, anulações).", ""),
    "soldadura.sol_historico": ("historico", "Histórico de alterações de cada certificado (campo, antes, depois, motivo).", ""),
    "soldadura.sol_eps": ("principal", "Especificações de procedimento de soldadura (EPS/WPS): processos, junta, posição, espessuras, RQPS e imagem.", ""),
    "soldadura.sol_notas": ("config", "Notas fixas mostradas na Soldadura (títulos e textos).", ""),
    "soldadura.sol_ficheiros": ("ficheiros", "Ficheiros anexados aos certificados e validações (PDF dos certificados).", "Costuma pesar bastante."),
    "soldadura.sol_imagens": ("ficheiros", "Biblioteca de imagens da Soldadura (esquemas de juntas, etc.).", ""),
    "soldadura.sol_cert_imagens": ("config", "Liga cada certificado às imagens da biblioteca.", ""),
    # ------------------------------------------------------------------ Gestão Estratégica
    "estrategica.ge_indicadores": ("principal", "Indicadores de desempenho: número, processo, nome, sentido, unidade, meta, fórmula e responsável.", ""),
    "estrategica.ge_resultados": ("principal", "Resultados mensais de cada indicador (ano, mês, valor e origem).", ""),
    "estrategica.ge_dados": ("principal", "Dados de base mensais (valores que alimentam os indicadores): chave, ano, mês e valor.", ""),
    "estrategica.ge_dados_def": ("config", "Definição dos dados de base: descrição, unidade, tipo, frequência e responsável.", ""),
    "estrategica.ge_itens": ("principal", "Itens da análise de contexto e riscos (SWOT/riscos e oportunidades): quadrante, descrição, probabilidade, gravidade, medidas e responsável.", ""),
    "estrategica.ge_objetivos": ("config", "Objetivos ligados a cada indicador.", ""),
    "estrategica.ge_processos": ("config", "Lista dos processos do sistema de gestão.", ""),
    "estrategica.ge_indicadores_hist": ("historico", "Histórico de alterações dos indicadores (campo, antes, depois, motivo).", ""),
    "estrategica.ge_fecho": ("historico", "Fecho de cada ano (quem fechou e quando): depois de fechado, os dados do ano ficam protegidos.", ""),
    "estrategica.ge_revisao": ("principal", "Textos da revisão pela gestão de cada ano.", ""),
    "estrategica.ge_anexos": ("ficheiros", "Ficheiros anexados aos indicadores.", ""),
    # ------------------------------------------------------------------ Orçamentação
    "orcamentacao.orc_orcamentos": ("principal", "Os orçamentos: número, revisão, cliente, obra, datas, estado, parâmetros (custos, margens) e dados do documento do cliente. Cada revisão é uma linha.", "O «par_hash» serve para detetar se os parâmetros mudaram desde o envio."),
    "orcamentacao.orc_linhas": ("principal", "As linhas de cada orçamento (cada linha guarda os seus campos em JSON na coluna «dados»).", "É a tabela que mais cresce na Orçamentação."),
    "orcamentacao.orc_historico": ("historico", "Histórico de alterações de cada orçamento (quando, quem, campo, antes e depois).", ""),
    # ------------------------------------------------------------------ Auditorias
    "auditorias.aut_programa": ("principal", "O programa de auditorias: código, ano, tipo, âmbito, entidade, datas planeada/realizada e notas.", ""),
    "auditorias.aut_constatacoes": ("principal", "Constatações das auditorias (não conformidades, observações, oportunidades): norma, cláusula, descrição, estado e fecho.", ""),
    "auditorias.aut_eficacia": ("principal", "Ações e verificação de eficácia: descrição, responsável, prazo, executada e eficaz.", ""),
    "auditorias.aut_documentos": ("principal", "Índice dos documentos de auditoria arquivados (pasta, ficheiro, título, tipo, ano, páginas).", ""),
    "auditorias.aut_lacunas": ("principal", "Lacunas identificadas nas normas, com evidência, risco, ação, responsável, prazo e estado.", ""),
    "auditorias.aut_requisitos": ("config", "Requisitos cruzados entre as normas (ISO 9001, 14001, 45001, 19443), estado atual e prioridade.", ""),
    "auditorias.aut_fontes": ("config", "Fontes de informação a considerar e respetivos aspetos.", ""),
    "auditorias.aut_roteiro": ("principal", "Roteiro de implementação: fases, tarefas, responsáveis, datas e estado.", ""),
    "auditorias.aut_textos": ("config", "Textos editáveis das páginas de Auditorias (chave e texto).", ""),
    "auditorias.aut_historico": ("historico", "Histórico de alterações dos registos de Auditorias.", ""),
    "auditorias.aut_anexos": ("ficheiros", "Ficheiros anexados aos programas, constatações e ações de eficácia.", ""),
    # ------------------------------------------------------------------ Dossiers
    "dossiers.dos_dossiers": ("principal", "Os dossiers de obra: número, cliente, obra, local, revisão, estado e estrutura de pastas.", ""),
    "dossiers.dos_ficheiros": ("ficheiros", "Os ficheiros de cada dossier (certificados, relatórios, etc.), por item da estrutura.", "Costuma ser a tabela mais pesada do programa."),
}


def listar_tabelas(c):
    """Todas as tabelas do banco com o guia (módulo, categoria, descrição, nota) e o peso medido pelo PostgreSQL.
    «dados» = a tabela (inclui os ficheiros guardados nela), «indices» = os índices, «ficheiros» = a parte da tabela guardada à parte (TOAST: PDFs, fotos, textos grandes),
    «total» = tudo. «linhas» é a contagem exata. «colunas» = [[nome, tipo, obrigatória]] para o suporte."""
    cols = {}
    for r in c.execute("SELECT table_schema AS e, table_name AS t, column_name AS n, data_type AS d, is_nullable AS nul FROM information_schema.columns "
                       "WHERE table_schema NOT IN ('pg_catalog','information_schema') ORDER BY table_schema, table_name, ordinal_position").fetchall():
        cols.setdefault(r["e"] + "." + r["t"], []).append([r["n"], r["d"], r["nul"] == "NO"])
    out = []
    for r in c.execute("SELECT n.nspname AS e, c.relname AS t, pg_table_size(c.oid) AS dados, pg_indexes_size(c.oid) AS indices, pg_total_relation_size(c.oid) AS total, "
                       "COALESCE(pg_total_relation_size(NULLIF(c.reltoastrelid, 0)), 0) AS toast "
                       "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                       "WHERE c.relkind = 'r' AND n.nspname NOT IN ('pg_catalog','information_schema','pg_toast') ORDER BY n.nspname, c.relname").fetchall():
        nome = r["e"] + "." + r["t"]
        cat, desc, nota = T.get(nome, ("sistema", "Tabela sem descrição no guia (é nova: peça a quem programa para a descrever em guia_bd.py).", ""))
        n = c.execute('SELECT COUNT(*) AS n FROM "%s"."%s"' % (r["e"], r["t"])).fetchone()["n"]
        out.append({"nome": nome, "esquema": r["e"], "tabela": r["t"], "modulo": MODULOS.get(r["e"], r["e"]), "categoria": cat, "descricao": desc, "nota": nota,
                    "semGuia": nome not in T, "linhas": n, "dados": int(r["dados"]), "indices": int(r["indices"]), "ficheiros": int(r["toast"]), "total": int(r["total"]), "colunas": cols.get(nome, [])})
    bd = c.execute("SELECT current_database() AS nome, pg_database_size(current_database()) AS bytes, version() AS versao").fetchone()
    return {"bd": bd["nome"], "bytes": int(bd["bytes"]), "versao": bd["versao"], "categorias": CATEGORIAS, "tabelas": out}


def _tam(n):
    return "%.1f GB" % (n / 1073741824) if n >= 1073741824 else "%.1f MB" % (n / 1048576) if n >= 1048576 else "%d KB" % round(n / 1024)


def guia_pdf(c):
    """O guia da base de dados em PDF (para o suporte consultar fora do programa): uma secção por módulo, com o que cada tabela guarda e o peso."""
    import datetime
    from sgq.nucleo.pdf import Pdf
    g = listar_tabelas(c)
    pdf = Pdf("SGQ · Guia da base de dados · %s" % datetime.date.today().strftime("%d/%m/%Y"))
    pdf.cabecalho("Guia da base de dados", "%d tabelas · banco com %s · %s" % (len(g["tabelas"]), _tam(g["bytes"]), g["bd"]))
    por = {}
    for t in g["tabelas"]:
        por.setdefault(t["modulo"], []).append(t)
    for modulo in sorted(por):
        ts = sorted(por[modulo], key=lambda t: -t["total"])
        pdf.titulo_secao("%s (%d tabelas, %s)" % (modulo, len(ts), _tam(sum(t["total"] for t in ts))))
        pdf.tabela([("Tabela", 2.6), ("O que guarda", 5), ("Linhas", 0.9), ("Peso", 1)],
                   [[t["tabela"], t["descricao"] + ((" Nota: " + t["nota"]) if t["nota"] else ""), str(t["linhas"]), _tam(t["total"])] for t in ts], 8)
    return pdf.bytes()
