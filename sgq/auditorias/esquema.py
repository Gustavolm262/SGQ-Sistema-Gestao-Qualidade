"""Esquema «auditorias» da base de dados: Programa de Auditorias (adaptado do «Programa de Auditorias 2025-2027» da EMPRESA EXEMPLO).

Tabelas (prefixo «aut_»; o search_path junta os schemas, por isso os nomes não repetem os de outras áreas):
  aut_programa       uma auditoria do programa (ou revisão pela gestão / diagnóstico): código, ano, tipo, referencial, datas planeada e realizada
  aut_constatacoes   NC / OM / PAC / OBS das auditorias, com recorrência e estado
  aut_eficacia       ações com verificação de eficácia pendente (prazo, execução, decisão)
  aut_documentos     ficheiros do dossiê de auditorias (registo do arquivo)
  aut_lacunas        lacunas e inconsistências por fechar
  aut_roteiro        roteiro para as certificações ISO 14001, ISO 45001 e ISO 19443
  aut_requisitos     requisitos (cláusulas) acrescentados por cada norma
  aut_fontes         fontes de aspetos ambientais e perigos de SST
  aut_anexos         ficheiros anexados a uma auditoria, constatação ou verificação de eficácia (evidências)
  aut_historico      quem alterou o quê em cada registo (e o fecho e a reabertura das constatações)
  aut_textos         textos descritivos editáveis (só os que foram alterados; os de origem estão em dados.py)
Os estados «Realizada», «Em atraso»… calculam-se sempre a partir das datas (dados.py): não se guardam."""

SCHEMA = "auditorias"

DDL = """
CREATE TABLE IF NOT EXISTS aut_programa(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  cod TEXT NOT NULL, ano INTEGER NOT NULL, tipo TEXT NOT NULL DEFAULT '', ref TEXT, ambito TEXT, entidade TEXT, planeada TEXT, realizada TEXT,
  nc_pac INTEGER, om_obs INTEGER, pasta TEXT, notas TEXT, criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS aut_constatacoes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  cod TEXT NOT NULL, origem TEXT, data TEXT, tipo TEXT, norma TEXT, clausula TEXT, descr TEXT, ocorr TEXT, tema TEXT, relacionada TEXT, recorrencia TEXT, relevante TEXT,
  estado TEXT, pasta TEXT, criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS aut_eficacia(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ocorr TEXT NOT NULL, origem TEXT, tipo TEXT, descr TEXT, resp TEXT, prazo TEXT, executada TEXT, eficaz TEXT, obs TEXT,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS aut_documentos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  cod TEXT NOT NULL, pasta TEXT, ficheiro TEXT, titulo TEXT, tipo TEXT, ano INTEGER, pg_ini INTEGER, pg_fim INTEGER, pags INTEGER, repetido TEXT, obs TEXT,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS aut_lacunas(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  num INTEGER, lacuna TEXT NOT NULL, evidencia TEXT, risco TEXT, acao TEXT, resp TEXT, prazo TEXT, estado TEXT NOT NULL DEFAULT 'Por fechar',
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS aut_roteiro(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  fase TEXT NOT NULL, tarefa TEXT, norma TEXT, resp TEXT, inicio TEXT, fim TEXT, entregavel TEXT, estado TEXT NOT NULL DEFAULT 'Por iniciar',
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS aut_requisitos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  clausula TEXT NOT NULL, tema TEXT, iso9001 TEXT, iso14001 TEXT, iso45001 TEXT, iso19443 TEXT, estado_atual TEXT, prioridade TEXT,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS aut_fontes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  fonte TEXT NOT NULL, aspetos TEXT, criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS aut_anexos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  prog_id INTEGER REFERENCES aut_programa(id) ON DELETE CASCADE, cons_id INTEGER REFERENCES aut_constatacoes(id) ON DELETE CASCADE, efic_id INTEGER REFERENCES aut_eficacia(id) ON DELETE CASCADE,
  nome TEXT NOT NULL, mime TEXT, tamanho INTEGER, conteudo BLOB NOT NULL, nota TEXT, criado_por TEXT, criado_em TEXT);
CREATE TABLE IF NOT EXISTS aut_historico(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ent TEXT NOT NULL, reg_id INTEGER NOT NULL, em TEXT, por TEXT, acao TEXT, campo TEXT, antes TEXT, depois TEXT, motivo TEXT);
CREATE TABLE IF NOT EXISTS aut_textos(
  chave TEXT PRIMARY KEY, texto TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE INDEX IF NOT EXISTS ix_aut_anx_prog ON aut_anexos(prog_id);
CREATE INDEX IF NOT EXISTS ix_aut_anx_cons ON aut_anexos(cons_id);
CREATE INDEX IF NOT EXISTS ix_aut_anx_efic ON aut_anexos(efic_id);
CREATE INDEX IF NOT EXISTS ix_aut_hist ON aut_historico(ent, reg_id);
"""

# classe = Interna, Externa, Cliente ou Fornecedor (antes deduzia-se do texto do tipo/código); prog_id liga a constatação à sua auditoria; cons_id liga a eficácia à constatação;
# pessoa_id = o responsável (Pessoa), que recebe os avisos; fechada_em/decisao = fecho da constatação
NOVAS_COLUNAS = {
    "aut_programa": [("classe", "TEXT NOT NULL DEFAULT ''"), ("pessoa_id", "INTEGER")],
    "aut_constatacoes": [("classe", "TEXT NOT NULL DEFAULT ''"), ("prog_id", "INTEGER"), ("pessoa_id", "INTEGER"), ("fechada_em", "TEXT"), ("decisao", "TEXT")],
    "aut_eficacia": [("cons_id", "INTEGER"), ("pessoa_id", "INTEGER")],
    "aut_lacunas": [("pessoa_id", "INTEGER")],
}
