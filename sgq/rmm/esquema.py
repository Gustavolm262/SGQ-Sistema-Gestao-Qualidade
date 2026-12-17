"""Esquema «rmm» da base de dados.

RMM = recursos de monitorização e medição: equipamentos sujeitos a verificação, tipos, critérios de aceitação (com versões),
verificações e leituras, movimentos (trocas, atribuições…) e ficheiros (certificados). O detentor e o executante ligam-se às Pessoas.

Tabelas: rmm_tipos, rmm_criterios, rmm_equipamentos, rmm_calibracoes, rmm_leituras, rmm_movimentos, rmm_ficheiros
(todas com o prefixo «rmm_»: o search_path junta os schemas, por isso os nomes não podem repetir os de outras áreas).
"""

SCHEMA = "rmm"

# DDL (sintaxe base; o bd.py adapta-a ao PostgreSQL). Valores decimais em DOUBLE PRECISION (REAL do PostgreSQL só tem 7 algarismos).
DDL = """
CREATE TABLE IF NOT EXISTS rmm_tipos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE COLLATE NOCASE, periodicidade INTEGER, instrucao TEXT);
CREATE TABLE IF NOT EXISTS rmm_criterios(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  grupo TEXT NOT NULL, versao INTEGER NOT NULL, nome TEXT NOT NULL, tipo_id INTEGER REFERENCES rmm_tipos(id) ON DELETE SET NULL,
  valor DOUBLE PRECISION, unidade TEXT, relativo INTEGER NOT NULL DEFAULT 0, regra TEXT NOT NULL DEFAULT 'conservadora',
  fonte TEXT, notas TEXT, valido_desde TEXT, valido_ate TEXT, revisto_em TEXT, revisto_por TEXT, ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, UNIQUE(grupo, versao));
CREATE TABLE IF NOT EXISTS rmm_equipamentos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  codigo TEXT NOT NULL UNIQUE, designacao TEXT NOT NULL, tipo_id INTEGER REFERENCES rmm_tipos(id) ON DELETE SET NULL,
  marca TEXT, modelo TEXT, n_serie TEXT, detentor TEXT, detentor_id INTEGER REFERENCES pessoas(id) ON DELETE SET NULL, localizacao TEXT,
  sujeito INTEGER NOT NULL DEFAULT 1, modo TEXT, periodicidade INTEGER, padrao_id INTEGER REFERENCES rmm_equipamentos(id) ON DELETE SET NULL,
  criterio_id INTEGER REFERENCES rmm_criterios(id) ON DELETE SET NULL, e_padrao INTEGER NOT NULL DEFAULT 0,
  erro_padrao DOUBLE PRECISION, incerteza_padrao DOUBLE PRECISION, un_padrao TEXT,
  estado TEXT NOT NULL DEFAULT 'Ativo', obs TEXT, origem TEXT, criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS rmm_calibracoes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  equipamento_id INTEGER NOT NULL REFERENCES rmm_equipamentos(id), tipo TEXT NOT NULL, data TEXT NOT NULL,
  estado TEXT NOT NULL DEFAULT 'Rascunho', resultado TEXT, proxima TEXT,
  padrao_id INTEGER, padrao_cod TEXT, erro_padrao DOUBLE PRECISION, incerteza_padrao DOUBLE PRECISION,
  criterio_id INTEGER, crit_nome TEXT, crit_valor DOUBLE PRECISION, crit_unidade TEXT, crit_relativo INTEGER, crit_regra TEXT, crit_fonte TEXT, crit_versao INTEGER,
  entidade TEXT, certificado TEXT, executante TEXT, executante_id INTEGER REFERENCES pessoas(id) ON DELETE SET NULL,
  acao TEXT, impacto TEXT, obs TEXT, justificacao_prox TEXT, origem TEXT,
  criado_por TEXT, criado_em TEXT, concluido_por TEXT, concluido_em TEXT, anulado_por TEXT, anulado_em TEXT, anulado_motivo TEXT);
CREATE TABLE IF NOT EXISTS rmm_leituras(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  calibracao_id INTEGER NOT NULL REFERENCES rmm_calibracoes(id) ON DELETE CASCADE, ordem INTEGER, descricao TEXT,
  v_padrao DOUBLE PRECISION, v_eq DOUBLE PRECISION, unidade TEXT, erro_padrao DOUBLE PRECISION, incerteza DOUBLE PRECISION, limite DOUBLE PRECISION,
  erro DOUBLE PRECISION, erro_total DOUBLE PRECISION, resultado TEXT);
CREATE TABLE IF NOT EXISTS rmm_movimentos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  equipamento_id INTEGER NOT NULL REFERENCES rmm_equipamentos(id) ON DELETE CASCADE, data TEXT NOT NULL, tipo TEXT NOT NULL,
  de TEXT, de_id INTEGER, para TEXT, para_id INTEGER, notas TEXT, criado_por TEXT, criado_em TEXT);
CREATE TABLE IF NOT EXISTS rmm_ficheiros(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  equipamento_id INTEGER REFERENCES rmm_equipamentos(id) ON DELETE CASCADE,
  calibracao_id INTEGER REFERENCES rmm_calibracoes(id) ON DELETE CASCADE,
  nome TEXT NOT NULL, mime TEXT, tamanho INTEGER, conteudo BLOB NOT NULL, criado_por TEXT, criado_em TEXT);
CREATE TABLE IF NOT EXISTS rmm_grupos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE COLLATE NOCASE, ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS rmm_familias(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  grupo_id INTEGER NOT NULL REFERENCES rmm_grupos(id) ON DELETE CASCADE,
  nome TEXT NOT NULL, ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT,
  UNIQUE(grupo_id, nome));
CREATE TABLE IF NOT EXISTS rmm_fotos(
  equipamento_id INTEGER PRIMARY KEY REFERENCES rmm_equipamentos(id) ON DELETE CASCADE,
  mime TEXT NOT NULL, conteudo BLOB NOT NULL, atualizado_em TEXT, atualizado_por TEXT);
CREATE INDEX IF NOT EXISTS ix_rmm_cal_eq ON rmm_calibracoes(equipamento_id, data);
CREATE INDEX IF NOT EXISTS ix_rmm_fich_eq ON rmm_ficheiros(equipamento_id);
CREATE INDEX IF NOT EXISTS ix_rmm_fich_cal ON rmm_ficheiros(calibracao_id);
"""

# Colunas novas acrescentadas a tabelas que já existam (bases de dados antigas ficam intactas)
NOVAS_COLUNAS = {'rmm_tipos': [('categoria', "TEXT NOT NULL DEFAULT 'verificacao'"), ('padrao_id', 'INTEGER REFERENCES rmm_equipamentos(id) ON DELETE SET NULL')],
 'rmm_calibracoes': [('categoria', "TEXT NOT NULL DEFAULT 'verificacao'")],
 'rmm_equipamentos': [('grupo', "TEXT NOT NULL DEFAULT ''"), ('familia', "TEXT NOT NULL DEFAULT ''")]}
