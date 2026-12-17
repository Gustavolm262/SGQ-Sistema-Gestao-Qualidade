"""Esquema «estrategica» da base de dados: Gestão Estratégica (indicadores, dados de base, riscos e oportunidades, revisão pela gestão).

Tabelas (todas com o prefixo «ge_»: o search_path junta os schemas, por isso os nomes não podem repetir os de outras áreas):
  ge_processos     cadastro dos processos (Gestão Estratégica, Comercial, Produção…) a que cada indicador pertence
  ge_indicadores   os indicadores (nº, nome, processo, responsável, sentido da meta, meta, unidade, como se calcula). Não se apagam: desativam-se
  ge_indicadores_hist  histórico das alterações de cada indicador (meta, sentido, unidade, periodicidade, fórmula, responsável, nome, processo, situação): quem, quando, antes e depois
  ge_resultados    resultado de cada indicador por ano e mês (os escritos à mão e o histórico trazido do programa anterior)
  ge_dados_def     cadastro dos «dados de base» (volume de negócios, toneladas, horas…): quem os preenche (ligado a uma Pessoa), se somam ou fazem média e de quanto em quanto tempo se preenchem (mensal, trimestral, semestral ou anual)
  ge_dados         valor de cada dado de base por ano e mês
  ge_objetivos     objetivos gerais da qualidade (cada um ligado a um indicador)
  ge_itens         contexto (SWOT) e registo de riscos e oportunidades: pontos fortes/fracos, oportunidades e ameaças com probabilidade e severidade
  ge_revisao       texto de cada ponto da Revisão pela Gestão, por ano
  ge_anexos        evidências anexadas a cada indicador (PDF, imagens, Excel, Word, CSV) para as auditorias
  ge_fecho         anos fechados («congelados»): quem fechou, quando e a nota
(ge_itens também guarda o indicador e o processo a que cada risco ou oportunidade se liga)
"""

SCHEMA = "estrategica"

DDL = """
CREATE TABLE IF NOT EXISTS ge_processos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE COLLATE NOCASE, ordem INTEGER NOT NULL DEFAULT 0, ativo INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS ge_indicadores(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  num INTEGER NOT NULL UNIQUE, processo_id INTEGER REFERENCES ge_processos(id), nome TEXT NOT NULL,
  sentido TEXT NOT NULL DEFAULT '', unidade TEXT, meta DOUBLE PRECISION, monit TEXT NOT NULL DEFAULT 'M', formula TEXT, nota TEXT,
  ordem INTEGER NOT NULL DEFAULT 0, ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT, pessoa_id INTEGER);
CREATE TABLE IF NOT EXISTS ge_indicadores_hist(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ind_id INTEGER NOT NULL REFERENCES ge_indicadores(id) ON DELETE CASCADE, campo TEXT NOT NULL, antes TEXT, depois TEXT, motivo TEXT,
  por TEXT, em TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ge_resultados(
  ind_id INTEGER NOT NULL REFERENCES ge_indicadores(id) ON DELETE CASCADE, ano INTEGER NOT NULL, mes INTEGER NOT NULL,
  valor DOUBLE PRECISION NOT NULL, origem TEXT, alterado_por TEXT, alterado_em TEXT,
  PRIMARY KEY(ind_id, ano, mes));
CREATE TABLE IF NOT EXISTS ge_dados_def(
  chave TEXT PRIMARY KEY, descricao TEXT NOT NULL, unidade TEXT, pessoa_id INTEGER, resp_texto TEXT,
  tipo TEXT NOT NULL DEFAULT 's', freq TEXT NOT NULL DEFAULT 'M', ordem INTEGER NOT NULL DEFAULT 0, ativo INTEGER NOT NULL DEFAULT 1,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS ge_dados(
  chave TEXT NOT NULL, ano INTEGER NOT NULL, mes INTEGER NOT NULL, valor DOUBLE PRECISION NOT NULL, alterado_por TEXT, alterado_em TEXT,
  PRIMARY KEY(chave, ano, mes));
CREATE TABLE IF NOT EXISTS ge_objetivos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ind_id INTEGER NOT NULL REFERENCES ge_indicadores(id) ON DELETE CASCADE, texto TEXT NOT NULL, ordem INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS ge_itens(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ref TEXT NOT NULL UNIQUE, quadrante TEXT NOT NULL, descricao TEXT NOT NULL, prob INTEGER NOT NULL DEFAULT 0, sev INTEGER NOT NULL DEFAULT 0,
  resp_texto TEXT, pessoa_id INTEGER, medida TEXT, origem TEXT, ind_id INTEGER, processo_id INTEGER,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS ge_anexos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ind_id INTEGER NOT NULL REFERENCES ge_indicadores(id) ON DELETE CASCADE, nome TEXT NOT NULL, mime TEXT, tamanho INTEGER, conteudo BLOB NOT NULL, nota TEXT,
  criado_por TEXT, criado_em TEXT);
CREATE TABLE IF NOT EXISTS ge_fecho(
  ano INTEGER PRIMARY KEY, por TEXT NOT NULL, em TEXT NOT NULL, nota TEXT);
CREATE TABLE IF NOT EXISTS ge_revisao(
  ano INTEGER NOT NULL, chave TEXT NOT NULL, texto TEXT, alterado_por TEXT, alterado_em TEXT, PRIMARY KEY(ano, chave));
CREATE INDEX IF NOT EXISTS ix_ge_res_ano ON ge_resultados(ano);
CREATE INDEX IF NOT EXISTS ix_ge_anexos_ind ON ge_anexos(ind_id);
CREATE INDEX IF NOT EXISTS ix_ge_hist_ind ON ge_indicadores_hist(ind_id, id);
CREATE INDEX IF NOT EXISTS ix_ge_dados_ano ON ge_dados(ano, chave);
"""

# Colunas novas acrescentadas a tabelas que já existam (bases de dados antigas ficam intactas)
NOVAS_COLUNAS = {'ge_indicadores': [('pessoa_id', 'INTEGER')], 'ge_itens': [('ind_id', 'INTEGER'), ('processo_id', 'INTEGER')]}
