"""Esquema «orcamentacao» da base de dados: Orçamentação (orçamentos de fabrico e montagem de estruturas metálicas).

Tabelas (prefixo «orc_»: o search_path junta os schemas, por isso os nomes não podem repetir os de outras áreas):
  orc_orcamentos  um orçamento (cabeçalho: nº, revisão, cliente, obra, distância, tratamento, validade, estado, especificação do cliente, capa…)
  orc_historico   o que mudou em cada orçamento (quem, quando, campo, valor de antes e de depois)
  orc_linhas      as linhas de cada orçamento, pela ordem em que aparecem. Cada linha guarda o que se escolheu (tipo, capítulo, material, perfil,
                  quantidade, margem, valores manuais) em «dados» (JSON): os custos NÃO se guardam, calculam-se sempre (calculo.py)
Os parâmetros (preços do aço, custos horários, percentagens…) e a configuração dos avisos ficam na tabela «meta» (chaves orc_*)."""

SCHEMA = "orcamentacao"

DDL = """
CREATE TABLE IF NOT EXISTS orc_orcamentos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  num TEXT NOT NULL, rev INTEGER NOT NULL DEFAULT 0, cliente TEXT NOT NULL DEFAULT '', obra TEXT NOT NULL DEFAULT '', local TEXT, data TEXT NOT NULL,
  pessoa_id INTEGER, por TEXT, km DOUBLE PRECISION NOT NULL DEFAULT 100, esq TEXT NOT NULL DEFAULT 'C3-M', exc TEXT NOT NULL DEFAULT 'EXC2', extra TEXT,
  valid INTEGER NOT NULL DEFAULT 30, mont_sel TEXT NOT NULL DEFAULT 'auto', contacto TEXT, email TEXT, prazo_sem INTEGER, pag TEXT, descr TEXT,
  sec TEXT, sp TEXT, img TEXT, estado TEXT NOT NULL DEFAULT 'Em elaboração',
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT, ver INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS orc_linhas(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  orc_id INTEGER NOT NULL REFERENCES orc_orcamentos(id) ON DELETE CASCADE, ordem INTEGER NOT NULL DEFAULT 0, dados TEXT NOT NULL DEFAULT '{}');
CREATE INDEX IF NOT EXISTS ix_orc_linhas_orc ON orc_linhas(orc_id, ordem);
CREATE TABLE IF NOT EXISTS orc_historico(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  orc_id INTEGER NOT NULL REFERENCES orc_orcamentos(id) ON DELETE CASCADE, em TEXT NOT NULL, por TEXT, acao TEXT NOT NULL DEFAULT '', campo TEXT, antes TEXT, depois TEXT);
CREATE INDEX IF NOT EXISTS ix_orc_hist_orc ON orc_historico(orc_id, id);
CREATE INDEX IF NOT EXISTS ix_orc_orc_num ON orc_orcamentos(num);
"""

# par_hash/total_env/par_em: «fotografia» tirada quando o orçamento fecha (Enviado…): impressão digital dos Parâmetros e total nessa altura
# ajuste: (8.6.152, substituído por «ajustes» em 8.6.158) coluna antiga, por usar — fica para trás por não haver «DROP COLUMN» nestas migrações
# ajustes: acerto manual (+/-) a cada componente do custo (Preparação, Fabrico, Soldadura…), na Decomposição do preço do Resumo de custos — JSON {chave: valor};
#          nunca entra no cálculo nem em nenhum relatório/documento do cliente, só no «Total ajustado» que só aparece nesse ecrã
NOVAS_COLUNAS = {'orc_orcamentos': [('par_hash', 'TEXT'), ('total_env', 'DOUBLE PRECISION'), ('par_em', 'TEXT'), ('ajuste', 'DOUBLE PRECISION NOT NULL DEFAULT 0'), ('ajustes', "TEXT NOT NULL DEFAULT '{}'")]}
