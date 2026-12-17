# Gestão documental

Documentos, tarefas, normas e requisitos (schema «documental»).

## Ficheiros

| Ficheiro | O que contém |
|---|---|
| `alertas.py` | Alertas de prazos: configuração e geração dos avisos de documentos/tarefas. |
| `dados_iniciais.py` | Normas e requisitos iniciais do SGQ. Só são usados UMA vez: na primeira arrancada, para preencher a base de dados. |
| `documentos.py` | Gravação de documentos (campos, responsável, próxima revisão, versão). |
| `esquema.py` | Esquema «documental» da base de dados. Gestão documental: documentos, versões e leituras, tarefas (e anexos/comentários), ficheiros, normas e requisitos. |
| `estado.py` | Estado do módulo documental enviado ao ecrã (documentos, tarefas, etc.) numa só leitura. |
| `normas.py` | Normas e requisitos: criar, editar, apagar e carga inicial. |
| `recorrencia.py` | Cálculo de datas das tarefas periódicas (periodicidade, próximas datas, séries). |
| `rotas.py` | Rotas HTTP da gestão documental (/api/estado, /api/registos, /api/normas, /api/ficheiros, anexos, comentários, …) e métodos auxiliares do Pedido. |
| `tarefas.py` | Tarefas: gravação, registos em massa, conflitos, séries periódicas e geração das tarefas recorrentes. |
| `versoes.py` | Histórico de versões dos documentos, comparação e confirmações de leitura. |

## Detalhe por ficheiro

### `alertas.py`

Alertas de prazos: configuração e geração dos avisos de documentos/tarefas.

- Constantes/variáveis: `ALERTAS_PADRAO`
- Funções:
  - `validar_alertas()` — Valida a configuração de alertas e completa o que faltar com os valores de origem.
  - `ler_alertas()`
  - `gravar_alertas()`
- + 3 funções auxiliares internas (começam por `_`).

### `dados_iniciais.py`

Normas e requisitos iniciais do SGQ. Só são usados UMA vez: na primeira arrancada, para preencher a base de dados. Depois disso as normas e requisitos editam-se no próprio site (aba «Normas e prazos»), por isso alterar este ficheiro NÃO muda uma base de dados que já exista.

- Constantes/variáveis: `NORMAS_INICIAIS`

### `documentos.py`

Gravação de documentos (campos, responsável, próxima revisão, versão).

- Constantes/variáveis: `CAMPOS_DOC`
- + 1 funções auxiliares internas (começam por `_`).

### `esquema.py`

Esquema «documental» da base de dados. Gestão documental: documentos, versões e leituras, tarefas (e anexos/comentários), ficheiros, normas e requisitos.

- Constantes/variáveis: `SCHEMA`, `DDL`, `NOVAS_COLUNAS`

### `estado.py`

Estado do módulo documental enviado ao ecrã (documentos, tarefas, etc.) numa só leitura.

- Funções:
  - `ler_estado()`
- + 3 funções auxiliares internas (começam por `_`).

### `normas.py`

Normas e requisitos: criar, editar, apagar e carga inicial.

- Constantes/variáveis: `RE_NORMA`
- Funções:
  - `semear_normas()` — Carga inicial das normas e requisitos que antes estavam no código. Corre uma só vez (marca em meta).
  - `listar_normas()`
  - `criar_norma()`
  - `atualizar_norma()`
  - `apagar_norma()`
  - `criar_requisito()`
  - `atualizar_requisito()`
  - `apagar_requisito()`
- + 3 funções auxiliares internas (começam por `_`).

### `recorrencia.py`

Cálculo de datas das tarefas periódicas (periodicidade, próximas datas, séries).

- Constantes/variáveis: `PERIODOS`
- + 9 funções auxiliares internas (começam por `_`).

### `rotas.py`

Rotas HTTP da gestão documental (/api/estado, /api/registos, /api/normas, /api/ficheiros, anexos, comentários, …) e métodos auxiliares do Pedido.

- Classes: `DocumentalRotas`

### `tarefas.py`

Tarefas: gravação, registos em massa, conflitos, séries periódicas e geração das tarefas recorrentes.

- Constantes/variáveis: `CAMPOS_TAREFA`, `ROTULO_TAREFA`, `MAX_OPS`
- Funções:
  - `registar_massa()` — Uma linha na Auditoria a resumir uma alteração em massa, com a lista do que foi alterado (id e nome, lidos da base de dados).
  - `gravar_estado()` — Grava documentos e tarefas numa só transação. Recusa se outra pessoa gravou entretanto (versão diferente).
  - `gravar_registos()` — Grava só os registos que mudaram (criar / alterar / apagar tarefas e documentos), todos na mesma transação.
  - `gerar_recorrentes()` — Cria as tarefas periódicas que já deviam existir (copia a tarefa original, só muda o prazo). Devolve quantas criou.
- + 10 funções auxiliares internas (começam por `_`).

### `versoes.py`

Histórico de versões dos documentos, comparação e confirmações de leitura.

- Funções:
  - `doc_versoes()`
  - `doc_leituras()`
  - `doc_confirmar_leitura()`
  - `leituras_pendentes()` — Documentos que exigem confirmação de leitura e que este utilizador ainda não confirmou (na versão atual).
- + 3 funções auxiliares internas (começam por `_`).
