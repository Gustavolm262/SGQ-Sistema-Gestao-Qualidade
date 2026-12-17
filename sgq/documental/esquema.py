"""Esquema «documental» da base de dados.

Gestão documental: documentos, versões e leituras, tarefas (e anexos/comentários), ficheiros, normas e requisitos.

Tabelas: documentos, documento_requisito, doc_versoes, doc_leituras, tarefas, tarefa_ficheiros, tarefa_comentarios, ficheiros, ficheiro_versoes, normas, normas_ficheiros, requisitos
"""

SCHEMA = "documental"

# DDL (sintaxe base; o bd.py adapta-a ao PostgreSQL)
DDL = """
CREATE TABLE IF NOT EXISTS documentos(
  id TEXT PRIMARY KEY, cod TEXT NOT NULL, titulo TEXT NOT NULL, tipo TEXT,
  responsavel TEXT, versao TEXT, aprovacao TEXT, revisao TEXT, estado TEXT,
  obrigacao TEXT, localizacao TEXT, ordem INTEGER);
CREATE TABLE IF NOT EXISTS documento_requisito(
  doc_id TEXT NOT NULL REFERENCES documentos(id) ON DELETE CASCADE,
  req_id TEXT NOT NULL, PRIMARY KEY(doc_id, req_id));
CREATE TABLE IF NOT EXISTS doc_versoes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  doc_id TEXT NOT NULL, num INTEGER NOT NULL, versao TEXT NOT NULL DEFAULT '',
  dados TEXT NOT NULL, nota TEXT NOT NULL DEFAULT '', criado_por TEXT, criado_em TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_doc_versoes ON doc_versoes(doc_id, num);
CREATE TABLE IF NOT EXISTS doc_leituras(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  doc_id TEXT NOT NULL, versao TEXT NOT NULL DEFAULT '', utilizador TEXT NOT NULL, lido_em TEXT NOT NULL,
  UNIQUE(doc_id, versao, utilizador));
CREATE TABLE IF NOT EXISTS tarefas(
  id TEXT PRIMARY KEY, titulo TEXT NOT NULL, tipo TEXT, doc_cod TEXT,
  responsavel TEXT, prazo TEXT, estado TEXT, ordem INTEGER);
CREATE TABLE IF NOT EXISTS tarefa_ficheiros(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tarefa_id TEXT NOT NULL REFERENCES tarefas(id) ON DELETE CASCADE,
  nome TEXT NOT NULL, mime TEXT, tamanho INTEGER,
  criado_em TEXT DEFAULT CURRENT_TIMESTAMP, conteudo BLOB NOT NULL, criado_por TEXT);
CREATE INDEX IF NOT EXISTS ix_tarefa_ficheiros_tarefa ON tarefa_ficheiros(tarefa_id);
CREATE TABLE IF NOT EXISTS ficheiros(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  doc_id TEXT NOT NULL REFERENCES documentos(id) ON DELETE CASCADE,
  nome TEXT NOT NULL, mime TEXT, tamanho INTEGER,
  criado_em TEXT DEFAULT CURRENT_TIMESTAMP, conteudo BLOB NOT NULL);
CREATE INDEX IF NOT EXISTS ix_ficheiros_doc ON ficheiros(doc_id);
CREATE TABLE IF NOT EXISTS tarefa_comentarios(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tarefa_id TEXT NOT NULL REFERENCES tarefas(id) ON DELETE CASCADE,
  utilizador TEXT NOT NULL, nome TEXT NOT NULL, texto TEXT NOT NULL, criado_em TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_tarefa_comentarios ON tarefa_comentarios(tarefa_id, id);
CREATE TABLE IF NOT EXISTS ficheiro_versoes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ficheiro_id INTEGER NOT NULL REFERENCES ficheiros(id) ON DELETE CASCADE,
  numero INTEGER NOT NULL, nome TEXT NOT NULL, mime TEXT, tamanho INTEGER,
  conteudo BLOB NOT NULL, nota TEXT, criado_por TEXT, criado_em TEXT);
CREATE INDEX IF NOT EXISTS ix_ficheiro_versoes ON ficheiro_versoes(ficheiro_id, numero);
CREATE TABLE IF NOT EXISTS normas_ficheiros(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  norma TEXT NOT NULL, nome TEXT NOT NULL, mime TEXT NOT NULL DEFAULT 'application/pdf',
  tamanho INTEGER NOT NULL, conteudo BLOB NOT NULL,
  criado_por TEXT, criado_em TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS ix_normas_ficheiros_norma ON normas_ficheiros(norma, id);
CREATE TABLE IF NOT EXISTS normas(
  id TEXT PRIMARY KEY, nome TEXT NOT NULL UNIQUE COLLATE NOCASE,
  edicao TEXT NOT NULL DEFAULT '', prazos TEXT NOT NULL DEFAULT '', acao TEXT NOT NULL DEFAULT '',
  ordem INTEGER NOT NULL DEFAULT 0,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS requisitos(
  id TEXT PRIMARY KEY,
  norma_id TEXT NOT NULL REFERENCES normas(id) ON DELETE CASCADE,
  codigo TEXT NOT NULL, titulo TEXT NOT NULL, nota TEXT NOT NULL DEFAULT '',
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT,
  UNIQUE(norma_id, codigo));
CREATE INDEX IF NOT EXISTS ix_requisitos_norma ON requisitos(norma_id);
"""

# Colunas novas acrescentadas a tabelas que já existam (bases de dados antigas ficam intactas)
NOVAS_COLUNAS = {'documentos': [('responsavel_id', 'INTEGER REFERENCES pessoas(id) ON DELETE SET NULL'),
                ('criado_por', 'TEXT'),
                ('criado_em', 'TEXT'),
                ('alterado_por', 'TEXT'),
                ('alterado_em', 'TEXT'),
                ('rev', 'INTEGER NOT NULL DEFAULT 1'),
                ('leitura', 'INTEGER NOT NULL DEFAULT 0')],
 'tarefas': [('responsavel_id', 'INTEGER REFERENCES pessoas(id) ON DELETE SET NULL'),
             ('ref_externa', 'TEXT'),
             ('criado_por', 'TEXT'),
             ('criado_em', 'TEXT'),
             ('alterado_por', 'TEXT'),
             ('alterado_em', 'TEXT'),
             ('notificar', 'INTEGER NOT NULL DEFAULT 0'),
             ('periodicidade', "TEXT NOT NULL DEFAULT ''"),
             ('dia_auto', 'INTEGER'),
             ('proxima_auto', 'TEXT'),
             ('serie_id', 'TEXT'),
             ('data_auto', 'TEXT'),
             ('periodo_ym', 'TEXT'),
             ('area', 'TEXT'),
             ('rev', 'INTEGER NOT NULL DEFAULT 1')],
 'ficheiros': [('criado_por', 'TEXT'), ('numero', 'INTEGER NOT NULL DEFAULT 1'), ('nota', 'TEXT')]}
