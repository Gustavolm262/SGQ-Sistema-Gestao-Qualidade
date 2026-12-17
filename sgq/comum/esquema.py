"""Esquema «comum» da base de dados.

Dados partilhados por todo o programa: pessoas, áreas, setores, utilizadores e permissões, sessões, auditoria, perfis, lixeira, e-mail, notificações e relatórios personalizados.

Tabelas: pessoas, areas, setores, utilizadores, utilizador_permissoes, sessoes, auditoria, logotipo, perfis, lixeira, fila_email, meta, notificacoes, notificacoes_lidas, eq_relatorios
"""

SCHEMA = "comum"

# DDL (sintaxe base; o bd.py adapta-a ao PostgreSQL)
DDL = """
CREATE TABLE IF NOT EXISTS pessoas(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL, setor TEXT, ativo INTEGER NOT NULL DEFAULT 1,
  extra TEXT NOT NULL DEFAULT '{}',
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS acesso_registo(
  entidade TEXT NOT NULL, registo TEXT NOT NULL, tipo TEXT NOT NULL CHECK(tipo IN ('setor','utilizador')), ref INTEGER NOT NULL,
  PRIMARY KEY(entidade, registo, tipo, ref));
CREATE TABLE IF NOT EXISTS areas(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE COLLATE NOCASE, ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS setores(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE COLLATE NOCASE, ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS utilizadores(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE COLLATE NOCASE,
  pessoa_id INTEGER REFERENCES pessoas(id) ON DELETE SET NULL,
  papel TEXT NOT NULL DEFAULT 'utilizador' CHECK(papel IN ('admin','utilizador')),
  senha_hash TEXT NOT NULL, ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, ultimo_login TEXT);
CREATE TABLE IF NOT EXISTS utilizador_permissoes(
  utilizador_id INTEGER PRIMARY KEY REFERENCES utilizadores(id) ON DELETE CASCADE,
  acesso_utilizadores INTEGER NOT NULL DEFAULT 0,
  acesso_auditoria INTEGER NOT NULL DEFAULT 0,
  excluir_anexos INTEGER NOT NULL DEFAULT 0,
  gerir_normas INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessoes(
  token_hash TEXT PRIMARY KEY,
  utilizador_id INTEGER NOT NULL REFERENCES utilizadores(id) ON DELETE CASCADE,
  criado_em TEXT, expira_em TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS auditoria(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  quando TEXT NOT NULL, utilizador TEXT NOT NULL, acao TEXT NOT NULL,
  entidade TEXT NOT NULL, entidade_id TEXT, referencia TEXT, detalhe TEXT);
CREATE INDEX IF NOT EXISTS ix_auditoria_id ON auditoria(id DESC);
CREATE TABLE IF NOT EXISTS importacoes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  quando TEXT NOT NULL, utilizador TEXT NOT NULL, entidade TEXT NOT NULL, ficheiro TEXT,
  ids TEXT NOT NULL, desfeita_em TEXT, desfeita_por TEXT);
CREATE TABLE IF NOT EXISTS logotipo(
  id INTEGER PRIMARY KEY, mime TEXT NOT NULL, conteudo BLOB NOT NULL, atualizado_em TEXT);
CREATE TABLE IF NOT EXISTS perfis(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE, descricao TEXT, modulos TEXT NOT NULL, extras TEXT NOT NULL,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS lixeira(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  entidade TEXT NOT NULL, ref_id TEXT NOT NULL, titulo TEXT NOT NULL, dados TEXT NOT NULL,
  info TEXT, lote TEXT, apagado_por TEXT, apagado_em TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fila_email(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  notificacao_id INTEGER, destino TEXT NOT NULL, assunto TEXT NOT NULL, corpo TEXT NOT NULL,
  criado_em TEXT NOT NULL, tentativas INTEGER NOT NULL DEFAULT 0, ultima_tentativa TEXT, enviado_em TEXT, erro TEXT);
CREATE TABLE IF NOT EXISTS meta(chave TEXT PRIMARY KEY, valor TEXT);
CREATE TABLE IF NOT EXISTS notificacoes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tarefa_id TEXT, titulo TEXT NOT NULL, mensagem TEXT NOT NULL, prazo TEXT,
  responsavel_id INTEGER, responsavel TEXT, origem TEXT, criado_em TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_notificacoes_resp ON notificacoes(responsavel_id, id DESC);
CREATE TABLE IF NOT EXISTS notificacoes_lidas(
  notificacao_id INTEGER NOT NULL REFERENCES notificacoes(id) ON DELETE CASCADE,
  utilizador_id INTEGER NOT NULL REFERENCES utilizadores(id) ON DELETE CASCADE,
  lida_em TEXT NOT NULL, PRIMARY KEY(notificacao_id, utilizador_id));
CREATE TABLE IF NOT EXISTS eq_relatorios(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE COLLATE NOCASE, pipe TEXT NOT NULL, tipo TEXT NOT NULL DEFAULT 'a4',
  larg REAL NOT NULL, alt REAL NOT NULL, def TEXT NOT NULL DEFAULT '{}',
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS cenarios_colunas(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  lista TEXT NOT NULL, nome TEXT NOT NULL, dono_id INTEGER REFERENCES utilizadores(id) ON DELETE SET NULL,
  chaves TEXT NOT NULL, criado_em TEXT);
CREATE INDEX IF NOT EXISTS ix_cenarios_lista ON cenarios_colunas(lista);
CREATE TABLE IF NOT EXISTS biblioteca_imagens(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL, mime TEXT NOT NULL, conteudo BLOB NOT NULL, criado_por TEXT, criado_em TEXT);
"""

# Colunas novas acrescentadas a tabelas que já existam (bases de dados antigas ficam intactas)
NOVAS_COLUNAS = {'notificacoes': [('tipo', 'TEXT')],
 'fila_email': [('conta_id', 'INTEGER'), ('modulo', 'TEXT'), ('anexos', 'TEXT')],
 'setores': [('cor', 'TEXT'),
             ('vis_doc', 'INTEGER NOT NULL DEFAULT 1'),
             ('vis_maq', 'INTEGER NOT NULL DEFAULT 1'),
             ('vis_rmm', 'INTEGER NOT NULL DEFAULT 1'),
             ('vis_sol', 'INTEGER NOT NULL DEFAULT 0'),
             ('vis_est', 'INTEGER NOT NULL DEFAULT 1'),
             ('vis_orc', 'INTEGER NOT NULL DEFAULT 1'),
             ('vis_aud', 'INTEGER NOT NULL DEFAULT 1')],
 'eq_relatorios': [('modulo', "TEXT NOT NULL DEFAULT 'maq'")],
 'utilizadores': [('preferencias', 'TEXT')],
 'areas': [('cor', 'TEXT')],
 'perfis': [('config', 'TEXT')],
 'pessoas': [('email', 'TEXT'),
             ('codigo', 'TEXT'),
             ('cargo', 'TEXT'),
             ('obs', 'TEXT'),
             ('ausente_de', 'TEXT'),
             ('ausente_ate', 'TEXT'),
             ('substituto_id', 'INTEGER'),
             ('num_soldador', 'TEXT'),
             ('area_id', 'INTEGER REFERENCES areas(id) ON DELETE SET NULL'),
             ('setor_id', 'INTEGER')],
 'sessoes': [('ip', 'TEXT'), ('agente', 'TEXT'), ('ultimo_uso', 'TEXT')],
 'utilizador_permissoes': [('gerir_normas', 'INTEGER NOT NULL DEFAULT 0'),
                           ('acesso_configuracoes', 'INTEGER NOT NULL DEFAULT 0'),
                           ('modulos', 'TEXT'),
                           ('config', 'TEXT'),
                           ('extras', 'TEXT')]}
