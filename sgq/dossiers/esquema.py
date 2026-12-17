"""Esquema «dossiers» da base de dados: Dossiers de qualidade (dossier de controlo de qualidade de cada obra de estruturas metálicas).

Tabelas (prefixo «dos_»):
  dos_dossiers   um dossier: identificação da obra (nº, cliente, obra, local, classe de execução, data, revisão), a opção dos separadores vazios e o
                 ÍNDICE (capítulos e itens em português, inglês e francês) guardado em «estrutura» (JSON). Cada capítulo e item tem um código «id» próprio.
  dos_ficheiros  os documentos (PDF, JPG, PNG) carregados para cada item do índice («item» = código do item)
O modelo de índice que serve de ponto de partida de cada dossier novo fica na tabela «meta» (chave dos_modelo)."""

SCHEMA = "dossiers"

DDL = """
CREATE TABLE IF NOT EXISTS dos_dossiers(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  num TEXT NOT NULL, cli TEXT NOT NULL DEFAULT '', obra TEXT NOT NULL DEFAULT '', loc TEXT, exc TEXT NOT NULL DEFAULT 'EXC2', data TEXT, rev TEXT NOT NULL DEFAULT '00',
  vazios INTEGER NOT NULL DEFAULT 1, estado TEXT NOT NULL DEFAULT 'Em preparação', estrutura TEXT NOT NULL DEFAULT '[]',
  gerado_em TEXT, gerado_por TEXT, criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT, ver INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dos_ficheiros(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  dos_id INTEGER NOT NULL REFERENCES dos_dossiers(id) ON DELETE CASCADE, item TEXT NOT NULL, ordem INTEGER NOT NULL DEFAULT 0,
  nome TEXT NOT NULL, mime TEXT, tamanho INTEGER, conteudo BLOB NOT NULL, criado_por TEXT, criado_em TEXT);
CREATE INDEX IF NOT EXISTS ix_dos_fich ON dos_ficheiros(dos_id, item);
"""

NOVAS_COLUNAS = {}
