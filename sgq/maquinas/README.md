# Equipamentos e materiais

Equipamentos, tipos de verificação, materiais, stock e intervenções (schema «maquinas»).

## Ficheiros

| Ficheiro | O que contém |
|---|---|
| `avisos.py` | Avisos de equipamentos (verificações em atraso, stock negativo). |
| `compras.py` | Relatório de compras (por fornecedor, material ou compra), histórico de preços de um material e contagem de inventário em lote. |
| `configuracao.py` | Configuração do módulo de equipamentos (validar, ler, gravar). |
| `constantes.py` | Constantes dos equipamentos/materiais (unidades, tipos extra, configuração padrão). |
| `consumo.py` | Relatório de consumo e materiais habituais por tipo/equipamento. |
| `dados_equipamentos.py` | Carga inicial do módulo Equipamentos (vinda do ficheiro «Gestão de Equipamentos»). |
| `equipamentos.py` | Equipamentos: listar, criar, editar, apagar e planos de verificação. |
| `esquema.py` | Esquema «maquinas» da base de dados. Equipamentos e materiais (RMM de máquinas): equipamentos, tipos de verificação, unidades, materiais, planos, intervenções, fotos, avisos e movimentos de stock. |
| `fornecedores.py` | Cadastro de fornecedores: criar, renomear (propaga aos materiais e movimentos), ativar/inativar e apagar (Reciclagem). |
| `grupos.py` | Famílias e grupos de materiais (cadastro): criar, renomear, ativar/inativar e apagar. Cada grupo pertence a uma família. Os materiais guardam o nome do grupo e da família; ao renomear aqui, os materiais acompanham. |
| `historico.py` | Linha do tempo (histórico) de materiais e equipamentos. |
| `intervencoes.py` | Intervenções de manutenção: iniciar, concluir, apagar, baixa de stock, fotos. |
| `materiais.py` | Materiais: cadastro, conversões de unidade, movimentos de stock e listagens. |
| `migracoes.py` | Migrações e cargas iniciais de equipamentos (movimentos, unidades, «semear» dados). |
| `movimentos.py` | Novo movimento (compra, entrada, saída), estorno de movimentos e anexos (fatura, guia) dos movimentos. |
| `permissoes.py` | Permissões de equipamentos/materiais (gerir, ajustar stock). |
| `rotas.py` | Rotas HTTP de equipamentos e materiais (/api/equip/…) e métodos auxiliares do Pedido. |
| `uso.py` | Proteção contra apagar cadastros já usados (a não ser com a opção do suporte). |
| `tipos_unidades.py` | Tipos de verificação e unidades de medida: criar, editar, apagar. |
| `util.py` | Funções auxiliares de equipamentos (datas, próxima verificação, versão dos dados). |

## Detalhe por ficheiro

### `avisos.py`

Avisos de equipamentos (verificações em atraso, stock mínimo).

- + 1 funções auxiliares internas (começam por `_`).

### `configuracao.py`

Configuração do módulo de equipamentos (validar, ler, gravar).

- Funções:
  - `validar_equip_cfg()`
  - `ler_equip_cfg()`
  - `gravar_equip_cfg()`
- + 2 funções auxiliares internas (começam por `_`).

### `constantes.py`

Constantes dos equipamentos/materiais (unidades, tipos extra, configuração padrão).

- Constantes/variáveis: `EQ_UNID`, `EQ_EXTRA_TIPOS`, `EQ_UNIDADES_MAT`, `EQ_CFG_PADRAO`, `EQ_STOCK_NEG`, `EQ_ROT`

### `consumo.py`

Relatório de consumo e materiais habituais por tipo/equipamento.

- Funções:
  - `relatorio_consumo()` — Consumo de materiais (saídas das intervenções menos os estornos) no período, agrupado por material, equipamento, grupo ou família.
  - `gravar_habituais()` — Materiais habituais de uma verificação (tipoId) ou de um equipamento (equipamentoId): substitui a lista.

### `dados_equipamentos.py`

Carga inicial do módulo Equipamentos (vinda do ficheiro «Gestão de Equipamentos»).

- Constantes/variáveis: `TIPOS`, `EQUIPAMENTOS`

### `equipamentos.py`

Equipamentos: listar, criar, editar, apagar e planos de verificação.

- Funções:
  - `listar_equip()`
  - `criar_equip()`
  - `atualizar_equip()`
  - `apagar_equip()`
  - `gravar_plano_equip()`
- + 9 funções auxiliares internas (começam por `_`).

### `esquema.py`

Esquema «maquinas» da base de dados. Equipamentos e materiais (RMM de máquinas): equipamentos, tipos de verificação, unidades, materiais, planos, intervenções, fotos, avisos e movimentos de stock.

- Constantes/variáveis: `SCHEMA`, `DDL`, `NOVAS_COLUNAS`

### `grupos.py`

Famílias e grupos de materiais (cadastro): criar, renomear, ativar/inativar e apagar. Cada grupo pertence a uma família. Os materiais guardam o nome do grupo e da família; ao renomear aqui, os materiais acompanham.

- Constantes/variáveis: `CAT_EQ`
- Funções:
  - `lista_grupos()` — Grupos com as suas famílias e o nº de materiais de cada um (para o ecrã e para os seletores).
  - `resolver_grupo_familia()` — Valida (e devolve com a grafia do cadastro) a família e o grupo escolhidos para um material.
  - `garantir_grupo_familia()` — Para a importação de materiais: cria no cadastro o grupo/família que ainda não existam e devolve-os com a grafia do cadastro.
  - `semear_grupos_familias()` — Em cada arranque: o que já está escrito nos materiais (texto livre das versões antigas) passa para o cadastro, se ainda não estiver lá.
  - `criar_grupo()`
  - `atualizar_grupo()`
  - `apagar_grupo()`
  - `criar_familia()`
  - `atualizar_familia()`
  - `apagar_familia()`
- + 2 funções auxiliares internas (começam por `_`).

### `historico.py`

Linha do tempo (histórico) de materiais e equipamentos.

- Funções:
  - `historico_eq()` — Linha do tempo de um material ou de um equipamento: alterações do cadastro (auditoria) + movimentos de stock / intervenções.
- + 1 funções auxiliares internas (começam por `_`).

### `intervencoes.py`

Intervenções de manutenção: iniciar, concluir, apagar, baixa de stock, fotos.

- Constantes/variáveis: `MAX_FOTOS_INTERV`
- Funções:
  - `iniciar_intervencao()`
  - `pausar_intervencao()`
  - `retomar_intervencao()`
  - `concluir_intervencao()`
  - `editar_intervencao()` — Edita uma intervenção concluída (quem, duração, observações, notas das verificações e materiais).
  - `apagar_intervencao()`
  - `anexar_foto_interv()`
  - `apagar_foto_interv()`
  - `gravar_foto_equip()`
  - `apagar_foto_equip()`
- + 18 funções auxiliares internas (começam por `_`).

### `materiais.py`

Materiais: cadastro, conversões de unidade, movimentos de stock e listagens.

- Constantes/variáveis: `LOTE_MATERIAIS`
- Funções:
  - `proximo_codigo()` — Próximo código sequencial (1, 2, 3…): o maior código só com algarismos + 1, saltando os que já estejam em uso.
  - `criar_eq_material()`
  - `atualizar_eq_material()`
  - `editar_lote_materiais()` — Edição em lote: aplica os mesmos campos a vários materiais (família e grupo, stock mínimo, fornecedor, localização, estado).
  - `mov_material()` — Entrada (compra/receção) ou ajuste (contagem, perda) de stock de um material, na unidade-base ou numa de conversão.
  - `apagar_eq_material()`
  - `listar_movimentos()` — Movimentos de stock (mais recentes primeiro), com filtros e paginação no servidor.
- + 5 funções auxiliares internas (começam por `_`).

### `migracoes.py`

Migrações e cargas iniciais de equipamentos (movimentos, unidades, «semear» dados).

- Funções:
  - `migrar_movimentos()` — Uma só vez: cria os movimentos de stock (saídas) das intervenções já concluídas com materiais do cadastro, para o relatório de consumo.
  - `semear_unidades()` — Unidades de medida iniciais (uma só vez; depois cada uma pode ser renomeada ou apagada em Cadastros › Unidades).
  - `semear_equip()`

### `permissoes.py`

Permissões de equipamentos/materiais (gerir, ajustar stock).

- Funções:
  - `pode_gerir_equip()` — Administradores e quem tem a «Gestão completa de Máquinas» (com acesso de edição ao módulo).
  - `pode_ajustar_stock()` — Ajustar (contar/corrigir) o stock de um material: administradores, gestão completa ou a opção «ajustar stock».
  - `pode_eq()` — Permissão fina de Máquinas: «equip», «tipos», «mat», «un» (nível «editar» no respetivo cadastro) ou «int» (apagar intervenções concluídas).

### `rotas.py`

Rotas HTTP de equipamentos e materiais (/api/equip/…) e métodos auxiliares do Pedido.

- Classes: `MaquinasRotas`

### `tipos_unidades.py`

Tipos de verificação e unidades de medida: criar, editar, apagar.

- Funções:
  - `criar_eq_tipo()`
  - `atualizar_eq_tipo()`
  - `apagar_eq_tipo()`
  - `criar_eq_unidade()`
  - `atualizar_eq_unidade()`
  - `apagar_eq_unidade()`
- + 2 funções auxiliares internas (começam por `_`).

### `util.py`

Funções auxiliares de equipamentos (datas, próxima verificação, versão dos dados).

- + 5 funções auxiliares internas (começam por `_`).
