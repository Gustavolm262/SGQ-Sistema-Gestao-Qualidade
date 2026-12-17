"""Auditorias › descrição das entidades (uma só descrição serve a validação, as rotas, a Reciclagem e o ecrã).

Cada entidade tem: tabela, nome para a Reciclagem/auditoria, campo de título e a lista de campos
(chave = nome da coluna, tipo, rótulo, obrigatório, tamanho máximo, opções).
Tipos: t texto curto · ta texto longo · i inteiro · dl data (AAAA-MM-DD) ou texto curto · s escolha (as opções são sugestões; texto livre até ao tamanho máximo, salvo «fixa»)
· p Pessoa (id de «pessoas») · r ligação a outra lista (id; «ref» diz qual). «ro» = só se altera por uma ação própria (fechar a constatação), nunca pelo formulário."""

CLASSES = ("Interna", "Externa", "Cliente", "Fornecedor")

ESTADOS_LAC = ("Por fechar", "Em curso", "Fechada", "Já existe (localizar)")
ESTADOS_ROT = ("Por iniciar", "Em curso", "Concluída", "Bloqueada")
ESTADOS_CONS = ("A confirmar", "Aberta", "Em curso", "Fechada – eficaz", "Fechada – não eficaz", "Reaberta", "Validada pela SGS")
TIPOS_CONS = ("NC", "OM", "OBS", "PAC maior", "PAC menor")
PRIORIDADES = ("Alta", "Média", "Baixa")


DECISOES = ("Eficaz", "Não eficaz")


def C(chave, tipo, rot, obrig=False, mx=300, ops=None, fixa=False, ref=None, ro=False):
    return {"k": chave, "t": tipo, "rot": rot, "ob": obrig, "mx": mx, "ops": list(ops) if ops else None, "fixa": fixa, "ref": ref, "ro": ro}


ENT = {
    "prog": {"tab": "aut_programa", "ent": "aut_programa", "titulo": "cod", "unico": "cod", "nome": "Auditoria do programa", "campos": [
        C("cod", "t", "Código", True, 30), C("ano", "i", "Ano", True), C("classe", "s", "Classe", True, 20, CLASSES, True), C("tipo", "s", "Tipo", True, 60), C("ref", "t", "Referencial", False, 100),
        C("ambito", "t", "Âmbito / processos", False, 300), C("entidade", "t", "Auditor / entidade", False, 200), C("pessoa_id", "p", "Responsável (Pessoa)"), C("planeada", "dl", "Planeada", False, 40),
        C("realizada", "dl", "Realizada", False, 40), C("nc_pac", "i", "NC / PAC (só vale se não houver constatações ligadas)", False), C("om_obs", "i", "OM / OBS (só vale se não houver constatações ligadas)", False), C("pasta", "t", "Pasta do arquivo", False, 300),
        C("notas", "ta", "Notas", False, 2000)]},
    "cons": {"tab": "aut_constatacoes", "ent": "aut_constatacao", "titulo": "cod", "unico": "cod", "nome": "Constatação", "campos": [
        C("cod", "t", "Referência", True, 40), C("classe", "s", "Classe", True, 20, CLASSES, True), C("prog_id", "r", "Auditoria do programa", False, ref="prog"), C("origem", "t", "Origem (texto)", False, 100),
        C("data", "dl", "Data", False, 40), C("tipo", "s", "Tipo", True, 40, TIPOS_CONS),
        C("norma", "t", "Norma", False, 100), C("clausula", "t", "Cláusula", False, 100), C("descr", "ta", "Descrição", False, 3000), C("ocorr", "t", "Ocorrência (Imp. 851.01)", False, 60),
        C("tema", "t", "Tema", False, 200), C("relacionada", "t", "Relacionada com", False, 200), C("recorrencia", "s", "Recorrência", False, 40, ("Sim", "Parcial", "Não")),
        C("relevante", "t", "Relevante para", False, 100), C("pessoa_id", "p", "Responsável (Pessoa)"), C("estado", "s", "Estado", False, 100, ESTADOS_CONS), C("pasta", "t", "Pasta do arquivo", False, 300),
        C("fechada_em", "dl", "Fechada em", False, 40, ro=True), C("decisao", "s", "Decisão de eficácia", False, 30, DECISOES, True, ro=True)]},
    "efic": {"tab": "aut_eficacia", "ent": "aut_eficacia", "titulo": "ocorr", "unico": None, "nome": "Verificação de eficácia", "campos": [
        C("ocorr", "t", "Ocorrência", True, 60), C("cons_id", "r", "Constatação", False, ref="cons"), C("origem", "t", "Origem", False, 100), C("tipo", "s", "Tipo", False, 60, ("Correção", "Causa", "Ação corretiva", "Verificação")),
        C("descr", "ta", "Descrição", False, 3000), C("resp", "t", "Responsável (texto)", False, 100), C("pessoa_id", "p", "Responsável (Pessoa)"), C("prazo", "dl", "Prazo", False, 40), C("executada", "dl", "Executada / verificada em", False, 40),
        C("eficaz", "s", "Decisão de eficácia", False, 30, ("Eficaz", "Não eficaz"), True), C("obs", "ta", "Observação no registo", False, 2000)]},
    "docs": {"tab": "aut_documentos", "ent": "aut_documento", "titulo": "ficheiro", "unico": "cod", "nome": "Documento do dossiê", "campos": [
        C("cod", "t", "ID", True, 30), C("pasta", "t", "Pasta", False, 300), C("ficheiro", "t", "Ficheiro", True, 300), C("titulo", "t", "Título", False, 400), C("tipo", "t", "Tipo", False, 100),
        C("ano", "i", "Ano", False), C("pg_ini", "i", "Pág. inicial (PDF original)", False), C("pg_fim", "i", "Pág. final (PDF original)", False), C("pags", "i", "Páginas", False),
        C("repetido", "t", "Repetido em", False, 300), C("obs", "ta", "Observações", False, 2000)]},
    "lac": {"tab": "aut_lacunas", "ent": "aut_lacuna", "titulo": "lacuna", "unico": None, "nome": "Lacuna", "campos": [
        C("num", "i", "Nº", False), C("lacuna", "ta", "Lacuna / inconsistência", True, 2000), C("evidencia", "ta", "Evidência no dossiê", False, 2000), C("risco", "ta", "Risco", False, 2000),
        C("acao", "ta", "Ação sugerida", False, 2000), C("resp", "t", "Responsável (texto)", False, 100), C("pessoa_id", "p", "Responsável (Pessoa)"), C("prazo", "dl", "Prazo", False, 40),
        C("estado", "s", "Estado", True, 40, ESTADOS_LAC, True)]},
    "rot": {"tab": "aut_roteiro", "ent": "aut_roteiro", "titulo": "tarefa", "unico": None, "nome": "Tarefa do roteiro", "campos": [
        C("fase", "t", "Fase", True, 100), C("tarefa", "ta", "Tarefa", True, 2000), C("norma", "t", "Norma(s)", False, 100), C("resp", "t", "Responsável", False, 100),
        C("inicio", "dl", "Início", False, 40), C("fim", "dl", "Fim", False, 40), C("entregavel", "ta", "Entregável", False, 1000), C("estado", "s", "Estado", True, 40, ESTADOS_ROT, True)]},
    "req": {"tab": "aut_requisitos", "ent": "aut_requisito", "titulo": "clausula", "unico": None, "nome": "Requisito", "campos": [
        C("clausula", "t", "Cláusula", True, 60), C("tema", "t", "Tema", False, 200), C("iso9001", "ta", "ISO 9001 (já certificada)", False, 2000), C("iso14001", "ta", "ISO 14001 acrescenta", False, 2000),
        C("iso45001", "ta", "ISO 45001 acrescenta", False, 2000), C("iso19443", "ta", "ISO 19443 acrescenta", False, 2000), C("estado_atual", "ta", "Estado atual (dossiê)", False, 2000),
        C("prioridade", "s", "Prioridade", False, 20, PRIORIDADES, True)]},
    "fon": {"tab": "aut_fontes", "ent": "aut_fonte", "titulo": "fonte", "unico": None, "nome": "Fonte de aspetos e perigos", "campos": [
        C("fonte", "t", "Fonte", True, 300), C("aspetos", "ta", "Aspetos e perigos", False, 2000)]},
}
