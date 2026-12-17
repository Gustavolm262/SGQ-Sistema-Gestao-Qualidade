"""Esquema «nc» da base de dados: Não Conformidades e Ações.

Um REGISTO (nc_registos) é uma não conformidade, uma reclamação (de cliente ou ao fornecedor), uma ação de melhoria ou uma alteração de obra.
Cada registo percorre 8 fases (identificação, ocorrência, correção, causas, ações, eficácia, resposta e fecho). As CAUSAS e as AÇÕES são
tabelas filhas (vários por registo); os DEPARTAMENTOS também (um registo pode envolver vários).

Tabelas (todas com o prefixo «nc_»: o search_path junta os schemas, por isso os nomes não podem repetir os de outras áreas):
  nc_tipos, nc_listas, nc_campos, nc_campo_tipos   configuração (tipos de registo, listas de opções, campos do formulário)
  nc_registos, nc_registo_dep, nc_causas, nc_acoes  os dados
  nc_historico                                      quem alterou o quê em cada registo
"""

SCHEMA = "nc"

# DDL (sintaxe base; o bd.py adapta-a ao PostgreSQL). Valores decimais em DOUBLE PRECISION (REAL do PostgreSQL só tem 7 algarismos).
# Datas em texto ISO (AAAA-MM-DD), como no resto do programa.
DDL = """
CREATE TABLE IF NOT EXISTS nc_tipos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE COLLATE NOCASE, categoria TEXT NOT NULL DEFAULT 'nc', ordem INTEGER NOT NULL DEFAULT 0, ativo INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS nc_listas(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  lista TEXT NOT NULL, valor TEXT NOT NULL, ordem INTEGER NOT NULL DEFAULT 0, UNIQUE(lista, valor));
CREATE TABLE IF NOT EXISTS nc_campos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  chave TEXT NOT NULL, rotulo TEXT NOT NULL, tipo TEXT NOT NULL DEFAULT 't', seccao TEXT NOT NULL, grupo TEXT NOT NULL DEFAULT '',
  obrigatorio INTEGER NOT NULL DEFAULT 1, ordem INTEGER NOT NULL DEFAULT 0, UNIQUE(chave, grupo));
CREATE TABLE IF NOT EXISTS nc_campo_tipos(
  campo_id INTEGER NOT NULL REFERENCES nc_campos(id) ON DELETE CASCADE,
  tipo_id INTEGER NOT NULL REFERENCES nc_tipos(id) ON DELETE CASCADE,
  PRIMARY KEY(campo_id, tipo_id));
CREATE TABLE IF NOT EXISTS nc_registos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ref TEXT NOT NULL UNIQUE, tipo_id INTEGER NOT NULL REFERENCES nc_tipos(id),
  obra TEXT, data_abertura TEXT, identificado_por TEXT, entidade TEXT, descricao TEXT, recl_associada TEXT, nc_similares TEXT,
  corr_desc TEXT, corr_custo DOUBLE PRECISION, corr_resp TEXT, corr_data TEXT, corr_obs TEXT,
  efic_forma TEXT, efic_resp TEXT, efic_prazo TEXT, efic_data TEXT, efic_decisao TEXT, efic_just TEXT,
  resp_origem TEXT, resp_dest TEXT, resp_proposta TEXT, resp_forn TEXT, resp_resp TEXT, resp_data TEXT, resp_obs TEXT,
  custo_outros DOUBLE PRECISION, data_fecho TEXT, fecho_obs TEXT,
  arquivada INTEGER NOT NULL DEFAULT 0, so_identificacao INTEGER NOT NULL DEFAULT 0, extras TEXT, origem TEXT,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS nc_registo_dep(
  registo_id INTEGER NOT NULL REFERENCES nc_registos(id) ON DELETE CASCADE, departamento TEXT NOT NULL,
  PRIMARY KEY(registo_id, departamento));
CREATE TABLE IF NOT EXISTS nc_causas(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  registo_id INTEGER NOT NULL REFERENCES nc_registos(id) ON DELETE CASCADE, ordem INTEGER NOT NULL DEFAULT 0,
  n TEXT, m TEXT, descricao TEXT, colaborador TEXT, extras TEXT);
CREATE TABLE IF NOT EXISTS nc_acoes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  registo_id INTEGER NOT NULL REFERENCES nc_registos(id) ON DELETE CASCADE, ordem INTEGER NOT NULL DEFAULT 0,
  causa TEXT, tipo TEXT, descricao TEXT, custo DOUBLE PRECISION, responsavel TEXT, prazo TEXT, conclusao TEXT, obs TEXT, extras TEXT);
CREATE TABLE IF NOT EXISTS nc_historico(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  registo_id INTEGER NOT NULL REFERENCES nc_registos(id) ON DELETE CASCADE, quando TEXT NOT NULL, utilizador TEXT, texto TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_nc_reg_data ON nc_registos(data_abertura);
CREATE INDEX IF NOT EXISTS ix_nc_causas_reg ON nc_causas(registo_id);
CREATE INDEX IF NOT EXISTS ix_nc_acoes_reg ON nc_acoes(registo_id);
CREATE INDEX IF NOT EXISTS ix_nc_hist_reg ON nc_historico(registo_id);
"""

# Colunas novas acrescentadas a tabelas que já existam (bases de dados antigas ficam intactas)
NOVAS_COLUNAS = {}
