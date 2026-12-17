# SGQ – código do servidor (pacote `sgq`)

O `server.py` da raiz só arranca o programa. Tudo o resto está aqui, dividido por áreas. **Cada pasta tem um `README.md` com a lista de ficheiros e o que contém cada um.**

| Pasta | Schema PostgreSQL | O que é |
|---|---|---|
| [`nucleo/`](nucleo/README.md) | — | Base: constantes, ligação à BD, criação dos schemas, cópias, atualização guiada e verificação da instalação, versão, servidor HTTP, arranque |
| [`comum/`](comum/README.md) | `comum` | Utilizadores, permissões, pessoas, áreas, setores, Reciclagem, auditoria, e-mail, importação (com «Desfazer»), relatórios |
| [`documental/`](documental/README.md) | `documental` | Documentos, versões, tarefas, normas, requisitos |
| [`nc/`](nc/README.md) | `nc` | Não conformidades, reclamações, ações de melhoria: registos, causas, ações, eficácia, fecho, custos, configuração e importação |
| [`maquinas/`](maquinas/README.md) | `maquinas` | Equipamentos, materiais, stock, intervenções |
| [`rmm/`](rmm/README.md) | `rmm` | RMM (recursos de monitorização e medição): RMMs, verificações, critérios, padrões, plano, avisos e importação de Excel |

O site (navegador) está em `static/`, uma pasta por módulo, cada uma com `html/` (corpo das páginas), `css/` e `js/`: [`static/README.md`](../static/README.md).

## Como as peças se ligam

- **Pedido HTTP** → `nucleo/http.py` (classe `Pedido`) trata do que é comum (sessão, JSON, ficheiros estáticos, login) e pergunta a cada área, por ordem, se a rota é dela (`comum/rotas.py`, `documental/rotas.py`, `maquinas/rotas.py`, `rmm/rotas.py`, `nc/rotas.py`). Cada área devolve `NAO_TRATADO` se a rota não for sua.
- **Base de dados** → cada área define as suas tabelas em `<área>/esquema.py`; `nucleo/esquema.py` cria os schemas e as tabelas (e, em bases antigas, move as tabelas de `public` para o schema certo). O SQL não leva prefixo de schema (usa-se o `search_path`).
- **Imports**: os módulos importam uns dos outros no **fim** do ficheiro (`from sgq.x import y`), para evitar problemas de importação circular. Ao acrescentar uma função nova que use outra área, acrescente o import nessa lista, no fim do ficheiro.
- **Arranque**: `server.py` → `nucleo/arranque.py: main()` → `nucleo/migracoes.py: iniciar_bd()` → threads de cópias, e-mail e tarefas periódicas → servidor HTTP → (se houve atualização) `autoverificacao.py` testa o site e só então confirma a atualização.

## Onde mexer para…

| Quero… | Ficheiro |
|---|---|
| Acrescentar uma coluna/tabela | `<área>/esquema.py` |
| Mudar limites, duração da sessão, caminhos | `nucleo/constantes.py` |
| Permissões (módulos, níveis, extras) | `comum/acesso/permissoes.py` |
| Novas regras de documentos/tarefas | `documental/` |
| Novas regras de equipamentos/materiais | `maquinas/` |
| Nova rota HTTP | `<área>/rotas.py` |
| Versão do programa, ficheiros marcados | `nucleo/versao.py` (e `static/nucleo/js/config.js`) |
| «O que mudou» de cada versão | `nucleo/novidades.py` (entrada nova no topo) |
| O que se testa depois de uma atualização | `nucleo/autoverificacao.py` |
| Novas regras do RMM | `rmm/` |
| Novas regras de não conformidades | `nc/` |
