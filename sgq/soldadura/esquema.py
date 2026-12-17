"""Esquema «soldadura» da base de dados.

Soldadura = certificados de soldadores (qualificação por ensaio), os seus prazos (validade externa e revalidação interna de 6 em 6 meses),
as EPS (especificações do procedimento de soldadura) a que cada certificado dá habilitação, e os PDF dos certificados.

Tabelas (todas com o prefixo «sol_»: o search_path junta os schemas, por isso os nomes não podem repetir os de outras áreas):
  sol_certificados   um registo por VERSÃO de cada certificado. «grupo» é o identificador do certificado ao longo das versões (o id da 1.ª versão);
                     «atual» = 1 só na versão em vigor. As versões anteriores ficam como histórico.
  sol_eps            as EPS (com a imagem da folha)
  sol_ficheiros      PDF (ou imagens) dos certificados: ligados ao «grupo» e, em «cert_id», à VERSÃO a que pertencem (cada versão guarda o seu PDF)
  sol_notas          avisos de qualidade dos dados trazidos na importação inicial («Dados a corrigir»)
  sol_imagens        CADASTRO DE IMAGENS (desenhos da posição e do tipo de soldadura): cada imagem existe uma só vez e liga-se a vários certificados
  sol_historico      histórico de alterações de cada certificado (ligado ao «grupo»): quem, quando, o quê (campo, antes e depois) e o motivo
  sol_cert_imagens   liga o certificado (pelo «grupo», por isso vale para todas as versões) às imagens do cadastro; serve de filtro nas listas
  sol_validacoes     registo das validações de cada certificado (ligado ao «grupo»): tipo «int» = revalidação interna (de 6 em 6 meses; «prevista»=1 = ainda por confirmar, gerada ao criar o certificado), «ext» = validação
                     externa (prolonga o vencimento do certificado). Não se apagam: anulam-se, com motivo (ficam visíveis e deixam de contar).
"""

SCHEMA = "soldadura"

# DDL (sintaxe base; o bd.py adapta-a ao PostgreSQL). Datas em texto ISO (AAAA-MM-DD), como no resto do programa.
DDL = """
CREATE TABLE IF NOT EXISTS sol_certificados(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  grupo INTEGER NOT NULL DEFAULT 0, versao INTEGER NOT NULL DEFAULT 1, atual INTEGER NOT NULL DEFAULT 1,
  soldador_num TEXT NOT NULL, soldador_nome TEXT NOT NULL, codigo TEXT NOT NULL, chave TEXT NOT NULL,
  processo TEXT, junta TEXT, posicoes TEXT,
  execucao TEXT, vencimento TEXT, ult_validacao TEXT, prox_validacao TEXT,
  obs TEXT, em_prazos INTEGER NOT NULL DEFAULT 1, origem TEXT, qual TEXT, notas_versao TEXT,
  criado_por TEXT, criado_em TEXT, alterado_por TEXT, alterado_em TEXT);
CREATE TABLE IF NOT EXISTS sol_eps(
  n INTEGER PRIMARY KEY, titulo TEXT, processos TEXT, junta TEXT, posicao TEXT, espessuras TEXT, rqps TEXT,
  multipasse INTEGER NOT NULL DEFAULT 0, especial TEXT, versao TEXT, tm DOUBLE PRECISION, tx DOUBLE PRECISION, imagem BLOB, mime TEXT);
CREATE TABLE IF NOT EXISTS sol_ficheiros(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  grupo INTEGER NOT NULL, nome TEXT NOT NULL, mime TEXT, tamanho INTEGER, conteudo BLOB NOT NULL, criado_por TEXT, criado_em TEXT);
CREATE TABLE IF NOT EXISTS sol_notas(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  titulo TEXT NOT NULL, texto TEXT NOT NULL, ordem INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS sol_validacoes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  grupo INTEGER NOT NULL, tipo TEXT NOT NULL, data TEXT NOT NULL, ate TEXT, por TEXT, entidade TEXT, obs TEXT, origem TEXT,
  anulada INTEGER NOT NULL DEFAULT 0, anulada_motivo TEXT, anulada_por TEXT, anulada_em TEXT, criado_por TEXT, criado_em TEXT);
CREATE TABLE IF NOT EXISTS sol_imagens(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL, descricao TEXT, mime TEXT, tamanho INTEGER, conteudo BLOB NOT NULL, criado_por TEXT, criado_em TEXT);
CREATE TABLE IF NOT EXISTS sol_cert_imagens(
  grupo INTEGER NOT NULL, imagem_id INTEGER NOT NULL, PRIMARY KEY(grupo, imagem_id));
CREATE TABLE IF NOT EXISTS sol_historico(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  grupo INTEGER NOT NULL, em TEXT, por TEXT, acao TEXT NOT NULL, campo TEXT, antes TEXT, depois TEXT, motivo TEXT);
CREATE INDEX IF NOT EXISTS ix_sol_hist_grupo ON sol_historico(grupo, id);
CREATE INDEX IF NOT EXISTS ix_sol_val_grupo ON sol_validacoes(grupo, tipo);
CREATE INDEX IF NOT EXISTS ix_sol_cert_grupo ON sol_certificados(grupo, versao);
CREATE INDEX IF NOT EXISTS ix_sol_cert_chave ON sol_certificados(chave, atual);
CREATE INDEX IF NOT EXISTS ix_sol_fich_grupo ON sol_ficheiros(grupo);
"""

# Colunas novas acrescentadas a tabelas que já existam (bases de dados antigas ficam intactas)
# manter_valido: a pessoa confirma que este certificado é válido por si (número próprio), mesmo que outro, mais recente, cubra tudo o que ele qualifica;
# tira-o do cálculo automático de «substituído por» (ver sgq/soldadura/calculo.py:substituicoes)
NOVAS_COLUNAS = {'sol_certificados': [('pessoa_id', 'INTEGER'), ('manter_valido', 'INTEGER NOT NULL DEFAULT 0')], 'sol_ficheiros': [('cert_id', 'INTEGER'), ('val_id', 'INTEGER'), ('outro', 'INTEGER NOT NULL DEFAULT 0')], 'sol_eps': [('imagem_nome', 'TEXT')], 'sol_validacoes': [('prevista', 'INTEGER NOT NULL DEFAULT 0'), ('antes', 'TEXT')]}
