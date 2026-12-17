"""Esquema «maquinas» da base de dados.

Equipamentos e materiais (RMM de máquinas): equipamentos, tipos de intervenção preventiva, unidades, materiais, planos, intervenções, fotos, avisos e movimentos de stock.

Tabelas: equipamentos, eq_tipos, eq_unidades, eq_fornecedores, eq_materiais, eq_mat_conv, eq_plano, eq_verif_hist, eq_intervencoes, eq_fotos, eq_ficheiros, eq_avisos, eq_mov, eq_mov_ficheiros, eq_mat_hab, eq_interv_edicoes, eq_interv_fotos, eq_grupos, eq_familias
"""

SCHEMA = "maquinas"

# DDL (sintaxe base; o bd.py adapta-a ao PostgreSQL)
DDL = """
CREATE TABLE IF NOT EXISTS eq_tipos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  texto TEXT NOT NULL UNIQUE COLLATE NOCASE, ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS eq_unidades(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE COLLATE NOCASE, sigla TEXT NOT NULL DEFAULT '', ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS eq_fornecedores(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE COLLATE NOCASE, nif TEXT NOT NULL DEFAULT '', contacto TEXT NOT NULL DEFAULT '', telefone TEXT NOT NULL DEFAULT '',
  email TEXT NOT NULL DEFAULT '', morada TEXT NOT NULL DEFAULT '', obs TEXT NOT NULL DEFAULT '', ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS eq_materiais(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE COLLATE NOCASE, unidade_id INTEGER NOT NULL REFERENCES eq_unidades(id),
  quantidade REAL NOT NULL DEFAULT 0, ativo INTEGER NOT NULL DEFAULT 1, obs TEXT NOT NULL DEFAULT '',
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS eq_grupos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE COLLATE NOCASE, ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS eq_familias(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  grupo_id INTEGER NOT NULL REFERENCES eq_grupos(id) ON DELETE CASCADE,
  nome TEXT NOT NULL, ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT,
  UNIQUE(grupo_id, nome));
CREATE TABLE IF NOT EXISTS eq_egrupos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE COLLATE NOCASE, ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS eq_efamilias(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  grupo_id INTEGER NOT NULL REFERENCES eq_egrupos(id) ON DELETE CASCADE,
  nome TEXT NOT NULL, ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT,
  UNIQUE(grupo_id, nome));
CREATE TABLE IF NOT EXISTS eq_mat_conv(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  material_id INTEGER NOT NULL REFERENCES eq_materiais(id) ON DELETE CASCADE,
  unidade_id INTEGER NOT NULL REFERENCES eq_unidades(id), fator REAL NOT NULL,
  UNIQUE(material_id, unidade_id));
CREATE TABLE IF NOT EXISTS equipamentos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  cod TEXT NOT NULL UNIQUE COLLATE NOCASE,
  descricao TEXT NOT NULL DEFAULT '', marca TEXT NOT NULL DEFAULT '', serie TEXT NOT NULL DEFAULT '',
  localizacao TEXT NOT NULL DEFAULT '', obs TEXT NOT NULL DEFAULT '',
  area_id INTEGER REFERENCES areas(id) ON DELETE SET NULL,
  responsavel_id INTEGER REFERENCES pessoas(id) ON DELETE SET NULL,
  ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS eq_plano(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  equipamento_id INTEGER NOT NULL REFERENCES equipamentos(id) ON DELETE CASCADE,
  tipo_id INTEGER NOT NULL REFERENCES eq_tipos(id),
  n INTEGER NOT NULL DEFAULT 12, u TEXT NOT NULL DEFAULT 'm', ultima TEXT,
  UNIQUE(equipamento_id, tipo_id));
CREATE TABLE IF NOT EXISTS eq_verif_hist(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  equipamento_id INTEGER NOT NULL REFERENCES equipamentos(id) ON DELETE CASCADE,
  tipo_id INTEGER, texto TEXT NOT NULL, data TEXT, nova TEXT, origem TEXT, por TEXT, em TEXT);
CREATE INDEX IF NOT EXISTS ix_eq_verif_hist ON eq_verif_hist(equipamento_id, id);
CREATE TABLE IF NOT EXISTS eq_intervencoes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  equipamento_id INTEGER NOT NULL REFERENCES equipamentos(id) ON DELETE CASCADE,
  extra INTEGER NOT NULL DEFAULT 0, tipo_extra TEXT, descricao TEXT,
  quem TEXT NOT NULL DEFAULT '', utilizador TEXT,
  inicio TEXT NOT NULL, fim TEXT, dia TEXT NOT NULL, data_exec TEXT, segundos INTEGER,
  obs TEXT NOT NULL DEFAULT '', sem_materiais INTEGER NOT NULL DEFAULT 0,
  materiais TEXT NOT NULL DEFAULT '[]', itens TEXT NOT NULL DEFAULT '[]', concluido_por TEXT);
CREATE INDEX IF NOT EXISTS ix_eq_int_eq ON eq_intervencoes(equipamento_id, id);
CREATE INDEX IF NOT EXISTS ix_eq_int_dia ON eq_intervencoes(dia);
CREATE TABLE IF NOT EXISTS eq_interv_edicoes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  interv_id INTEGER NOT NULL REFERENCES eq_intervencoes(id) ON DELETE CASCADE,
  por TEXT NOT NULL, em TEXT NOT NULL, mudancas TEXT NOT NULL DEFAULT '[]');
CREATE INDEX IF NOT EXISTS ix_eq_ied ON eq_interv_edicoes(interv_id);
CREATE TABLE IF NOT EXISTS eq_interv_fotos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  interv_id INTEGER NOT NULL REFERENCES eq_intervencoes(id) ON DELETE CASCADE,
  nome TEXT NOT NULL DEFAULT '', mime TEXT NOT NULL, conteudo BLOB NOT NULL,
  por TEXT, em TEXT);
CREATE INDEX IF NOT EXISTS ix_eq_ifoto ON eq_interv_fotos(interv_id);
CREATE TABLE IF NOT EXISTS eq_fotos(
  equipamento_id INTEGER PRIMARY KEY REFERENCES equipamentos(id) ON DELETE CASCADE,
  mime TEXT NOT NULL, conteudo BLOB NOT NULL, atualizado_em TEXT);
CREATE TABLE IF NOT EXISTS eq_ficheiros(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  equipamento_id INTEGER NOT NULL REFERENCES equipamentos(id) ON DELETE CASCADE,
  nome TEXT NOT NULL, mime TEXT, tamanho INTEGER, conteudo BLOB NOT NULL,
  criado_por TEXT, criado_em TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS ix_eq_ficheiros ON eq_ficheiros(equipamento_id, id);
CREATE TABLE IF NOT EXISTS eq_avisos(chave TEXT PRIMARY KEY, criado_em TEXT);
CREATE TABLE IF NOT EXISTS eq_mov(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  quando TEXT NOT NULL, material_id INTEGER, material TEXT NOT NULL, tipo TEXT NOT NULL,
  qtd REAL NOT NULL, saldo REAL, custo REAL NOT NULL DEFAULT 0, unidade TEXT NOT NULL DEFAULT '',
  motivo TEXT NOT NULL DEFAULT '', utilizador TEXT, interv_id INTEGER, equipamento_id INTEGER, equipamento TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS ix_eq_mov_mat ON eq_mov(material_id, id);
CREATE INDEX IF NOT EXISTS ix_eq_mov_quando ON eq_mov(quando);
CREATE TABLE IF NOT EXISTS eq_mov_ficheiros(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  mov_id INTEGER NOT NULL REFERENCES eq_mov(id) ON DELETE CASCADE,
  nome TEXT NOT NULL, mime TEXT, tamanho INTEGER, conteudo BLOB NOT NULL,
  criado_por TEXT, criado_em TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS ix_eq_mov_ficheiros ON eq_mov_ficheiros(mov_id, id);
CREATE TABLE IF NOT EXISTS eq_mat_hab(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  equipamento_id INTEGER, tipo_id INTEGER,
  material_id INTEGER NOT NULL, qtd REAL NOT NULL, unidade_id INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS ix_eq_mat_hab ON eq_mat_hab(tipo_id, equipamento_id);
"""

# Colunas novas acrescentadas a tabelas que já existam (bases de dados antigas ficam intactas)
NOVAS_COLUNAS = {'equipamentos': [('setor_id', 'INTEGER REFERENCES setores(id) ON DELETE SET NULL'), ('grupo', "TEXT NOT NULL DEFAULT ''"), ('familia', "TEXT NOT NULL DEFAULT ''")],
                 'eq_mov': [('fornecedor_id', 'INTEGER'), ('fornecedor', "TEXT NOT NULL DEFAULT ''"), ('documento', "TEXT NOT NULL DEFAULT ''"), ('estorno_de', 'INTEGER'), ('anul', "TEXT NOT NULL DEFAULT ''")],
                 'eq_intervencoes': [('pausado_desde', 'TEXT'), ('pausa_seg', 'INTEGER NOT NULL DEFAULT 0')],
                 'eq_materiais': [('codigo', "TEXT NOT NULL DEFAULT ''"),
                  ('fornecedor', "TEXT NOT NULL DEFAULT ''"),
                  ('fornecedor_id', 'INTEGER'),
                  ('localizacao', "TEXT NOT NULL DEFAULT ''"),
                  ('grupo', "TEXT NOT NULL DEFAULT ''"),
                  ('familia', "TEXT NOT NULL DEFAULT ''"),
                  ('custo', 'REAL NOT NULL DEFAULT 0'),
                  ('minimo', 'REAL NOT NULL DEFAULT 0')]}
