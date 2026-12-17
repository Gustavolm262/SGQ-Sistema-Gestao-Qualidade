"""Valores de origem do módulo Não Conformidades e Ações: fases, tipos de registo, listas de opções e campos do formulário.

Tudo o que aqui está é só o ponto de partida: na primeira utilização é gravado nas tabelas nc_tipos, nc_listas e nc_campos
(Configuração do módulo), e a partir daí é a base de dados que manda. A «categoria» de cada tipo é que decide o comportamento
(ex.: só as reclamações têm a fase «Resposta»), por isso um tipo pode ser renomeado à vontade."""

# Fases de cada registo, pela ordem do formulário. «Causas» e «Ações» são listas (várias linhas por registo).
SECCOES = ["Identificação", "Ocorrência", "Correção", "Causas", "Ações", "Eficácia", "Resposta", "Fecho"]
SECCOES_LISTA = {"Causas": "causa", "Ações": "acao"}   # secção -> grupo de campos que se repete
SECCOES_FECHO = ("Eficácia", "Fecho")                    # só quem tem o módulo «Eficácia e fecho» em «editar» altera estas fases

# Categorias de tipo de registo (decidem o comportamento) e o nome mostrado.
CATEGORIAS = {"nc": "Não conformidade", "rc": "Reclamação de cliente", "rf": "Reclamação ao fornecedor", "melhoria": "Ação de melhoria", "alteracao": "Alteração de obra"}
CAT_RECLAMACAO = ("rc", "rf")                            # têm «Entidade envolvida» e a fase «Resposta»
CAT_COM_CORRECAO = ("nc", "rc", "rf", "alteracao")       # só a melhoria não tem correção imediata

# (nome, categoria)
TIPOS = [("Não Conformidade", "nc"), ("Reclamação de Cliente", "rc"), ("Reclamação ao Fornecedor", "rf"), ("Ação de Melhoria", "melhoria"), ("Alteração Obra", "alteracao")]

# Listas de opções editáveis (além dos tipos de registo). A «decisão» da eficácia é fixa (o programa conta as «Eficaz»).
DECISOES = ("Eficaz", "Não Eficaz")
LISTAS = {
    "ident": ["Cliente", "Departamento Técnico", "Qualidade", "Produção", "Receção Material", "Montagem", "Administrativo", "Auditoria de Cliente",
              "Auditoria Interna", "Auditoria Externa", "Verificação de eficácia"],
    "dep": ["Administrativo-financeiro", "Técnico", "Produção", "Transformação", "Quinagem", "Assemblagem", "Soldadura", "Tratamento Superfície",
            "Expedição", "Montagem", "Qualidade", "Terceiro", "Outro"],
    "m": ["Material", "Máquina", "Método", "Meio Ambiente / Envolvente", "Medição", "Mão de Obra"],
    "tacao": ["Ação Melhoria", "Ação Corretiva", "Ação Preventiva"],
    "origem": ["Cliente", "Empresa"],
    "dest": ["Fornecedor", "Empresa"],
}
NOMES_LISTAS = {"ident": "Identificado por", "dep": "Departamentos / sectores", "m": "Causas (6M)", "tacao": "Tipos de ação",
                "origem": "Origem da resposta", "dest": "Destinatário da resposta"}

# Tipos de campo: t texto · a texto longo · d data · n número · s:<lista> escolha numa lista · m:dep várias opções da lista de departamentos
# Campos do formulário: (chave, rótulo, tipo, secção, categorias em que aparece (vazio = todas), grupo, obrigatório)
# As chaves são as do registo na API (camelCase). Os campos criados pela pessoa têm chave «x_…».
_RC = ("rc", "rf")
_NCT = CAT_COM_CORRECAO
CAMPOS = [
    ("ref", "Nº Ref", "t", "Identificação", (), "", 1), ("obra", "Obra", "t", "Identificação", (), "", 1),
    ("dataAbertura", "Data de abertura", "d", "Identificação", (), "", 1), ("identificadoPor", "Identificado por", "s:ident", "Identificação", (), "", 1),
    ("tipo", "Tipo", "s:tipo", "Identificação", (), "", 1), ("departamento", "Departamento / Sector", "m:dep", "Identificação", (), "", 1),
    ("entidade", "Entidade envolvida", "t", "Identificação", _RC, "", 1), ("reclAssoc", "Reclamação associada", "t", "Identificação", ("nc",), "", 0),
    ("ncSimilares", "NC similares", "t", "Identificação", ("nc", "rc"), "", 0),
    ("descricao", "Descrição da ocorrência", "a", "Ocorrência", (), "", 1),
    ("corrDesc", "Descrição da correção", "a", "Correção", _NCT, "", 1), ("corrCusto", "Custo da correção (€)", "n", "Correção", _NCT, "", 0),
    ("corrResp", "Responsável", "t", "Correção", _NCT, "", 1), ("corrData", "Data da correção", "d", "Correção", _NCT, "", 1),
    ("corrObs", "Observações", "a", "Correção", _NCT, "", 0),
    ("n", "Nº causa", "t", "Causas", (), "causa", 1), ("m", "M (6M)", "s:m", "Causas", (), "causa", 1),
    ("desc", "Identificação da causa", "a", "Causas", (), "causa", 1), ("colab", "Colaborador envolvido", "t", "Causas", (), "causa", 0),
    ("causa", "Causa assoc.", "t", "Ações", (), "acao", 1), ("tipo", "Tipo de ação", "s:tacao", "Ações", (), "acao", 1),
    ("desc", "Descrição da ação", "a", "Ações", (), "acao", 1), ("custo", "Custo (€)", "n", "Ações", (), "acao", 0),
    ("resp", "Responsável", "t", "Ações", (), "acao", 1), ("prazo", "Prazo", "d", "Ações", (), "acao", 1),
    ("conc", "Data de conclusão", "d", "Ações", (), "acao", 1), ("obs", "Observações", "a", "Ações", (), "acao", 0),
    ("eficForma", "Forma de avaliação da eficácia", "a", "Eficácia", (), "", 1), ("eficResp", "Responsável pela verificação", "t", "Eficácia", (), "", 1),
    ("eficPrazo", "Prazo de verificação", "d", "Eficácia", (), "", 1), ("eficData", "Data de conclusão", "d", "Eficácia", (), "", 1),
    ("eficDecisao", "Decisão", "s:decisao", "Eficácia", (), "", 1), ("eficJust", "Justificação da eficácia", "a", "Eficácia", (), "", 1),
    ("respOrigem", "Origem", "s:origem", "Resposta", _RC, "", 1), ("respDest", "Destinatário", "s:dest", "Resposta", _RC, "", 1),
    ("respProposta", "Proposta de solução / condições", "a", "Resposta", _RC, "", 1), ("respForn", "Resposta do fornecedor", "a", "Resposta", ("rf",), "", 1),
    ("respResp", "Responsável pela resposta", "t", "Resposta", _RC, "", 1), ("respData", "Data da resposta", "d", "Resposta", _RC, "", 1),
    ("respObs", "Observações", "a", "Resposta", _RC, "", 0),
    ("custoOutros", "Outros custos (€)", "n", "Fecho", (), "", 0), ("dataFecho", "Data de fecho", "d", "Fecho", (), "", 1),
    ("fechoObs", "Observações de fecho", "a", "Fecho", (), "", 0),
]
