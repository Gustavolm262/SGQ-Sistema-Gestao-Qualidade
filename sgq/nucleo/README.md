# Núcleo

Base do sistema, sem regras de negócio de nenhum módulo: configuração, ligação à BD, schemas, cópias, versão, servidor HTTP e arranque.

## Ficheiros

| Ficheiro | O que contém |
|---|---|
| `arranque.py` | main(): lê a configuração, liga à BD, arranca as threads de fundo (cópias, e-mail, tarefas periódicas) e o servidor HTTP/HTTPS. Também --repor-senha e --criar-admin. |
| `atualizar.py` | Atualização guiada: o administrador envia o .zip da atualização, o programa verifica-o, mostra o que muda, guarda cópia dos ficheiros substituídos (para reverter), aplica e pede o reinício. |
| `auditoria.py` | auditar(): grava uma linha no registo de auditoria (quem, quando, o quê). |
| `autoverificacao.py` | Verificação da instalação: depois de uma atualização (e quando o suporte pedir em Diagnóstico) o servidor testa-se a si próprio. |
| `bd.py` | CAMADA DE BASE DE DADOS do SGQ. Serve dois motores com a MESMA interface, para o resto do código não saber qual está a usar: - PostgreSQL → modo REDE (vários utilizadores em simultâneo, em computadores diferentes). Recomendado. |
| `bd_acesso.py` | Abrir a ligação à base de dados (ligar), nome do motor, e os metadados/versão dos dados (_meta, _versao) usados para a atualização automática dos ecrãs. |
| `config.py` | Configuração do SGQ (rede, base de dados, HTTPS). A configuração lê-se, por esta ordem de prioridade (a primeira que existir ganha): 1. opções na linha de comandos (ex.: --porta 9000, --rede, --banco postgresql://...) 2. |
| `constantes.py` | Caminhos (BASE, STATIC, DADOS), limites (tamanho máximo de ficheiro/JSON, duração da sessão, horizonte das tarefas periódicas), nome do cookie e a configuração em uso (CFG, preenchida no arranque). |
| `copias.py` | Cópias de segurança: configuração, agendamento diário/por hora, criar/listar/apagar/restaurar (pg_dump/pg_restore no PostgreSQL), cópia externa e informação para o painel Configurações › Cópias. |
| `diagnostico.py` | Diagnóstico para o administrador: leitura do registo do servidor (dados/servidor.log e os 3 anteriores) com filtros, e lista de novidades por versão. |
| `erros.py` | ErroHTTP (erro com código HTTP, apanhado pelo servidor) e NAO_TRATADO (marca devolvida por uma área quando a rota pedida não é dela). |
| `esquema.py` | Schemas do PostgreSQL: um por área (comum, documental, maquinas, rmm, nc). |
| `http.py` | Classe Pedido (servidor HTTP): autenticação, resposta JSON/ficheiros, ficheiros estáticos, login/logout/senha. Junta as rotas das áreas (comum, documental, maquinas) e despacha cada pedido GET/PUT/POST/DELETE. |
| `log.py` | Ficheiro de registo (log) rotativo do servidor. |
| `migracoes.py` | Arranque da base de dados: iniciar_bd() (cria schemas e tabelas, migra, semeia dados iniciais) e migrar() (acrescenta colunas novas a tabelas existentes). |
| `pdf.py` | Escritor de PDF «à mão» (só biblioteca padrão): páginas A4, texto Helvetica com acentos, tabelas que continuam na página seguinte. Usado pelas fichas em PDF da Soldadura, Máquinas e RMM. |
| `novidades.py` | O que mudou em cada versão (Configurações › Diagnóstico › Novidades). Acrescente uma entrada no TOPO a cada release, com a mesma VERSAO de versao.py (formato ano.entrega.release, ex.: 2026.27.2). |
| `pg_minimo.py` | Driver mínimo de PostgreSQL (sobre a biblioteca «libpq» que vem com o PostgreSQL). |
| `util.py` | Funções pequenas partilhadas: data/hora atual (agora), somar horas e limpar texto (_txt). |
| `versao.py` | Versão do programa (VERSAO), deteção de ficheiros desatualizados (MANIFESTO dos ficheiros estáticos com o seu «build»), informação do servidor e pedido de reinício. |

## Detalhe por ficheiro

### `arranque.py`

main(): lê a configuração, liga à BD, arranca as threads de fundo (cópias, e-mail, tarefas periódicas) e o servidor HTTP/HTTPS. Também --repor-senha e --criar-admin.

- Funções:
  - `repor_senha()` — Recuperação: python server.py --repor-senha UTILIZADOR (só quem tem acesso ao servidor).
  - `criar_admin()` — Cria o primeiro administrador a partir do servidor (útil sem navegador local):
  - `main()`
- + 11 funções auxiliares internas (começam por `_`).

### `atualizar.py`

Atualização guiada: o administrador envia o .zip da atualização, o programa verifica-o, mostra o que muda, guarda cópia dos ficheiros substituídos (para reverter), aplica e pede o reinício. Nunca mexe em dados/, config.ini nem em ficheiros fora do programa.

- Constantes/variáveis: `PASTA`, `PENDENTE`, `REVERSAO_AUTO`, `MAX_ZIP`, `MAX_DESCOMPRIMIDO`, `MAX_FICHEIROS`, `RAIZES`, `RAIZ_FICHEIROS`, `PROIBIDOS`, `LISTA_REMOVIDOS`, `MANTER_REGISTOS`, `MANTER_COPIAS`, `HISTORICO`
- Funções:
  - `previsao()` — Verifica o .zip enviado e guarda-o à espera da confirmação. Devolve o que vai mudar, os avisos e os erros.
  - `aplicar()`
  - `podar()` — Liberta espaço: das atualizações antigas apaga a pasta inteira (ficheiros antigos e pacote) e passa o manifesto para um único
  - `listar()`
  - `reverter()`
  - `marcar_bd_falhou()` — O arranque falhou por a base de dados não responder: isso não é culpa da atualização, por isso não conta para a reversão automática.
  - `confirmar()` — Chamado quando o servidor novo já responde: a atualização pendente fica confirmada (deixa de poder ser revertida sozinha).
  - `processar_reversao_automatica()` — Depois de um arranque que seguiu uma reversão automática: avisa os administradores (Notificações) e guarda o motivo no log.
  - `estado_atualizacao()` — A última atualização (para o ecrã): estado «pendente», «confirmada», «revertida-auto», «revertida» ou «aplicada», e se há aviso por ler.
  - `limpar_aviso()`
- + 17 funções auxiliares internas (começam por `_`).

### `auditoria.py`

auditar(): grava uma linha no registo de auditoria (quem, quando, o quê).

- Constantes/variáveis: `AUDITORIA_MESES_PADRAO`
- Funções:
  - `auditar()` — Regista na mesma transação da alteração: ou grava tudo ou nada.
  - `purgar_auditoria()` — Apaga da auditoria o que tem mais de N meses (por omissão 36) e deixa uma linha a dizê-lo. Corre com as tarefas periódicas.

### `autoverificacao.py`

Verificação da instalação: depois de uma atualização (e quando o suporte pedir em Diagnóstico) o servidor testa-se a si próprio.

- Constantes/variáveis: `ROTAS_API`
- Funções:
  - `verificar_instalacao()` — Corre todos os testes. Devolve {"ok": bool, "falhas": [texto…], "testes": n}.
- + 6 funções auxiliares internas (começam por `_`).

### `bd.py`

CAMADA DE BASE DE DADOS do SGQ. Serve dois motores com a MESMA interface, para o resto do código não saber qual está a usar: - PostgreSQL → modo REDE (vários utilizadores em simultâneo, em computadores diferentes). Recomendado. - SQLite → um único ficheiro local (dados/sgi.db). Útil para testes ou uso num só computador.

- Classes: `ErroIntegridade`, `Linha`, `Ligacao`, `CursorPG`
- Constantes/variáveis: `URL`, `SEARCH_PATH`, `TAMANHO_POOL`, `TABELAS_COM_ID`
- Funções:
  - `configurar()` — Define a ligação PostgreSQL (ou '' para SQLite). Chamado no arranque do servidor.
  - `usa_postgres()`
  - `nome_driver()`
  - `esquema_para_postgres()` — Converte o esquema (escrito em SQLite) para PostgreSQL.
  - `ligar()` — Abre uma ligação (PostgreSQL se configurado, senão o ficheiro SQLite indicado). Feche com .close().
- + 10 funções auxiliares internas (começam por `_`).

### `bd_acesso.py`

Abrir a ligação à base de dados (ligar), nome do motor, e os metadados/versão dos dados (_meta, _versao) usados para a atualização automática dos ecrãs.

- Funções:
  - `ligar()` — Abre uma ligação à base de dados (PostgreSQL em rede, ou SQLite local). Feche sempre com c.close().
  - `NOME_BANCO()` — Nome mostrado no topo do site.
- + 2 funções auxiliares internas (começam por `_`).

### `config.py`

Configuração do SGQ (rede, base de dados, HTTPS). A configuração lê-se, por esta ordem de prioridade (a primeira que existir ganha): 1. opções na linha de comandos (ex.: --porta 9000, --rede, --banco postgresql://...) 2. variáveis de ambiente (SGI_DATABASE_URL, SGI_HOST, SGI_PORTA, ...) 3. ficheiro config.ini (ao lado do server.py) — veja config.exemplo.ini 4. valores por omissão (só neste computador, porta 8080, base de dados SQLite)

- Constantes/variáveis: `OMISSAO`
- Funções:
  - `carregar()`
  - `banco_sem_senha()` — Para mostrar no ecrã sem expor a palavra-passe.
- + 2 funções auxiliares internas (começam por `_`).

### `constantes.py`

Caminhos (BASE, STATIC, DADOS), limites (tamanho máximo de ficheiro/JSON, duração da sessão, horizonte das tarefas periódicas), nome do cookie e a configuração em uso (CFG, preenchida no arranque).

- Constantes/variáveis: `SEM_JANELA`, `BASE`, `STATIC`, `DADOS`, `DB`, `MAX_FICHEIRO`, `MAX_JSON`, `SESSAO_HORAS`, `HORIZONTE_MESES`, `CFG`, `COOKIE`, `PBKDF2_ITER`, `RE_USER`

### `copias.py`

Cópias de segurança: configuração, agendamento diário/por hora, criar/listar/apagar/restaurar (pg_dump/pg_restore no PostgreSQL), cópia externa e informação para o painel Configurações › Cópias.

- Constantes/variáveis: `BACKUP_PADRAO`, `PASTA_COPIAS`, `SUFIXO_CONFIG`
- Funções:
  - `ler_backup_cfg()` — Configuração das cópias: o que foi guardado em Configurações › Cópias; o que faltar vem do config.ini.
  - `validar_backup_cfg()`
  - `gravar_backup_cfg()`
  - `copia_seguranca()` — Cópia automática diária à hora configurada. Se o computador estava desligado a essa hora, a cópia faz-se logo que o servidor
  - `caminho_config_copia()` — Caminho do config.ini guardado junto com a cópia «nome» (404 se essa cópia não o tem).
  - `listar_copias()`
  - `info_backup()`
  - `copia_agora()` — Cria já uma cópia (a pedido, ou como rede de segurança antes de restaurar). Devolve o nome do ficheiro.
  - `apagar_copia()`
  - `restaurar_copia()` — Repõe a base de dados a partir de uma cópia. Antes guarda uma cópia do estado atual (…-antes-restauro) para se poder desfazer.
- + 17 funções auxiliares internas (começam por `_`).

### `diagnostico.py`

Diagnóstico para o administrador: leitura do registo do servidor (dados/servidor.log e os 3 anteriores) com filtros, e lista de novidades por versão.

- Constantes/variáveis: `NIVEIS`, `MAX_LINHAS`
- Funções:
  - `categoria()` — «programa» = erro do programa (exceções, erros 5xx, tarefas que falham); «ambiente» = problemas de operação (porta, base de dados fora do ar,
  - `codigo()` — Código do tipo de problema (SGQ-PORTA, SGQ-EMAIL…); «SGQ-PROG» para um erro do próprio programa sem tipo conhecido.
  - `ler_log()` — Entradas mais recentes primeiro. «nivel»: mostra esse nível e os mais graves (WARNING, ERROR…); «cat»: programa, ambiente, aviso ou info (vazio = tudo);
  - `limpar_log()` — Esvazia o registo (servidor.log e os 3 anteriores). Devolve quantos ficheiros tinha.
  - `log_completo()` — Texto de todo o registo disponível (para descarregar e enviar ao suporte).
  - `resumo_erros()` — Quantos erros/avisos nos últimos dias (para o separador mostrar logo se há problemas).
- + 3 funções auxiliares internas (começam por `_`).

### `erros.py`

ErroHTTP (erro com código HTTP, apanhado pelo servidor) e NAO_TRATADO (marca devolvida por uma área quando a rota pedida não é dela).

- Classes: `ErroHTTP`
- Constantes/variáveis: `NAO_TRATADO`

### `esquema.py`

Schemas do PostgreSQL: um por área (comum, documental, maquinas, rmm, nc).

- Constantes/variáveis: `AREAS`, `SCHEMAS`
- Funções:
  - `tabelas_de()`
  - `schema_de_tabela()` — {tabela: schema} para todas as tabelas conhecidas.
  - `novas_colunas()` — Junta as NOVAS_COLUNAS de todas as áreas ({tabela: [(coluna, tipo), …]}).
  - `ddl_completo()` — Todo o DDL numa só string (usado pelo SQLite, que não tem schemas).
  - `mover_tabelas_antigas()` — PostgreSQL: tabelas que ainda estejam em «public» (base criada antes dos schemas, ou cópia antiga restaurada)
  - `criar_tudo()` — Cria (se faltarem) os schemas e as tabelas de todas as áreas.

### `http.py`

Classe Pedido (servidor HTTP): autenticação, resposta JSON/ficheiros, ficheiros estáticos, login/logout/senha. Junta as rotas das áreas (comum, documental, maquinas) e despacha cada pedido GET/PUT/POST/DELETE.

- Classes: `Pedido`

### `log.py`

Ficheiro de registo (log) rotativo do servidor.

- Constantes/variáveis: `LOG`
- Funções:
  - `iniciar_log()` — Regista o que se passa em dados/servidor.log (1 MB por ficheiro, guarda os 3 anteriores). Serve para descobrir

### `migracoes.py`

Arranque da base de dados: iniciar_bd() (cria schemas e tabelas, migra, semeia dados iniciais) e migrar() (acrescenta colunas novas a tabelas existentes).

- Funções:
  - `migrar()`
  - `iniciar_bd()`

### `novidades.py`

O que mudou em cada versão (Configurações › Diagnóstico › Novidades). Acrescente uma entrada no TOPO a cada release, com a mesma VERSAO de versao.py (formato ano.entrega.release, ex.: 2026.27.2).

- Constantes/variáveis: `NOVIDADES`
- Funções:
  - `versao_exibida()` — Nome da versão mostrado a todos: o que o suporte escreveu ao atualizar, ou a VERSAO dos ficheiros.
  - `validar_entrada()`
  - `guardar_entrada()` — Guarda (ou substitui) o texto «O que mudou» de uma versão. Usa a ligação «c» já aberta.
  - `definir_versao_exibida()` — Só fica um nome «à mão» quando é diferente da VERSAO dos ficheiros; senão volta ao normal.
  - `remover_entrada()` — Numa reversão: tira o nome e o texto da versão que deixou de estar em uso.
  - `entrada_do_pacote()` — Texto «O que mudou» que vem no novidades.py de um pacote (lido sem o executar). Devolve {versao, titulo, itens, data} ou None.
  - `entrada_atual()` — O texto guardado para uma versão (editado ou do programa), se existir.
  - `novidades()` — Entradas das versões posteriores a «desde» (todas se vazio), da mais recente para a mais antiga; as editadas na atualização substituem as do programa.
- + 3 funções auxiliares internas (começam por `_`).

### `pg_minimo.py`

Driver mínimo de PostgreSQL (sobre a biblioteca «libpq» que vem com o PostgreSQL).

- Classes: `Error`, `IntegrityError`, `Cursor`, `Connection`
- Constantes/variáveis: `OIDS_INT`, `OIDS_FLOAT`
- Funções:
  - `connect()`
- + 3 funções auxiliares internas (começam por `_`).

### `util.py`

Funções pequenas partilhadas: data/hora atual (agora), somar horas e limpar texto (_txt).

- Funções:
  - `agora()`
  - `daqui_horas()`
- + 1 funções auxiliares internas (começam por `_`).

### `versao.py`

Versão do programa (VERSAO), deteção de ficheiros desatualizados (MANIFESTO dos ficheiros estáticos com o seu «build»), informação do servidor e pedido de reinício.

- Constantes/variáveis: `VERSAO`, `MANIFESTO`, `INICIO_SERVIDOR`
- Funções:
  - `estado_ficheiros()` — Lista os ficheiros com a marca de versão e diz se algum está desatualizado ou em falta.
  - `info_servidor()`
  - `pedir_reinicio()`
- + 5 funções auxiliares internas (começam por `_`).
