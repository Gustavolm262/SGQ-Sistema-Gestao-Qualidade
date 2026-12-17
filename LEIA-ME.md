# SGQ – Guia de manutenção

Sistema de gestão da qualidade: um servidor em Python + uma base de dados **PostgreSQL** (uso em rede por várias pessoas; o suporte a SQLite só serve para desenvolvimento e não é testado) + um site em HTML/CSS/JavaScript simples, sem dependências nem compilação. Módulos ativos: Gestão documental, Não Conformidades e Ações, Máquinas e RMM.

> **Vários utilizadores em rede?** Leia o capítulo **8. Rede e PostgreSQL** (instalação em 10 minutos).

## 1. Como arrancar

```
python server.py                 # abre em http://localhost:8080
python server.py --porta 9000    # outra porta
python server.py --repor-senha NOME   # recuperar o acesso de um utilizador
```
Para terminar: feche a janela (ou Ctrl+C). **Depois de substituir qualquer ficheiro, pare e volte a arrancar o servidor** e, no navegador, atualize com **Ctrl+F5**.

## 2. Onde está cada coisa

```
server.py            Só o ponto de arranque (python server.py). Todo o código está em sgq/
sgq/                 O servidor, dividido por áreas (cada pasta tem um README.md com o que há em cada ficheiro)
  nucleo/            Base: constantes, ligação à BD (bd.py, pg_minimo.py), schemas, cópias, atualização guiada (atualizar.py), verificação da instalação (autoverificacao.py), versão, novidades, servidor HTTP, arranque, config.py
  comum/             Partilhado: utilizadores, permissões, pessoas, áreas, setores, Reciclagem, auditoria, e-mail, importação, relatórios
  documental/        Gestão documental: documentos, versões, tarefas, normas, requisitos (dados_iniciais.py = normas de arranque)
  nc/                Não conformidades e ações (registos, causas, ações, eficácia, fecho, custos, importação)
  maquinas/          Equipamentos e materiais (dados_equipamentos.py = carga inicial dos equipamentos)
  rmm/               Módulo RMM: RMMs, verificações (calibrações), critérios e padrões, plano, avisos, relatórios e etiquetas, importação
migrar_para_postgres.py  Copia um sgi.db antigo (SQLite) para o PostgreSQL
static/              O site que o navegador mostra
  index.html         Estrutura da página e lista dos ficheiros de código
  <módulo>/          Uma pasta por módulo (nucleo, capa, comum, documental, nc, maquinas, rmm e os futuros soldadura, estrategica, auditorias, rh, ambiente, obras)
    html/            O corpo das páginas (modelos .html com marcadores {{…}})      → README.md
    css/             Os estilos do módulo                                            → README.md
    js/              O código do módulo                                              → README.md
  README.md          Mapa do site e como funcionam os modelos HTML
docs/                Guias curtos (atualizar, restaurar cópia, perfis…) e o mapa-do-programa.md (cada ficheiro, linhas e o que faz)
tests/               Testes automáticos: python tests/testar.py (API, contra PostgreSQL) e python tests/testar_telas.py (navegador, Playwright)
dados/
  sgi.db             A BASE DE DADOS no modo SQLite (com PostgreSQL os dados estão no servidor da base)
  copias/            Uma cópia automática por dia (as últimas 30)
```

### Os ficheiros do site (por ecrã; a lista completa de cada módulo está no `README.md` da sua pasta `js/`, e `docs/mapa-do-programa.md` lista tudo)

| Ficheiro | O que contém |
|---|---|
| `nucleo/js/textos.js` | **Textos centrais**: nomes dos módulos, abas do RMM e o termo «RMM» (`TERMO`, `TEXTO`, `t('chave')`) |
| `nucleo/js/config.js` | **Listas que se mudam com frequência** (tipos de documento, estados, periodicidades, abas `TABS0`, secções `SECOES`) e a versão do site |
| `nucleo/js/utilitarios.js`, `dados.js`, `modelos.js` | Funções pequenas, ligação ao servidor e carregamento dos modelos HTML |
| `nucleo/js/navegacao.js` | Abas, desenho do ecrã atual (`render`) e permissões por aba (`MOD_ABA`) |
| `nucleo/js/impressao.js` | **Impressão/PDF padronizados**: `imprimirPagina()` com cabeçalho (logótipo e organização), rodapé (data, utilizador, versão) e numeração de páginas |
| `nucleo/js/exportar.js` | Exportar para **Excel** (.xlsx feito no navegador) e relatório de conformidade |
| `nucleo/js/melhorias.js` | Aviso de alterações por guardar nas fichas, foco/Enter, clique duplo, datas |
| `nucleo/js/lateral.js`, `ajuda.js`, `colunas.js`, `paginacao.js`, `autenticacao.js`, `anexos.js` | Menu lateral, ajuda e guia, colunas à escolha, páginas nas listas, entrada, pré-visualização de anexos |
| `capa/js/capa.js`, `resumo-geral.js` | **Ecrã inicial** (cartões dos módulos) e a página «Ver Resumo» |
| `documental/js/…` | Resumo, Documentos, Matriz, Planeamento, Normas, ações em massa |
| `maquinas/js/equip-painel.js` | **Painel de Máquinas** (atrasos, vencimentos, em curso, stock baixo, avarias) |
| `maquinas/js/equipamentos.js`, `equip-janelas.js`, `equip-eventos.js`, `equip-cadastros.js`, `equip-relatorios.js`, `equip-designer.js`, `equip-gerar.js` | Equipamentos (Execuções, Registo de tempos, Matriz, Relatórios), janelas, Cadastros e relatórios/etiquetas |
| `nc/js/nc-*.js` | Não conformidades e ações |
| `rmm/js/rmm-*.js` | RMM |
| `comum/js/…` | Configurações: pessoas, setores, utilizadores, auditoria, importar, diagnóstico, aparência… |
| `nucleo/js/arranque.js` | Ponto de entrada (**tem de ser o último** no `index.html`) |

Cada função tem um comentário `/** … */` a explicar o que faz.

## 3. Alterações mais comuns

**Mudar o nome de um módulo, de uma aba do RMM ou o termo «RMM»** → `static/nucleo/js/textos.js` (`TERMO` e `TEXTO`): é uma troca só e vale em todos os sítios que já usam `t('…')`. Outras abas → `static/nucleo/js/config.js`, lista `TABS0`.

**Acrescentar um tipo de documento / estado / tipo de tarefa** → `static/nucleo/js/config.js` (`TIPOS_DOC`, `ESTADOS_DOC`, `TIPOS_TAREFA`). Não é preciso mexer em mais nada.
> Não mude o nome do estado **«Concluída»** nem **«Obsoleto»/«A criar»**: o código usa-os.

**Mudar as cores** → `static/nucleo/css/base.css`, no início: `--acc` (cor principal), `--bad` (vermelho), `--ok` (verde)…

**Mudar o título ou o texto do cabeçalho** → `static/index.html`.

**Mudar a antecedência das tarefas automáticas** (hoje 12 meses) → `sgq/nucleo/constantes.py`, `HORIZONTE_MESES`.

**Mudar quando se avisa o prazo** (hoje 1 semana e 2 dias antes) → `sgq/documental/alertas.py`, função `_gerar_avisos`.

**Mudar a duração da sessão** → `sgq/nucleo/constantes.py`, `SESSAO_HORAS`.

**Acrescentar uma coluna na lista de Documentos** → `static/documental/js/documentos.js`, lista `cols` dentro de `vDocs` e a linha da tabela logo abaixo (`rows`).

**Acrescentar um campo novo num documento** (4 passos):
1. `sgq/documental/esquema.py`: em `NOVAS_COLUNAS["documentos"]` acrescente a coluna e, em `sgq/documental/documentos.py`, em `CAMPOS_DOC` o par (nome no site, nome na base).
2. `static/documental/js/documentos.js`: acrescente o campo no formulário `editDoc` e a leitura no botão Guardar.
3. Reinicie o servidor (a coluna é criada sozinha na base existente).
4. Teste criando um documento.

## 4. Base de dados e cópias de segurança (modo SQLite, só desenvolvimento)

> O programa usa PostgreSQL: a cópia de segurança faz-se como no capítulo 8. Esta secção só vale para o modo SQLite de desenvolvimento.

- Tudo vive em `dados/sgi.db`. **Copiar este ficheiro (com o servidor parado) é a cópia de segurança completa**, incluindo os ficheiros anexados.
- O servidor faz sozinho uma cópia por dia em `dados/copias/` (hora, quantidade e pasta externa em Configurações › Cópias). O «Registo recente» dessa página mostra o mais recente em cima.
- Para voltar atrás: pare o servidor, substitua `dados/sgi.db` por uma cópia e arranque de novo.
- Ao usar uma versão nova do programa com uma base antiga, as tabelas e colunas novas são criadas **automaticamente** no arranque; os dados antigos ficam intactos.

## 5. Como funcionam as regras principais

- **Utilizadores:** o administrador vê tudo. Os outros só veem as tarefas em que são o responsável e só as abas/opções autorizadas (Configurações › Utilizadores).
- **Palavras-passe:** só os administradores as alteram (em Configurações › Utilizadores).
- **Tarefas periódicas:** guardam-se a tarefa «original» (com a periodicidade) e as cópias. **Cada cópia é criada no dia 1 do mês** (o servidor verifica de 10 em 10 minutos) e **mantém o dia do prazo da original**: mensal com prazo 28/11/2026 → nova tarefa criada a 01/12/2026 com prazo 28/12/2026; trimestral com prazo 18/11/2026 → criada a 01/02/2027 com prazo 18/02/2027. Em meses mais curtos o prazo vai para o último dia do mês. A periodicidade exige prazo. As cópias só passam a existir no dia 1 (já não são criadas com um ano de antecedência).
- **Anexos nas tarefas:** no formulário da tarefa (secção «Anexos da tarefa»). Ficam na tabela `tarefa_ficheiros` da base de dados e apagam-se com a tarefa. Só o responsável pela tarefa e os administradores os veem e alteram. Código: `server.py` (`_anexar_tarefa`, `_descarregar_tarefa`) e `static/documental/js/planeamento.js`.
- **Por área / por responsável:** Planeamento › botão «Por área». Cada número abre a vista Geral já filtrada. Código: `static/documental/js/painel.js`.
- **Exportar para Excel:** botão «Exportar para Excel» na Lista, na Geral (exporta o que está filtrado) e no quadro «Por área». Código: `static/nucleo/js/exportar.js`.
- **Resumo com indicadores:** números principais e gráficos (atrasadas por área, pendentes por responsável, lacunas por norma, documentos por estado). Código: `indicadoresResumo()` em `static/documental/js/resumo.js`.
- **Relatório para auditoria:** Matriz de conformidade › «Relatório Excel» (3 folhas: resumo por norma, matriz requisito × documentos, lista de documentos) e «Relatório PDF» (abre a janela de impressão; escolha «Guardar como PDF»).
- **Setores (antes «Áreas» e «Setores»):** cadastro único em Configurações › Setores (tabela `setores`; as antigas áreas foram juntadas aos setores na versão 2026.28.1; quem tem acesso a Configurações pode criar, renomear, inativar ou apagar). Cada tarefa guarda a sua área (coluna `area`). Renomear uma área atualiza as tarefas; uma área em uso não se apaga (ponha-a Inativa). A área aparece nas grelhas Lista e Geral, com filtro, e as tarefas periódicas copiam-na para as cópias automáticas.
- **Documentos ligados a uma tarefa:** uma tarefa pode ter vários; guardam-se no campo `doc_cod` separados por «; » (tarefas antigas com um só documento continuam válidas). Código: `docsDe()` e o formulário em `static/documental/js/planeamento.js`.
- **Apagar tarefa periódica:** apagar uma tarefa de uma série (a original ou uma cópia) apaga também **todas as seguintes** (prazo igual ou posterior) e termina a criação automática; as anteriores ficam. O ecrã avisa quantas serão apagadas. Código: `server.py` (`_seguintes_da_serie`, `_parar_series`) e `static/documental/js/planeamento.js` (botão apagar).
- **Notificações:** avisos 1 semana (7 a 3 dias) e 2 dias (2 a 0 dias) antes do prazo, tarefa criada automaticamente, tarefa concluída e tarefa apagada. Os dois últimos só os administradores veem.
- **Auditoria:** tudo o que se cria, altera ou apaga fica registado (Configurações › Auditoria).
  - Cada linha mostra **quando, quem, o quê e o detalhe**. Ao criar ou apagar documentos e tarefas, o detalhe traz os dados principais (tipo, responsável, prazo, estado…); ao editar, o antes e o depois de cada campo.
  - Fica registado: documentos, tarefas (incluindo as geradas por periodicidade), comentários, anexos, pessoas, áreas, utilizadores, perfis e permissões, listas, alertas, aparência, normas e requisitos, importações de Excel, **alterações em massa** (uma linha-resumo «N tarefa(s)» + uma linha por registo alterado), **geração do relatório da revisão pela gestão**, **execução manual dos alertas**, cópias de segurança, Reciclagem (apagar/restaurar), inícios e fins de sessão, logins falhados e mudanças de palavra-passe.
  - **Clicar numa linha** abre uma janela com todos os pormenores: data e hora, utilizador, ação, tipo, **nome e identificador (ID)**, o antes e o depois de cada campo, e, nas alterações em massa, a lista das tarefas/documentos alterados. O botão «Ver histórico deste registo» filtra a lista por esse ID (a pesquisa também encontra IDs).
  - Não fica registado (de propósito): preferências pessoais (ex.: o tema), leitura de notificações e exportações para Excel/PDF.

## 6. Se algo não funcionar

| Sintoma | Causa provável |
|---|---|
| Aparece a página antiga / falta uma aba | O navegador guardou a versão antiga: **Ctrl+F5**. Ou o servidor não foi reiniciado |
| Ecrã em branco | Falta um ficheiro de `static/<módulo>/js/` ou o `index.html` não lista todos. Abra o navegador (F12 › Consola) e veja o erro |
| «NÃO foi possível guardar» | O aviso diz a razão (ex.: falta o prazo numa tarefa periódica). Corrija e guarde de novo |
| Tarefas automáticas não aparecem | Confirme que a tarefa tem **periodicidade e prazo** e que está a correr o `server.py` atual com a base `dados/sgi.db` certa (a janela do servidor mostra «Dados em: …») |

## 7. Regras de ouro

1. Antes de mexer no código, **copie a pasta toda** (e o `dados/sgi.db`).
2. Mude **um ficheiro de cada vez** e teste no navegador.
3. Nunca apague `dados/` — é onde estão os registos.
4. Os ficheiros `.js` não têm de ser «compilados»: basta gravar, atualizar a página (Ctrl+F5) e ver.

## 8. Rede e PostgreSQL

### 8.1 Como funciona
Um computador (o **servidor**) corre o `server.py` e o PostgreSQL. Os outros abrem no navegador `http://NOME-DO-SERVIDOR:8080`. Todos veem os mesmos dados em tempo real; se duas pessoas editarem o mesmo registo ao mesmo tempo, a segunda recebe um aviso para recarregar (ninguém apaga o trabalho do outro sem saber).

### 8.2 Instalar (Linux/Windows)
1. **Instale o PostgreSQL** (versão 13 ou superior) e o driver Python: `pip install "psycopg[binary]"` (ou `pip install -r requirements.txt`).
   Sem o `psycopg`, o SGQ usa um driver mínimo incluído (`pg_minimo.py`, precisa da biblioteca libpq do PostgreSQL) — funciona, mas o recomendado é o `psycopg`.
2. **Crie o utilizador e a base de dados** (uma vez):
   ```
   sudo -u postgres psql
   CREATE USER sgi WITH PASSWORD 'UMA-SENHA-FORTE';
   CREATE DATABASE sgi OWNER sgi;
   ```
3. **Configure**: copie `config.exemplo.ini` para `config.ini` e preencha a secção `[banco]` (e `host = 0.0.0.0` em `[servidor]`).
4. **Arranque**: `python server.py --rede`. As tabelas são criadas sozinhas na primeira vez.
5. **Primeiro administrador**: abra `http://localhost:8080` **no próprio servidor** e crie-o (por segurança, a criação só é permitida a partir do servidor), ou use `python server.py --criar-admin NOME`.
6. **Firewall**: permita a porta 8080 (TCP) na rede interna. O PostgreSQL (porta 5432) só precisa de estar acessível ao servidor SGQ — **não o abra à rede**.

Para correr como serviço no Windows use `instalar-oculto.bat` (abaixo). Em Linux, crie um serviço (systemd) que execute `python3 server.py --rede --sem-browser` na pasta do programa.

### 8.2.1 Windows: abrir sempre em rede (ficheiros prontos)
- `iniciar-sgi.bat` — duplo clique: arranca o SGQ **sempre em rede**, mostra os endereços para os outros computadores e reinicia sozinho se parar. Deixe a janela aberta.
- `liberar-firewall.bat` — **uma vez**, como administrador: abre a porta 8080 na rede privada.
- `instalar-oculto.bat` — **uma vez**, como administrador: o SGQ passa a arrancar **escondido** (sem janela preta) ao iniciar sessão e cria o atalho «SGQ» na área de trabalho.
- `iniciar-sgi-oculto.vbs` — duplo clique: arranca o SGQ escondido. `parar-sgi.bat` — para o servidor.
Para o modo em rede ser permanente, ponha também `host = 0.0.0.0` em `[servidor]` do `config.ini`.

### 8.4 Configuração (por ordem de prioridade)
| Opção | Linha de comandos | Variável | config.ini |
|---|---|---|---|
| Aceitar a rede | `--rede` / `--host 0.0.0.0` | `SGI_HOST` | `[servidor] host` |
| Porta | `--porta 9000` | `SGI_PORTA` | `[servidor] porta` |
| Base de dados | `--banco URL` | `SGI_DATABASE_URL` | `[banco]` |
| Forçar SQLite | `--sqlite` | — | — |
| Atrás de proxy | — | `SGI_PROXY_CONFIAVEL`, `SGI_COOKIE_SEGURO` | `proxy_confiavel`, `cookie_seguro` |

### 8.5 Segurança (leia antes de abrir à rede)
- Em HTTP simples, as palavras-passe viajam sem cifra. Na rede interna de confiança é aceitável; fora dela use **HTTPS** atrás de nginx/Caddy/IIS, com `proxy_confiavel = sim` e `cookie_seguro = sim`. O SGQ já não serve HTTPS diretamente (removido na 2026.31.20).
- Use uma senha forte para o utilizador `sgi` do PostgreSQL e não guarde o `config.ini` em locais partilhados.
- O limite de tentativas de login e os cabeçalhos de segurança estão sempre ativos.

### 8.6 Cópias de segurança e restauro (PostgreSQL)
- O servidor faz sozinho uma cópia por dia em `dados/copias/` (ficheiro `.dump`, formato `pg_dump`; precisa do programa `pg_dump` instalado no servidor).
- Manual: `pg_dump --format=custom -U sgi -h localhost sgi > sgi.dump`
- Restaurar numa base vazia: `pg_restore -U sgi -h localhost -d sgi --clean --if-exists sgi.dump`
- Guarde cópias **fora** do servidor (outro disco/computador).

### 8.6.1 Segunda cópia automática para fora do servidor
Em `config.ini`, acrescente (veja `config.exemplo.ini`):
```
[copias]
pasta_extra = E:\backup-sgi        ; disco externo, ou uma pasta de rede como \\NAS\backup\sgi
manter_dias = 30
```
Todos os dias o SGQ faz a cópia local e **copia-a também para essa pasta**, apagando aí as cópias com mais de `manter_dias` dias. Verifica de 10 em 10 minutos, por isso funciona mesmo com o servidor ligado durante semanas. O que aconteceu fica em `dados\copias.log` (cópias feitas, erros, pasta inacessível). Se a pasta de rede não estiver disponível, o erro fica nesse ficheiro e o servidor continua a funcionar.

### 8.6.2 Versões dos ficheiros dos documentos

Em **Documentos › abrir um documento › Ficheiros**, cada ficheiro mostra a sua versão (v1, v2…) e a marca **Em vigor**.
- **Nova versão:** substitui o ficheiro em vigor por outro (pode indicar o que mudou). A versão anterior fica guardada no histórico, com quem a enviou e quando. O endereço do ficheiro não muda.
- **Remover a versão em vigor:** se o ficheiro tiver versões anteriores, o «Remover» apaga só a versão em vigor e a anterior mais recente passa a ser a em vigor (as restantes continuam no histórico). Só quando não há versões anteriores é que o ficheiro é removido por completo. Fica registado na auditoria.
- **Apagar um documento:** o botão «Apagar» pede confirmação antes de apagar; o documento vai para a Reciclagem e pode ser restaurado.
- **Equipamentos › Guardar:** «Guardar plano» e «Guardar» (dados do equipamento) fecham a janela depois de gravar e mostram um aviso de confirmação.
- **Equipamentos › foto na ficha:** a foto aparece em miniatura à direita dos botões (já não ocupa a largura toda). Ao clicar abre o visualizador, onde se pode ampliar, «Descarregar» ou abrir noutra janela.
- **Equipamentos › nome obrigatório e cartões expansíveis:** o **nome** (campo «Descrição» do cadastro) passa a ser obrigatório, no formulário e no servidor (400 se vier vazio); o código continua a ser único e obrigatório. Na aba **Hoje**, cada equipamento é um cartão **recolhido** que mostra o total de verificações a tratar (e quantas em atraso / hoje / em breve), com **Abrir** e **Registar intervenção**. Clicar no cabeçalho (ou Enter) expande a lista de verificações; abrir outro cartão recolhe o anterior. Estado em `EQS.hx`, que se mantém quando o ecrã se redesenha.
- **Ajuda («?») e guia de primeiro acesso:** o botão **?** do cabeçalho (ou a tecla **F1**) abre a ajuda **do ecrã em que se está**: o que se pode fazer e o passo a passo, com índice de todos os temas à esquerda e pesquisa. Cada pessoa só vê os temas das secções e módulos a que tem acesso. No topo há o botão **▶ Guia do programa**, que percorre o programa com destaque nos elementos (ecrã inicial, sino, menu, cada aba da Gestão documental, Máquinas, RMM e Configurações), só com os passos a que a pessoa tem acesso; setas ← → e Esc funcionam. O guia **abre sozinho na primeira entrada de cada pessoa** (também de quem já tinha conta, uma vez) e fica marcado como visto no servidor (`pref.guiaVisto`, por utilizador, aceita só verdadeiro/falso). Navegadores automatizados (testes) não o recebem sozinho. Para corrigir ou acrescentar textos: `AJUDA_TOPICOS` (ajuda) e `GUIA_PASSOS` (guia) em `static/nucleo/js/ajuda.js`. Ficheiro novo: `ajuda.js` (carregado antes do `arranque.js`).
- **Equipamentos › Histórico de verificações:** sempre que a data da «última verificação» de uma verificação muda, a data anterior fica guardada (com a nova data, quem alterou e quando) e a nova passa a valer. Acontece tanto ao editar o plano («Guardar plano») como ao concluir uma intervenção que marca a verificação como feita. Aparece na ficha do equipamento, do mais recente para o mais antigo, e acompanha o equipamento na Reciclagem/restauro. Tabela nova `eq_verif_hist` (criada sozinha ao arrancar).
- **Equipamentos › filtros nos cabeçalhos:** as tabelas de Equipamentos (lista), Registo de tempos (as duas) e Tipos de verificação têm um filtro por coluna, por baixo do título: caixa de texto (ignora maiúsculas e acentos) ou lista de valores. Há o botão «Limpar filtros». Na lista, Área e Estado passaram do topo para os cabeçalhos.
- **Histórico:** lista as versões anteriores; pode abri-las, **restaurar** uma (passa a ser a nova versão em vigor, a atual vai para o histórico) ou removê-las (quem tem a permissão de apagar anexos).
- Tudo fica registado na Auditoria e nas cópias de segurança. Apagar o documento apaga também o histórico.

### 8.6.3 Comentários nas tarefas

Em **Planeamento › abrir uma tarefa › Comentários** pode escrever notas com data e autor (ex.: «aguardando retorno do fornecedor»). Ficam gravados logo que carrega em **Comentar** (não é preciso «Guardar»). Na lista aparece 💬N com o número de comentários.
- Veem e escrevem comentários os administradores e o responsável pela tarefa.
- Cada pessoa apaga os seus comentários; os administradores apagam qualquer um.
- Quando alguém comenta, o responsável recebe um aviso nas notificações. Tudo fica na Auditoria.

### 8.6.4 Registo do servidor (dados/servidor.log)

O servidor escreve o que se passa em **`dados/servidor.log`** (arranques, erros, pedidos inválidos, falhas das cópias de segurança). Serve para descobrir problemas quando corre oculto. Abra o ficheiro no Bloco de Notas e vá ao fim; cada erro tem a data, o pedido e a causa. O ficheiro roda sozinho (1 MB cada, guarda os 3 anteriores), por isso não enche o disco.

### 8.6.5 Calendário: filtros e resumo por semana

Em **Planeamento › Calendário** pode filtrar por **estado, área e responsável** (o calendário, a contagem do mês e a janela de cada dia respeitam o filtro). À direita de cada semana há um resumo (S47, S48…) com o total de tarefas, quantas faltam concluir e quantas estão em atraso, para ver a carga de cada semana.

### 8.6.6 Aparência e personalização

- **Configurações › Aparência** (administradores): nome do sistema, subtítulo, **logótipo** (aparece no cabeçalho, no ecrã de entrada e como ícone do separador), **cor principal**, **cor de cada norma** (etiquetas dos documentos, cartões do Resumo e Matriz) e os limites do **semáforo** (vermelho/amarelo/verde) das percentagens. Vale para todos os utilizadores. O botão «Repor» volta às cores originais.
- **Cabeçalho:** uma só barra, com o nome, as abas, o ponto de ligação (só aparece, a vermelho, se houver erro de ligação ao servidor), o sino de notificações, a ajuda e o menu do utilizador (alterar palavra-passe, tema, terminar sessão).
- **Documentos › Colunas:** escolha as colunas visíveis; também fica guardado por utilizador.
- **Ficheiros:** nas janelas pode arrastar ficheiros para a área tracejada ou clicar para escolher.
- **Avisos e confirmações:** passam a aparecer dentro do sistema (cantos do ecrã), em vez das caixas do navegador.
- **Resumo:** números principais, cobertura por norma com semáforo, «Próximos 7 dias» e «As minhas tarefas».
- **Ecrã de entrada:** botão 👁 para mostrar a palavra-passe.

- **Notificações das tarefas:** estão sempre ativas (já não há caixa para ligar ou desligar). O responsável recebe sempre os avisos.
- **Resumo:** as barras de «Documentos por estado» abrem a lista de documentos nesse estado.

- **Atualizar sem janela:** depois de copiar ficheiros novos, duplo clique em `reiniciar-oculto.bat`. Ele fecha o servidor antigo (mesmo oculto), arranca o novo sem janela e confirma que respondeu. Já não é preciso usar o `iniciar-sgi.bat`.

### 8.6.7 Permissões por módulo, perfis, alertas e cópias

**Permissões por módulo** (Configurações › Utilizadores, só administradores). Cada utilizador tem, para **Documentos, Matriz de conformidade, Planeamento e Normas e prazos**, um destes níveis:
- **Sem acesso:** a aba desaparece e o servidor não envia esses dados (nos Documentos e no Planeamento).
- **Só consulta:** vê tudo mas não altera. Os botões de criar desaparecem, as janelas abrem bloqueadas («🔒 só tem acesso de consulta») e o servidor recusa qualquer alteração (erro 403) e anexos/comentários.
- **Pode editar:** como até aqui. Nas tarefas continua a valer a regra de cada pessoa só gerir as tarefas de que é responsável (os administradores gerem todas).
A Matriz de conformidade é só de consulta. «Normas e prazos» com «pode editar» equivale à antiga permissão de gerir normas. Além dos módulos há quatro opções extra: Configurações, Ver Utilizadores e Perfis, Ver Auditoria e Apagar anexos. As contas que já existiam ficam como estavam (tudo editável; Normas só consulta, a não ser que já pudessem gerir normas).

**Perfis** (Configurações › Perfis): predefinições de permissões que o administrador cria, edita e apaga (já vêm três de exemplo: Consulta, Colaborador, Gestor da qualidade). Ao criar ou editar um utilizador escolhe-se «Aplicar um perfil» e as permissões são **copiadas** para ele (e podem ser ajustadas). Alterar um perfil depois **não muda** os utilizadores que já o usaram.

**Alertas** (Administração da Gestão documental, ou Configurações › Alertas no ecrã inicial; quem tem acesso a «Alertas» em Configurações): 
- **Lembretes antes do prazo:** até 6, em dias (0 = no próprio dia). Origem: 7 e 2 dias antes. Cada lembrete é feito uma só vez por prazo; se o prazo mudar, avisa de novo.
- **Tarefas em atraso:** aviso opcional (desligado de origem), com «repetir a cada N dias» (0 = uma só vez) e «parar após N dias de atraso».
- **Acontecimentos:** avisar o responsável ao criar uma tarefa; avisar os administradores ao concluir ou apagar.
- **Tarefas periódicas:** só avisa da criação automática das que têm prazo dentro de N dias.
- **Limpeza:** apagar notificações com mais de N dias (0 = nunca).
- O botão **Verificar agora** grava e aplica já as regras. O servidor também verifica de 10 em 10 minutos.

**Cópias** (Configurações › Cópias; só administradores, porque as cópias contêm todos os dados):
- **Cópia automática:** ligar/desligar, **hora** da cópia diária (o servidor verifica de 30 em 30 segundos e faz a cópia à hora marcada; se o computador estava desligado a essa hora, a cópia em falta faz-se logo que o servidor arranca, antes de abrir a base de dados; cada cópia automática tem a data e a hora no nome), quantas cópias automáticas guardar (as manuais ficam até as apagar) e a **pasta externa** (disco de rede/externo) com os dias a guardar. A pasta é testada ao guardar.
- **Fazer cópia agora**, **Descarregar** (ficheiro `.db` no SQLite, `.dump` no PostgreSQL) e **Apagar**.
- **Restaurar:** repõe a base de dados a partir de uma cópia. O ecrã explica o que acontece e pede para escrever RESTAURAR. Antes de restaurar o sistema guarda sozinho uma cópia do estado atual («antes-restauro»), por isso é possível desfazer restaurando essa. Quem restaurou mantém a sessão; os outros utilizadores podem ter de iniciar sessão outra vez. No PostgreSQL precisa do programa `pg_restore` neste computador (se não existir, o ecrã avisa e a cópia restaura-se no servidor da base de dados, como no capítulo 8.6).
- No PostgreSQL, fazer cópias e restaurar precisam do `pg_dump` e do `pg_restore`. O sistema procura-os sozinho, por esta ordem: pasta indicada em Configurações › Cópias, PATH do Windows, `C:\Program Files\PostgreSQL\16\bin` e as outras versões em `C:\Program Files\PostgreSQL\`. Só se não os encontrar aparece o campo «Pasta do PostgreSQL» para indicar a pasta `bin` (a pasta é validada ao guardar).

**Auditoria:** passa a registar também as alterações de permissões (com o antes e o depois de cada módulo, ex. «Permissão · Documentos: ver → editar»), de perfis, de alertas e de cópias (criar, apagar, restaurar, alterar definições).

### 8.6.8 Cor das áreas, tema, listas, Reciclagem, e-mail e auditoria

- **Cor dos setores** (Configurações › Setores): cada setor pode ter a sua cor; sem cor escolhida usa a cor do sistema («Usar a cor do sistema»). A cor aparece nas listas de tarefas e no calendário.
- **Tema e letra por utilizador** (menu do utilizador): tema automático/claro/escuro e letra normal/grande/maior; fica guardado para cada utilizador.
- **Listas** (aba Administração da Gestão documental; já não existe em Configurações): tipos e estados de documento e de tarefa editáveis (adicionar, renomear, reordenar, tirar). Renomear atualiza os registos que usam o valor. Os valores usados pelo programa (A criar, Em vigor, Obsoleto; Por iniciar, Em curso, Concluída) estão bloqueados.
- **Reciclagem** (só administradores): documentos e tarefas apagados ficam guardados (com anexos, versões e comentários) e podem ser restaurados. Apagam-se definitivamente após N dias (por defeito 30; 0 = nunca).
- **E-mail**: desligado por agora (a aba e o campo foram retirados; o código fica pronto e volta com `EMAIL_DISPONIVEL = True` em `sgq/comum/correio.py`).
- **Auditoria**: pesquisa, filtros (utilizador, tipo, ação, datas) e páginas de 50. Regista também tentativas de login em contas desativadas.


### 8.6.9 Permissões por secção de Configurações

Cada secção de Configurações tem o seu próprio nível: **Sem acesso** (a sub-aba nem aparece), **Só consulta** (vê, mas campos bloqueados e sem botões de alterar) ou **Pode editar**. Secções: Pessoas, Utilizadores (contas e palavras-passe), Perfis, Áreas, Listas, Alertas, Aparência, Auditoria (só consulta), Reciclagem, Cópias de segurança. Há ainda duas opções à parte: **Apagar anexos** e **Restaurar cópias de segurança** (precisa também de «editar» em Cópias, porque o restauro substitui todos os dados).

Regras de segurança:
- Os administradores têm sempre tudo.
- Quem não é administrador e pode editar «Utilizadores» **não** cria nem altera administradores, **não** altera a própria conta e **não** dá a ninguém mais acesso do que ele próprio tem (cada nível e cada opção). Os níveis acima do seu aparecem bloqueados no formulário.
- Quem edita «Utilizadores» vê os perfis para os poder aplicar; quem só consulta «Utilizadores» não vê os perfis.
- As contas criadas antes desta versão mantêm o que tinham: «Configurações» passou a Pessoas/Áreas/Listas/Alertas/Aparência em «editar»; «Utilizadores e Perfis» a «só consulta»; «Auditoria» a «só consulta». Cópias e Reciclagem ficam sem acesso (eram só de administradores) até lhes dar acesso.
- Todas as alterações de permissões ficam na Auditoria («Configurações · Áreas: ver → editar»).
- Perfil novo de origem: «Gestor de configurações» (só em instalações novas).

O menu do utilizador (canto direito) fica aberto ao mudar o tema; fecha ao clicar no nome outra vez ou fora dele. As Configurações abrem-se no menu lateral.


### 8.6.10 Palavra-passe própria, sessões ativas, ausência com substituto e sino

- **Alterar a própria palavra-passe**: qualquer utilizador (menu do nome, canto direito). Pede a atual; após 5 erros seguidos espera 1 minuto. As outras sessões dessa conta terminam.
- **Sessões ativas** (só administradores): Configurações › Auditoria › «Sessões ativas». Mostra utilizador, IP, dispositivo, início e última atividade. Dá para encerrar uma sessão ou todas as de um utilizador (a sua não). Fica registado na Auditoria.
- **Ausência com substituto** (Configurações › Pessoas › ficha da pessoa): datas «de/até» e quem substitui. Durante a ausência o substituto vê também os avisos dessa pessoa (sino e lista), marcados «em substituição»; só os criados desde o início da ausência. Fora do período volta tudo ao normal. Se a pessoa substituta for apagada, a ausência é removida.
- **Notificações**: já não há aba; abrem-se pelo sino 🔔, que mostra um painel com as últimas (as novas primeiro; «Marcar como vistas» e «Ver todas»). Na lista completa, clicar no sino outra vez volta ao ecrã anterior.

### 8.6.11 Importar de Excel (tarefas, documentos, pessoas e áreas)

- **Onde**: botão «Importar Excel» em Planeamento, Documentos, Configurações › Pessoas e Configurações › Setores (só aparece a quem pode editar essa parte).
- **Passo 1 – Ficheiro**: escolha um .xlsx (até 5000 linhas). Pode descarregar o **modelo** de cada tabela: tem todos os campos possíveis, com os **obrigatórios marcados com \***, uma folha «Instruções» e uma folha «Listas» (valores aceites, em listas pendentes). Não é preciso preencher todas as colunas, só as obrigatórias (Tarefa; Código e Título; Nome; Área).
- **Passo 2 – Colunas**: o programa sugere o que cada coluna é pelo nome; pode mudar na lista de cada coluna, escolher a folha e a linha dos títulos. Uma coluna de «texto livre» (comentário / campo adicional) pode ser usada várias vezes.
- **Passo 3 – Rever**: mostra linha a linha OK / aviso / já existe / erro. Valores que não existem (tipos, estados, áreas, responsáveis, documentos) listam-se para decidir: criar, usar um existente, manter como texto ou ignorar. Só se criam valores novos se escolher «Criar» **e** tiver permissão em Configurações para isso (Listas, Áreas, Pessoas). Com o botão **Validar avisos** confirma as decisões tomadas: as linhas que ficarem conformes passam a OK e as outras (ex.: data inválida) continuam com aviso. Tudo é gravado de uma vez: se algo falhar, nada é importado.
- **Tarefas**: «Referência (ID externo)» evita duplicar ao importar o mesmo ficheiro duas vezes (sem ela compara título + prazo + área). Periodicidade só fica ativa com «Prazo» válido (as repetições são criadas no dia 1 do mês, com o mesmo dia de prazo); datas inválidas e documentos não encontrados podem ficar registados num comentário. Colunas de texto (Descrição, Observações…) viram comentários da tarefa.
- Fica tudo registado na Auditoria («importada de …»). Datas aceites: DD/MM/AAAA, AAAA-MM-DD ou datas do Excel.

### 8.6.12 (retirado)

As opções «Densidade das tabelas» e «Letra» do menu do utilizador foram retiradas na versão 2026.31.28.

### 8.6.13 Ações em massa (tarefas e documentos)

Em Planeamento (vistas Lista e Geral) e em Documentos, o botão **☑ Selecionar** (só para quem pode editar) põe uma caixa em cada linha. Marque as linhas (ou **Selecionar visíveis**, que respeita a pesquisa e os filtros), preencha, na barra que aparece em baixo, **um ou vários campos** (o que ficar «não alterar» não muda) e carregue em **Aplicar alterações**; o programa mostra o resumo, pede confirmação e diz quantas linhas mudam.
- **Tarefas:** responsável, estado, área, tipo, prazo (data) ou **adiar o prazo N dias** (negativo antecipa).
- **Documentos:** responsável, estado, tipo ou data de revisão.
- Quem não é administrador só vê (e altera) as tarefas de que é responsável. Cada alteração fica na Auditoria como qualquer outra. Código: `static/documental/js/massa.js`.

### 8.6.14 Relatório da revisão pela gestão

**Só administradores.** Em Resumo › «Relatório da revisão pela gestão». Escolha o período e o programa calcula, a partir dos dados: tarefas (por estado, por área, concluídas, em atraso, por responsável, próximos 30 dias), documentos (por estado e tipo, revisões em atraso e dos próximos 90 dias), cobertura de cada norma (requisitos sem documento) e atividade registada na Auditoria. As secções de reunião (participantes, decisões e ações, oportunidades de melhoria…) são caixas de texto a preencher no próprio relatório.
- **Imprimir / guardar PDF** usa a impressão do navegador (só o relatório sai na página). **Word (.doc)** descarrega o relatório com o texto que escreveu.
- «Concluídas no período» vem do registo de Auditoria (mudança de estado para «Concluída»); tarefas que já entraram concluídas não contam.
- Código: `sgq/comum/revisao.py` (`relatorio_revisao`, rota `GET /api/relatorio/revisao`) e `static/comum/js/relatorio.js`.

### 8.6.15 Resumo para quem tem pouco acesso

O Resumo aparece a todos. Ao clicar num indicador, numa norma, num gráfico ou em «Nova tarefa/Novo documento» **sem ter acesso** a esse ecrã, o programa não abre nada e mostra um aviso a explicar a falta de permissão e a pedir acesso ao administrador (quem só pode consultar é avisado de que não pode criar nem alterar). Código: `semAcesso()` em `static/documental/js/resumo.js`.

### 8.7 Problemas típicos em rede
| Sintoma | Causa provável |
|---|---|
| «Não foi possível ligar ao PostgreSQL» no arranque | Serviço parado, senha/nome errados no `config.ini`, ou `pg_hba.conf` não permite o servidor SGQ |
| Outros computadores não abrem o site | Falta `--rede` (ou `host = 0.0.0.0`) ou o firewall bloqueia a porta |
| «Os dados foram alterados por outro utilizador» ao guardar | Duas pessoas editaram ao mesmo tempo: atualize a página (F5) e repita a alteração |
| Não consigo criar o primeiro administrador a partir de outro PC | Intencional: faça-o no servidor ou use `--criar-admin` |


### 8.6.16 Avisos de alteração de tarefas, área da pessoa e tema
- **Avisos:** qualquer alteração, conclusão ou eliminação de uma tarefa gera um aviso para **todos os administradores** e para o **responsável** da tarefa (e para quem o substitui durante a ausência). O aviso diz quem alterou e o que mudou (ex.: «Tarefa alterada por ana — Estado: Por iniciar → Em curso»). Os utilizadores que não são administradores não recebem o aviso das alterações que eles próprios fizeram. As opções «avisar ao concluir/apagar» foram retiradas dos Alertas porque agora é sempre.
- **Setor da pessoa:** em Configurações › Pessoas há o campo **Setor** (a antiga «Área» foi juntada ao setor). Aparece na lista de pessoas e na pesquisa; em Setores há a coluna «Pessoas». Ao escolher o responsável numa tarefa sem setor, o setor dele é sugerido. Apagar um setor deixa as suas pessoas sem setor (fica na Auditoria).
- **Tema:** o menu do utilizador só alterna entre **claro** e **escuro** (sem escolha inicial, usa o do computador).

- **Auditoria só com o que importa:** por defeito mostra **só a semana atual** (segunda a domingo); para ver mais antigo, altere as datas «de/até» («Limpar» volta à semana atual; «Ver histórico deste registo» alarga as datas). Entradas e saídas de sessão **já não são registadas** (os registos antigos ficam escondidos). Continuam registados os logins falhados e as contas desativadas que tentaram entrar.
- **Cadastro da pessoa (2026.28.2):** campos próprios **Código**, **Nome**, **Cargo** (obrigatórios), **Setor**, **E-mail** e **Observações**, mais os campos adicionais livres. O código é único e numa pessoa nova vem sugerido o seguinte ao último numérico em uso. Pessoas antigas sem código aparecem com «falta» e têm de ser completadas ao editar.
- **Importar pessoas:** colunas Código, Nome, Cargo (obrigatórias), Setor, E-mail, Observações e Ativa; as restantes viram campos adicionais. Repetidas são detetadas pelo código. Setor que não existe é criado na importação (com permissão em Pessoas).
- **Tabela do registo:** a lista da Auditoria tem a coluna «Tabela» e a janela de detalhe mostra a «Tabela na base de dados» (ex.: `tarefas`, `pessoas`, `meta`), para encontrar o registo ou corrigir erros.

### 8.6.17 Pré-visualização de anexos e Reciclagem em lote
- **Anexos:** clicar num PDF ou imagem (em documentos, tarefas, versões antigas, normas e Reciclagem) abre-o numa janela dentro do sistema, sem sair da página. Setas ← → (ou os botões ‹ ›) passam ao anexo seguinte do mesmo registo, Esc fecha, e há «Descarregar» e «Abrir noutra janela». Outros tipos de ficheiro continuam a descarregar. Ctrl+clique abre num separador, como antes.
- **Reciclagem:** o botão **Ver** mostra o que está guardado (dados, anexos que se podem abrir e comentários) antes de restaurar. As caixas de seleção permitem **Restaurar selecionados** de uma só vez; o que não puder ser restaurado (ex.: já existe um documento com o mesmo identificador) fica na Reciclagem e aparece numa lista de avisos. Quem só tem consulta na Reciclagem pode ver mas não restaurar.
- O servidor passou a permitir que as páginas do próprio sistema mostrem PDFs (cabeçalho `X-Frame-Options: SAMEORIGIN`); outros sites continuam impedidos.

### 8.6.18 Gravação registo a registo (várias pessoas ao mesmo tempo)
- **Como era:** cada «Guardar» enviava todos os documentos e tarefas, e bastava outra pessoa ter gravado entretanto (qualquer coisa!) para dar erro de versão.
- **Como é agora:** o navegador compara o que está no ecrã com o que recebeu do servidor e envia **só o que foi criado, alterado ou apagado** (`POST /api/registos`, tudo na mesma transação: ou grava tudo ou nada). Cada tarefa e documento tem a sua própria versão (coluna `rev`, campo `rv` no navegador).
- **Conflitos:** só há conflito se **outra pessoa mexeu no mesmo registo**. A mensagem diz qual registo e quem o alterou (e quando); nada é gravado e os dados mais recentes são carregados para repetir a alteração. Ana a editar a tarefa A e Rui a tarefa B já não se atrapalham.
- **Segurança mantida:** as permissões são as mesmas (utilizador comum só mexe nas tarefas em que é o responsável; «só consulta» recusa gravar; tudo fica na Auditoria). Quando outra pessoa gravou entretanto, o ecrã recarrega sozinho após gravar para mostrar o estado completo.
- **Compatibilidade:** `PUT /api/estado` (gravar tudo) continua a existir e também atualiza a versão de cada registo. As colunas novas (`rev`) são criadas sozinhas no arranque; não é preciso fazer nada na base de dados.
- Não mudou o que se vê nem o modo de usar. Medido em teste: com 3000 tarefas, uma alteração envia cerca de 0,4 KB em vez de cerca de 1 MB.

### 8.6.19 Aviso «Não foi possível verificar o fabricante» do Windows
- **Porquê:** o Windows marca como «bloqueados» os ficheiros que vêm de um zip descarregado e pergunta de cada vez que se abre um `.bat`.
- **Já resolvido pelo programa:** `iniciar-sgi.bat`, `reiniciar-oculto.bat` e `instalar-oculto.bat` desbloqueiam sozinhos todos os ficheiros da pasta. Depois de **uma** confirmação («Executar»), o aviso deixa de aparecer.
- **Por que ainda aparece uma vez:** o Windows marca como «vindos da internet» todo ficheiro extraído de um zip descarregado, e o aviso aparece *antes* de o .bat poder correr. Os .bat agora desbloqueiam a pasta logo na primeira linha (antes de pedir administrador), por isso o aviso fica limitado a **uma** vez por atualização, no primeiro duplo clique.
- **Para nem essa primeira vez, em cada atualização:** antes de extrair o zip, clique nele com o botão direito › Propriedades › marque **Desbloquear** › OK. Ou, na pasta já extraída, uma vez: `powershell -Command "Get-ChildItem -Recurse 'C:\caminho\Programa' | Unblock-File"`.
- Só se resolve de vez com um certificado de assinatura de código (pago); para uso interno não compensa.

### 8.6.20 Equipamentos (manutenção preventiva e avarias)
Aba nova, feita a partir do ficheiro «Gestão de Equipamentos». Código: `static/maquinas/js/equipamentos.js` (ecrãs) e, em `sgq/maquinas/`, os ficheiros de equipamentos, materiais e intervenções. Tabelas: `equipamentos`, `eq_tipos` (catálogo de verificações), `eq_plano` (verificação × equipamento, de quanto em quanto tempo e data da última), `eq_intervencoes`, `eq_fotos`, `eq_ficheiros` e `eq_avisos`.
- **Abas:** **Hoje** (em atraso / para hoje / próximos N dias, intervenções em curso, equipamentos sem data de início) · **Equipamentos** (lista, pesquisa, ficha com foto, plano, ficheiros e folha de manutenção, relatório para imprimir/PDF ou descarregar) · **Registo de tempos** (o que foi feito num dia, total por pessoa e por equipamento) · **Matriz** (verificação × equipamento, em lista ou grelha) · **Tipos de verificação**. Os **avisos** estão em Configurações › Alertas (ver 8.6.22).
- **Intervenção:** «Registar intervenção» escolhe as verificações (as vencidas vêm marcadas) e arranca o cronómetro; «Terminar» marca o que foi feito, notas, **materiais (obrigatório, ou «não foi utilizado material»)**, observações e duração. A data da última de cada verificação feita passa a ser a data da execução (nunca recua se registar uma execução mais antiga). **Intervenção extra** (avaria, reparação, outra): com duração preenchida fica logo concluída; sem duração fica em curso.
- **Permissões** (Configurações › Utilizadores e Perfis): módulo **Equipamentos** = sem acesso / só consulta / pode editar (editar = registar intervenções, avarias, materiais e anexar ficheiros) e a opção extra **Gerir equipamentos** (cadastro, planos, tipos, avisos, foto, apagar registos; só vale com «Pode editar»). Perfis novos: **Técnico de manutenção** e **Gestor de equipamentos**. Administradores têm tudo. Quem não tem acesso não recebe estes dados.
- **Regras:** o código do equipamento é único; equipamento **inativo** não gera avisos nem aceita intervenções; um equipamento com intervenções registadas **não se apaga** (pôr Inativo); uma verificação no plano de algum equipamento não se apaga (pôr Inativa). Cancelar uma intervenção em curso: quem a iniciou ou quem gere; apagar uma concluída: só quem gere. Cada intervenção guarda o texto das verificações da altura (renomear no catálogo não mexe no histórico).
- **Notificações:** um aviso **por equipamento** (não por verificação) quando há verificações a vencer (nos marcos escolhidos, origem: 30 e 7 dias) e em atraso (repetido a cada 7 dias, origem). **Avaria** registada avisa logo; quando concluída avisa de novo. Recebem: o responsável do equipamento (campo na ficha), os administradores e quem tem «Gerir equipamentos»; quem registou não recebe o próprio aviso. Clicar na notificação abre o equipamento. A carga inicial não gera avisos de uma só vez.
- **Auditoria:** tudo fica registado (criar/alterar/apagar equipamento, plano verificação a verificação com «antes → depois», intervenções iniciadas/concluídas/apagadas, tipos, ficheiros, fotos, configuração dos avisos).
- **Carga inicial:** com o módulo vazio, o botão «Carregar os equipamentos iniciais» cria os 103 equipamentos, 114 verificações e 801 linhas de plano do ficheiro enviado. As datas «última» vêm do mês/ano do ficheiro (dia 1): **corrija-as** nas fichas, senão quase tudo aparece em atraso.
- **Exportar:** botão «Exportar Excel» (3 folhas: Equipamentos, Plano, Intervenções).
- **Números rápidos:** o cartão **Máquinas** do ecrã inicial mostra quantos equipamentos têm verificações em atraso e as avarias em curso (para quem tem acesso). O Resumo da Gestão documental já não os mostra.

### 8.6.22 RMM completo (2026.29.x / 2026.30.1)
- Abas: Painel, Equipamentos, Calibrações, Cadastros (Grupos e famílias, Tipos, Critérios), Relatórios (plano anual e etiquetas no desenhador comum, módulo `rmm`), Administração; cabeçalhos das listas ordenam ao clicar. Grupos/famílias: tabelas `rmm_grupos/rmm_familias` e, em Máquinas, `eq_egrupos/eq_efamilias` (separadas dos de materiais), classe `Catalogo` em `sgq/comum/grupos_cat.py` (código em `static/rmm/js/`, backend em `sgq/rmm/`).
- Permissões só em Configurações › Utilizadores/Perfis (não há gestão de acessos dentro do RMM): módulos `rmm` (equipamentos e calibrações), `rmmcr` (critérios/tipos), `rmmadm` (administração) e extra `rmmAnular`.
- Detentor e executante são Pessoas do cadastro. Avisos diários via Notificações (não por e-mail). Calendário .ics público por chave (`?t=`; o bloco «Calendário» saiu do ecrã na 2026.33.44, mas o endereço já subscrito continua a funcionar), exportações CSV, anulação com motivo; resultado não aprovado exige ação e impacto e põe o equipamento fora de serviço.
- **Importar de Excel (2026.29.2):** cada aba tem «Modelo Excel» (planilha com folhas Modelo, Instruções e Listas, gerada por `importar.escrever_modelo`) e «Importar Excel» (`static/rmm/js/rmm-excel.js`, `sgq/rmm/excel.py`). O ficheiro é validado sem gravar (pré-visualização linha a linha: Nova, Atualizada, Já existe, Erro, com avisos) e só grava ao confirmar; linhas com erro ficam de fora. Tabelas: Tipos, Critérios (nome já existente = ignorado; nova versão faz-se no ecrã), Equipamentos (atualiza por código só com o que vem preenchido; detentor por código ou nome da pessoa, senão fica texto; padrão e critério por código/nome; tipo novo é criado se tiver permissão de critérios), Calibrações (histórico concluído, origem «Importado (Excel)»; duplicados na mesma data ignorados; sem próxima data usa a periodicidade). Ordem recomendada: tipos e critérios, equipamentos, calibrações. Rotas: `GET /api/rmm/excel/modelo?entidade=rm_equip|rm_cal|rm_crit|rm_tipos` e `POST /api/rmm/excel?entidade=…[&gravar=1][&existentes=ignorar]` (corpo = .xlsx). Equipamentos e calibrações exigem editar o módulo `rmm`; critérios e tipos, `rmmcr`.
- A importação do `rmm.db` e a aba Acessos foram retiradas. Administração: Alertas e prazos, Pessoas e detentores, Auditoria e Manutenção (apagar todos os dados, só administrador).

### 8.6.21 Três secções: Gestão documental, Máquinas e RMM
- **Ecrã inicial:** depois de entrar aparecem 3 cartões. **Gestão documental** (Resumo, Documentos, Matriz, Planeamento, Normas e prazos), **Máquinas** (os Equipamentos) e **RMM** (calibrações, ver 8.6.22). Cada cartão mostra números rápidos. Os cartões sem acesso aparecem esbatidos. Quem só tem acesso a uma secção entra direto nela.
- **Navegação:** dentro de uma secção a barra tem **⌂ Início**, o nome da secção, as abas dela e **Configurações**. O endereço guarda a secção (`#doc`, `#maq`, `#rmm`): F5 não volta ao início. Notificações e ligações de uma secção para outra (ex.: notificação de equipamento) abrem a secção certa.
- **Menu do utilizador (nome no canto):** só no **ecrã inicial** ganha a entrada **Configurações**. Dentro das secções o menu fica como antes (as Configurações estão na barra).
- **Permissões por secção** (Configurações › Pessoas e acessos › Utilizadores e Perfis): primeiro marca-se a que **secções** a pessoa tem acesso; ao marcar, aparecem as permissões dessa secção (módulos sem acesso / consulta / editar e as opções extra dela: «Apagar anexos» na documental, «Gerir equipamentos» nas Máquinas). Ao marcar, os módulos ficam em «Só consulta»; ao desmarcar, o acesso é retirado. Não há coluna nova: a secção deduz-se dos módulos (acesso a algum módulo = acesso à secção). O módulo novo **RMM** (sem acesso / consulta / editar) fica em «sem acesso» nas contas antigas. As Configurações (Pessoas, Utilizadores, Perfis, Áreas, Listas, Alertas, Aparência, Auditoria, Reciclagem, Cópias) continuam globais, num quadro à parte. Quem não é administrador não pode dar acesso a uma secção que não tem.
- **Auditoria por secção:** a lista tem o filtro **Secção** (Todas, Gestão documental, Máquinas, RMM, Geral). Aberta pelo menu do **ecrã inicial** mostra tudo; aberta por dentro de uma secção vem já filtrada por ela (dá para mudar à mão). A coluna **Secção** diz a que parte pertence cada registo. A lista de «tipos de registo» acompanha a secção. Regra (sem coluna nova, vale também para registos antigos): **Máquinas** = equipamentos, verificações, intervenções e os alertas dos equipamentos; **Gestão documental** = documentos, tarefas, ficheiros, comentários, normas, requisitos, relatórios, importações, Reciclagem, listas e alertas das tarefas; **RMM** = tudo o que comece por `rmm`; **Geral** = contas, perfis, pessoas, áreas, aparência, cópias, sessões e e-mail. Para acrescentar registos do RMM, use `auditar(c, …, "rmm_<algo>", …)` e eles já caem no filtro certo.

### 8.6.22 Máquinas: Configurações, Reciclagem, Aparência, Matriz e fotos
- **(Desde a 2026.33.39, estas partes estão na aba Administração de Máquinas, ver 8.6.42.)** **Configurações dentro de Máquinas:** sem **Listas** (são da Gestão documental). **Alertas** passam a ser os dos equipamentos (os antigos «Avisos» saíram da aba Equipamentos): avisar a X dias do vencimento, atrasos, repetição e limite. Pode alterar quem **gere os equipamentos** ou quem edita Configurações › Alertas (basta ver o módulo); quem não pode vê o quadro só em consulta. Quem gere os equipamentos vê a aba Configurações em Máquinas só com «Alertas». **Gestão documental fica exatamente como estava**. No RMM também não há Listas nem Alertas. No **ecrã inicial** (menu › Configurações) aparece tudo: os Alertas mostram os documentais e, por baixo, os dos equipamentos.
- **Reciclagem com filtro por secção** (como a Auditoria): aberta no ecrã inicial mostra tudo; por dentro de uma secção vem filtrada por ela (Gestão documental = documentos e tarefas; Máquinas = equipamentos, verificações e intervenções; RMM = vazia por agora). Dá para mudar o filtro à mão. «Esvaziar» só apaga o que está no filtro. Agora vão para a Reciclagem: **equipamentos apagados** (guarda a ficha, o plano, a foto e os ficheiros), **verificações apagadas** e **intervenções concluídas apagadas**. Restaurar recria tudo; recusa (aviso) se o código/texto já existir ou se o equipamento da intervenção já não existir; se uma verificação do plano entretanto foi apagada, é recriada. Um equipamento com intervenções continua a não se poder apagar (pôr Inativo). Chave no código: `LIXO_SECOES` no `server.py`.
- **Aparência:** em Máquinas desaparecem as **cores das normas** e o semáforo das percentagens (ficam como estão, o servidor só altera o que vier no pedido). Há um **semáforo dos equipamentos**: vermelho = verificação em atraso, **amarelo = vence dentro de N dias** (por defeito 30), verde = em dia. Esse N é a janela «a vencer» da aba Hoje. Na Gestão documental a Aparência é a de sempre; no ecrã inicial aparece tudo.
- **Matriz clicável:** na lista, cada equipamento (código · periodicidade) é um botão que abre o cadastro; na grelha, o código do cabeçalho também.
- **Fotos:** o formulário de **novo equipamento** (e o de edição) tem «Escolher foto» com pré-visualização e «Remover foto»; a foto é reduzida (800 px) e enviada ao guardar. A lista de equipamentos ganhou uma coluna **Foto** (miniatura; sem foto mostra um ícone).
- **Documentos › Nova versão:** com o painel «Nova versão» aberto aparece só uma área de anexo (a da versão); a área de «anexar ficheiros» esconde-se e volta ao fechar o painel.

### 8.6.23 Páginas nas listas, Setores e «Quem executa»
- **Itens por página:** as listas extensas (Documentos, Planeamento › Geral, Equipamentos › lista, Hoje, Tipos e tempos por equipamento, Notificações, Pessoas, Utilizadores, Perfis, Auditoria, Sessões e Reciclagem) mostram **10, 25 ou 50 itens por página** (por omissão 25). A escolha, no fim da lista, é guardada **por utilizador** no servidor (preferência `porPagina`). Mudar um filtro ou a pesquisa volta à 1.ª página. Com 10 itens ou menos a barra não aparece. Código: `static/nucleo/js/paginacao.js` (`pgFatia`, `pgBarra`).
- **Setores (Configurações › Setores):** novo cadastro (tabela `setores`, permissão «Pessoas»). No formulário da **pessoa**, «Setor» passou a ser uma lista dos setores ativos (coluna `pessoas.setor_id`; o texto `pessoas.setor` mantém-se sincronizado para listas e pesquisa). Os setores que estavam escritos nas pessoas foram **convertidos sozinhos** no arranque (`migrar_setores`, idempotente). Renomear um setor atualiza as pessoas; apagar deixa-as sem setor. Importações de pessoas com a coluna Setor criam o setor se não existir. Rotas: `GET/POST/PUT/DELETE /api/setores`; `setores` vem também em `/api/estado`.
- **Setor visível em… / Quem executa:** cada setor tem as caixas **Gestão documental / Máquinas / RMM** (colunas `setores.vis_doc/vis_maq/vis_rmm`; por omissão todas marcadas). As listas de escolha de pessoas só mostram pessoas ativas de setores marcados na secção respetiva: **Máquinas** → «Quem executa» (Iniciar e Intervenção extra) e responsável do equipamento; **Gestão documental** → responsável de documentos e tarefas; **RMM** → a marca fica guardada para quando houver escolhas de pessoas nessa secção. Sem nenhum setor cadastrado, aparecem todas as pessoas ativas. **«Quem executa» deixou de ser texto livre:** é sempre uma pessoa cadastrada (o servidor recusa outro valor). A escolha antiga de «setores que executam» (Alertas de Máquinas) foi convertida sozinha na marca «Máquinas» de cada setor. As alterações de visibilidade vão para a Auditoria.
- **Matriz de conformidade:** páginas (10/25/50) e linhas **expansíveis** (uma aberta de cada vez; clique ou Enter): a linha recolhida mostra norma, ponto, requisito e o nº de documentos (ou «Lacuna»); ao expandir vêem-se os documentos e a nota. Igual na vista «Por documento». **Normas:** o anexo de PDF passou a uma área compacta numa só linha.
- **Matriz: pesquisa, ordenação e filtros:** caixa de pesquisa (palavra ou número no norma/ponto/requisito/nota; na vista por requisito não pesquisa nos documentos ligados, para não trazer requisitos que só têm um documento com essa palavra no título) e, em cada coluna, botão de ordenar (1.º clique crescente, 2.º decrescente, 3.º tira a ordenação) e filtro (Norma, Ponto, Documentos: com documento / só a criar / lacuna; na vista por documento: Tipo e Norma).
- **Registar intervenção:** as verificações vêm **desmarcadas** (marca-se o que foi feito). «Iniciar» abre logo a folha de manutenção; «Voltar» deixa a intervenção **em aberto** (aba Hoje › Em curso). Uma intervenção em aberto só é vista (e só pode ser continuada ou apagada) por **quem a iniciou e pelos administradores** — o servidor filtra-a para os outros utilizadores. Depois de concluída fica visível como as restantes.

### 8.6.24 Máquinas › Cadastros: Materiais e Unidades (stock)
- **Abas de Máquinas:** Hoje · **Cadastros** · Registo de tempos · Matriz. Dentro de **Cadastros** há um segundo nível, por esta ordem: **Equipamentos**, **Tipos de verificação**, **Materiais** e **Unidades** (código novo em `static/maquinas/js/equip-cadastros.js`).
- **Unidades** (tabela `eq_unidades`): nome + abreviatura + ativa/inativa. Vêm criadas unidade, litro, mililitro, quilograma, grama, metro, caixa e embalagem (uma só vez). Uma unidade em uso (de um material ou numa conversão) não se apaga: ponha-a Inativa.
- **Materiais** (`eq_materiais`, `eq_mat_conv`): nome, unidade, **quantidade em stock**, estado, observações e **unidades de conversão** (ex.: 1 Caixa = 100 un). A lista mostra o stock também convertido.
- **Baixa de stock:** em «Materiais utilizados» (Iniciar/Concluir e Intervenção extra) escolhe-se o material do cadastro, a unidade (a base ou uma de conversão) e a quantidade; ao concluir o stock desce `quantidade × fator` (2 caixas de 100 un = 200 un). «Outro (não cadastrado)» continua a aceitar texto livre sem mexer no stock. A intervenção guarda o material, a unidade escolhida (`u`), `q` e a quantidade em unidades-base (`qb`). **Apagar** uma intervenção concluída devolve o stock; **restaurá-la** da Reciclagem volta a dar baixa. O stock pode ficar negativo (falta de registo de entradas): corrija a quantidade no material.
- **Permissões:** cada cadastro tem a sua permissão própria (ver §8.6.25); quem não a tem só consulta. Tudo fica na **Auditoria** (secção Máquinas; entidades `eq_material` e `eq_unidade`). Rotas: `/api/equip/materiais` e `/api/equip/unidades` (POST/PUT/DELETE); `unidades` e `materiais` vêm em `GET /api/equip`.
- **Máquinas: abas e Execuções:** a ordem passou a ser **Execuções** (antes «Hoje») · Registo de tempos · Matriz · Cadastros. Em Execuções há **pesquisa** (máquina, marca, série, local, área, responsável, texto das verificações) e as máquinas aparecem **por código, do menor para o maior**; o botão «Ordem» alterna crescente/decrescente. **Guia de ajuda:** o destaque e o cartão adaptam-se a ecrãs pequenos/zoom (destaque nunca sai do ecrã, abas que rolam na horizontal vêm para a vista, o cartão escolhe o lado onde não tapa o destaque e rola por dentro se for maior que o ecrã).
- **Excel:** o botão «Exportar Excel» saiu do **Registo de tempos**; a exportação (3 folhas) continua em Cadastros › Equipamentos.


### 8.6.25 Permissões separadas em Máquinas

Em Configurações › Utilizadores/Perfis, a secção **Máquinas** tem a mesma tabela das outras (Sem acesso · Só consulta · Pode editar), com uma linha por área:

- **Execuções, registo de tempos e matriz** (`equ`): «Pode editar» permite **registar intervenções e avarias** e anexar ficheiros.
- **Cadastro de equipamentos** (`eqeq`): equipamentos, planos, fotos e anexos.
- **Tipos de verificação** (`eqtp`), **Materiais** (`eqmt`) e **Unidades de medida** (`equn`).

«Sem acesso» num cadastro esconde essa aba em Cadastros; «Só consulta» mostra sem botões de criar/editar; «Pode editar» cadastra. Um cadastro pode ser editado mesmo com Execuções só em consulta; sem acesso a Execuções não há cadastros. Duas caixas à parte: **Apagar intervenções já concluídas** e **Gestão completa de Máquinas** (edita todos os cadastros e os avisos em Configurações › Alertas; ambas exigem «Pode editar» em Execuções).

Exemplo: um operador com «Pode editar» em Execuções e «Só consulta» nos cadastros regista intervenções mas não cadastra nada; outro com «Pode editar» só em Materiais e Unidades cadastra produtos e unidades. O servidor valida cada rota (403 sem a permissão) e quem não é admin não pode dar mais do que tem. Contas e perfis antigos: quem tinha «Gerir equipamentos» passa a editar todos os cadastros; os restantes passam a só consultar.

### 8.6.26 Páginas de 20, 50 e 100 em Documentos e Matriz

Na Gestão documental, as listas de **Documentos** e da **Matriz de conformidade** (por requisito e por documento) mostram **20, 50 ou 100** itens por página (por omissão 20), com escolha própria guardada por utilizador (`pref.porPaginaGq`). Todas as outras listas continuam com 10, 25, 50 ou 100 (`pref.porPagina`).

### 8.6.27 Execuções: filtro de situação

Em Máquinas › Execuções há um filtro **Situação**: **Pendentes** (atraso, hoje e a vencer; o comportamento de sempre), **Só em atraso** e **Concluídos** (lista das intervenções já feitas, mais recentes primeiro, com quem fez, duração, verificações e observações; quem tem «Apagar intervenções concluídas» vê o ✕). A pesquisa e os filtros de equipamento, área e responsável valem nos três; os totais do topo não mudam com a situação.

### 8.6.28 Materiais: stock, movimentos, consumo e importação

- **Cadastro**: código, **grupo › família**, fornecedor, localização, custo unitário e stock mínimo. A família só existe dentro de um grupo; o código é único.
- **Movimentos**: toda a alteração de stock (stock inicial, entrada, ajuste, saída por intervenção, estorno ao apagar intervenção) fica no histórico com saldo e custo. Entradas e ajustes (o ajuste exige motivo) fazem-se na ficha do material; uma entrada com custo atualiza o custo unitário.
- **Stock mínimo**: ao atingir o mínimo gera-se o aviso «Stock baixo» (notificações) para o administrador, a gestão completa e quem edita Materiais.
- **Stock negativo** (Máquinas › Avisos): *permitir*, *avisar* (por omissão; pede confirmação) ou *bloquear*.
- **Consumo**: por período, agrupado por material, equipamento, grupo ou família; com custo e Excel.
- **Materiais habituais** por verificação ou equipamento: sugeridos (um clique) ao concluir a intervenção.
- **Importar Excel**: modelo padrão com folhas Modelo, Instruções e Listas; colunas Material, Código, Grupo, Família, Unidade, Stock inicial, Stock mínimo, Custo unitário, Fornecedor, Localização, Ativo e Observações. Aceita números como «1.234,5».


### 8.6.29 Relatórios e etiquetas personalizados (Máquinas › Equipamentos › Relatórios)

- **Aba Relatórios**: lista de modelos com *Gerar*, *Editar*, *Duplicar* e *Apagar*. Qualquer pessoa com acesso a Máquinas gera; criar, editar e apagar exige poder editar **Equipamentos** ou **Materiais**.
- **Designer** (`static/maquinas/js/equip-relatorios.js`): folha (A4/A5/A3 ou tamanho livre em mm, margem de 10 mm) ou etiqueta (100×150 … 30×20 mm ou tamanho livre). Bandas: título, cabeçalho das colunas, cabeçalho do grupo, detalhe, rodapé do grupo e resumo. Elementos: texto, campo (com formato e cálculos soma/contagem/média/mín/máx nos rodapés), **imagem** (redimensionada a 900 px), linha, retângulo, **QR code**, **código de barras (Code 128)**, data, nº de registos, nome do relatório. Colunas rápidas, ajuste à largura, linhas alternadas, fundo e linha por banda, desfazer/refazer (Ctrl+Z/Y), duplicar (Ctrl+D), setas, grade de 1/2/5/10 px e zoom.
- **Pipelines** (dados, só o que o utilizador pode ver): Materiais (inclui quantidade em kg, calculada pela unidade base ou pela conversão para kg), Movimentos, Equipamentos (com foto) e Intervenções concluídas.
- **Etiquetas**: uma por registo (com cópias); *rolo* (`@page` com o tamanho da etiqueta) ou *folha A4* com colunas, espaços e margem.
- **Códigos**: o QR leva `SGQ:M:<código>` (material) ou `SGQ:E:<código>` (equipamento) e o código de barras o código simples; material sem código usa `#id` / `M<id>`. Geradores em `static/maquinas/js/codigos.js` (sem bibliotecas).
- **Ler código** (botão ▦ no topo de Máquinas): campo para leitor USB/Bluetooth (escreve + Enter) ou câmara, onde o navegador suporta; `GET /api/equip/codigo?c=` devolve material e/ou equipamento e abre a ficha (se houver dois, pergunta qual).
- Tabela `eq_relatorios`; rotas `/api/equip/relatorios`, `/relpipes`, `/reldados`, `/codigo`. O servidor valida e normaliza o modelo (cores, imagens `data:image`, campos do pipeline).


### 8.6.30 Relatórios e etiquetas na gestão documental

- Nova aba **Relatórios** em Gestão documental (`tab = 'drel'`), com o mesmo designer de §8.6.29 (`static/maquinas/js/equip-relatorios.js`, estado por módulo em `RPTS`).
- **Pipelines**: Documentos (inclui normas e requisitos cobertos, nº de anexos, dias até à revisão, situação da revisão, QR `SGQ:D:código` e código de barras), Planeamento (tarefas; quem não é administrador só vê as suas), Requisitos, Matriz documento × requisito, Normas (com % de cobertura) e Anexos. Cada um exige o nível mínimo «ver» no módulo respetivo (Documentos, Matriz, Planeamento ou Normas).
- Criar, editar e apagar modelos: quem pode **editar Documentos**; gerar: qualquer pessoa com acesso a um dos módulos.
- Os modelos guardam-se em `eq_relatorios` com a coluna `modulo` (`maq` ou `doc`); rotas `/api/rel/{relpipes|relatorios[/id]|reldados|codigo}?modulo=doc`. Os modelos de Máquinas e os documentais não se misturam.
- O botão **▦ Ler código** também identifica documentos (QR `SGQ:D:` ou o código simples) e abre a ficha do documento.



### 8.6.31 Servidor: versão, reinício e ficheiros desatualizados (Configurações › Cópias)

- **Versão**: `VERSAO` em `sgq/nucleo/versao.py` e `SGQ_VERSAO` em `static/nucleo/js/config.js` (sobem juntas em cada entrega). O canto inferior esquerdo mostra «SGQ vX». Se o navegador tiver um site de outra versão, avisa para carregar em **Ctrl+F5**.
- **Ficheiros marcados**: os ficheiros alterados levam `/* build:N */` na primeira linha e o `MANIFESTO` de `sgq/nucleo/versao.py` diz o N esperado. Se uma atualização ficar a meio (ex.: um `pessoas.js` antigo), Configurações › Cópias › **Servidor** lista o ficheiro e a versão que tem. Cada entrega sobe o N dos ficheiros que muda.
- **Reiniciar servidor** (só administradores, `POST /api/servidor/reiniciar` com `{"confirmar":"REINICIAR"}`; fica na Auditoria). Se o servidor arranca sozinho quando pára (ciclo do `iniciar-sgi.bat`, systemd, Docker) o processo termina e volta a subir; senão lança um processo novo. A página espera e recarrega sozinha. `GET /api/servidor` mostra versão, motor, desde quando corre e o estado dos ficheiros.
- `reiniciar-oculto.bat` cria (ou refaz) o atalho **SGQ** (abre `http://localhost:8080/`) só na área de trabalho do utilizador (apaga o da pública, que fazia aparecer dois atalhos).

### 8.6.32 Permissões novas: Relatórios e ajustar stock

- **Relatórios** passam a ter nível próprio (Sem acesso / Só consulta / Pode editar): `eqrel` (Máquinas) e `docrel` (Gestão documental). A aba só aparece com acesso; criar, editar e apagar modelos exige «Pode editar». Contas e perfis anteriores mantêm o que já podiam fazer (editavam os cadastros → editam relatórios; senão, consulta). O nível só vale com acesso a algum módulo da secção.
- **Ajustar o stock dos materiais** (opção extra `eqAjustarStock`, em Máquinas): o ajuste por contagem e a alteração da quantidade pelo cadastro exigem-na (ou administrador / gestão completa). Registar **entradas** continua a ser de quem edita Materiais. Contas anteriores: quem editava Materiais mantém a permissão.
- As **etiquetas** e o botão **▦ Ler código** estão desativados por agora (código comentado em `equip-relatorios.js` e `equipamentos.js`, para reativar basta descomentar).

### 8.6.33 Histórico, importação, revisões e versões de documentos

- **Histórico** (`static/maquinas/js/equip-historico.js`, `GET /api/equip/historico?t=material|equipamento&id=`): no fim da ficha de cada material e de cada equipamento, linha do tempo com as alterações do cadastro (campo, antes → depois), os movimentos de stock (materiais) e as intervenções (equipamentos); filtro por tipo.
- **Importar Excel**: na revisão, **⬇ Baixar linhas rejeitadas** gera um Excel com as colunas originais do ficheiro + *Estado* e *Motivo* (linhas com erro e as que já existem), pronto para corrigir e importar de novo.
- **Revisões**: o documento tem agora o campo **Próxima revisão**; o **Resumo** mostra o cartão *Revisões a fazer* (vencidas e a vencer em 30 dias).
- **Versões** (`static/documental/js/documentos-versoes.js`, tabelas `doc_versoes` e `doc_leituras`): cada gravação com alterações guarda uma fotografia dos dados (o 1.º registo de um documento antigo guarda primeiro o estado de antes). Na ficha, *Versões e leitura › Ver histórico de versões* lista os registos e **compara** dois (campos e requisitos).
- **Confirmação de leitura**: o documento pode «exigir confirmação de leitura»; cada pessoa confirma a **Versão** em vigor (*Li e compreendi*), e ao mudar a Versão volta a ser pedida. O Resumo mostra *Documentos para ler*; quem edita vê quem leu e quem falta (contas ativas com acesso a Documentos). Rotas `/api/docver/{versoes|leituras|pendentes}` e `POST /api/docver/ler`; a leitura fica na Auditoria.

- **F5 mantém o sítio**: `navegacao.js` guarda em `sessionStorage` (`sgq-nav`: pessoa, secção, aba, sub-aba de Configurações e de Máquinas) e repõe-no no arranque se for a mesma pessoa e secção e a aba ainda for permitida. Vale só para o separador do navegador (um separador novo abre no início).

### 8.6.34 Organização do código e da base de dados (schemas)

- **Base de dados (PostgreSQL)**: as tabelas estão em 4 *schemas*: `comum` (pessoas, áreas, setores, utilizadores, permissões, sessões, auditoria, perfis, Reciclagem, e-mail, notificações, relatórios), `documental` (documentos, versões, leituras, tarefas, ficheiros, normas, requisitos), `maquinas` (equipamentos, tipos, unidades, materiais, planos, intervenções, fotos, avisos, movimentos) e `rmm` (reservado, ainda vazio). O SQL do programa não leva o nome do schema: a ligação usa `search_path = comum, documental, maquinas, rmm, public`.
- **Bases existentes**: ao arrancar com a versão nova, as tabelas que estavam em `public` passam sozinhas para o schema certo (sem mexer nos dados). Restaurar uma cópia antiga (feita antes dos schemas) também funciona: o programa reorganiza depois de restaurar.
- **Onde se define cada tabela**: `sgq/<área>/esquema.py` (`DDL` e `NOVAS_COLUNAS`). Para uma tabela nova, escreva-a no `esquema.py` da área e use-a normalmente; o `sgq/nucleo/esquema.py` junta tudo.
- **Código**: `sgq/` (servidor) e `static/` (site: `<módulo>/html`, `css`, `js`) têm uma pasta por área; cada pasta tem um `README.md` com a lista dos ficheiros e do que cada um contém. Mapa geral em `sgq/README.md`.
- **Nova rota HTTP**: ponha-a no `rotas.py` da área (métodos `_rotas_get_<área>`, `_rotas_post_<área>`, …); o `sgq/nucleo/http.py` despacha por área.
- Os ficheiros do site mudaram de caminho (ex.: `static/js/documentos.js` → `static/documental/js/documentos.js`). **Ao atualizar, apague a pasta `static/js` antiga** e os `.py` antigos da raiz (`bd.py`, `config.py`, `pg_minimo.py`, `dados_iniciais.py`, `dados_equipamentos.py`, `importar.py`); só ficam `server.py`, `migrar_para_postgres.py` e a pasta `sgq/`.

### 8.6.35 HTTPS, atualização guiada, alertas de cópia e fotos nas intervenções

- **HTTPS direto (removido na 2026.31.20)**: o SGQ fala só HTTP. Para HTTPS use um proxy (nginx, Caddy, IIS) à frente. Os campos `https_cert`/`https_chave` do `config.ini`, se existirem, são ignorados.
- **Atualizar o programa (mesmo sítio)**: escolha o `.zip` da entrega (com ou sem a pasta `alterados/` à volta). O programa verifica a sintaxe dos `.py` (e dos `.js` se houver Node.js), mostra o que é novo/alterado/igual, avisa se a versão for mais antiga, faz uma cópia da base de dados (opcional), guarda os ficheiros substituídos em `dados/atualizacoes/<data>/antes/` e só então aplica. «Reverter» repõe a última atualização. Só toca em `sgq/`, `static/` e nos ficheiros da raiz do programa; **nunca** em `dados/` nem no `config.ini`. Depois de aplicar, reinicie o servidor.
- **Falha na cópia de segurança**: quando a cópia automática (ou a da pasta externa) falha, os administradores recebem uma notificação «Falha na cópia de segurança» (no máximo uma por dia para cada local).
- **Fotos nas intervenções**: no detalhe de uma intervenção, «Adicionar foto» (câmara ou galeria no telemóvel/tablet; até 12 fotos, reduzidas a 1600 px). Cada foto acrescentada ou retirada fica no histórico de edições. Se a intervenção for apagada, as fotos vão com ela.

### 8.6.36 Grupos e famílias de materiais (Máquinas › Cadastros › Grupos e famílias)

- Os grupos e as famílias passam a ter **cadastro próprio**: cada família pertence a um grupo; os dois podem ser criados, renomeados, postos inativos e apagados (só se não estiverem em uso). Está numa aba própria de Cadastros; quem tem acesso de edição a «Materiais» gere-os.
- No formulário do material, **Grupo** e **Família** são listas de escolha (a família depende do grupo). Ao renomear um grupo ou uma família, os materiais acompanham. Os inativos deixam de aparecer para escolha, mas os materiais que já os têm mantêm-nos.
- **Bases existentes**: ao arrancar, o que já estava escrito nos materiais (texto livre) entra sozinho no cadastro, uniformizando a grafia (ex.: «óleos» e «Óleos»).
- **Importação de materiais**: os grupos/famílias novos que vierem no ficheiro são criados no cadastro automaticamente.

### 8.6.37 Manutenção: Diagnóstico, atualização com reversão automática, instalar.bat, cópia do config.ini, guias

- **Configurações › Manutenção › Diagnóstico** (só administradores): «O que mudou» por versão (lista em `sgq/nucleo/novidades.py`; acrescente uma entrada no topo a cada entrega, com a mesma `VERSAO`) e o **registo do servidor** (`dados/servidor.log` e os 3 anteriores) com filtro por nível, data e texto, e botão para descarregar. Depois de atualizar, o administrador vê uma vez a janela «O que mudou». API: `GET /api/diagnostico/log`, `/api/diagnostico/log/descarregar`, `/api/novidades`.
- **Atualização com reinício automático**: ao aplicar um pacote, a opção «Reiniciar automaticamente» (ligada por omissão) escreve `dados/atualizacoes/pendente.json` e reinicia. O `server.py` conta os arranques; quando o servidor novo responde a si próprio, a atualização fica **confirmada**. Se não arrancar 3 vezes seguidas, o `server.py` repõe sozinho os ficheiros de `dados/atualizacoes/<data>/antes`, os administradores recebem uma notificação e a causa fica no Diagnóstico. Falhas da base de dados não contam. Sem supervisor, o ajudante do reinício espera ~60 s e reverte se o novo não subir. À mão: `python server.py --reverter-pendente`.
- **instalar.bat** (Windows, administrador): cria `dados`, encontra ou instala o Python (também aceita uma pasta `python\` ao lado), instala as dependências, cria o `config.ini` se faltar, gera `iniciar-sgi-servico.cmd` (mantém o servidor a correr), regista a tarefa «SGI servidor» (arranca com o Windows, sem janela) e abre a porta no firewall. `instalar.bat desinstalar` retira o serviço. Pode correr de novo para reparar.
- **Cópia do config.ini**: cada cópia (manual, automática, antes de restaurar/atualizar, externa) guarda ao lado o `<cópia>.config.ini`. Em Cópias, o administrador descarrega-o e, ao restaurar, pode marcar «Restaurar também o config.ini» (o atual fica em `config.ini.bak`; vale depois de reiniciar). O ficheiro tem a palavra-passe da base de dados: proteja a pasta das cópias.
- **Guias curtos** na pasta `docs/`: criar perfil, restaurar cópia, mudar de servidor, atualizar, se não abre.

### 8.6.38 Área «Manutenção» (Backup, Diagnóstico) e aviso de atualização

- **Configurações › Manutenção** reúne o **Backup** (antes «Cópias») e o **Diagnóstico**. Só o utilizador **suporte** (administrador com o nome de utilizador `suporte`) entra direto; todos os outros, mesmo administradores, têm de indicar a **palavra-passe do suporte**, que fica liberada 30 minutos nessa sessão (botão «Bloquear de novo»). O servidor recusa (403) qualquer pedido a `/api/backup`, `/api/servidor` e `/api/diagnostico` sem essa liberação. 5 tentativas erradas bloqueiam durante 1 minuto; entradas e falhas ficam na Auditoria.
- A palavra-passe guarda-se na base de dados só como hash (a inicial foi combinada com o suporte; **mude-a** na própria área: botão «Mudar a palavra-passe», só visível ao suporte). O nome do utilizador de suporte pode mudar-se com a variável de ambiente `SGQ_UTILIZADOR_SUPORTE`.
- **Aviso de atualização** (só o suporte, na área Manutenção): indica os minutos (0 = já) e uma mensagem. Todos os utilizadores veem uma faixa com a contagem decrescente; quando chega a zero, o servidor responde 503 a todos menos ao suporte, o ecrã dos outros mostra «Sistema em manutenção» e ninguém novo consegue entrar. O suporte atualiza à vontade e carrega em **Encerrar manutenção**: as páginas dos outros recarregam sozinhas. O estado fica na base de dados e sobrevive ao reinício do servidor feito na atualização. API: `GET /api/manutencao/aviso` (público), `POST /api/manutencao/aviso` e `/aviso/cancelar` (só suporte).


### 8.6.39 Módulo Não Conformidades e Ações (2026.32.1)

- **O que é**: secção `nc` (cartão «Não Conformidades e Ações» do Início). Portado do programa `SGQ_Programa_SQL.html` e adaptado ao SGQ: PostgreSQL (schema `nc`), permissões, colunas com cenários, auditoria e interface do programa. Código em `sgq/nc/` e `static/nc/js/` (cada pasta tem README.md).
- **Abas**: Painel, Registos, Ações, Custos, Configuração. (O histórico de alterações está na Auditoria, secção «Não conformidades e ações»; os registos arquivados veem-se em Registos › «só arquivados».) A ficha do registo abre numa janela com as fases Identificação, Ocorrência, Correção, Causas, Ações, Eficácia, Resposta (só reclamações) e Fecho.
- **Estados** (`sgq/nc/calculo.py`): Aberta, **Atrasada** (ação com prazo vencido ou verificação de eficácia por fazer fora do prazo), Fechada, **Fechada fora do prazo** (alguma ação ou a verificação concluída depois do prazo) e **Histórico** (registo importado só com identificação). «Pronta a fechar» = ações todas concluídas e decisão da eficácia preenchida. **Fechar** só é possível com todos os campos obrigatórios (*) do tipo preenchidos, em todas as fases (`registos.em_falta`): o servidor recusa (409) e a mensagem lista o que falta; não há «fechar mesmo assim».
- **Permissões**: `nc` (ver/editar), `ncfec` (fases Eficácia e Fecho, fechar e arquivar), `nccfg` (configuração) e opção extra `ncImportar`. O servidor ignora alterações às fases Eficácia e Fecho de quem não tem `ncfec`.
- **Configuração** (`nc_tipos`, `nc_listas`, `nc_campos`, `nc_campo_tipos`): tipos de registo (a categoria define o comportamento), listas de opções, ordem/obrigatório/tipos de cada campo e campos novos (guardados em `extras`). O «Nº Ref» e o «Tipo» aparecem sempre. Obrigatórios de Identificação e Ocorrência exigem-se ao criar o registo (registos já existentes, como os importados, não são bloqueados); em todas as fases o contador da ficha mostra o que falta.
- **Importação** (Configuração › Importar registos, opção `ncImportar`): Excel do controlo de registos, cópia do programa anterior (`.sqlite`) ou `.json`; pré-visualização, «só novos» ou «todos» (substitui). Datas impossíveis (31 de setembro) passam para o último dia do mês e decisões de eficácia fora de «Eficaz/Não Eficaz» vão para a justificação.
- **Auditoria**: secção «Não conformidades e ações» (entidades `nc_*`). Cada registo tem ainda o seu histórico (aba Histórico da ficha).
- **Registos iniciais** (2026.32.2): `sgq/nc/dados_iniciais.json` traz os 205 registos do programa anterior; entram uma única vez, no primeiro arranque com a tabela vazia (marca `nc_dados_iniciais` na tabela `meta`).
- **Ainda não existe**: avisos nas Notificações (sino) para ações em atraso e apagar registos (só arquivar).

### 8.6.40 Site organizado por módulo: html, css e js em pastas separadas (2026.33.1; Gestão documental em 2026.33.3)

- **O que mudou**: antes, o site tinha `static/js/<área>/` e um único `static/style.css` de ~2100 linhas, e o corpo das páginas estava escrito dentro dos `.js`. Agora cada módulo tem a sua pasta com `html/`, `css/` e `js/`, cada uma com `README.md`: `nucleo`, `capa`, `comum`, `documental`, `nc`, `maquinas`, `rmm` e, já preparadas para o futuro (com modelo de arranque), `soldadura`, `estrategica`, `auditorias`, `rh`, `ambiente`, `obras`. O mapa está em `static/README.md`.
- **Estilos**: o `style.css` foi dividido por módulo (`nucleo/css/base.css`, `lateral.css`, `ajuda.css`, `comum/css/comum.css`, `capa/css/capa.css`, `documental/css/documental.css`, `maquinas/css/maquinas.css`, `rmm/css/rmm.css`, `nc/css/nc.css`) e ligado no `index.html`. O aspeto não mudou (comparado ecrã a ecrã). As cores (`--acc`, `--bad`, `--ok`…) estão no início de `nucleo/css/base.css`.
- **Corpo das páginas em HTML**: `nucleo/js/modelos.js` + rota `/modelos.json` (`sgq/nucleo/http.py`) carregam os `static/*/html/*.html` ao arrancar; `modelo('nc/registos', { … })` devolve o HTML preenchido (`{{x}}` = texto protegido, `{{{x}}}` = HTML pronto). Já passaram para `.html`: o ecrã inicial e os cartões (`capa/html/`) o cabeçalho, Registos e Ações das NC (`nc/html/`) toda a Gestão documental (`documental/html/`, desde 2026.33.3) e, nas NC, tudo (Painel, Custos, Configuração e Ficha) todo o módulo Máquinas (2026.33.6) todo o RMM (2026.33.7) todo o Comum/Configurações (2026.33.8) e o Núcleo (2026.33.9): todos os módulos estão migrados. **Nomes:** o nome de cada modelo é o da função do `.js` que o usa (ex.: `v-set` = `vSet()`), e os marcadores têm o nome do que representam (`campoNome`, `botaoApagar`…). O teste automático (`tests/testar.py`) confere que as chaves passadas a `modelo()` são exatamente os marcadores do `.html`. **Atenção:** funções chamadas quando os scripts carregam (como `ic()`, os ícones) não podem usar `modelo()`, porque os modelos só chegam do servidor depois (em `iniciar()`). **Vários modelos num só ficheiro:** os pequenos ficam juntos por assunto; cada um começa numa linha `<!--# nome -->` e é chamado por esse nome (o servidor separa-os em `_modelos_html`). Os restantes módulos passam um de cada vez.
- **Ao atualizar**: apague a pasta antiga `static/js/` e o ficheiro `static/style.css` (o pacote novo traz tudo em `static/<módulo>/…`). Reinicie o servidor.

### 8.6.41 Novidades da 2026.33.x: Painel de Máquinas, impressão padronizada, textos centrais, verificação da instalação, desfazer importação

- **Painel de Máquinas** (primeira aba de Máquinas, `static/maquinas/js/equip-painel.js` + `maquinas/html/painel.html`): cartões clicáveis (verificações em atraso, para hoje, a vencer, intervenções em curso, materiais com stock baixo, concluídas no mês, máquinas ativas), listas dos mais atrasados e dos que vencem, avarias por máquina nos últimos 90 dias e intervenções concluídas por mês. Usa os dados que a aba Equipamentos já carrega (`/api/equip`); o «a vencer» usa o amarelo do semáforo (Configurações › Aparência). Cada cartão/linha abre o ecrã certo, já filtrado.
- **Impressão e PDF padronizados** (`static/nucleo/js/impressao.js`, modelo `nucleo/impressao`): relatório de conformidade, registo de NC, relatório de manutenção de Máquinas e relatórios/etiquetas do RMM saem com o mesmo cabeçalho (logótipo e nome da organização de Configurações › Aparência), o mesmo rodapé (data, utilizador, versão) e a numeração de páginas, repetidos em todas as páginas. Para um relatório novo basta chamar `imprimirPagina({ titulo, subtitulo, corpo })`. As exportações para Excel e os layouts do designer de etiquetas têm formato próprio.
- **Textos centrais** (`static/nucleo/js/textos.js`): nomes dos módulos, abas do RMM e o termo «RMM» num só ficheiro; `t('chave')` devolve o texto. Só os sítios já migrados seguem uma troca; os restantes textos continuam escritos nos ficheiros e passam para lá à medida que se mexe neles.
- **Verificação da instalação** (`sgq/nucleo/autoverificacao.py`): depois de reiniciar a seguir a uma atualização, o servidor testa a si próprio (a página inicial e todos os .js/.css que ela pede, os modelos HTML que o código usa, as rotas principais, a base de dados e se as versões batem) e **só então confirma a atualização**; se falhar, volta a reiniciar com a contagem em 2, o arranque seguinte reverte para a versão anterior e os administradores são avisados com o motivo. Em Configurações › Manutenção › Geral há o botão **Verificar agora** (rota `/api/servidor/verificar`).
- **Importação de Excel com «Desfazer»**: o passo 3 já mostrava a pré-visualização (nada se grava antes de «Importar»). Cada importação passa a guardar os registos que criou (tabela `importacoes`); no fim aparece **Desfazer esta importação**, e no passo 1 aparece a última importação de cada tipo. O desfazer é tudo ou nada e recusa se algum registo já foi usado noutro sítio (por exemplo, material com movimentos de stock).
- **Alterações por guardar**: o aviso ao sair de uma ficha também vale para os botões Fechar/Voltar/Sair de Máquinas e RMM.
- **Administração em cada módulo (2026.33.39, ver 8.6.42):** Gestão documental e Máquinas ganham a aba **Administração**, com Listas, Alertas e Reciclagem já filtrados pelo módulo.
- **Outros**: página «Ver Resumo» no Início (`capa/js/resumo-geral.js`); Painel do RMM com rascunhos e padrões em risco; Sessões sem repetições e «Limpar inativas»; verificação do pacote de atualização mais rápida.

### 8.6.42 Administração em cada módulo (2026.33.39)
- **O que é:** uma aba **Administração** no fim das abas de **Gestão documental** e de **Máquinas** (o RMM já a tinha, com Alertas e prazos e Pessoas e detentores). Reúne as definições do módulo, que antes estavam em Configurações:
  - **Gestão documental:** Listas (tipos e estados de documento e de tarefa), Alertas (lembretes, atrasos e limpeza das tarefas) e Reciclagem (só o que se apagou na Gestão documental).
  - **Máquinas:** Alertas dos equipamentos e Reciclagem (só o que se apagou em Máquinas). Máquinas não tem Listas (os cadastros ficam em Cadastros).
  - **Não Conformidades:** a aba que se chamava **Configuração** passou a chamar-se **Administração** (tipos de registo, listas de opções, campos e importação). Não tem Alertas nem Reciclagem próprios.
- **Permissões:** as mesmas de antes, sem nada de novo para configurar. Cada parte aparece a quem tem acesso à secção correspondente em Configurações (Listas, Alertas, Reciclagem); em Máquinas, quem gere os equipamentos também vê Alertas. Quem não tem acesso a nenhuma não vê a aba. «Só consulta» mostra tudo sem botões de alterar.
- **Em Configurações:** dentro de Gestão documental ou de Máquinas, Configurações deixa de mostrar Listas, Alertas e Reciclagem (estão na Administração) e fica com Pessoas e acessos, Setores, Aparência, Auditoria e Manutenção. No **ecrã inicial** (menu lateral › Configurações) continuam a aparecer Alertas e Reciclagem (esta deixa escolher a secção); **Listas** já não aparece em Configurações (2026.33.40) e só existe na Administração da Gestão documental.
- **Como está feito:** `static/nucleo/js/navegacao.js` (`ADM_ABAS`, `ADM_SUBS`, `admSubs()`, `vAdm()`, modelo `nucleo/v-adm`) reutiliza as funções `vLis`, `vAle` e `vLix`; as abas são `doc_ad` e `maq_ad` (`config.js`). Nada mudou no servidor.

### 8.6.43 Reciclagem no RMM (2026.33.42)
- **O que mudou:** até aqui, apagar no RMM era definitivo. Agora o que se apaga fica guardado na Reciclagem e restaura-se em **RMM › Administração › Reciclagem** (só aparece a quem tem acesso à Reciclagem em Configurações; mostra apenas o RMM, sem o seletor de secção).
- **O que fica guardado:** RMM apagado (com a foto, os anexos e os movimentos), rascunho de verificação apagado (com as leituras e os anexos), anexo, foto, tipo, família e grupo. Ao restaurar, o que apontava para algo que entretanto deixou de existir (tipo, detentor, padrão, critério) fica vazio em vez de falhar; não se restaura um RMM ou tipo cujo código/nome já exista de novo, nem um anexo ou uma verificação sem o seu RMM.
- **Não entra:** o que foi apagado antes desta versão (não estava guardado) e as verificações já concluídas, que não se apagam (anulam-se, como sempre).
- **Alertas do RMM em Configurações (2026.33.43):** em Configurações › Alertas (ecrã inicial) o bloco do RMM mostra e altera os mesmos avisos e prazos de RMM › Administração (a quem tem acesso à administração do RMM).
- **Como está feito:** `sgq/rmm/reciclagem.py` (guardar antes de apagar, restaurar e «Ver»), ligado a `sgq/comum/registos/lixeira.py` (secção `rmm` do filtro) e ao cadastro de famílias e grupos (`Catalogo`, parâmetro `lixo`). No ecrã, `rmAdAbas()` em `static/rmm/js/rmm-admin.js` reutiliza `vLix` da Gestão documental e de Máquinas.

### 8.6.44 Listas de opções das Não Conformidades (2026.33.46)
- **O que mudou:** em Não Conformidades › Administração › Listas de opções, cada opção tem agora a sua linha (antes era uma caixa de texto com uma opção por linha). Há ▲ ▼ para ordenar, ✕ para tirar e «+ Acrescentar opção».
- **Mais seguro:** cada opção mostra em quantos registos está em uso; tirar uma opção em uso pede confirmação (os registos mantêm o valor, mas ela deixa de poder ser escolhida). Opções repetidas (sem contar maiúsculas nem espaços) ficam a vermelho e impedem guardar; linhas em branco são ignoradas; máximo de 200 opções por lista.
- **Como está feito:** `configuracao.usos_listas()` (sgq/nc/configuracao.py) devolve `usosListas` em `/api/nc/dados` (config); a interface está em `ncCfgListas()` (static/nc/js/nc-config.js) com os modelos `nc/cfg-listas` e `nc/cfg-lista-linha`. As alterações continuam no rascunho até «Guardar configuração».

### 8.6.45 Apagar registos das Não Conformidades com segurança (2026.33.48)
- **Botão «🗑 Apagar»** no topo da ficha (à esquerda do «?» e do «×»). Antes de apagar, o programa mostra o que se perde: histórico, causas, ações, campos de outras fases já preenchidos e se o registo está fechado.
- **Três níveis:** *simples* (só tem a identificação: confirmação normal), *atenção* (tem trabalho feito: é preciso escrever a referência do registo) e *crítico* (fechado ou com a eficácia decidida: além da referência, só quem tem «Eficácia e fecho» em editar). O servidor confirma tudo isto; não depende só do ecrã.
- **Reciclagem das NC:** o registo apagado vai, com causas, ações, departamentos e histórico, para Administração › Reciclagem (e Configurações › Reciclagem › secção Não Conformidades). Restaura-se com um clique (o histórico volta, com a linha «Restaurado da Reciclagem»). Não restaura se já existir outro registo com a mesma referência ou se o tipo entretanto desapareceu.
- **Dentro da ficha:** remover uma causa ou ação diz quantos campos preenchidos tem e que só sai ao guardar.
- **Como está feito:** `sgq/nc/reciclagem.py` (`impacto`, `apagar`, `restaurar`, `detalhe`), rotas `GET /api/nc/registos/<ref>/impacto` e `DELETE /api/nc/registos/<ref>?confirmar=<ref>`, ligado a `LIXO_SECOES["nc"]` em `sgq/comum/registos/lixeira.py`.
- **Roda do rato (2026.33.47):** `navegacao.js` passa a roda para a página quando a caixa de uma tabela não tem mais por onde rolar.

### 8.6.46 Editar e apagar critérios de aceitação do RMM (2026.33.50)
- **Editar** (RMM › Cadastros › Critérios de aceitação): corrige nome, tipo, fonte e notas sem criar versão. O limite, a unidade, o tipo de limite e a regra só mudam se nenhuma verificação usou o critério; depois disso usa-se «Nova versão» (o histórico das verificações não muda, porque cada verificação guarda a sua cópia do critério).
- **Apagar** (dentro de «Editar»): pede confirmação com o impacto (RMMs e verificações). Se havia versão anterior, volta a ser a atual e os RMMs passam para ela; senão ficam sem critério. Vai para a Reciclagem do RMM e restaura-se (desfazendo essa volta).
- **Histórico de versões (2026.33.51, regra ajustada na 2026.33.53):** dentro de «Editar», mostra todas as versões do critério. «Restaurar» só existe na versão **imediatamente anterior** à atual (com a v3 atual, só a v2; a v1 fica só como histórico): essa versão volta a ser a atual, a versão atual é apagada (vai para a Reciclagem) e os RMMs passam para a restaurada. As verificações já feitas não mudam (`restaurar_versao_criterio`, `POST /api/rmm/criterios/<id>/restaurar-versao`).
- **Como está feito:** `editar_criterio` e `eliminar_criterio` em `sgq/rmm/dados.py`; `PUT/DELETE /api/rmm/criterios/<id>` (permissão «rmmcr» em editar); Reciclagem em `sgq/rmm/reciclagem.py` (entidade `rmm_criterio`).

### 8.6.47 Aparência da Gestão documental (2026.33.52)
- **Gestão documental › Administração › Aparência:** as **cores das normas**, com «Repor cores das normas» e «Guardar cores». Só guarda as cores escolhidas à mão (as outras seguem a paleta). Usa a permissão «Aparência» das Configurações (ver/editar).
- **Semáforo das percentagens (2026.33.54):** também está nesta aba (vermelho abaixo de X %, amarelo abaixo de Y %), com as cores das normas, num só «Guardar aparência». **Configurações › Aparência** deixou de ter as cores das normas e o semáforo das percentagens.
- **Como está feito:** `vAparNormas()` e `ligarCoresNormas()` em `static/comum/js/aparencia.js`, modelo `comum/v-apar-normas`, sub-aba `apn` em `ADM_SUBS` (navegacao.js). Grava com o mesmo `PUT /api/aparencia`.

### 8.6.48 Criar por cima das listas na Administração das NC (2026.33.55)
- Em Não Conformidades › Administração, «Novo tipo de registo» (Tipos), «Acrescentar opção» (Listas de opções) e o formulário «Novo campo» (Campos e fases) estão **por cima** das listas. O item novo entra no fim da lista; o programa leva-o à vista e põe o cursor nele. Em «Campos e fases», se o filtro de fase estiver numa fase diferente da do campo criado, passa a mostrar a fase do campo novo.

### 8.6.49 Trava de pacotes em falta, pacote para o suporte, cor do menu (2026.33.56)
- **Trava:** ao analisar um pacote que traz o `sgq/nucleo/versao.py`, o programa simula o resultado: para cada ficheiro do site da lista `MANIFESTO`, o «build» final (o do pacote, ou o já instalado) tem de ser pelo menos o esperado. Se não for, o pacote **não pode ser aplicado** e a mensagem diz que ficheiros faltam (pacote anterior por instalar). Pacotes sem `versao.py` (reposições) não passam por esta verificação.
- **Pacote para o suporte:** `GET /api/diagnostico/suporte` (só administrador) e botão em Diagnóstico › Geral. Leva `estado.txt` (versão, Python, builds), os registos do servidor e `atualizacoes/historico.json`, `pendente.json` e `reversao-automatica.json`. Nunca leva `config.ini`, base de dados ou senhas.
- **Cor do menu:** o padrão passou de `#1c2f5e` para `#2f5d73` (`base.css`, `aparencia.js`, `aparencia.py`). Quem gravou outra cor em Aparência mantém-na; quem gravou exatamente `#1c2f5e` continua com ela até a mudar.

### 8.6.50 Módulo Soldadura (2026.34.1)
- **Onde está:** backend em `sgq/soldadura/` (`esquema.py` tabelas `sol_*`, `calculo.py` regras de prazos e habilitações, `dados.py` leitura/escrita e carga inicial, `rotas.py` API `/api/sol/…`, `reciclagem.py`, `relatorio.py`, `saidas.py` alertas e CSV, `permissoes.py`); front-end em `static/soldadura/` (`js/sol-base.js` abas de consulta e Administração, `js/sol-cert.js` certificados, `html/soldadura.html` modelos, `css/soldadura.css`).
- **Carga inicial:** na primeira vez, `dados.semear` traz de `dados_iniciais.json` os 94 certificados, as 33 EPS (imagens em `eps/eps-NN.jpg`) e as notas de «Dados a corrigir». Corre uma só vez (marca `sol_semeado` na tabela `meta`).
- **Regras:** validade externa = vencimento; revalidação interna = última validação + 6 meses (ou a próxima registada); estados 0 vencido/em atraso, 1 a expirar (externo 60 d, interno 30 d por omissão), 2 em dia, 3 substituído (outro certificado do mesmo soldador, em vigor e mais recente, cobre-o). A habilitação por EPS cruza processo, junta, posição, passes e espessura (`calculo.corresponde`).
- **Versões:** cada versão é uma linha em `sol_certificados` (`grupo` = id da primeira, `atual=1` só na vigente). «Editar» corrige a vigente; «Nova versão» exige motivo e passa a anterior a histórico; apagar a vigente repõe a anterior. Os PDF ligam-se ao `grupo`.
- **Permissões:** módulos `sol`, `solrel`, `soladm` + opção `solApagar`. **Reciclagem/Auditoria:** entidades `sol_certificado` e `sol_ficheiro`, secção `sol`.
- **Relatórios:** módulo `sol` do desenhador comum (pipelines `sol_cert` e `sol_eps`), com 3 modelos criados uma vez.
- **Alertas:** resumo diário (a partir das 07:00) nas Notificações para quem edita/administra a Soldadura; configuração em Soldadura › Administração.
- **PDF originais:** o ficheiro «Certificados de soldadores» só continha ligações aos PDF (não os próprios); `pdf_paginas_origem.json` guarda a página de cada certificado para os separar quando os PDF forem fornecidos.

### 8.6.51 Soldadores ligados às Pessoas (2026.34.3)
- **Setor da Soldadura:** coluna `setores.vis_sol` (por omissão 0; opção «Soldadura» em Configurações › Setores). Só as pessoas desses setores têm `pessoas.num_soldador` (único; validado em `comum/cadastros/pessoas.py › _num_soldador`).
- **Certificados:** `sol_certificados.pessoa_id`. Com pessoa, o nome e o nº vêm do cadastro (`dados.validar`); sem pessoa, um nº que já seja de uma pessoa liga-se sozinho. Mudar o nome/nº da pessoa atualiza todas as versões dos certificados ligados. Não se apaga a pessoa nem se tira o nº enquanto houver certificados ligados.
- **Certificados antigos:** `GET /api/sol/por-ligar` e `POST /api/sol/ligar-pessoas` (Administração › Soldadores e pessoas); a pessoa sem nº fica com o do certificado.

### 8.6.52 Soldadura: restaurar versões (2026.34.4)

Na ficha do certificado, a tabela «Versões» tem, em cada versão anterior, o botão **Restaurar** (permissão «editar» da Soldadura): a versão escolhida passa a ser a em vigor e as versões mais recentes seguem para a Reciclagem (recuperáveis; ao recuperar, volta a vigorar a mais recente). Rota: `POST /api/sol/certificados/{id}/restaurar`. Alternativa: **Apagar** a versão em vigor (opção «Soldadura: apagar»), o que faz a anterior voltar a vigorar.

### 8.6.53 Soldadura: Painel, abas reunidas e EPS editáveis (2026.34.5)

Abas da Soldadura: Painel, Certificados (vistas Prazos / Por soldador / Lista completa), EPS e habilitados, Dados a corrigir, Relatórios, Administração. As linhas das tabelas abrem a ficha ao clicar. EPS: `POST /api/sol/eps` (criar), `PUT /api/sol/eps/{n}` (editar; o nº não muda), `POST /api/sol/eps/{n}/imagem?nome=&tipo=` (trocar o anexo, PDF ou imagem); coluna nova `sol_eps.imagem_nome`. Requer a permissão «editar» da Soldadura.

### 8.6.54 Soldadura: ordenar colunas (2026.34.6)

Os títulos das tabelas de Certificados (Prazos e Lista completa) e de EPS e habilitados são botões de ordenação (`solTh` / `solOrdenar` em sol-base.js; estado em `solS.ord`). Só no ecrã: não há alterações no servidor.

### 8.6.55 Soldadura: listas sem rolagem da página e paginação (2026.34.8 e 2026.34.9)

As tabelas de Certificados ocupam a altura do ecrã e rolam por dentro, com o cabeçalho fixo (CSS). Prazos e Lista completa usam a paginação comum (`pgFatia` / `pgBarra`, chaves `solpr` e `solli`).

### 8.6.56 Listas padrão (2026.34.16)

`static/soldadura/js/sol-lista.js` é o desenho padrão para listas com colunas (igual à lista de RMM): abas de filtro com contagem, barra de pesquisa e seletores, «⚙ Colunas» (`COLS.reg`) e «⬇ Exportar lista», seleção, ordenação (`solTh` / `solOrdenar`), paginação (`pgFatia` / `pgBarra`) fora da caixa que rola e modelo `soldadura/lista`. Listas novas devem copiá-lo.

### 8.6.57 «Por soldador» no padrão da lista (2026.34.18)

A vista «Por soldador» (Certificados) deixou o desenho de duas colunas (cartões à esquerda, texto à direita) e passou a usar a **lista padrão** (`sol-lista.js`, modelo `soldadura/lista`), com o id `so`:

- **Itens**: `solSoldadoresItens()` agrupa os certificados por soldador (`solGrupos()` em `sol-base.js`) e calcula o pior estado (`w`), as contagens, o próximo prazo e as EPS habilitadas (`solEpsSoldador()`).
- **Colunas**: catálogo próprio `SOL_COLS_SO` (Soldador, Certificados, Situação, Próximo prazo, EPS em dia, EPS a expirar, PDF); `solCat(id)` escolhe o catálogo de cada lista. Pílulas em `SOL_PILULAS.so`.
- **Seleção**: as chaves da seleção passaram a ser texto (o soldador é identificado pelo nº, que pode não ser numérico).
- **Ficha**: `solA.soldador` abre a janela `soldadura/soldador` (números, EPS como etiquetas e tabela de certificados). Clicar numa EPS fecha a janela e abre a aba «EPS e habilitados».
- O modelo `lista` ganhou os marcadores `ph` (texto da pesquisa) e `filtros` (seletores, em HTML pronto) no lugar de `optSol`, `optProc` e `semPdf`; o modelo `soldadores` foi removido.

### 8.6.58 Lista padrão comum e itens da Soldadura (2026.35.1)

- **`static/nucleo/js/lista-padrao.js` (`LP`)**: componente comum das listas com colunas (modelo `nucleo/lista`, CSS `nucleo/css/lista.css`). Cada lista é uma configuração: `LP.criar({ id, base, chave, pesq, colunas, defeito, pilulas, filtros, extras, ordem, linha, … })` e na página põe-se `LP.corpo(id)`. Trata sozinho das abas de filtro com contagem, pesquisa, seletores, «⚙ Colunas» (`COLS`), «⬇ Exportar lista» (só as selecionadas, se houver), caixas de seleção, ordenação (clicar no título inteiro), paginação (`pgFatia`/`pgBarra`) e rolagem só nas linhas (`--lp-off` = px ocupados acima da lista). `sol-lista.js` só configura as três listas da Soldadura. **Lista nova com colunas: usar o LP.**
- **Data de referência** (Prazos): `solRefBarra()`; muda `solS.ref` e recarrega os dados.
- **Criar as pessoas em falta**: `POST /api/sol/criar-pessoas` (`dados.criar_pessoas`): cria em Pessoas quem ainda não existe (código seguinte, cargo «Soldador», setor da Soldadura) e liga os certificados.
- **Apagar EPS**: `DELETE /api/sol/eps/{n}` (precisa de «Soldadura: apagar»); `reciclagem.guardar_eps` / `restaurar_eps`; tipo `sol_eps` na Reciclagem.
- **NC**: caixas de seleção em Registos e Ações (`ncCx`, `ncThCx`, `ncS.sel`).
- **Rolagem da página**: os desvios de altura de `.docs-wrap`, da matriz (`.mxt`) e de `.nc-tw-reg` foram acertados para a paginação ficar visível.

### 8.6.59 Listas no padrão: Notificações, NC Ações, Documentos e Matriz (2026.35.3)

- **Notificações** (`comum/js/notificacoes.js`): migradas para o LP (`LP.criar({ id: 'not', … })`); o LP ganhou `periodo` («De… até…») e `classe` (classe extra da linha). O modelo `v-not` só tem o resumo e a lista; `not-filtros` foi removido.
- **NC › Ações, Documentos e Matriz (por requisito)**: o seletor de estado/situação foi trocado por abas com contagem (`ncAcChips`, `data-docest`, `data-mxe`).
- **Ainda fora do padrão completo**: Documentos (modo «Selecionar» próprio, sem caixas em todas as linhas), Matriz (sem «⚙ Colunas»; tem «Relatório Excel/PDF»), Planeamento, Normas e Sol › EPS e habilitados. Ao migrar, usar o LP.

### 8.6.60 Todas as listas no padrão, alturas flexíveis, build automático, PDF do soldador e NC mais leve (2026.36.1)

- **Listas migradas para o LP** (`static/nucleo/js/lista-padrao.js`): Documentos (`docs`), Planeamento (`plan`, numa só lista com abas de estado), Matriz (`mxr` por requisito e `mxd` por documento, agora com «⚙ Colunas», «⬇ Exportar lista» e caixas de seleção), Máquinas › Equipamentos (`equip`), NC › Registos e Ações (`nc_reg`, `nc_ac`), RMM (`rmm_eq`, `rmm_cal`), Pessoas, Setores, Utilizadores, Perfis, Reciclagem (`lix`) e Sessões (`ses`). A Auditoria usa o mesmo desenho, mas continua **paginada no servidor** (`/api/auditoria`), porque pode ter milhares de linhas. Ainda fora do LP: Normas, Soldadura › EPS e habilitados, e os cadastros de materiais, unidades e consumos de Máquinas.
- **Alturas flexíveis**: já não há alturas fixas em CSS. `LP.ajustar()` mede o espaço que sobra por baixo da lista e define o `max-height` (mínimo de 160 px, igual ao `min-height` do CSS). Corre em cada `render()` e no `resize`. Em ecrãs de largura ≤ 760 px a lista usa a altura natural.
- **Teclado**: `acessivel()` / `LINHAS_CLICAVEIS` (`navegacao.js`) tornam as linhas clicáveis focáveis (`tabindex=0`; Enter e Espaço abrem). As caixas de seleção (`.lp-cx`) não abrem a ficha.
- **Seleção massiva** (`documental/js/massa.js`) usa a seleção da lista padrão (`LP.est[id].sel`).
- **Build automático**: `python3 tools/carimbar.py` calcula o hash de cada `.js`/`.css`/`.html` de `static/` e regista-o em `sgq/nucleo/manifesto.json`; o `gerar-atualizacao.bat` corre-o sozinho antes de empacotar. `--verificar` só confere (a suíte usa-o). O atualizador continua a usar `build:N` e a lista `MANIFESTO` de `versao.py`.
- **Ficha do soldador em PDF**: `GET /api/sol/soldadores/<nº>/ficha.pdf[?ref=AAAA-MM-DD]` (`sgq/soldadura/ficha_pdf.py`). Não há biblioteca de PDF no programa: o ficheiro escreve um PDF simples à mão (Helvetica, WinAnsi, A4, várias páginas). Conteúdo: cadastro, certificados em vigor com prazos e situação, e EPS em que está habilitado. Botão «📄 Ficha do soldador (PDF)» na ficha de cada certificado. Basta «ver» em Soldadura.
- **NC mais leve**: `GET /api/nc/dados?sig=<assinatura>` devolve só `{"igual": true}` quando nada mudou (`registos.assinatura()`: contagens, última alteração, configuração e o dia). O ecrã guarda `ncS.d.sig`. Além disso, as respostas JSON com mais de ~1,4 KB seguem comprimidas (gzip) se o navegador o aceitar (`_resp` em `nucleo/http.py`).
- **Máquinas, ficheiros divididos**: `equip-janelas.js` (janelas) + `equip-eventos.js` (eventos e atualização automática); `equip-designer.js` (desenhador) + `equip-gerar.js` (imprimir, gerar, exportar e câmara). Ordem de carga no `index.html`: cada novo ficheiro vem logo a seguir ao original.
- **Atualização automática (como funciona)**: cada ecrã consulta `…/versao` a cada 10 s e só recarrega os dados se o número mudou. Com mais de ~30 utilizadores em simultâneo convém trocar isto por um cabeçalho de versão em cada resposta (o servidor responde 304 / «igual» sem trabalho), em vez de cada cliente perguntar sozinho.
- **Testes**: `python3 tests/testar.py` (API, PostgreSQL) ganhou Documentos, Planeamento (periódicas e fins de semana), permissões «ver», Máquinas (planos, prazos, stock), carimbador, NC por assinatura/gzip e a ficha PDF. **Novo** `python3 tests/testar_telas.py`: abre cada lista num Chromium sem janela (Playwright), em 3 tamanhos, e confere ausência de erros, de rolagem da página, paginação visível, pesquisa e «⚙ Colunas». Sem Playwright instalado, avisa e sai com 0.

### 8.6.61 Período numa linha própria e mês atual por omissão (2026.36.2)

- O modelo `nucleo/lista` ganhou o marcador `periodo`: a barra «De… até…» deixou a linha dos seletores e fica por baixo (classe `lp-per`); sem `periodo` na configuração, o marcador vai vazio.
- Nova opção `periodoMes: true` no `LP.criar` (hoje só em Planeamento): o período começa no mês atual (`LP.mes()`, data local do computador); «Limpar» repõe-no (`LP.aplicarMes`); e, se o mês mudar com a página aberta e as datas ainda forem as por omissão, avançam sozinhas. Para ver tudo, apagam-se as duas datas. O mês por omissão não conta como filtro ativo.
- Com `periodoMes`, a barra do período tem «◀ Mês anterior», «Mês seguinte ▶» e «Mês atual» (`data-lp="mes"`, `data-k` = -1, 1 ou 0; anda a partir do «De»). (2026.36.5)
- Opções `semPeriodo: ['todas']` (abas que ignoram o período, também na contagem) e `periodoAviso` (texto de aviso, classe `lp-aviso`) — usadas no Planeamento (2026.36.4).
- `tests/testar_telas.py` confere: abre com o mês atual, as datas ficam abaixo dos filtros e «Limpar» volta ao mês.

### 8.6.62 Ano fora do intervalo deixa a data por preencher (2026.36.6 / 2026.36.7)

`nucleo/js/melhorias.js` (item 19): em qualquer `<input type="date">`, se o ano estiver fora de 1800–2200 a alteração fica escondida dos programas e, ao fim de 0,7 s sem novas alterações (para não atrapalhar quem ainda escreve o ano), a data é **esvaziada**, o campo ganha a classe `data-invalida` (vermelho, em `base.css`) e o aviso diz o dia e o mês que tinha escrito. Um campo de data nativo não permite limpar só o ano, e assim nada se grava sem o ano ser conferido (na 2026.36.6 o ano era trocado pelo atual, o que podia gravar sem conferência). O vermelho sai quando a pessoa escreve uma data válida.

### 8.6.63 Ficha do RMM em PDF, atualização automática mais leve e ficheiros divididos (2026.37.1)

- **Fichas em PDF.** O escritor de PDF que existia só na Soldadura passou para `sgq/nucleo/pdf.py` (classe `Pdf`, com cabeçalho e **tabelas** que passam sozinhas para a página seguinte). Dele usam a ficha do soldador, a **ficha do RMM** (`GET /api/rmm/equipamentos/<id>/ficha.pdf`). Cada um tem o seu `ficha_pdf.py`; o RMM tem o botão «📄 Ficha em PDF» na ficha. (Nas Máquinas não há ficha em PDF: já existe o Relatório.) Quem só pode «ver» também obtém o PDF; sem acesso ao módulo, 403.
- **Atualização automática.** Cada resposta do servidor traz o cabeçalho `X-SGQ-Geracao`: um número que sobe a cada gravação com sucesso (POST/PUT/DELETE) e que começa na hora do arranque. `GET /api/geracao` devolve só esse número. De 10 em 10 s o ecrã pergunta isto e só recarrega estado, pessoas e normas se mudou; a cada 60 s recarrega sempre (apanha o que se altere fora do servidor, como restaurar uma cópia). Máquinas usa a mesma pergunta antes de consultar a versão dos equipamentos.
- **Notificações por partes.** `GET /api/notificacoes?tam=100` devolve as `tam` mais recentes (20 a 1000) e `temMais`; o botão «Carregar mais antigas» soma 100. Os Movimentos de stock já eram paginados no servidor e a Auditoria também.
- **Ficheiros divididos.** `equip-cadastros.js` → + `equip-stock.js` (movimentos e consumo) e `equip-cad-acoes.js` (habituais, unidades e ações); `sol-base.js` → + `sol-eps.js` e `sol-admin.js`; `nc-ficha.js` → + `nc-gravar.js` e `nc-imprimir.js`. A ordem de carga no `index.html` é a mesma de antes.
- **Listas.** Soldadura › EPS e habilitados e Máquinas › Consumo passaram à lista padrão. Os cadastros em cartões (famílias e grupos) e o «Hoje» das Máquinas ficam como estão: não são listas de colunas. O teste de telas passou a abrir também Pessoas, Utilizadores, Perfis, Setores e Reciclagem com dados de exemplo.
- **Altura das listas.** `LP.ajustar()` passou a tirar o `max-height` de todas as listas antes de medir; antes media com a altura antiga e, quando a página não rolava, cada chamada (cada tecla da pesquisa) tirava 8 px. O teste de telas escreve na pesquisa e confere que a altura não muda.
- **CSS retirado:** `.docs-table`, `.plan-table`, `.mxt`, `.doc-*` (filtros antigos), `.nc-cx`, `.nc-ord`, `.nc-tw` e `.docs-wrap`.

### 8.6.64 Dicas, estados vazios, erros com solução, permissões por registo, janelas no servidor e QR (2026.38.1)

- **Dicas «?» por campo: retiradas na 2026.38.2** (ficheiro `dicas.js` apagado). Fica só o «?» de ajuda do canto de cada janela.
- **Estados vazios que ensinam.** Opção `ensina: { titulo, texto, novo }` do `LP.criar`. `novo` é o seletor do botão «Novo…» da lista; `LP.ensinaAcao()` (corre depois de a lista estar na página) mostra o botão que faz o mesmo clique, ou o aviso de falta de acesso. Aplicado a documentos, planeamento, normas, pessoas, setores, utilizadores, perfis, RMM, verificações, NC, equipamentos, materiais, unidades, reciclagem e notificações.
- **Erros com solução** (`static/nucleo/js/erros.js`). `mensagemComSolucao(status, mensagem)` acrescenta «Como resolver: …» conforme o estado HTTP e o texto; `api()` usa-a e guarda o texto original em `erro.bruta`. Mensagens que já trazem solução não são alteradas. Quem testa o texto do erro deve usar o início da mensagem (o prefixo `[stock]` e a palavra «bloqueada» continuam a funcionar).
- **Permissões por registo.** Tabela `acesso_registo(entidade, registo, tipo, ref)`; módulo `sgq/comum/acesso/registo.py`. Sem linhas = acesso normal; com linhas só vêem o administrador, os utilizadores listados e os utilizadores cuja pessoa tem um setor listado. Rotas `GET/PUT /api/acesso-registo`. Aplicado a documentos (estado, gravar registos, versões, leitura, ficheiros, estado completo → 409 se houver documentos escondidos) e a NC (lista, assinatura, resumo, histórico, gravar, apagar). Cliente: `static/comum/js/acesso-registo.js` (botão «🔒 Acesso» e cadeado nas listas). **Limites conhecidos:** a importação «todos» das NC pode sobrescrever NC restritas; as contagens da Matriz/Planeamento são calculadas no cliente com os documentos visíveis.
- **Janelas no servidor.** `GET /api/rmm/calibracoes?tam=N` e `GET /api/lixeira?tam=N` devolvem `{itens, total, temMais}`; a barra «Carregar mais» (`LP.mais`) soma 300. Sem `tam`, o RMM continua a devolver a lista inteira. A pesquisa e os filtros valem só para as linhas carregadas (a barra avisa).
- **QR (experimental, isolado).** `static/maquinas/js/qr-ligacao.js`: botão «▦ QR» acrescentado às fichas de equipamento e de RMM, janela com o código (gerador de `codigos.js`) e etiqueta para imprimir; a ligação é `…/#qr=equip:ID` ou `…/#qr=rmm:ID` e, depois do início de sessão, abre a ficha. **Para retirar:** apagar esse ficheiro, a linha `<script>` em `index.html` e as 4 regras `.qr-*` no fim de `base.css`. O servidor não foi alterado.
- **Altura das listas.** `LP.ajustar()` não limita nada quando a página não rola; e voltou a correr 250 ms depois de cada desenho.
- **Testes.** `testar.py`: acesso por registo (documentos e NC, 403, versões, ficheiros) e janelas `?tam=`. `testar_telas.py`: estados vazios e QR (botão, janela, ligação direta).

### 8.6.65 Permissões de apagar, erros em aviso e QR com o nome do computador (2026.38.2)

- **Apagar à parte de editar.** Novas opções extra (`docApagar`, `planApagar`, `ncApagar`; ver `EXTRAS`, `SECAO_EXTRAS` e `APAGAR_MODS` em `sgq/comum/acesso/permissoes.py`). Contas e perfis guardados antes (sem a chave) ficam com «quem edita, apaga»; as novas gravações guardam o valor escolhido. O servidor recusa com 403 (`POST /api/registos` com `op: apagar` e `DELETE /api/nc/registos/<ref>`) e a interface esconde o botão «Apagar». A importação, o «apagar» da Soldadura, do RMM e das Máquinas já tinham a sua opção.
- **Acesso por registo retirado.** Apagados `sgq/comum/acesso/registo.py`, `static/comum/js/acesso-registo.js`, as rotas `/api/acesso-registo` e a tabela `acesso_registo` do esquema (em instalações da 2026.38.1 fica uma tabela vazia, sem efeito). Documentos e NC voltaram a ser listados sem filtro por registo.
- **Erros em aviso.** `static/nucleo/js/erros.js` observa os `<p class="bad">` dentro das janelas: o texto passa para `toast(...)` (canto do ecrã) e o parágrafo é esvaziado. Vale para todas as janelas, sem mexer em cada uma.
- **Dicas «?» por campo retiradas** (`dicas.js` apagado). Fica só o «?» de ajuda do cabeçalho de cada janela.
- **QR com o nome do computador.** `GET /api/sessao` devolve também `computador` (`socket.gethostname()`); `qr-ligacao.js` monta `http://NOME:PORTA/#qr=…` com ele. Para retirar o QR: apagar `qr-ligacao.js`, a linha em `index.html`, as regras `.qr-*` e a chave `computador` da resposta (inofensiva).
- **Colunas de ações sempre visíveis (padrão para todas as listas).** Na definição das colunas do `LP.criar`, a coluna que só tem botões (Ver, Restaurar, Apagar, Editar…) leva `acao: true` (ou `rot: ''`, que é tratado como ação). `COLS.chaves()` põe-na sempre no fim, `COLS` não a lista em «⚙ Colunas» e a exportação ignora-a. Aplicado a Reciclagem, Sessões, ações de NC, Normas e Soldadura. **Regra para listas novas:** toda coluna de botões leva `acao: true`.
- **Cores padronizadas (padrão da Soldadura).** `base.css` ganhou `--ok-v`, `--warn-v` e `--bad-v` (verde #16a34a, âmbar #f59e0b e vermelho #dc2626; versões claras no tema escuro) para **filetes, barras e fundos**; `--ok`, `--warn` e `--bad` (texto) ficaram mais fortes (#15803d, #b45309, #dc2626). Os cartões do painel (`.rm-k-*`, `.nc-k-*`, `.mq-k-*`, `.sol-k`), a barra de distribuição e as legendas usam estes tokens. **Regra para painéis novos:** filete/barra/fundo = `--*-v`; número ou texto = `--ok/--warn/--bad`; nunca cores escritas à mão.
- **Utilizadores e permissões (modelo inspirado no Shop da Alterdata).** Janela larga (`window.dlgLarga = true` antes de `abrirDialogo()`). Cada secção é um painel que abre/recolhe (`permAbrir`, vem recolhido, resumo no cabeçalho); cada módulo tem a sua linha de ações (`EXTRA_MOD` em `definicoes.js`), sempre visível e acinzentada sem «Pode editar». `permAtualizar()` é a única função que mexe em `disabled` e nos resumos. Busca `#pm-busca`; «Marcar tudo / Tudo só consulta / Limpar» por secção; «Duplicar utilizador» e «Criar perfil com estas permissões» (`editUser(-1, copiaDe)`, `editPerfil(-1, pre)`); `static/comum/js/acessos-relatorio.js` (matriz utilizador × permissão com exportação para Excel). O perfil só **copia** permissões (não fica ligado ao utilizador), por isso não há «perfil em uso». Reciclagem: botão «Esvaziar» sempre visível.
- **Testes.** `testar.py`: apagar separado de editar (sem opção → 403 em documentos, tarefas e NC; com opção passa; contas anteriores não são travadas). `testar_telas.py`: nome do computador na ligação do QR.

### 8.6.66 Permissões «criar» e «exportar» e uso no telemóvel (2026.38.3)

- **Criar.** Novas opções `docCriar`, `planCriar`, `ncCriar`, `rmmCriar` e `solCriar` (em `EXTRAS`, `SECAO_EXTRAS` e `APAGAR_MODS` de `sgq/comum/acesso/permissoes.py`; a regra de «contas anteriores» é a mesma de «apagar»: se a opção não está guardada, vale `módulo == editar`). Servidor: `POST /api/registos` (op `criar`, documentos e tarefas, em `documental/tarefas.py`), `POST /api/nc/registos`, `POST /api/rmm/equipamentos` e `POST /api/sol/certificados` respondem 403 com «peça ao administrador…». Máquinas não ganhou opção: criar equipamentos já exige «Pode editar» nos Equipamentos (`eqeq`).
- **Exportar.** Opções `docExportar`, `eqExportar`, `ncExportar`, `rmmExportar` e `solExportar` (`EXPORTAR_SECAO` em `permissoes.py`): valem com qualquer acesso (até «Só consulta») a algum módulo da secção; contas anteriores mantêm o que podiam. Servidor: `self._exportar(flag, módulo, rótulo)` (em `nucleo/http.py`) protege `ficha.pdf` do RMM e da Soldadura, `/api/rmm/exportar/*.csv` e `/api/sol/exportar/certificados.csv`. Cliente: `podeFlag(k)`, `podeExportar()` e `semExportar()` em `navegacao.js` (esconde `BTN_EXPORTAR` depois de cada desenho); `baixarXlsx` recusa com aviso (salvo as «Rejeitadas_…» da importação); `COLS.botao` não desenha «Exportar lista». **Limite honesto:** o Excel das listas é feito no navegador com dados já carregados, por isso só se esconde e recusa na interface; PDF e CSV do servidor são recusados a sério.
- **Interface das permissões.** `definicoes.js`: as novas opções ficam na linha de «Ações» do módulo principal da secção; as de «exportar» (`EXTRA_VER`) só exigem «Só consulta», as de «criar» exigem «Pode editar».
- **Telemóvel.** `rmm.css`: `dialog[open].rmdlg` ocupa o ecrã (≤560 px) e `.rm-resumo` fica em 2 colunas compactas. `maquinas.css` + `janelas.html` + `equip-janelas.js`: `table.eqpl` (plano de verificações) vira cartões com `data-l` por célula; `label.eqr` com 44 px. `lista.css`: `.lp-f` em grelha de 2 colunas. A ficha QR abre o mesmo diálogo, por isso já herda tudo.
- **Testes.** `testar.py`: criar e exportar (403 sem a opção, passa com ela, contas anteriores não são travadas, sem acesso ao módulo a opção não vale). `testar_telas.py`: a 390×844 as fichas de RMM e de Máquinas não saem do ecrã (plano em cartões, alvos ≥ 40 px) e, sem as opções, os botões não aparecem e `baixarXlsx` é recusado.

### 8.6.67 Etiquetas configuráveis com QR, leitor de QR, fotos no telemóvel e contraste (2026.38.4)

- **Campo `lig_qr`.** Os dados de relatório de `equipamentos` (`sgq/comum/saidas/relatorios.py`) e de `rmm_equip` (`sgq/rmm/relatorio.py`) trazem `lig_qr` = `#qr=equip:ID` / `#qr=rmm:ID`. O cliente (`rlInterior`, em `equip-relatorios.js`) transforma-o na ligação completa com `qrLigDe(valor)` (`qr-ligacao.js`, usa o nome do computador). No desenhador aparece em «Valor do campo» do QR e arrasta-se como o `cod_qr`.
- **Imprimir etiqueta.** O botão da janela ▦ QR chama `rptImprimirSel(mod, pipe, [id], 'etiqueta')` (novo 4.º parâmetro: só etiquetas): 0 modelos → devolve `false` e usa `qrImprimirSimples`; 1 → gera; vários → pergunta. Só aparece o que o utilizador pode ver em Relatórios.
- **Modelos padrão.** `etiqueta_qr(...)` em `sgq/rmm/relatorio.py` (60 × 40 mm, QR `lig_qr` + código + designação). RMM: «Etiqueta QR do RMM», criado uma vez por base (chave `meta` `rmm_rel_sementes_qr`, independente da dos outros modelos para as bases que já os tinham). Máquinas: `_maq_sementes` (chave `maq_rel_sementes_qr`) cria «Etiqueta QR do equipamento» ao listar os relatórios. Apagar ou alterar um modelo não o recria. As etiquetas voltaram a poder ser criadas em Máquinas (`equip-relatorios.js`).
- **▦ Ler QR.** `qr-ligacao.js`: `qrLeitorBotao()` (botão nas listas de RMM e de equipamentos), `qrInterpretar` (ligação `#qr=…` ou `SGQ:R:`/`SGQ:E:`), `qrAbrirCodigo`, `qrLeitor` (câmara com `BarcodeDetector`, foto com `capture`, campo para texto/leitor USB). `qrCamaraMotivo()` explica, em português simples, quando a câmara não está disponível (página http, navegador sem câmara ou sem leitor de QR, p. ex. Safari/iPhone). Limite honesto: em `http://NOME:PORTA` os navegadores de telemóvel bloqueiam `getUserMedia`; para ter a câmara dentro do programa seria preciso servir o SGQ por https.
- **Tirar foto.** Segunda `<label class="so-toque">` com `<input capture="environment">` ao lado do «Adicionar/Trocar foto» (ficha do equipamento, intervenção e ficha do RMM); os tratadores já eram por `data-*`, por isso reaproveitam o redimensionamento. `.so-toque` (base.css) só aparece em `pointer: coarse`.
- **Contraste.** `--ok` passou a `#166534` e `--bad` a `#b91c1c` (texto; os vivos `--ok-v/--bad-v` não mudaram); `.nc-alerta span` e `.nc-k-bad2 b` ajustados. Cores de painel e preenchimentos ficam como estavam.
- **Testes.** `testar.py`: modelos padrão (RMM e Máquinas, sem repetir), campo `lig_qr` nos dados e no desenhador. `testar_telas.py`: contraste (WCAG 4,5:1; 3:1 em texto grande) em oito áreas e na ficha do RMM, nos temas claro e escuro (o tema aplica-se por `U.pref.tema` + `aplicarTema()`; o programa repõe o atributo a cada desenho); teclado (Tab até à lista, foco visível, Enter abre, Tab fica na ficha, Esc fecha e devolve o foco); etiqueta QR, leitor e «Tirar foto». Nota: o foco passa pelo `body` ao sair do último botão de uma janela (ecrã do navegador); o teste só falha se cair noutro elemento da página.

### 8.6.68 Limpeza das cópias «antes da atualização» (2026.38.5)

- **Causa.** `_RE_COPIA_AUTO` (`sgq/nucleo/copias.py`) só reconhece `sgi-AAAA-MM-DD[_HHMMSS].dump`; as cópias `…-antes-atualizacao.dump` (criadas por `copia_agora(u, "antes-atualizacao")` em `atualizar.py`) ficavam fora da limpeza e acumulavam-se.
- **Correção.** Nova `limpar_antigas(cfg)`: apaga as automáticas além de «Cópias automáticas a guardar» e as «antes da atualização» além das últimas `MANTER_ANTES_ATUALIZACAO` (3), juntamente com o `config.ini` de cada uma; as manuais e as «antes do restauro» não se tocam. É chamada ao criar a cópia automática, ao criar uma «antes da atualização» e uma vez no arranque de `_ciclo_copias` (limpa o que já estava acumulado). `_tipo_copia` devolve «antes da atualização» e o texto da lista (`definicoes.js`) explica a regra.
- **Testes.** `testar.py`: pasta temporária com 7 automáticas, 6 «antes da atualização», 1 manual e 1 «antes do restauro» → ficam 5, 3, 1 e 1, o `config.ini` desaparece com a cópia e uma segunda passagem não apaga nada.

### 8.6.69 Telemóvel e tablet: nada corta nem rola para o lado (2026.38.6)

- **Notificações.** `.notp` (base.css) passa a `position: fixed; left/right: 8px` em ecrãs ≤ 700 px e `alternarNotp` (`comum/js/notificacoes.js`) põe-lhe o `top` logo abaixo do sino (com `top: auto` o painel ficava na posição estática, abaixo do fim do ecrã).
- **Tabelas → cartões.** Novo `static/nucleo/js/movel.js` (isolado, pode ser apagado com a sua linha em `index.html`): em ≤ 820 px acrescenta a cada `td` o `data-l` com o nome da coluna (sem os símbolos de ordenação) e a classe `t-cartoes` à tabela, para as listas padrão (`.lp-tab`) e as `.tw`; um `MutationObserver` trata também o que é desenhado depois (filtros, páginas, janelas). Ficam de fora (`MV_FORA`): `.permt`, `.ar`, `.eqpl` (que tem os seus cartões), `.lx`, `.mx`, `.mxt`, `.rl-tab`, `table[data-nomv]` e a pré-visualização dos relatórios. O CSS está no fim de `base.css` («Telemóvel e tablet»): ≤ 820 px cartões (`display: block`, `td::before { content: attr(data-l) }`), 560–820 px em duas colunas; ≤ 700 px também notificações, separadores a quebrar linha (`.subnav` já não rola), janelas a 96 vw e campos com `max-width: 100%` (`label.rm-opc` quebra linha). **Limite:** com o cabeçalho escondido a ordenação por coluna só existe fora do telemóvel.
- **Cuidado de CSS.** Não pôr `flex-wrap: wrap` em todos os `label` de janelas: os que são colunas (`flex-direction: column`) passam a quebrar em duas colunas. Por isso a regra é só para `.rm-opc`.
- **Testes.** `testar_telas.py`: a 390×844 e 768×1024 (toque) percorre todas as abas (28), abre as janelas dos botões «Novo…/Importar/⚙» de oito listas (22) e o painel das notificações; falha se houver rolagem da página, elemento fora do ecrã (exceto o menu lateral escondido) ou contentor com rolagem lateral, e se o painel das notificações sair do ecrã.

### 8.6.70 Telemóvel: a janela «O que mudou» e as abas deixam de alargar a página (2026.38.7)

- **Sintoma (Android real).** A janela «O que mudou» (`svJanelaAviso` → `svJanela`, `dialog` com `position: fixed; inset: 0; margin: auto`) aparecia deslocada para a direita e cortada. Não era a janela: quando algum conteúdo é mais largo que o ecrã, o Chrome do telemóvel **alarga a janela de layout** (`innerWidth` passa, por exemplo, de 400 para 640 enquanto `visualViewport.width` fica em 400) e as janelas fixas centram-se nessa largura maior.
- **Causas.** `grid-template-columns: repeat(auto-fit, minmax(430px, 1fr))` em `.mq-cols`, `.nc-cols` e `.rmm` (e outros `minmax(≥300px, 1fr)` em `base.css`, `comum.css`, `soldadura.css`), mais `.mq-lista` (grelha de coluna automática que crescia até ao texto sem quebra), `.mq-m` (meses do gráfico) e a etiqueta do campo `#ec-dias`.
- **Correção.** Todos os mínimos ≥ 300 px passam a `minmax(min(Npx, 100%), 1fr)` (nos ecrãs grandes ficam iguais); `.mq-lista` usa `minmax(0, 1fr)`; `.mq-m` tem `min-width: 0` e o gráfico reduz o intervalo ≤ 480 px; a etiqueta de `#ec-dias` (classe `col-m`) empilha ≤ 480 px (precisa de `!important`, porque `base.css` força `flex-direction: row !important` nas etiquetas de `.apar .f1`). Não usar `:has()` em CSS novo: nem todos os navegadores antigos o entendem.
- **Testes.** `testar_telas.py`: a medição passa a usar `min(innerWidth, visualViewport.width)` e conta como problema qualquer página cuja largura de layout seja maior que a visual; novo teste que abre a janela «O que mudou» a 390 e 768 px e confere que fica centrada e inteira.

### 8.6.71 Leitor de QR desligado por agora (2026.38.8)

- **O que mudou.** `static/maquinas/js/qr-ligacao.js` ganhou o interruptor `let QR_LEITOR_ATIVO = false;`. Com `false`, `qrLeitorBotao()` devolve vazio (as listas de RMM e de equipamentos deixam de mostrar «▦ Ler QR») e o clique em `[data-qrl]` não abre o leitor. O resto (`qrInterpretar`, `qrAbrirCodigo`, `qrLeitor`, câmara, código escrito/colado) ficou intacto.
- **Para religar.** Pôr `QR_LEITOR_ATIVO = true` (ou ligá-lo a uma definição). Etiquetas com QR e `lig_qr` não dependem do leitor e continuam a funcionar.
- **Testes.** `testar_telas.py` confere que o botão não aparece (RMM e equipamentos) e liga o interruptor à força para continuar a testar o leitor.

### 8.6.72 «Ordenar por» nos cartões e cópias «antes da atualização» configuráveis (2026.38.9)

- **Ordenar nos cartões.** `static/nucleo/js/movel.js` (`barraOrdenar`, `ordenarMovel`): em ≤ 820 px, por cima de cada tabela com cabeçalhos ordenáveis, cria uma barra `.mv-ord` (select das colunas + botão de sentido). Não reimplementa a ordenação: clica no cabeçalho escondido (lista padrão `.lp-ord`, Soldadura `.sol-ord`, RMM `th[data-rm=ord]`), cuja sequência é crescente → decrescente → ordem normal, e relê o estado em `aria-sort` depois de cada redesenho. CSS em `base.css` (`.mv-ord` escondido por omissão; só aparece ≤ 820 px). Listas sem ordenação (resumos, painéis, relatórios) não ganham barra.
- **Cópias «antes da atualização».** Nova chave `manterAntes` em `BACKUP_PADRAO` (`sgq/nucleo/copias.py`, por omissão 3 = `MANTER_ANTES_ATUALIZACAO`), validada de 1 a 50 em `validar_backup_cfg`, usada por `limpar_antigas` e escrita na auditoria das definições. Configurações antigas sem a chave ficam com 3. Campo `#cp-an` em `definicoes.js` (`lerBackupForm`).
- **Testes.** `testar.py`: limpeza com 2 em vez de 3 e validação (1–50, omissão 3). `testar_telas.py`: «Ordenar por» na lista de documentos a 390 e 768 px e ausência da barra a 1366 px.

### 8.6.73 Soldadura: imagens da qualificação nos certificados (2026.38.10)

- **Modelo.** As imagens são anexos normais do certificado (`sol_ficheiros`, ligados ao `grupo`, por isso acompanham as versões). É «imagem» o anexo cujo tipo é `image/*` (sem SVG) ou cuja extensão é png/jpg/jpeg/gif/webp/bmp (`e_imagem` em `sgq/soldadura/dados.py`, `solEImagem` em `sol-lista.js`). Sem tabelas novas.
- **Servidor.** `certificados_atuais` devolve `imgs` (`[{id, nome}]`, nunca o conteúdo) e `nimg` por certificado. `GET /api/sol/ficheiros/<id>?mini=1` devolve miniatura de 160 px se o Pillow estiver instalado (opcional, não está em `requirements.txt`; cache em memória de 300) ou o original; as respostas levam `Cache-Control: private, max-age=86400` (o conteúdo de um ficheiro nunca muda).
- **Cliente.** Coluna `img` em `SOL_COLS` (lista padrão: ⚙ Colunas, ordenação e exportação como as outras; 1.ª nas colunas por omissão da Lista completa). Pré-visualização em `solFicheirosFicha` (`sol-cert.js`). CSS em `soldadura.css` (`.sol-fimg`, `.sol-th`, `.sol-imgs`).
- **Importação em bloco** (`static/soldadura/js/sol-imagens.js`, Administração › Imagens dos certificados). Tudo no navegador: lê o diretório central do .zip e descomprime com `DecompressionStream('deflate-raw')` (Chrome/Edge 80+, Firefox 113+, Safari 16.4+), lê o .csv (separador `;` ou `,`, aspas, UTF-8/BOM ou Windows-1252; colunas `imagem` e `certificado` obrigatórias, `soldador` opcional), cruza o número do certificado com `solS.d.certs` e mostra o plano antes de gravar. Grava cada imagem por `POST /api/sol/ficheiros` (mesma permissão de editar). Salta o que já existe (mesmo nome no mesmo certificado). `None`/vazio = sem certificado; nome de soldador diferente só gera aviso (o número do certificado manda).
- **Dados reais.** Com o zip e o CSV entregues: 83 linhas → 82 imagens ligadas a 77 certificados; a linha «None» (Soldador 15) não liga por não ter certificado.
- **Testes.** `testar.py`: anexo de imagem na lista, miniatura, PDF fora das imagens. `testar_telas.py`: zip (comprimido e armazenado) + CSV com 7 linhas → pré-visualização, ligar, repetir, bytes iguais, coluna «Imagem», miniaturas, ficha.

### 8.6.74 Soldadura: imagens ligadas automaticamente no arranque (2026.38.11)

- **O que mudou.** Em vez do menu de importação da 2026.38.10 (removido: `static/soldadura/js/sol-imagens.js`, a aba «Imagens dos certificados» e a sua linha em `index.html`), a ligação é feita pelo servidor. O pacote traz as 32 imagens e o mapa em `sgq/soldadura/imagens/` (`mapa_certificado_imagem.csv`, separador `;`, colunas `imagem`, `certificado`, `soldador`…).
- **Como.** `ligar_imagens_iniciais(c)` (`sgq/soldadura/dados.py`), chamada por `_semear_soldadura()` (`sgq/nucleo/arranque.py`) a seguir à carga inicial. Para cada linha acha o certificado em vigor pelo número (`chave`), e grava a imagem em `sol_ficheiros` (conteúdo na própria base, `criado_por = «importação inicial»`), por isso entra nas cópias. Salta números vazios/`None`, certificados inexistentes e imagens em falta; não repete um anexo com o mesmo nome. Corre **uma só vez** (`sol_imagens_ligadas` na tabela meta): quem remover uma imagem depois não a vê regressar. Uma falha nunca impede o arranque (fica no registo).
- **Para ligar mais imagens no futuro:** anexar na ficha do certificado («＋ Anexar PDF ou imagem»), que mostra a miniatura; ou, numa instalação nova, pôr mais linhas/imagens nesta pasta antes do primeiro arranque (apagar a chave `sol_imagens_ligadas` em `meta` repete a carga, que nunca duplica).
- **Dados reais.** 83 linhas → 82 imagens em 77 certificados; só a linha «None» não liga.
- **Testes.** `testar.py`: 82 imagens/77 certificados ligados no arranque, certificado de duas EPS com as duas, «None» sem imagem. `testar_telas.py`: coluna «Imagem», miniaturas e pré-visualização na ficha, e que já não há menu de importação. Verificado à parte: um segundo arranque não duplica nem recria uma imagem removida.

### 8.6.75 Soldadura: «Imagem» em 2.º lugar por padrão (2026.38.12)

- **O que mudou.** Em `static/soldadura/js/sol-lista.js` a entrada `img` passou a ficar logo depois de `nome` em `SOL_COLS`, e `SOL_DEF` (`pr` e `li`) lista-a em 2.º lugar.
- **Cuidado ao acrescentar colunas.** A ordem padrão das colunas de uma lista padrão (LP) é a **ordem das chaves do catálogo** (`COLS.reg` percorre `Object.entries`), não a ordem do array `defeito` (que só diz quais estão ligadas). Para pôr uma coluna nova num certo lugar por padrão, declare-a nesse lugar no catálogo.
- **Testes.** `testar_telas.py`: «Imagem» é a coluna a seguir a «Soldador» na Lista completa e em Prazos (utilizador sem ordem guardada).

### 8.6.76 EPS e habilitados: mais espaço para a lista (2026.38.13)

- **Detalhes compactos.** `solEps()` (`sol-eps.js`): título (`.sol-eht`) com «Editar EPS»/«Apagar EPS» ao lado; `.sol-dl` em quatro colunas (≥ 900 px); miniatura do anexo com `max-height: 90px` e sem o nome do ficheiro. Em ecrã de 881 px de altura a lista passa de ~1,5 para ~3,3 linhas, sem rolagem da página.
- **Ocultar detalhes.** Botão `data-sol="epsDet"` (`solEpsOculto`, `solA.epsDet`): acrescenta `.sol-eh0` e esconde dl, critério e anexo (~4,8 linhas). Guardado em `localStorage` (`sgq-sol-eps-det` = `0` oculto).
- **Correção de CSS.** A miniatura dos certificados (coluna «Imagem») passou de `.sol-th` para `.sol-cth`: `.sol-th` já era a miniatura do anexo da EPS (`img.sol-th`, `.sol-th0`) e o nome repetido achatava-a. Regra: antes de criar uma classe, procurar o nome em todo o CSS (`grep -rn "nome" static --include=*.css`).
- **Testes.** `testar_telas.py`: miniatura da EPS com altura normal, «Ocultar detalhes» aumenta a lista e fica lembrado, a página não rola, «Mostrar detalhes» repõe.

### 8.6.77 Soldadura: registo de validações interna e externa (2026.38.14)

- **Dados.** Tabela `sol_validacoes` (`esquema.py`, criada no arranque em bases existentes; registada em `TABELAS_COM_ID` de `bd.py`, senão o PostgreSQL não devolve o `id`): `grupo` (liga às versões do certificado), `tipo` (`int`/`ext`), `data`, `ate` (próxima revalidação / nova validade), `por`, `entidade`, `obs`, `origem` (`registo`/`inicial`), campos de anulação e de criação. Não se apaga: **anula-se** com motivo (por isso não passa pela Reciclagem).
- **Regras** (`dados.py`: `registar_validacao`, `anular_validacao`, `validacoes_iniciais`). Interna: pede «confirmado por»; `ate` = data + 6 meses (`calculo.add_m`) e atualiza `ult_validacao`/`prox_validacao`. Externa: pede entidade e nova validade (> data) e atualiza `vencimento`. Data não pode ser futura nem repetida (mesmo certificado e tipo). Um registo mais antigo não faz recuar as datas do certificado. Anular repõe as datas a partir do último registo válido restante.
- **Arranque.** `validacoes_iniciais` (marca `sol_validacoes_ini` na `meta`) cria uma só vez o histórico a partir de `ult_validacao` e de `execucao`+`vencimento`.
- **API.** `POST /api/sol/validacoes` (201), `POST /api/sol/validacoes/<id>/anular`; `/api/sol/dados` traz `vals`; `GET /api/sol/certificados/<id>` traz `validacoes`. Exige «editar» da Soldadura.
- **Interface.** `static/soldadura/js/sol-validacoes.js`: aba `sol_va` («Validações», registada em `config.js`, `navegacao.js`, `SOL_VISTAS`) com sub-abas `solS.vv` e listas LP `sol_vi`/`sol_ve`; diálogos `valNova`/`valAnular`; secção «Validações» na ficha (`solValidacoesFicha`).
- **Testes.** `testar.py`: permissões, campos obrigatórios, data futura/repetida, efeito nas datas do certificado, anular e registo inicial.

### 8.6.78 Certificados: juntar versões, PDF por versão e EPS vinculadas (2026.38.15)

- **PDF por versão.** `sol_ficheiros.cert_id` (coluna nova em `NOVAS_COLUNAS`) liga cada ficheiro à versão (`sol_certificados.id`); `grupo` continua a existir. `ficheiros_por_versao` (marca `sol_fich_versao` na `meta`, corre no arranque) liga os antigos: cada um vai para a versão mais recente já existente quando foi anexado. `POST /api/sol/ficheiros?grupo=&cert=` (por omissão, a versão em vigor). A lista conta (`nfich`, `imgs`) só a versão em vigor; a ficha mostra os da versão aberta e a tabela «Versões» mostra os de cada uma. Apagar a versão em vigor leva para a Reciclagem só os ficheiros dessa versão (restaurar remapeia `cert_id`).
- **Nova versão com anexo.** O diálogo tem `#sol-novo-up`; depois de criar a versão, `solA.guardar` envia os ficheiros com `cert=<nova versão>`.
- **Juntar.** `D.juntar_certificado(origem, destino)`: o grupo da origem passa para o do destino, `atual=0`, ficheiros e validações vão juntos, versões renumeradas por `execucao` (a em vigor é a última) e a nota «Juntado ao certificado X…» fica na versão. Só certificados em vigor, do mesmo soldador e de grupos diferentes. `GET /api/sol/certificados/<id>/juntar-opcoes`, `POST …/juntar {destinoId, motivo}`. Cliente: `solA.juntar`/`juntarOk` (sugere o `substituto` calculado).
- **EPS vinculadas.** A ficha só mostra «Passes» (`ml`) e a lista de EPS (`#sol-epsl`). Ao gravar: `qual = {...qualAntiga, ml, eps:[…], lig:true}`. `calculo.corresponde`: com `lig`, só conta a lista `eps` (e `ml` nas EPS multipasse em FW); sem `lig` (dados antigos) cruza como antes por processos/juntas/posições/espessuras. `calcular` devolve `eps_cor` (todas as EPS que se aplicam) para pré-marcar a lista.
- **Testes.** `testar.py`: PDF por versão, juntar (erros, renumeração, vários no mesmo, ficheiros e validações), EPS vinculadas. `testar_telas.py`: diálogos, botões e a ficha só com «Passes» e a lista de EPS.

### 8.6.79 Soldadura: Cadastro de imagens e filtro por imagem (2026.38.16)

- **Dados.** `sol_imagens` (id, nome único sem distinguir maiúsculas, descrição, mime, tamanho, conteúdo, criado por/em; registada em `TABELAS_COM_ID`) e `sol_cert_imagens(grupo, imagem_id)` (liga ao «grupo», por isso vale para todas as versões). Substitui o que a 38.10–38.11 fazia (uma cópia da imagem em `sol_ficheiros` por certificado).
- **Migração e arranque.** `migrar_imagens_catalogo` (marca `sol_img_catalogo`): as cópias com `criado_por='importação inicial'` e tipo imagem passam para o cadastro (uma por nome) com a ligação a cada certificado e saem de `sol_ficheiros`; anexos feitos à mão não se tocam. `ligar_imagens_iniciais` (bases novas) já escreve direto no cadastro. Ambas no arranque, cada uma com o seu try/except.
- **Regras** (`dados.py`: `criar_imagem`, `editar_imagem`, `apagar_imagem`, `definir_imagens`): só imagens (PNG/JPG/GIF/WebP/BMP, SVG não), máx. 10 MB, nome não repetido; apagar só sem uso e vai para a Reciclagem (`sol_imagem` em `REGISTOS` de `lixeira.py`, secção «sol»). Certificado: `imagens: [ids]` em criar, editar e nova versão (se a chave vier); juntar une as imagens; apagar o último certificado do grupo remove as ligações e a Reciclagem guarda-as para restaurar.
- **API.** `GET /api/sol/imagens/<id>[?mini=1]`, `POST /api/sol/imagens?nome=&tipo=&desc=` (corpo em bruto), `PUT`/`DELETE /api/sol/imagens/<id>`; `/api/sol/dados` traz `imagens` (sem conteúdo, com `uso`), cada certificado `imgs`/`nimg`, e `GET` do certificado traz `imagens`.
- **Interface.** `sol-cad-imagens.js`: aba `imagens` da Administração (lista LP `sol_im`, botão «Adicionar imagens» no cabeçalho, janela de edição). Ficha: campo com sugestões e miniaturas (`#sol-imgq`), em `sol-cert.js`, ao lado do das EPS (as duas partilham o tratamento de Enter/Backspace/Esc em `SOL_CB`). Filtro `im` («Todas as imagens») em `SOL_FILTROS_CERT`.
- **Testes.** `testar.py`: permissões, nomes repetidos, ligar/retirar, juntar, apagar com e sem uso, Reciclagem e restaurar. `testar_telas.py`: aba, miniaturas, janela, filtro e etiquetas na ficha, sem rolagem da página.

### 8.6.80 Cadastro de imagens: «Adicionar imagem» com nome (2026.38.17)

- O botão do cabeçalho (`data-sol="imNova"`) abre uma janela (`solA.imNova`): ficheiro (`#sol-im-f`, com pré-visualização em `solC.imFic`), nome * (sugerido sem a extensão) e descrição. `solA.imNovaOk` valida e envia `POST /api/sol/imagens?nome=&tipo=&desc=` com o ficheiro em bruto. Substitui o envio direto de vários ficheiros (`imUp`), que usava o nome do ficheiro.
- Teste de telas: janela com campos obrigatórios, «sem ficheiro não adiciona», pré-visualização e nome sugerido, e a imagem entra no cadastro com o nome dado.

### 8.6.81 Validações sem repetidas e mais colunas nos certificados (2026.38.18)

- `solValSit(v, L)` (sol-validacoes.js) devolve a situação: só a mais recente (por certificado e tipo, ignorando anuladas) conta; as anteriores são «Substituída»; a mais recente com `ate` passado é «Vencida». O filtro «Inválidas» é tudo o que não é «Válida».
- Causa das repetidas: `validacoes_iniciais` corria em dois processos ao mesmo tempo e ambos viam a marca ainda por criar. Agora usa `pg_advisory_xact_lock(727403)` e volta a ler a marca depois do bloqueio, e `_ini()` nunca insere um (grupo, tipo, data) inicial que já exista. `limpar_validacoes_duplicadas` (marca `sol_val_dedup`, chamada no arranque) apaga uma só vez os iniciais repetidos (mesmo grupo, tipo, data e validade), ficando o mais antigo; os de origem «registo» e os anulados nunca são tocados.
- Catálogo `SOL_COLS` (sol-lista.js): colunas `proc`, `junta`, `pos`, `pass`, `eps`, `ult`, `obs`; a «Lista completa» mostra as principais por padrão e a pesquisa inclui posições e observações.
- Testes: situação das validações (`ssvaxv`) e colunas novas na Lista completa.

### 8.6.82 Datas de validação só de leitura na ficha (2026.38.19)

- `solCamposFicha` (sol-cert.js): `ult_validacao` e `prox_validacao` passam a `disabled` (o `solLer` lê-os na mesma, por isso o valor atual não se perde). Quem os atualiza é `registar_validacao`/`anular_validacao` (dados.py).

### 8.6.83 Soldadura: separar versão, avisos por marcos, gráfico, ficha completa (2026.38.20)

- `sgq/soldadura/dados.py` foi dividido: `base.py` (constantes e ajudas: txt, aud, meta_get…), `validacoes.py`, `juntar.py` (juntar e separar), `imagens.py`. O `dados.py` volta a exportar tudo (importações explícitas, porque `import *` não traz nomes com «_»), por isso `D.xxx` continua a funcionar em todo o programa. Regra: um ficheiro novo importa de `base`; se precisar de algo do `dados`, importa-o dentro da função (evita o ciclo).
- `separar_versao` (juntar.py, `POST /api/sol/certificados/<id>/separar`): só versões anteriores cujo número difere do em vigor; a versão passa a `grupo=id`, `versao=1`, `atual=1`, ficheiros e imagens vão com ela, as restantes são renumeradas, cria as validações iniciais a partir das datas.
- Avisos: `meta` `sol_dest` (ids de pessoas; vazio = contas que editam/administram). Os «avisos por marcos» da 38.20 foram removidos na 38.22 a pedido (ficou só o resumo diário).
- Painel: gráfico em HTML/CSS puro (`.sol-grf`), 13 colunas («em atraso» + 12 meses). Cada número fica fora da barra colorida (contraste).
- Ficha PDF (`ficha_pdf.py`): secções «Histórico de validações» (usa `situacao_validacoes`) e «Versões anteriores». Lista «Por soldador» ganhou a coluna de ações (`acoes`) com o link da ficha.
- Testes: separar, marcos (config, previsão), ficha com validações, painel/gráfico, alertas, coluna de ações.

### 8.6.84 RMM: critérios e tipos na lista padrão; dados.py dividido (2026.38.21)

- `static/rmm/js/rmm-criterios.js`: `LP.criar` com `rmm_crit` (critérios; `extras.hist` = «mostrar versões anteriores», efeito em `base`; coluna `acoes` com `acao: true`) e `rmm_tipos` (tipos, pílulas por grupo). O modelo `rmm/criterios` só tem a explicação e `{{{lista}}}`.
- Ficam como estavam, de propósito, as tabelas que não são listas de registos: pré-visualizações do Painel (já têm «ver todos»), mapa de ligação Pessoas (Administração), leituras da verificação, tabelas de impressão, importação de Excel e histórico de versões do critério.
- `sgq/rmm/dados.py` dividido em `base.py`, `criterios.py` (tipos e critérios), `verificacoes.py`; `dados.py` continua a exportar tudo. Regra: ficheiro novo importa de `base`; nada importa de `dados`.
- Removidos `rmOrd`, `rmTh`, `rmSort` e `rmA.ord` (ordenador antigo sem uso).
- Testes de telas: duas páginas novas na lista de páginas padrão (sem rolagem da página, paginação visível, etc.).

### 8.6.160 Documentos: os anexos só se leem ao abrir a ficha (2026.49.1)

`ler_estado()` (`sgq/documental/estado.py`), chamada por `GET /api/estado` sempre que a tela de Documentos abre, lia **todos** os anexos de **todos** os documentos do sistema numa só consulta sem filtro (`SELECT ... FROM ficheiros ORDER BY id`), para montar o `files` de cada documento. Com poucos anexos isto é instantâneo; medido numa simulação com 2 milhões de anexos (pedido do utilizador, para testar o sistema com os volumes que a EMPRESA EXEMPLO pode vir a ter), a mesma consulta passou a demorar **~54 segundos** e a devolver **~330 MB** de JSON numa única resposta — e só 5 pedidos em simultâneo já esgotavam a memória do servidor de teste. Não era um caso para índice (a consulta não tem `WHERE`): o problema é estrutural, trazer anexos a mais do que o ecrã precisa.

Corrigido para só ler os anexos de um documento quando são mesmo precisos:

- **`sgq/documental/estado.py`**: `ler_estado()` deixou de trazer `files`; em vez disso traz só a contagem por documento (`nFich`, de `SELECT doc_id, COUNT(*) FROM ficheiros GROUP BY doc_id`) — é o que já alimentava o 📎 da lista. Nova função `ler_ficheiros_doc(c, doc_id)` lê os anexos de **um** documento (`WHERE doc_id=?`), com a mesma forma de antes (nome, tamanho, versões…).
- **Rota nova**: `GET /api/docver/ficheiros?id=<doc>` (`sgq/documental/rotas.py`), ao lado das já existentes `/api/docver/versoes` e `/api/docver/leituras`.
- **Índice novo** (`sgq/documental/esquema.py`): `ficheiros.doc_id` não tinha índice — a nova consulta por documento (e o `COUNT(*)` já existente ao apagar um documento) passam a usar `ix_ficheiros_doc`. Aproveitado para indexar também `tarefa_ficheiros.tarefa_id` (`ix_tarefa_ficheiros_tarefa`), com o mesmo problema. Aplica-se sozinho ao reiniciar o servidor (migração igual à de colunas novas, `NOVAS_COLUNAS`).
- **Frontend (`static/documental/js/documentos.js`)**: novo `carregarFichDoc(d, avisar)` — lê os anexos de um documento uma vez (`d.files`) e marca `d._fichCarregados` para não voltar a pedir. `editDoc()` passou a `async` e chama-o ao abrir a ficha de um documento existente. A coluna «Código» da lista usa `d.nFich` (só a contagem) em vez de `d.files.length`.
- **Matriz de conformidade (`static/documental/js/matriz.js`)**: o detalhe (por requisito ou por documento) também só lia `d.files` dos documentos que mostra — agora usa `carregarFichDoc` através de um novo ponto de extensão opcional no motor de lista (`aoAbrir`, em `static/nucleo/js/lista-padrao.js`: chamado ao abrir o detalhe de uma linha, pode devolver uma promessa; ao resolver, volta a desenhar — não muda nada para quem não o usa).
- **Planeamento (`static/documental/js/planeamento.js`)**: os anexos dos documentos ligados a uma tarefa (painel «documentos ligados» na ficha da tarefa) também passam a carregar-se sob pedido, com uma nota «a carregar os anexos…» enquanto não chegam.
- Testes: `tests/testar.py` (anexar um ficheiro; `/api/estado` só traz `nFich`, sem `files`; `/api/docver/ficheiros` devolve os anexos certos; documento sem anexos devolve lista vazia sem erro).

### 8.6.158 Orçamentação: ajuste por componente na Decomposição do preço (2026.48.14)

O «Ajuste final» (8.6.152) era um único valor (`orc_orcamentos.ajuste`) que somava ao Total. Passa a ser por componente: nova coluna `ajustes` (migração em `NOVAS_COLUNAS`, `sgq/orcamentacao/esquema.py`, `TEXT NOT NULL DEFAULT '{}'`, JSON `{chave: valor}`) — a coluna `ajuste` antiga fica por usar (sem suporte a `DROP COLUMN` nestas migrações). Os valores antigos de `ajuste` não são migrados (decisão: recomeçar do zero); quem tinha algum tem de o refazer por componente.

- **Backend** (`sgq/orcamentacao/registos.py`, `_cabecalho`): valida `d.get("ajustes")` como dict, só aceitando chaves de `B.LBL` (as 21 colunas de custo — `sgq/orcamentacao/base.py`) e valores numéricos entre −10M e 10M; chaves desconhecidas são ignoradas e um valor a 0 não entra no dict gravado (fica fora, não como `0`). Tratado como `sec`/`sp` (JSON, não como os campos escalares de `ROT_CAB`): comparação por `json_ou` para o bloqueio de «fechado» (`dif_c`) e para o histórico (`_hist`, uma entrada «Alterado» com o antes/depois do dict inteiro via `_v()`, que já sabia formatar dict/list).
- **`sgq/orcamentacao/dados.py`**: `_cabecalho()` devolve `"ajustes": json_ou(r["ajustes"], {})` em vez do antigo `"ajuste"`.
- **Cálculo (`calculo.py`): sem alterações** — continua a devolver só `tt` (por componente) e `T`/`somaTt` (sem ajuste nenhum); o ajuste continua a ser só de ecrã, como já era.
- **Frontend (`static/orcamentacao/js/orc-custos.js`):** a antiga linha única «Ajuste final» (no corpo da tabela de linhas) foi retirada; a tabela **Decomposição do preço** ganhou duas colunas — «Ajuste» (`<input data-orcc="ajusteCampo" data-k="<chave>">`, novo `orcC.ajusteCampo` em vez do antigo `data-orcc="hdr" data-k="ajuste"`) e «Valor ajustado» (`data-orcv="tta:<chave>"`) — e a linha de Total ganhou «Total dos ajustes» (`somaAj`) e «Total ajustado» (`somaTtAj`). A linha «Total ajustado (só aqui)», que ficava junto do «Total (sem IVA)» no corpo principal, manteve-se (continua a usar `data-orcv="Taj"`), agora a somar os ajustes de todos os componentes.
- **`static/orcamentacao/js/orc-lista.js` (`orcValor`):** `Taj` passou a `c.T + orcValor('somaAj')`; novos casos `tta:<chave>` (`tt[chave] + ajustes[chave]`) e `somaAj`/`somaTtAj` (soma de `orcS.o.ajustes` e desse mais `somaTt`).
- **`static/orcamentacao/html/orcamentacao.html`:** cabeçalho da tabela da Decomposição com as duas colunas novas.
- Testes: `tests/testar.py` (ajustes por componente gravam e não entram no cálculo; a zero não gravam; chave desconhecida é ignorada; mantidos ao mudar de estado; bloqueados com o orçamento fechado) e `tests/testar_telas.py` (campos «Ajuste» por componente na Decomposição, ajustar um sem mexer no outro, pôr a zero retira só esse, não aparece no documento do cliente).

**Corrigido de caminho (encontrado ao testar o e-mail pelo histórico, 8.6.157): «Novo orçamento» podia vir com um Orçamentista impossível de gravar.** A conta de quem cria o orçamento pode estar ligada a uma Pessoa (em Pessoas); essa pessoa vinha sempre pré-selecionada como Orçamentista na janela «Novo orçamento». Se, por causa dos Setores (8.6.155), essa pessoa já não pertencer a um setor com acesso à Orçamentação, a pré-seleção ficava inválida — e ao carregar em «Criar», o servidor recusava-a («... não pertence a um setor com acesso a este módulo.»), sem se perceber porquê, já que a pessoa nem tinha sido escolhida à mão. Corrigido em `sgq/orcamentacao/dados.py` (`_pessoa_pre`, usada em `tudo()`): a pessoa da conta só é sugerida se o seu setor tiver mesmo acesso; senão a janela abre sem ninguém escolhido (em vez de abrir com alguém que o próprio servidor ia recusar a seguir).

### 8.6.159 «Enviar por e-mail»: o campo «destino» já vem escolhido ao abrir (2026.48.15)

O mecanismo comum «Enviar por e-mail» (`static/comum/js/enviar-email.js`, usado por todos os módulos) ganhou um quarto parâmetro opcional no `emfBt()`: `destino` — um e-mail que, se válido, já vem escolhido como destinatário ao abrir a janela, sem impedir de escolher mais gente ou de o tirar. Pedido pela Orçamentação: ao clicar em «✉ Enviar por e-mail» num orçamento que já tem o «E-mail do cliente» preenchido (à mão ou pelo histórico, 8.6.157), esse e-mail já aparece escolhido, sem ter de o escrever outra vez. `emfAbrir()` tenta primeiro casar esse e-mail com alguém do cadastro (fica com o nome da pessoa); senão entra como endereço avulso. Em `static/orcamentacao/js/orc-lista.js`, o botão passa a ser `emfBt('orc', '#app', null, null, o.email)` — o valor já vem do estado do orçamento (`orcS.o.email`), não depende de qual separador da ficha está aberto. Outros módulos continuam sem usar este parâmetro (ficam exatamente como estavam).

### 8.6.157 Orçamentação: e-mail do cliente pelo histórico (2026.48.13)

Novo `orcEmailHist(cliente, idAtual)` (`static/orcamentacao/js/orc-lista.js`): procura em `orcS.d.orcamentos` (já carregado no ecrã, com `cliente` e `email` de todos os orçamentos — `resumo()`/`_cabecalho()` em `sgq/orcamentacao/dados.py`) o mais recente (por `data`, desempate por `id`), diferente do atual, com o mesmo Cliente (comparação sem maiúsculas nem espaços a mais) e com e-mail preenchido. Sem pedido novo ao servidor: os dados já estavam no cliente.

Dois pontos de entrada, ambos só preenchendo se o e-mail ainda estiver vazio (nunca substitui um já escrito):

- **Ficha aberta:** `orcC.hdr`, ao mudar o Cliente (`k==='cliente'`), chama `orcEmailHist` dentro do próprio `orcMudar` — grava tudo de uma vez (cliente + e-mail, se preenchido). Como o campo «E-mail do cliente» (`orcH`, `data-orcc="hdr"`) não tem `data-orcv` (só os campos calculados se atualizam sozinhos sem redesenhar — ver 8.6.156), o valor não apareceria no ecrã sem mais nada: `orcC.hdr` escreve-o a seguir, diretamente no `<input>`, só se a pessoa não estiver com o foco lá.
- **«Novo orçamento»:** `orcA.novoOk` passa `email: orcEmailHist(f.cliente, null) || ''` no `POST /api/orc/orcamentos` — chega já preenchido, sem corrida de ecrã nenhuma (o orçamento só se abre depois de criado).

Continua totalmente editável à mão depois de preenchido (é um campo normal; não há marca de «automático» a manter nem a repor, ao contrário das casas de custo).

### 8.6.156 Orçamentação: as casas de custo já mostram o valor logo a seguir a «Confirmar» (2026.48.12)

No Resumo de custos, cada casa de custo (`.orc-cc`, `data-orc="calc"`, `sgq/orcamentacao/js/orc-custos.js`) é um `<input readonly>` que só abre a calculadora (`<dialog id="dlg">`, `mnDlg`/`mnFechar`) ao clicar; `orcA.calcOk` (`orc-calc.js`) fecha o diálogo com `mnFechar()` (que chama `d.close()` do `<dialog>` nativo) e só depois faz `orcMudar(...)`, que grava (PUT, em fila) e no fim chama `orcPatch()` para atualizar os `[data-orcv]` no ecrã sem redesenhar a página.

O bug: o `close()` do `<dialog>` nativo devolve o foco ao elemento que o tinha antes do `showModal()` — ou seja, à própria casa que foi clicada para abrir a calculadora. `orcPatch()` (`orc-lista.js`) tinha uma proteção `if (document.activeElement !== el) el.value = …`, pensada para não apagar o que a pessoa está a escrever num campo editável (ex.: Quantidade) enquanto o PUT de outra alteração ainda está a caminho. Como essa casa fica focada mesmo depois de «Confirmar» — e o `<input>` é sempre `readonly`, nunca há nada para proteger — a atualização do valor ficava bloqueada até qualquer coisa tirar o foco de lá (normalmente, clicar na casa seguinte para abrir a calculadora dela), altura em que o `orcPatch()` seguinte já encontrava o foco noutro sítio e pintava o valor. Os dados já tinham sido gravados no servidor desde o primeiro «Confirmar» — só o ecrã é que ficava um passo atrasado.

Correção: `orcPatch()` passa a ignorar a proteção de foco quando `el.readOnly` é verdadeiro (`static/orcamentacao/js/orc-lista.js`) — só se aplica a inputs mesmo editáveis por digitação. Teste novo em `testar_telas.py`: depois de «Confirmar» na calculadora de Fabrico, sem clicar em mais nada, a casa já não pode mostrar «0,00».

### 8.6.155 Setores: visibilidade por módulo também na Gestão Estratégica, Orçamentação, Auditorias e RMM (2026.48.11)

A marca «Setor visível em…» (8.6.23) tinha **Gestão documental / Máquinas / RMM** (e, mais tarde, Soldadura); RMM guardava a marca mas nenhuma lista a usava ainda. Esta entrega estende a mesma lógica aos três módulos que faltavam e liga o filtro do RMM:

- **Três colunas novas em `setores`** (migração em `NOVAS_COLUNAS`, `sgq/comum/esquema.py`): `vis_est`, `vis_orc`, `vis_aud` — `INTEGER NOT NULL DEFAULT 1`, tal como `vis_doc/vis_maq/vis_rmm` (ao contrário da Soldadura, que é opt-in). Editor do setor (`static/comum/js/setores.js`) e lista (coluna «Visível em») atualizados com as três novas caixas/etiquetas: **Gestão Estratégica**, **Orçamentação**, **Auditorias**.
- **Filtro nas listas de escolha (frontend):** `pessoasSecao(sec, manter)` (`static/comum/js/pessoas.js`) passa a reconhecer `est`/`orc`/`aud` além de `doc`/`maq`/`rmm`/`sol`. Os seletores de responsável de cada módulo passam a usá-la: `gePessoasOpc()` e o ecrã «ligar responsáveis» (Gestão Estratégica), `orcPessoasOpc()` (Orçamentação, orçamentista) e o campo tipo «p» dos formulários (Auditorias).
- **Confirmação no servidor:** `pessoa_valida(c, pid, nome, setor=...)` (`sgq/comum/ajudas_modulo.py`) ganhou o parâmetro `setor` (`doc`/`maq`/`rmm`/`sol`/`est`/`orc`/`aud`) — havendo setores cadastrados, recusa (400) uma pessoa cujo setor não tenha a visibilidade marcada para esse módulo; sem nenhum setor cadastrado, não restringe nada (igual à Soldadura/Máquinas). A Gestão Estratégica (`sgq/estrategica/registos.py`: indicadores, dados de base, riscos e o ecrã de ligação) passou a usar esta função central em vez de validar a pessoa à mão; Orçamentação (`orcamentacao/registos.py`, orçamentista) e Auditorias (`auditorias/registos.py`, campo tipo «p» de todas as entidades) só precisaram de passar o novo parâmetro.
- **RMM, agora com o filtro ligado:** `pessoa()` (`sgq/rmm/base.py`), usada para o detentor do equipamento, o destino de um movimento e o executante das verificações, passou a recusar (400) uma pessoa fora de um setor com `vis_rmm` marcado, havendo setores cadastrados — o frontend (`rmPessoasOpts`, a lista de detentores por ligar) já filtrava; faltava esta confirmação no servidor.

### 8.6.154 Soldadura: opção «Manter válido» por certificado (2026.48.10)

O cálculo de «Substituído por» (`sgq/soldadura/calculo.py:substituicoes`) é recalculado em cada leitura a partir da qualificação de cada certificado em vigor — nunca houve nada guardado para desfazer num certificado que não passou por «Juntar». Para um certificado legitimamente distinto (numeração própria) que a lógica automática marcava como substituído mesmo sem dever ser, nova coluna `manter_valido` em `sol_certificados` (migração em `NOVAS_COLUNAS`, `sgq/soldadura/esquema.py`) e opção correspondente na ficha (`static/soldadura/js/sol-cert.js`): um certificado assim marcado nunca entra no lado «substituído» do cálculo (`substituicoes()` ignora-o quando `mv` é verdadeiro), continuando em vigor por si mesmo que outro, mais recente, cubra tudo o que ele qualifica — e continua a poder substituir outros normalmente. A lista (`sol-lista.js`) mostra uma etiqueta «Mantido válido» junto do código do certificado.

Gravação e leitura seguem o padrão já usado para `solApagar`: `pode_manter_valido_sol(u)` (novo, `sgq/soldadura/permissoes.py`) exige `u["papel"]=="admin"` ou a opção extra `solManterValido` com «Pode editar» na Soldadura; em `criar`/`editar`/`nova_versao` (`sgq/soldadura/dados.py`) o campo é reposto ao valor anterior (ou a `False`, ao criar) antes de `validar()` sempre que quem grava não tem a permissão, para que o pedido HTTP não consiga alterá-lo mesmo enviando o campo. A nova opção extra entra no registo central de permissões (`sgq/comum/acesso/permissoes.py`: `EXTRAS`, `SECAO_EXTRAS["sol"]`, e a normalização `out["solManterValido"] = out["solManterValido"] and mods["sol"]=="editar"`) e no editor de perfis/utilizadores (`static/comum/js/definicoes.js`: `EXTRAS_PERM`, `EXTRA_MOD`).

### 8.6.153 Manutenção › Ligação à base de dados (2026.48.9)

Nova sub-aba em Manutenção, só para o utilizador suporte (`e_suporte(u)`, igual a `mudar_senha`/`definir_aviso`): lê e grava a secção `[banco]` do `config.ini` (`sgq/nucleo/config.py`: `ler_banco`, `gravar_banco`, `montar_url_teste`, novo) — servidor, porta, nome da base, utilizador e senha, ou um URL direto; a senha nunca é devolvida ao cliente (só `temSenha`), e um campo deixado em branco ao gravar mantém a que já lá estava. `bd.testar_url(url)` (novo, em `sgq/nucleo/bd.py`) abre e fecha já uma ligação à parte, sem mexer na ligação ativa nem no pool, para o botão «Testar ligação» (obrigatório antes de «Guardar e reiniciar» — o botão só liga depois de um teste bem-sucedido, e qualquer alteração a um campo invalida-o outra vez). Rotas `GET/POST /api/suporte/banco` e `POST /api/suporte/banco/testar` (`sgq/comum/acesso/manutencao.py`: `info_banco`, `testar_banco`, `gravar_banco`); «Guardar e reiniciar» encadeia a gravação com o já existente `POST /api/servidor/reiniciar`. Tem também a opção de voltar ao SQLite local (apaga a secção `[banco]`), útil para recuperar o acesso se uma ligação ficou mal configurada. A gravação só entra em vigor ao reiniciar; não há arranque automático em SQLite vazio se o PostgreSQL configurado estiver em baixo (ficou de fora desta entrega).

### 8.6.152 Resumo de custos: grava ao escrever e «Ajuste final» ao Total (2026.48.8)

Os campos de texto/número com `data-orcc` (Orçamentação) só gravavam no evento `change` (ao sair do campo): quem escrevia um valor e não saía dele — nem tocava noutro campo — perdia-o. `orc-lista.js` acrescenta um `document.addEventListener('input', …)` com um `WeakMap` de temporizadores por elemento (`ORC_DEB`): ao fim de ~800 ms sem teclar, grava-se na mesma (chama `orcC[k](t)` diretamente); o `change` normal cancela o temporizador pendente, para não gravar duas vezes. Nova coluna `orc_orcamentos.ajuste` (migração em `NOVAS_COLUNAS`, `DOUBLE PRECISION NOT NULL DEFAULT 0`): acerto manual (+/-) ao Total, validado em `registos.py` (`_cabecalho`, INSERT/UPDATE, `ROT_CAB` para o histórico) e devolvido em `dados.py`. Não entra em `calculo.py` nem no documento do cliente (`orcProposta`): o Resumo de custos (`orc-custos.js`) mostra-o numa linha própria, com `orcValor('Taj')` = `T + ajuste` só para o ecrã.

### 8.6.151 Correção do campo de histórico e retirada de «Verificar agora» (2026.48.7)

O handler `onkeydown` do campo «Histórico de um registo» devolvia `false` (`ev.key === 'Enter' && …`), o que cancela a digitação: handlers de teclado usam `if`, nunca `&&` como retorno. Retirado o bloco «Verificação da instalação» de Manutenção › Geral (o endpoint `/api/servidor/verificar` continua a existir: corre depois de cada atualização e nos testes).

### 8.6.150 Ferramentas do suporte e cores da saúde do sistema (2026.48.6)

`acesso/suporte.py`: `verificar_integridade` (lista de verificações em `_verificacoes()`; cada uma tem SQL de leitura e, só se for segura, SQL de correção), `historico_registo` (Auditoria + Reciclagem) e `utilizadores_ver_como`. Rotas `/api/suporte/…` (prefixo protegido pela palavra-passe do suporte). **Ver como**: `sessoes.VER_COMO` (na memória; token → utilizador visto); `sessao_valida` devolve o utilizador visto com `verComo`, e `_auth` recusa tudo o que não seja GET/HEAD nesse modo (403). `DELETE /api/suporte/ver-como` sai do modo sem passar pelo `_auth`. `diagnostico.pacote_suporte` junta saúde, tabelas, integridade e erros; `guia_bd.guia_pdf` gera o guia em PDF. Cliente: `ferramentas-suporte.js` + `ferramentas-suporte.html`; cores da saúde em `diagnostico.js` (`corBk`, `corDisco`, `corLig`, `resumoSaude`).

### 8.6.149 Manutenção › Base de dados: guia das tabelas (2026.48.5)

`sgq/nucleo/guia_bd.py`: dicionário `T["esquema.tabela"] = (categoria, descrição, nota para o suporte)` com todas as tabelas; `listar_tabelas(c)` junta-lhe contagem exata de linhas, `pg_table_size`, índices, TOAST (ficheiros) e colunas. Rota `GET /api/basedados` (só administrador; prefixo protegido pela palavra-passe do suporte em `acesso/manutencao.py`). Cliente: `base-dados.js` + `base-dados.html`, sub-aba «Base de dados» em `diagnostico.js`. **Ao criar uma tabela nova, descreva-a em `guia_bd.py`** (o teste da API falha se faltar ou se sobrar).

### 8.6.148 E-mail: «Para» com etiquetas, PDF em anexo, senhas cifradas (2026.48.4)

`avisos/cifra.py` (só biblioteca padrão): senhas das contas cifradas com HMAC-SHA256 em modo contador + etiqueta HMAC («enc1:…»); chave em `dados/chave_email.key` (0600, criada na 1.ª vez) ou na variável `SGQ_CHAVE_EMAIL`. `ler_contas` decifra, `_guardar_contas` cifra, `cifrar_senhas_existentes()` (arranque, em `_ciclo_email`) cifra as antigas e limpa a senha da meta `smtp`. `fila_email.anexos` (JSON com base64, só PDF, ≤10 MB no total, apagado depois de enviado); `enfileirar_email` aceita vários endereços numa só mensagem. `enviar_ficha` aceita `extras` (endereços avulsos, ≤10) e `anexos`. Cliente (`enviar-email.js`): campo «Para» com sugestões, etiquetas (`EMF.sel`), PDF por `emfBt(mod, raiz, fn, [url, nome])`.

### 8.6.147 Enviar por e-mail a partir das fichas (2026.48.3)

`correio.py`: `destinos_email(c, modulo)` (pessoas ativas com e-mail + se o módulo tem conta) e `enviar_ficha(c, u, d)` (valida módulo/permissão `PERMISSAO_DO_MODULO`, monta o texto com a mensagem, o título, os itens «rótulo: valor» e o endereço do sistema, e põe um e-mail na fila por pessoa pela conta do módulo; audita). Rotas `GET /api/email/destinos?modulo=` e `POST /api/email/enviar` (qualquer utilizador com acesso ao módulo). Cliente: `comum/js/enviar-email.js` + modelo `comum/emf` (`email.html`); cada ficha usa `emfBt(módulo, raiz?, fn?)`; a ficha é lida do DOM (`emfLer`) ou por uma função própria (`data-emf-fn`, usada na NC: `ncEmailItens`).

### 8.6.146 Listas vazias sem sobreposição (2026.48.2)

`lista.css`: `.lp-sc:has(.lp-ensina)` fica sem `max-height` (`!important`, vence o valor medido por `LP.ajustar`) e sem rolagem, para o aviso do estado vazio não ficar cortado por baixo do cabeçalho fixo.

### 8.6.145 Configurações › E-mail: contas e conta por módulo (2026.48.1)

`correio.py`: as contas ficam em `meta` (`email_contas`, lista de dicionários com `id`; `email_modulos` {módulo: id}; `email_todos`; `email_urlbase`); a conta SMTP antiga (`smtp`) migra uma só vez (`_migrar_smtp_antigo`). `MODULOS_EMAIL` lista os módulos; `modulo_do_tipo(tipo)` decide o módulo de uma notificação pelo prefixo do tipo (`sol_`, `ge_`, `orc_`, `aut_`, `rmm_`, `equip…`; tarefas = `doc`; `sistema…` não envia). `enfileirar_email(c, modulo, destino, assunto, corpo)` grava em `fila_email` (colunas novas `conta_id`, `modulo`) só se o módulo tem conta ativa; `enviar_pendentes` agrupa por conta. Rotas: `GET /api/email`, `POST /api/email/contas`, `PUT|DELETE /api/email/contas/<id>`, `PUT /api/email/modulos`, `POST /api/email/teste` (todas com `_cfg("email")`). Nova secção de permissões `email` (`CFG_SECOES`, `CFG_SEC` no cliente). Cliente: `comum/js/email.js` + `comum/html/email.html` (`vEmail`, lista `eml_contas`, janela da conta); sub-aba `eml` em `subCfg`/`vCfg`.

### 8.6.144 Resumo geral: cartões uniformes (2026.47.9)

`capa.css`: `.rg-ind` com `auto-fill` + `grid-auto-rows: 1fr` (mesma largura e altura), 4 colunas a partir de 960 px; `.rg-i` com `min-height`, ícone de 46 px e `.rg-it` com `flex: 1` e `overflow-wrap: anywhere`.

### 8.6.143 Primeiro arranque: HTTP/1.1 (2026.47.8)

`http.py`: `Pedido.protocol_version = "HTTP/1.1"` e `timeout = 30` (ligações paradas fecham). Todas as respostas passam por `_resp`, que já enviava `Content-Length`; os pedidos que não são GET/HEAD enviam `Connection: close` e fecham (um corpo não lido nunca vira o «pedido seguinte»). Antes (HTTP/1.0) cada um dos ~120 ficheiros do site abria uma ligação TCP nova, o que na rede da empresa deixava a página em branco ~15 s. Teste novo em `testar.py` («Ligação reutilizável»).

### 8.6.142 Resumo geral com os módulos novos; «?» na importação (2026.47.7)

`resumo-geral.js`: `RGE` passa a guardar também `sol`, `ge`, `orc`, `aut` e `dos` (pedidos em `carregarResumoGeral`, cada um só se a pessoa tem acesso) e `rgConteudo` acrescenta um indicador + cartão para cada um (mesmos números da faixa do Início). `comum.css`: em `dialog.imp` o `.dlg-aj` fica em posição absoluta ao lado do `.dlg-close` (que também é absoluto nesse diálogo).

### 8.6.141 Histórico de versões: só as últimas 30 (2026.47.6)

`novidades.py`: a lista `NOVIDADES` ficou com as 30 entradas mais recentes e `MAXIMO_VERSOES = 30` limita também o que `novidades()` devolve (inclui as entradas editadas na atualização). Ao acrescentar uma entrada no topo, apague a mais antiga.

### 8.6.140 Orçamentação: colunas de custo em grupos (2026.47.5)

`orc-custos.js`: `ORC_GRUPOS` agrupa as colunas de `est.lbl` (mat, mon, ace, mrg); `orcS.cusG` guarda os grupos abertos (por omissão só `mat`); `orcA.cusG` abre/fecha e redesenha. Grupo fechado = uma coluna «Soma» (`data-orcv="l:<id>:g:<grupo>"`, formato `n4`, calculada em `orcValor`). O cabeçalho passou a ter uma linha de botões de grupo (o modelo recebe `<thead>` completo). CSS: `.orc-cc` com largura mínima de 92 px (antes herdava 100 % da célula e cortava o valor).

### 8.6.139 Ajuda e guia: um tópico por aba (2026.47.4)

`ajuda-topicos.js`: os cinco tópicos únicos de Soldadura, Gestão Estratégica, Orçamentação, Auditorias e Dossiers foram trocados por um tópico de visão geral e um por aba (`sol-pn`…`sol-ad`, `ge-pn`…`ge-ad`, `orc-pn`, `orc-lt`, `orc-ficha`, `orc-pa`, `orc-ad`, `aut-pn`, `aut-cls`…`aut-ad`, `dos-lt`, `dos-ficha`, `dos-ad`). `topicoAtual()` (em `ajuda.js`) devolve o tópico da aba (a ficha aberta em Orçamentação/Dossiers usa `orcS.aberto`/`dosS.aberto`). `ajuda-guia.js`: passos novos para NC, Soldadura, GE, Orçamentação, Auditorias e Dossiers, cada um com `ver` pela permissão da aba.

### 8.6.138 Orçamentação: acompanha o original nº 8 (2026.47.3)

Novo `orc-calc.js` (carrega depois de `orc-custos.js`): `ORC_CALC` define a fórmula de cada coluna de custo (campos com valor de partida dos Parâmetros e da linha); `orcA.calc` abre a janela (modelo `calculadora`), `orcC.cm` atualiza a conta, `orcA.calcOk` grava `ov[coluna]` (valor) e `cc[coluna]` (números usados) na linha, `orcA.calcRepor` apaga ambos. Servidor: `_linha` aceita `cc` (só colunas de `B.LBL`, até 20 campos, valores numéricos ou texto curto) e `ficha` retira-o a quem não vê custos. Documento do cliente: `vazios` começa `false` (cliente e servidor), só entram linhas com total > 0, coluna Item em branco, capítulos numerados em sequência, capa e desenho da viga novos. Rótulo «Identificação do cliente (A/C)».

### 8.6.137 Orçamentação: aviso de Parâmetros alterados (2026.47.2)

Colunas novas em `orc_orcamentos`: `par_hash` (impressão digital dos parâmetros de cálculo, sem folha de apoio nem adicionais), `total_env` e `par_em`. `registos.fotografar` grava-as quando o orçamento passa de «Em elaboração» a um estado fechado (e ao ficar «Substituído» sem fotografia); reabrir apaga-as; `fotografar_pendentes` (chamado em `GET /api/orc/dados`) trata os que já estavam fechados. `dados.ficha` devolve `fotoPar {mudou, total, em}` e a lista `parMudou`. Cliente: aviso na ficha, ⚠ na coluna Estado, pílula «Parâmetros alterados» e aviso no Painel.

### 8.6.136 Orçamentação: revisão completa (2026.47.1)

Esquema: tabela `orc_historico` (orc_id, em, por, acao, campo, antes, depois; vai para a Reciclagem com o orçamento). Estados: novo «Substituído»; `FECHADOS` = todos menos «Em elaboração». `registos.guardar`: versão obrigatória em PUT (409 sem ela); com o estado fechado recusa qualquer alteração de conteúdo (409) e só deixa mudar o estado; reabrir exige `pode_criar` (403); escreve o histórico (cabeçalho, secções, especificação, capa, linhas acrescentadas/apagadas/alteradas/reordenadas). `nova_revisao` marca as anteriores «Em elaboração»/«Enviado» como «Substituído»; `duplicar` (`POST /api/orc/orcamentos {duplicarDe, num}`) copia para outro Nº. `dados.lista` lê as linhas de todos de uma vez e marca `ultima`; `painel` conta só as últimas. Limites: quantidade 1e8, nº de peças 1e5, comprimento 1000 m, preços 1e5, custos manuais ±1e7. Cliente: `orcFechado/orcEdF`, `orcA.sobe/desce`, `orcA.duplicar`, separador `his`; modelos `duplicar` e `historico`.

### 8.6.135 Orçamentação: Painel clicável (2026.46.2)

`orcamentacao.js`: as linhas de «Valores» e de «Por ano» usam `orcA.irLista` (com `data-p` = aba da lista e `data-ano` = filtro «Todos os anos»); o número de adjudicados de cada ano é um botão. `orcA.irLista` repõe pesquisa e filtros antes de abrir a lista.

### 8.6.134 Soldadura: revisão completa (2026.46.1)

Esquema: tabela `sol_historico` (grupo, em, por, acao, campo, antes, depois, motivo) e coluna `sol_validacoes.antes` (JSON com o que o certificado mostrava antes da validação). `validacoes.anular_validacao` usa-a quando não há outra validação do tipo (repõe `vencimento` ou `ult/prox_validacao`). `reciclagem.guardar_certificado/restaurar` levam as `validacoes` e o `historico` de um certificado de versão única (e remapeiam o `val_id` dos anexos). `dados._versao` (impressão digital dos campos editáveis) vai em `versaoReg`; `editar` e `nova_versao` recusam com 409 se o pedido trouxer `versao` e o registo mudou. `dados.tipo_anexo`: tipo pelo conteúdo, máx. 25 MB (`MAX_ANEXO`) e 60 ficheiros por certificado; Office só em «Outros anexos». `validar` recusa execução/última validação no futuro (só quando mudam), última validação anterior à execução, textos longos e `qual` que não seja objeto; `registar_validacao` recusa data anterior à execução. `GET /api/sol/relatorio-periodo*` valida `de`/`ate`. `POST /api/sol/alertas/enviar` devolve `jaHoje` se os avisos de hoje já foram criados (com `repetir:true` cria de novo); a criação manual também marca `sol_alerta_dia`.

Cliente: `sol-lista.js` ganha as listas `sol_epsl` (todas as EPS) e `sol_corr` (dados a corrigir); `sol-eps.js` mostra a lista (`solS.epsAberta` nulo) ou a EPS aberta (com «← Todas as EPS»); `sol-cert.js` envia `versao`, recarrega a ficha em caso de 409 e mostra o «Histórico de alterações».

### 8.6.133 Dossiers: «+ Capítulo» e «+ Item» com foco no novo registo (2026.45.7)

`dosA.capNovo/itNovo` (`static/dossiers/js/dos-indice.js`) chamam `dosFoco`: esperam a fila de gravação, descem até ao campo do nome do novo capítulo/item, põem nele o cursor e destacam-no (`.dos-novo`) durante 2,5 s. Os dados já se acrescentavam; faltava o aviso visual, porque o novo registo entra no fim de uma página longa.

### 8.6.132 Soldadura: destinatários dos avisos com etiquetas e busca (2026.45.6)

`sol-admin.js` usa `mnDestIniciar/mnDestHtml/MN_DEST` (de `comum/js/mod-novo.js`), como GE, Orçamentação e Auditorias; o servidor não mudou (`destinatariosIds`). Removida a regra `.sol-dest`.

### 8.6.131 Auditorias: Painel com cartões clicáveis (2026.45.5)

A aba `aut_pn` passa a «Painel». `autA.ir` aceita `data-cls` (in/ex/cf), `data-sub` (pr/co), `data-lp` e `data-p` e limpa pesquisa, filtros e seleção da lista de destino antes de a abrir.

### 8.6.130 Auditorias: envio de anexos compacto (2026.45.4)

O envio de anexos usa `data-mini` (área pequena do `melhorarFicheiros`) numa linha `.aut-anx-l` (flex) em `auditorias.js` e `auditorias.css`.

### 8.6.129 Auditorias: botões da coluna Ações sempre lado a lado (2026.45.3)

`.aut-ac` passa a `flex-wrap: nowrap` e `white-space: nowrap`, para o par Editar/Apagar não quebrar de linha em nenhuma lista.

### 8.6.128 Auditorias: espaço entre botões da coluna Ações (2026.45.2)

A coluna Ações das listas das Auditorias passa a envolver os botões em `.aut-ac` (flex, `gap: 8px`), em `static/auditorias/css/auditorias.css` e `aut-listas.js`.

### 8.6.127 Auditorias: classe, ligações, anexos, histórico, fecho, avisos, textos, relatórios e PDF (2026.45.1)

Esquema: `aut_programa.classe/pessoa_id`; `aut_constatacoes.classe/prog_id/pessoa_id/fechada_em/decisao`; `aut_eficacia.cons_id/pessoa_id`; `aut_lacunas.pessoa_id`; tabelas novas `aut_anexos` (BLOB; uma só de `prog_id`/`cons_id`/`efic_id`, `ON DELETE CASCADE`), `aut_historico` (ent, reg_id, em, por, acao, campo, antes, depois, motivo) e `aut_textos` (só os textos alterados; os de origem estão em `dados.TEXTOS`).

`dados.migrar` (uma só vez, chave `aut_migr_45`) dá a classe às linhas antigas e liga constatação→auditoria (classe + ano + tipo; desempata pela pasta) e eficácia→constatação (`origem` «SGS PAC n» + ano da ocorrência; «AI aaaa NC nn»). `dados.carregar` junta o que se calcula: estados pelas datas, nome do responsável, códigos das ligações, n.º de anexos, `nc_pac`/`om_obs` contados das constatações ligadas (sem ligadas, vale o escrito à mão), `aberta`, `efPend` e `versao` (`alterado_em#n.º de entradas do histórico`). `dados.alertas` calcula os alertas do Resumo.

Versão: `guardar` recebe `versao` e devolve 409 se o registo mudou entretanto (sem `versao`, grava como antes). Campos `ro` (`fechada_em`, `decisao`) só mudam em `POST /api/aut/cons/<id>/fechar|reabrir`. Anexos: `anexos.py` (entidades da Reciclagem `aut_anexo_p/c/e`; os dos registos apagados vão no `filhos` do registo). Avisos: `saidas.py` (resumo às segundas ≥07:00, por responsável; `meta` `aut_avisos`, `aut_alerta_dia`; tipo de notificação `aut_alerta`) e `resumo_pdf`. Relatórios: `relatorio.py` (`aut_prog`, `aut_cons`, `aut_efic`, `aut_lac` + 3 modelos, marca `aut_rel_sementes`), módulo `aut` em `REL_MOD_PIPES`, permissão nova `autrel` (herda o nível de `aut` nas contas antigas). Rotas novas: `/api/aut/{historico,anexos,anexos/<id>,resumo.pdf,config,alertas/previsao,alertas/enviar,textos,cons/<id>/fechar,cons/<id>/reabrir}`.

### 8.6.126 Gestão Estratégica: média só dos meses medidos e aviso de valor fora do normal (2026.44.3)

`calculo.serie_indicador`: um valor manual só entra no mês em que o indicador é medido (`intervalo(monit, k)` não é `None`). Um valor guardado num mês não devido só vale no mês devido do seu período quando esse está vazio (ex.: o histórico do indicador 7, anual, guardado em junho, aparece em dezembro). A base de dados não é alterada.

Nova regra `calculo.suspeito(valor, outros, meta)`: com 3 ou mais outros resultados, assinala valor ≥ 10× ou ≤ 1/10 da mediana (zero nunca é assinalado); com menos, usa os resultados do ano anterior e, sem comparação, ≥ 10× a meta. Nova rota `POST /api/ge/resultados/verificar` (módulo `ge` editar; `{indId, ano, valores}` → `{suspeitos:[{mes, valor, motivo}]}`; não grava). O ecrã do indicador (`geA.indGravar`) chama-a antes do `PUT /api/ge/resultados` e pede confirmação («Guardar mesmo assim»).

### 8.6.125 Semáforo: «amarelo» (2026.44.2)

O nome da cor do meio do semáforo passa de «Âmbar» a «Amarelo» (`GE_SEM` em `estrategica.js`, `SEMAFORO` em `relatorio.py`, PDF do Painel). Os códigos internos (`v`, `a`, `r`) e a cor não mudaram.

### 8.6.124 Gestão Estratégica: fecho do ano, anexos, semáforo, riscos ligados e permissão de relatórios (2026.44.1)

Novas tabelas em `estrategica`: `ge_anexos` (BLOB, `ON DELETE CASCADE` com o indicador; apagar vai para a Reciclagem como `ge_anexo`) e `ge_fecho` (ano, quem, quando, nota); `ge_itens` ganha `ind_id` e `processo_id` (o risco herda o processo do indicador se não se escolher outro). `registos._checar_fecho`: num ano fechado, resultados, dados de base e revisão dão 409 a quem não tem `geadm` editar; a administração altera e fica «alterar em ano fechado» na auditoria; reabrir exige motivo. `calculo.tendencia_mensal` e `calculo.semaforo` (cada `serie[ano]` traz `t` e `sm`; `kpis.semaforo` conta). Rotas: `GET/POST /api/ge/anexos`, `GET/DELETE /api/ge/anexos/<id>`, `POST /api/ge/fecho` e `/api/ge/reabrir`. Nova permissão `gerel` (relatórios): quem não a tem definida herda o nível de `gerev`. 4.º modelo inicial «Evolução mensal dos indicadores» (marca `ge_rel_sementes_2`: as bases que já tinham os 3 primeiros só recebem este). O PDF do Painel ganhou a secção «Tendência dos indicadores». Testes: 1027 verificações no servidor.

### 8.6.123 Gestão Estratégica › Relatórios (2026.43.2)

Nova aba `ge_rel` (permissão `gerev`, como a «revisão pela gestão e relatórios»). Reutiliza o desenhador comum: `REL_MOD_PIPES["ge"]` = `ge_ind`, `ge_obj`, `ge_ris` (em `sgq/estrategica/relatorio.py`, que também cria uma vez os 3 modelos iniciais, marca `ge_rel_sementes`); `rel_pode_ver/rel_pode_gerir` tratam o módulo «ge»; `/api/rel/…?modulo=ge`. Cliente: estado `RPTS.ge`, `geRelatorios()` (`estrategica.js`) com `rptListaV('ge')`. Os modelos usam um cabeçalho em faixa colorida (fundo da banda `tit`, texto branco). Testes: 985 verificações no servidor.

### 8.6.122 Gestão Estratégica: responsável, PDF do Painel, histórico e varredura (2026.43.1)

Novas colunas/tabela no schema `estrategica`: `ge_indicadores.pessoa_id` e `ge_indicadores_hist` (campo, antes, depois, motivo, por, em; `ON DELETE CASCADE` com o indicador). `historico.py` regista uma linha por campo alterado (criação, nome, processo, responsável, sentido, meta, unidade, monitorização, cálculo, situação); no arranque `garantir_base` cria a «situação inicial» dos indicadores existentes. `registos.py`: `guardar_indicador` aceita `pessoaId`, `calculo` e `motivo`; `gravar_resultados` exige ser o responsável (ou `geDadosTodos`/admin) e só aceita meses devidos; desativar um indicador com objetivos dá 409. `saidas.py`: grupo «RESULTADOS DE INDICADORES POR LANÇAR» (opção `avisarResultados`, meta `ge_av_res`) e `painel_pdf`. Rotas novas: `GET /api/ge/painel.pdf?ano=` (exige `geExportar`) e `GET /api/ge/historico[?ind=]`. Cliente: coluna/filtro «Responsável», editor de cálculo, separador «Histórico de metas e cálculos», rascunhos do «Preencher um mês». Testes: 972 verificações no servidor, incluindo auditoria das tabelas na base de dados.

### 8.6.121 Modelos de página: ficheiros antigos não tapam os novos (2026.42.4)

Em `_modelos_html` (`http.py`), os ficheiros sem marcas (o nome do modelo é o do ficheiro, por exemplo um `painel.html` antigo) passam a ser lidos à parte e só entram se nenhum ficheiro com marcas definir o mesmo modelo. Antes, um `painel.html` que sobrasse de uma versão anterior (as atualizações por cópia não apagam ficheiros) substituía o modelo `painel` de `estrategica.html` e `auditorias.html`. Teste em `tests/testar.py` (secção do site).

### 8.6.120 Dossiers: «Designação» (2026.42.3)

Os cartões `orc` e `dos` saem de `CARTOES` (`capa.js`); os atalhos ficam na barra lateral. No modelo de índice (Administração) os botões passam para o marcador `topo` do modelo `dossiers/indice`, com `position: sticky`.

O campo `obra` dos Dossiers passa a mostrar-se como «Designação» (formulário, lista e ficha), para não repetir «Obra» junto de «Nº da obra». A coluna da base de dados não mudou.

### 8.6.119 Atalhos na barra lateral (2026.42.2)

`lateral.js` (`desenharLateral`) mostra, entre Favoritos e Configurações, os itens **Orçamentação** (`orc`) e **Dossiers** (`dos`) quando `podeSecao` e `podeVer` o permitem; o clique chama `entrarSecao(código)` e o item fica ativo enquanto `secao` for esse código.

### 8.6.118 Módulo Dossiers (2026.42.1)

Nova secção `dos` (servidor `sgq/dossiers/`, cliente `static/dossiers/`, esquema PostgreSQL `dossiers`, tabelas `dos_dossiers` e `dos_ficheiros`). Dossier de qualidade por obra: identificação, índice trilingue (JSON em `estrutura`), documentos por item (BLOB) e PDF único.

- **PDF** (`pdf.py`): escrito no servidor; capa, índice paginado, separadores de capítulo e de item, e os documentos carregados juntos com `pypdf` + `Pillow` (se faltarem, erro 501 a dizer o que instalar). Usa Helvetica em vez das fontes embutidas do HTML original.
- **Permissões**: módulos `dos`, `dosadm` (modelo de índice e Reciclagem); opções `dosCriar`, `dosApagar` (dossiers e documentos), `dosExportar` (gerar o PDF; basta «Só consulta»).
- **Reciclagem**: dossiers (`dos_dossier`, com os ficheiros) e documentos (`dos_ficheiro`). Apagar um item ou capítulo do índice envia os seus documentos para a Reciclagem.
- Gravações com controlo de versão (`versao` = `alterado_em#ver`). Atributos de interface com prefixo `dos` (`data-dos`, `data-dosc`).

### 8.6.117 Módulo Auditorias (2026.41.1)

Nova secção `aut` (servidor `sgq/auditorias/`, cliente `static/auditorias/`, esquema `auditorias`, tabelas `aut_*`). Dados iniciais em `semente.json` (extraídos do HTML do programa 2025-2027), semeados no arranque. Entidades genéricas descritas em `entidades.py` (programa, constatações, eficácia, documentos, lacunas, roteiro, requisitos, fontes); rotas `/api/aut/<entidade>`. Módulos `aut`, `autadm`; opções `autCriar`, `autApagar`, `autExportar`. Apagar usa a Reciclagem.

### 8.6.116 Módulo Orçamentação (2026.40.1)

Nova secção `orc` (servidor `sgq/orcamentacao/`, cliente `static/orcamentacao/`, esquema `orcamentacao`, tabelas `orc_*`). Todos os cálculos (`calculo.py`) correm no servidor e foram comparados com o JavaScript original (`tests/orc_ouro.json`, 60 casos). Quem não tem o módulo `orccus` não recebe custos nem margens. Módulos `orc`, `orccus`, `orcadm`; opções `orcCriar`, `orcApagar`, `orcExportar`. Gravação com `versao` (`alterado_em#ver`).

### 8.6.115 Painel da Gestão Estratégica e vínculo de responsáveis (2026.39.2)

- Painel redesenhado como o Dashboard original (6 KPIs + 4 quadros de largura total).
- Correção: os `<select>` de «Responsáveis e Pessoas» usavam `data-ld`/`data-li`, que a Reciclagem (`extras.js`) usa para o botão «Apagar»; passaram a `data-gld`/`data-gli`. Regra: **nunca usar nomes `data-*` genéricos** (`data-ld`, `data-lv`, `data-lr`…) em módulos novos; usar sempre o prefixo do módulo.

### 8.6.114 Módulo Gestão Estratégica (2026.39.1)

Nova secção `ge` (servidor `sgq/estrategica/`, cliente `static/estrategica/`, esquema PostgreSQL `estrategica`, tabelas `ge_*`). Adaptação do `SGQ_Exemplo_2027.html`: os dados iniciais vêm de `dados_iniciais.json` (carregados uma vez, `meta ge_semeado`).

- **Cálculo no servidor** (`calculo.py`): fórmulas `r` (rácio ×k), `m` (rentabilidade), `a` (média), `s` (soma), `v` (crescimento do volume de negócios), `c` (carteira em meses), `h` (horas de formação por colaborador). O volume de negócios do ano anterior é a soma de `vn` ou o valor definido à mão (`meta ge_vnref_<ano>`). O cliente só mostra.
- **Permissões**: módulos `ge`, `gerev`, `geadm`; opções `geCriar`, `geApagar`, `geExportar`, `geDadosTodos` (esta exige `ge` editar). Cada dado de base tem uma Pessoa responsável; só ela (ou quem tem `geDadosTodos`/administra) o preenche.
- **Reciclagem**: apagar riscos (`ge_item`) e objetivos (`ge_objetivo`) usa a Reciclagem; indicadores, dados de base e processos só se desativam.
- **Avisos**: `saidas.py` (resumo diário a partir das 07:00, à segunda-feira e no dia do mês escolhido); `meta ge_*` guarda a configuração. As não conformidades vêm de `bloco_nc` (módulo NC).
- **Destinatários dos avisos**: lista de etiquetas com busca (`geS.dest`, `geDestHtml`, `geA.destAdd/destX`), em vez de caixas de marcar.
- **Telas**: `estrategica.js` + `ge-*.js`; listas pela lista padrão (`ge_in`, `ge_da`, `ge_ev`, `ge_ri`, `ge_ad_in`, `ge_ad_da`, `ge_ad_pr`, `ge_ad_ob`); modelo `estrategica/*` num só `estrategica.html`.
- **Testes**: ~50 verificações novas em `testar.py` e uma secção em `testar_telas.py` (mais 8 páginas na lista padrão).

### 8.6.113 EPS sem soldador no Painel (2026.38.50)

O marcador `eps` do modelo «painel» passou a ser o cartão completo (`.sol-eps-sem` com `.sol-chip`) ou vazio quando `semHab` não tem EPS.

### 8.6.112 Painel simétrico (2026.38.49)

`soldadura.css`: `.sol-duo` (2 colunas iguais, mesma altura), `.sol-cartao.sol-larga` (largura total) e `.sol-kpis3`; o `.sol-cartao` a 760 px era o que deixava a coluna da direita vazia.

### 8.6.111 Vencidos a conferir no Painel (2026.38.48)

Substitui a aba «Vencidos» da 2026.38.46 (removida: `sol_vc`). `solPainel` monta `vencidos` (10 mais antigos com `se===0`, não arquivados nem substituídos) com as ações Abrir / Nova versão / Juntar / Arquivar (`solA.arquivar`, `POST /api/sol/certificados/arquivar`, que continua a aceitar vários `ids`).

### 8.6.110 Outros anexos (2026.38.47)

Coluna `sol_ficheiros.outro` (0/1; nova, `NOVAS_COLUNAS`). Upload com `&outro=1` (só em ficheiros do certificado, não de validações). `solOutrosAnexos` mostra-os na ficha; `ficheiros()` devolve `outro`; as contagens (`nfich`) e todas as saídas do relatório por período filtram `outro=0`. Se criar um relatório novo que leve ficheiros, filtre sempre `outro=0`.

### 8.6.109 Soldadura › Vencidos e estado real no relatório (2026.38.46)

Aba `sol_vc` (`solVencidos`, lista `sol_vc` em `sol-lista.js`): certificados com `se === 0` (vencimento passado) ainda não substituídos; «Arquivar» = `em_prazos=0` (já existia como «Em arquivo»), via `POST /api/sol/certificados/arquivar {ids, arquivar}` (`dados.arquivar`, com auditoria; exige editar). O relatório por período calcula o estado com `D.tudo` (`relatorio_periodo._estado`).

### 8.6.108 Relatório por período: separadores, paginação e PDF único (2026.38.45)

Listas paginadas com `pgFatia/pgBarra` (chaves `solrpc`, `solrpv`). `relatorio_periodo.pdf_unico` (rota `.pdf`): por soldador, folha-resumo com `nucleo/pdf.py` + anexos juntados com **pypdf** (dependência opcional; imagens via Pillow), marcadores por soldador/anexo; anexos inválidos/protegidos são listados na folha-resumo. Sem pypdf devolve 501 com a instrução `pip install pypdf`.

### 8.6.107 Relatório por período recolhido (2026.38.44)

`solRelPeriodo`: barra com «Filtro» (`solA.rpFiltro`) que abre De/Até/soldador/«Gerar relatório»; o relatório só é pedido ao gerar (no início pede-se só a lista de soldadores, com um período vazio).

### 8.6.106 Relatório por período e anexos compactos (2026.38.43)

`sgq/soldadura/relatorio_periodo.py`: `dados` (certificados cuja execução/vencimento cai no período e validações não anuladas cuja data cai no período, filtro opcional por soldador), `csv_texto` e `zip_bytes` (PDFs/imagens de `sol_ficheiros` por cert_id e val_id, pasta «Nº - Nome/Código vN/Certificado|Validações», mais `indice.csv`). Rotas `GET /api/sol/relatorio-periodo[.csv|.zip]` (ver: módulo «solrel»; CSV/ZIP: permissão «exportar»). Cliente: `solRelPeriodo` em `sol-admin.js` (aba Relatórios). `melhorarFicheiros` aceita `data-mini="texto"` para uma caixa de anexo de uma linha.

### 8.6.105 Ficha do soldador compacta (2026.38.42)

`soldadura.css`: havia um seletor solto («.sol-tab td» antes de um comentário) que fazia as regras de `.sol-kp` valerem só dentro de células de tabela; removido. Os cartões passam a 4 por linha, com o número e o texto lado a lado.

### 8.6.104 Soldadura: alertas das validações (2026.38.41)

Padrões 30 dias (externa) / 20 dias (interna) em `soldadura/base.py` (só valem enquanto nada estiver guardado em `meta`). `dados.config` ganha `avisarVencidas`, `avisarPorVencer`, `avisarEmDia` (`meta`: `sol_av_venc`, `sol_av_breve`, `sol_av_ok`); `saidas.digest` esvazia os grupos desmarcados e acrescenta o grupo «ok» (só o total). Painel: secção «Validações» em `solPainel`. `calculo.calcular`: com validações previstas por confirmar (`prev`), a próxima é a da 1.ª prevista.

### 8.6.103 Ficha do certificado: validações previstas compactas (2026.38.40)

`solValidacoesFicha` (sol-validacoes.js): as previstas não levam o botão/caixa «＋» de anexos, mostram «Prevista (6 em 6 meses)» e os botões ficam numa só linha; a tabela ordena por data e o separador conta «registadas + N previstas».

### 8.6.102 Validações internas também ao editar o certificado (2026.38.39)

`dados.editar` chama `gerar_internas` quando a data de execução mudou ou o certificado ainda não tem validações internas (só actua com «Última validação» vazia). Com a execução alterada (`refazer=True`) sai também a validação automática «Execução do ensaio» da data antiga (se não tiver anexos) e as previstas por confirmar; as confirmadas à mão ficam.

### 8.6.101 Soldadura: validações internas geradas ao criar o certificado (2026.38.38)

Ao criar um certificado (ou uma nova versão) com «Data de execução do ensaio» e «Vencimento» e sem «Última validação» indicada à mão, `sgq/soldadura/validacoes.py › gerar_internas` regista a execução como 1.ª validação interna (por «Execução do ensaio», origem `automatica`) e cria as seguintes de 6 em 6 meses até ao vencimento, como **previstas** (coluna `sol_validacoes.prevista`). Registar uma validação interna confirma a previsão mais antiga (UPDATE, sem duplicar); anular repõe as datas do certificado. No ecrã: separador «Previstas», estado «Prevista»/«Em atraso» e botão «Confirmar» (lista e ficha). Certificados existentes não são alterados.

### 8.6.100 Abertura mais rápida e vários anexos de uma vez (2026.38.37)

**Abertura.** Os ficheiros do site (≈1,4 MB, 190 ficheiros) seguem comprimidos em gzip (≈0,5 MB). O `index.html` pede cada `.js`/`.css` com `?v=<etiqueta>`; esses ficheiros levam `Cache-Control: immutable`, por isso o navegador guarda-os e, ao voltar, não os pede outra vez. A etiqueta muda quando qualquer ficheiro do site muda (por isso, depois de uma atualização, o navegador busca o código novo sozinho). O `index.html` e `/modelos.json` usam `ETag` (resposta 304, sem corpo, se nada mudou). Nada para configurar.

**Anexos.** Nas janelas com «Arraste ficheiros para aqui» e envio ao guardar (Novo certificado, Registar validação, Novo movimento), cada escolha ou arrastar **acrescenta** aos anteriores, e cada ficheiro tem um «×». Fechar o seletor sem escolher nada já não abre o aviso «Há alterações por guardar».

### 8.6.99 Anexos nas validações e caixa de anexos (2026.38.36)

**Soldadura › Validações.** Ao registar uma validação, interna ou externa, há «Anexar à validação» (ata, registo, foto…). O anexo fica ligado à validação e aparece: na lista de validações (coluna «Anexos»), na tabela «Validações» da ficha do certificado (onde o botão «＋» junta mais ficheiros depois) e em «PDF, imagens e ficheiros» do certificado, com a indicação «Validação interna de dd/mm/aaaa». Remover um anexo (opção «Soldadura: apagar») envia-o para a Reciclagem, como qualquer ficheiro do certificado.

**Caixa de anexos.**
Nas janelas com a caixa «Arraste ficheiros para aqui ou clique para escolher» (ex.: Soldadura › Novo certificado, Máquinas › Novo movimento), depois de escolher ou arrastar um ficheiro a caixa mostra ✔, o nome e o tamanho (ou o número de ficheiros) e «seguirá ao guardar». O ficheiro só é enviado quando se guarda o formulário («Criar certificado», «Registar»…), por isso a mensagem de confirmação só aparece nessa altura.

### 8.6.98 Máquinas › Movimentos: cancelar, estornar e apagar (2026.38.35)

No detalhe de um movimento registado à mão (compra, entrada ou saída) há três ações, com sentidos diferentes:

- **Cancelar…** — o movimento não chegou a concretizar-se (ex.: o fornecedor não entregou). O stock volta ao que era; o original fica «cancelado» e o lançamento inverso chama-se «Cancelamento».
- **Estornar…** — o movimento aconteceu e é preciso revertê-lo (devolução, engano). O original fica «estornado» e o lançamento inverso chama-se «Estorno».
- **Apagar…** — tira o movimento da lista. Se ainda estava ativo, é cancelado primeiro (pede o motivo). O movimento, o cancelamento/estorno e os anexos vão para a Reciclagem; restaurar devolve tudo sem mexer no stock.

Cancelamentos e estornos pedem o motivo, não contam nas compras nem no histórico de preços e aparecem na pílula «Cancel. e estornos». Ajustes e saídas das intervenções não se cancelam nem se apagam. API: `POST /api/equip/movimentos/<id>/estornar` (campo `modo`: `estorno` ou `cancelamento`) e `POST /api/equip/movimentos/<id>/apagar`.

### 8.6.97 Máquinas › Materiais: sai a aba «Compras» (2026.38.34)

A aba «Compras» (relatório por fornecedor/material) foi removida de **Materiais**, porque as compras já aparecem em **Movimentos**, na pílula «Compras». As abas ficam Stock, Movimentos, Contagem e Consumo. A rota da API `GET /api/equip/compras` mantém-se, mas já não tem tela.

No detalhe de um movimento, «Abrir material» e «Abrir fornecedor» abrem a ficha; ao fechá-la, o programa volta ao movimento que estava aberto.

### 8.6.96 Máquinas › Materiais: estorno, compras, preços, anexos, contagem (2026.38.33)

- `eq_mov`: coluna `estorno_de`; tipo novo `estorno_man` (o `estorno` antigo continua a ser o das intervenções; `consumo.py` só conta `saida`/`estorno`). Nova tabela `eq_mov_ficheiros` (anexos; Reciclagem: entidade `eq_mov_ficheiro`, filha de `eq_mov`).
- `sgq/maquinas/movimentos.py`: `estornar_movimento` (`POST /api/equip/movimentos/<id>/estornar`; motivo obrigatório; só compra/entrada/saída manual; uma vez; recusa se faltar stock; exige `pode_ajustar_stock`), anexos (`POST/GET/DELETE /api/equip/movfich`, `GET /api/equip/movimentos/<id>` → lista de anexos). `novo_movimento` devolve o `id`; compra/entrada sem valor guardam custo 0.
- `sgq/maquinas/compras.py`: `relatorio_compras` (`GET /api/equip/compras?agrupar=fornecedor|material|linha&de&ate&forn&mat`; exclui estornadas), `precos_material` (`GET /api/equip/materiais/<id>/precos`), `contagem_inventario` (`POST /api/equip/contagem`, tudo ou nada, ajustes «Contagem de inventário»). `listar_movimentos`: máx. 5000 por página e novos campos `est`, `estde`, `nf`.
- Cliente: lista padrão `mov` (carrega os 5000 mais recentes, `EQS.mv`), `eqMovDetalhe`/`eqMovEstornar`/`eqMovAnexar` (`equip-stock.js`); novo `equip-compras.js` (LP `comp`, `eqPrecos`, LP `cont` com estado em `EQS.ct`); secções `comp` e `cont` em `eqMatV`; relatório de manutenção com preventivas e corretivas separadas (`eqRelHtml`).

### 8.6.95 Cadastros: ordem das abas (2026.38.32)

- `EQ_CAD` (`equip-cadastros.js`): `eq`, `tp`, `gf`, `un`, `for` (Unidades antes de Fornecedores). A 1.ª aba a que o utilizador tem acesso continua a ser a de abertura.

### 8.6.94 Máquinas: aba «Materiais»; sem família/grupo de equipamentos (2026.38.31)

- Nova aba do topo `maq_mt` («Materiais», entre `equ` e `cad`; `TABS0`, `SEC_TABS`, `SEC_DA_ABA`, `dispatch` → `vEqu`). Mostra `EQS.sub = 'mat'` (lista/movimentos/consumos); o acesso é o do cadastro de materiais (`eqTemMat`). A troca automática entre abas (`navegacao.js`, render) passou a três grupos: `mat` → `maq_mt`, cadastros (`eqCadAbas`, já sem `mat` nem `ge`) → `cad`, o resto → `equ`; `irParaAba` repõe a sub-aba anterior de cada grupo.
- Família/grupo dos equipamentos removidos: aba `ge`, `EQ_GF.e`, campos `qe10/qe11`, colunas, `egrupos` no payload e rotas `/api/equip/egrupos|efamilias`. As colunas `equipamentos.grupo/familia` e as tabelas `eq_egrupos/eq_efamilias` ficam sem uso (dados preservados; a atualização do equipamento mantém o valor antigo); `CAT_EQ` fica definido em `grupos.py` só para a Reciclagem restaurar itens antigos.

### 8.6.93 Movimentos: detalhe ao clicar (2026.38.30)

- Linhas de `eqMovV` (`equip-stock.js`) com `class="eqclk" data-eq="mvver"`; `eqMovDetalhe(id)` monta a janela a partir de `EQS.mv.d.linhas` (sem pedido novo). `listar_movimentos` passa a devolver também `iid` (intervenção) e `eid` (equipamento).

### 8.6.92 Máquinas: «Novo movimento» (2026.38.29)

- `eq_mov` ganha `fornecedor_id`, `fornecedor` (nome copiado, acompanha a renomeação do fornecedor) e `documento` (`NOVAS_COLUNAS`). Novos tipos de movimento: `compra` e `saida_man` (saída registada à mão; `saida` continua a ser só a das intervenções, por isso `consumo.py` não muda).
- `sgq/maquinas/movimentos.py`: `novo_movimento` (`POST /api/equip/movimentos`, acesso «mat»; saída exige `pode_ajustar_stock`). Valida material ativo, unidade/conversão, fornecedor (ativo; obrigatório na compra), data não futura, valor por unidade ou total (`valorTipo`), saída sem stock suficiente. `_mov` aceita `quando`, `forn`, `doc`. `listar_movimentos` filtra por `forn` e pesquisa fornecedor/documento. Apagar fornecedor conta também os movimentos.
- Cliente: `eqNovoMov`/`eqNovoMovAtualizar`/`eqNovoMovGuardar` (`equip-stock.js`), template `movimento-form`, ações `mvnovo`/`mvsv`/`mvf`.

### 8.6.91 Máquinas: fornecedores; material sem stock mínimo (2026.38.28)

- Nova tabela `eq_fornecedores` (esquema, `TABELAS_COM_ID`) e coluna `eq_materiais.fornecedor_id` (sem chave estrangeira; o material guarda também o nome em `fornecedor`). `sgq/maquinas/fornecedores.py`: criar/atualizar (renomear propaga o nome aos materiais)/apagar (`proteger`: ligado a materiais só com a opção do suporte; vai para a Reciclagem, entidade `eq_fornecedor`) e `lista_fornecedores` (em `GET /api/equip` → `fornecedores`, com `uso`). Rotas `/api/equip/fornecedores[/id]` com o acesso dos Materiais (`eqmt`). Migração única `migrar_fornecedores` (chave `eq_fornecedores_migrados`): nomes em texto → cadastro, com ligação.
- `materiais.py`: `_dados_material` aceita `fornecedorId` (do cadastro; inativo só se já era o atual; vazio limpa); sem esse campo (importação, dados antigos) usa o texto e liga por nome se existir. Lote: `fornecedorId` no lugar de `fornecedor`.
- Stock mínimo removido: `_dados_material`, criar/atualizar, lote, `_lista_materiais`, relatórios (`relatorios.py`: coluna e situação «Stock negativo»), importação (`importar.py`, `importacao.py`) e cliente (`equip-cadastros.js`: `eqAbaixo` = stock negativo; painel e ajuda). A coluna `minimo` fica na base sem uso. `_mov` notifica «Stock negativo» (tipo `equip_stock`) quando o saldo passa a < 0.
- Cliente: aba `for` (`EQ_CAD`, `EQ_CAD_MOD`, `eqCorpo`), LP `for` e `eqForForm` em `equip-cad-acoes.js`; campo do material em `eqCampoFornecedor`/`eqOptsFornecedor` (`equip-cadastros.js`) com `[data-eq=cfmini|cfmsv|cfmx]`; templates `fornecedor-form`/`fornecedores`; «Grupo (dentro da família)» → «Grupo».

### 8.6.90 Máquinas: o que já foi usado não se apaga (2026.38.27)

- Novo `sgq/maquinas/uso.py`: `apagar_usados_permitido(c)` (chave `eq_apagar_usados` na tabela `meta`; por omissão desligada) e `proteger(c, descrição, n, sugestão)` (409 se `n` > 0 e a opção está desligada). Usada em `apagar_equip` (intervenções; com a opção ligada saem em cascata e ficam na Auditoria), `apagar_eq_tipo` (histórico `eq_verif_hist` e `itens` das intervenções; estar no plano continua a bloquear sempre), `apagar_eq_material` (movimentos de stock exceto «Stock inicial» e «Edição do cadastro») e `apagar_grupo`/`apagar_familia` (e `CAT_EQ`, via o novo parâmetro `proteger` de `Catalogo`; o RMM não o usa e fica como estava). Unidades: continuam bloqueadas por dependência (chave estrangeira).
- Opção do suporte: `retencao.py` (`opcoes.eqApagarUsados` em `GET/POST /api/servidor/geral`, só administrador) e caixa `#ger-eqapagar` em `diagnostico.js`/`diagnostico.html` (Manutenção › Geral).

### 8.6.89 Botão sem «(avaria)» (2026.38.26)

- `equipamentos.js` (vista Hoje): rótulo do botão `xm` passou a «＋ Intervenção Corretiva».
- `equip-janelas.js` `eqFicha`: marcador novo `historicoCorretivo` (template `equipamento-ficha`) com as intervenções `i.x` do equipamento (data, tipo, descrição, quem, tempo, «Ver» → `idet`); mostra também as em curso.

### 8.6.88 Máquinas: nomes novos e tempo em horas e minutos (2026.38.25)

- Rótulos: «verificação(ões)» → «intervenção(ões) preventiva(s)»; «extra» → «Intervenção Corretiva»; sub-aba `reg` «Registo de tempos» → «Intervenções» (ficheiros `static/maquinas/**`, `sgq/maquinas/*.py` exceto `dados_equipamentos.py` — nomes do catálogo importado —, e as linhas de Máquinas em `lixeira.py`, `relatorios.py`, `capa.js`, `resumo-geral.js`, `aparencia.js`, `auditoria.js`, `extras.js`, `notificacoes.js`, `textos.js`, ajuda e guia). Os valores guardados (`extra`, `tipo_extra`…) não mudam: só o que se vê.
- Permissão `eqEditarTempo` (`permissoes.py` comum: `EXTRAS`, `SECAO_EXTRAS`, normalização; `sgq/maquinas/permissoes.py: pode_editar_tempo`; cliente: `config.js`, `definicoes.js` `EXTRAS_PERM`/`EXTRA_MOD`, `equipamentos.js: podeEditarTempo`). Contas existentes: desligada.
- Servidor (`intervencoes.py`): `_eq_duracao(d)` lê `duracaoH` + `duracaoM` (minutos 0–59, horas até 1 ano em total; aceita o antigo `duracaoMin`); `_exigir_tempo(u, d)` devolve segundos e dá 403 sem a permissão, 400 se < 1 min. Usada em registar (corretiva já feita), concluir e editar. Sem duração indicada, concluir usa o cronómetro (mín. 1 min) e editar mantém o valor.
- Cliente: `eqDurCampos(prefixo, secs, rótulo)` e `eqLerDur(prefixo, soAlterado)` em `equipamentos.js`; janelas Folha de manutenção (`tempo`), Editar intervenção (`duracaoCampo`) e Intervenção Corretiva (`duracao`, `notaTempo`). Ao concluir/editar só se envia a duração se os campos foram alterados.

### 8.6.87 Soldadura: gráfico do painel clicável (2026.38.24)

- `sol-base.js`: o cálculo do mês passou para `solMesVenc(x, ref)` (0 = em atraso, 1..12 = meses; usado pelo gráfico e pelo filtro), `solNomeMes(k, ref)` e `solGcol(...)` (barra = `<button class="sol-gcol" data-sol="grfIr" data-t="e|i" data-m="0..12">` quando tem valor). `solA.grfIr` abre `sol_ce`/`pr` com `LP.est.sol_pr.f = {vt, vm}`.
- `sol-lista.js`: a LP `sol_pr` ganhou os filtros `vt` (tipo) e `vm` (mês). CSS: `button.sol-gcol` (hover/foco).

### 8.6.86 Documental: testes; ficheiros divididos (2026.38.23)

- `tests/testar.py`: bloco «Documental: normas e requisitos» (criar/duplicado 409/inválido 400/403 sem permissão, requisitos CRUD com mudança de id, `GET /api/normas`, apagar e restaurar pela Reciclagem).
- `static/comum/js/definicoes.js` → `definicoes-copias.js` (Cópias e Atualização); `static/nucleo/js/ajuda.js` → `ajuda-topicos.js` (carrega antes) e `ajuda-guia.js` (carrega depois); ordem em `static/index.html`.
- `sgq/comum/rotas.py` → `rotas_escrita.py` (classe `ComumRotasEscrita` com PUT/POST/DELETE; `ComumRotas` herda dela).

### 8.6.85 Máquinas: custos, listas padrão, designer dividido (2026.38.22)

- Relatório da máquina (`equip-janelas.js`): `eqRelCustos` busca `/api/equip/consumo?agrupar=material&eq=ID&de&ate` e guarda em `EQS.rcc`; `eqRelMateriais` desenha o resumo e a tabela com custos (sem acesso aos relatórios de consumo, cai para a tabela só com quantidades).
- `equipamentos.js`: `LP` `eq_reg` (Registo de tempos, `periodo` com abertura em hoje via `EQS.regIni`) e `eq_tmp` (nova sub-aba `tmp`, uma linha por equipamento e ano). O modelo `maquinas/registo` foi removido.
- `equip-relatorios.js`: `rptLpGarantir(mod)` cria a LP `rpt_<mod>` na primeira vez (partilhada por Máquinas, Documental, RMM e Soldadura).
- Ficam como estavam: Movimentos de stock (paginação no servidor, pode ter milhares de linhas), Matriz (grelha), tabelas de janelas/impressão/histórico de alterações.
- QR por equipamento já existia (`qr-ligacao.js`, botão «▦ QR» na ficha, etiquetas e leitor): nada a fazer.
- `equip-designer.js` dividido em `equip-designer.js`, `equip-designer-imagens.js`, `equip-designer-eventos.js` (carregam por esta ordem em `index.html`).

## Gerar o pacote de atualização para o servidor

Depois de testar tudo no ambiente de teste, dê duplo clique em **gerar-atualizacao.bat** (na pasta do programa). Ele cria
`atualizacoes-geradas\atualizacao-<versão>.zip` só com o código (`sgq`, `static`, `docs` e os ficheiros da raiz), sem `dados`,
`config.ini`, `tests` nem caches. Envie esse .zip no servidor, em Configurações › Manutenção › Atualização.

### 8.7 Manutenção › Geral (só suporte)
- **Saúde do sistema**: versão e tempo ligado, último backup (vermelho se passar de 7 dias), espaço livre em disco, tamanho da base de dados e ligações em uso, e erros desde ontem.
- **Conservação de dados antigos**: por quanto tempo se guardam a auditoria (36 meses por omissão), a Reciclagem (30 dias) e a fila de e-mail (30 dias). 0 na auditoria e na Reciclagem = nunca apagar. A limpeza corre sozinha, de 10 em 10 minutos, e a apagada fica registada na Auditoria.
- Os códigos que aparecem no registo do servidor (`SGQ-PORTA`, `SGQ-BD`…) estão explicados em `docs/se-nao-abre.md`.


### Ecrã inicial em módulos e menu lateral
- `static/capa/js/capa.js` desenha a grelha de módulos (lista `CARTOES`: nome, ícone, cor e a secção que abre; os nomes vêm de `textos.js`). Para ligar um módulo novo basta pôr a chave da secção no fim da sua linha (e criar a secção em `SECOES`, `SEC_TABS` e nas permissões). Os módulos com `null` só têm o desenho e não abrem nada.
- A cor do menu, a cor do botão ativo e a foto de fundo do ecrã inicial escolhem-se em Configurações › Aparência (`menuCor`, `menuDestaque` e `/api/fundo`; a foto fica na tabela `meta`, chaves `fundo_img`, `fundo_mime`, `fundo_v`).
- `static/nucleo/js/lateral.js` desenha o menu lateral (Início, Favoritos, Configurações e a ligação ao MIRA, cujo endereço está na constante `MIRA_URL`), os ícones (`ICONES`/`ic()`) e os favoritos (guardados no navegador, por utilizador).
