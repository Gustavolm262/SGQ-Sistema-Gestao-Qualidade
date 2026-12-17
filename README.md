<div align="center">

# SGQ — Sistema de Gestão da Qualidade

**Plataforma web multiutilizador para gestão da qualidade numa fábrica de estruturas metálicas: documentos, não conformidades, máquinas, instrumentos de medição, soldadura, auditorias e orçamentos num só sistema.**

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-sem%20frameworks-F7DF1E?logo=javascript&logoColor=black)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?logo=css3&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-pronto-2496ED?logo=docker&logoColor=white)
![Testes](https://img.shields.io/badge/testes-API%20%2B%20Playwright-2EAD33?logo=playwright&logoColor=white)

**Em produção · ~50 utilizadores diários · computadores e tablets no chão de fábrica**

![Tela inicial do SGQ](docs/screenshots/01-inicio.png)

</div>

> ⚠️ **Versão de demonstração.** Os dados, nomes, imagens e valores deste repositório são fictícios. Nenhuma informação real da empresa onde o SGQ está em produção foi incluída.

---

## 📌 Sobre o projeto

Numa fábrica de estruturas metálicas certificada (ISO 9001 e EN 1090), o controle da qualidade estava espalhado por planilhas, papéis e programas isolados. Ninguém sabia ao certo quais documentos estavam em vigor, quais instrumentos precisavam de verificação, quando vencia o certificado de cada soldador ou quem era o responsável por cada tarefa.

Desenvolvi o SGQ **do zero**, do levantamento de requisitos com os utilizadores à instalação no servidor. Hoje está **em produção**, usado diariamente por cerca de **50 pessoas**.

| Antes | Com o SGQ |
|---|---|
| Documentos em pastas e versões soltas | Gestão documental centralizada, com versões e histórico |
| Planilhas separadas por área | Um sistema único, com módulos ligados entre si |
| Prazos de verificações e certificados esquecidos | Alertas e notificações automáticas antes de cada prazo |
| Sem rastreio de quem alterou o quê | Auditoria completa de cada alteração |
| Um computador com acesso | Sistema em rede, multiutilizador, também em tablets |

---

## 🧩 Módulos

| Módulo | O que faz |
|---|---|
| 📄 **Gestão documental** | Documentos e versões, normas e requisitos, matriz de conformidade, tarefas e planeamento em calendário |
| ⚠️ **Não conformidades** | Registo, análise de causas, ações, verificação da eficácia, fecho e custos |
| ⚙️ **Máquinas** | Equipamentos, manutenções preventivas e corretivas com contagem de tempo, materiais, stock, fornecedores e consumos |
| 📏 **RMM** | Instrumentos de medição: verificações, critérios, padrões, certificados, etiquetas e códigos QR |
| 🔥 **Soldadura** | Certificados de soldadores, validades e revalidações, EPS, habilitações e alertas |
| 🔍 **Auditorias** | Programa de auditorias internas e externas, constatações e acompanhamento |
| 💶 **Orçamentação** | Orçamentos de fabrico e montagem de estruturas metálicas, com cálculo de custos e proposta em PDF |
| 📁 **Dossiers** | Dossier de qualidade de cada obra, gerado em PDF |
| 🎯 **Gestão estratégica** | Processos, indicadores, objetivos e revisão pela gestão |

Cada módulo abre num painel com os indicadores do dia, nas cores verde, âmbar e vermelho:

![Painel do módulo Máquinas](docs/screenshots/02-painel-modulo.png)

---

## ✨ Destaques

**Planeamento e prazos**
- Vista em calendário ou lista, com navegação por mês
- Tarefas periódicas criadas automaticamente (mensal, trimestral, semestral, anual); se a data cair num fim de semana, passa para a segunda-feira seguinte
- Notificações ao responsável 1 semana e 2 dias antes de cada prazo, e por e-mail quando configurado

![Planeamento em calendário](docs/screenshots/04-calendario.png)

**Listas pensadas para muitos registos**, com o mesmo padrão em todo o sistema: filtros em abas com contagem, pesquisa, escolha de colunas, exportação para Excel/PDF, ordenação, seleção múltipla e paginação sempre visível.

![Lista de RMM](docs/screenshots/03-lista-rmm.png)

**Segurança e rastreabilidade**
- Login com perfis e permissões detalhadas por módulo
- Auditoria que regista o autor e o conteúdo de cada alteração
- **Reciclagem:** nada se apaga de vez; os registos podem ser restaurados

| Perfis e permissões | Auditoria de alterações |
|---|---|
| ![Perfis e permissões](docs/screenshots/05-permissoes.png) | ![Auditoria](docs/screenshots/06-auditoria.png) |

**Operação sem dor de cabeça**
- Cópia de segurança diária automática (pg_dump), mais uma segunda cópia para fora do servidor
- Atualização guiada pelo próprio sistema, com pacotes gerados automaticamente
- Instalação num só passo no Windows (corre como serviço, em segundo plano), Docker ou systemd em Linux
- Migração de SQLite para PostgreSQL incluída

---

## 🏗️ Arquitetura

```mermaid
flowchart LR
    A["💻 Computadores"] -->|HTTP| S
    B["📱 Tablets"] -->|HTTP| S
    S["🐍 Servidor Python<br/>biblioteca padrão + psycopg"] --> D[("🐘 PostgreSQL 16")]
    S --> F["🌐 Site<br/>HTML · CSS · JavaScript puro"]
    D --> K["💾 Cópias diárias<br/>pg_dump"]
```

- **Servidor:** Python apenas com a biblioteca padrão e `psycopg`, sem frameworks
- **Base de dados:** PostgreSQL, com um esquema por módulo
- **Site:** HTML, CSS e JavaScript puro, sem frameworks nem build
- **Organização:** uma pasta por módulo no servidor (`sgq/`) e no site (`static/`), cada uma com o seu `README.md`

```
server.py        Ponto de arranque
sgq/             Servidor, dividido por módulos (nucleo, comum, documental, nc, maquinas, rmm, soldadura…)
static/          O site: uma pasta por módulo, com html/, css/ e js/
docs/            Guias (atualizar, restaurar cópia, mudar de servidor…) e mapa do programa
tests/           Testes automáticos da API e dos ecrãs
```

---

## 🚀 Como executar

### Opção A: Docker

```bash
export SGI_BD_SENHA='uma-senha-forte'
docker compose up -d --build
docker compose exec sgi python server.py --criar-admin NOME
```

Abra `http://localhost:8080`.

### Opção B: manual

Requisitos: Python 3 e PostgreSQL 16.

```bash
pip install -r requirements.txt
cp config.exemplo.ini config.ini     # ajuste a secção [banco]
python server.py --criar-admin NOME  # cria o primeiro administrador
python server.py                     # abre em http://localhost:8080
```

No Windows, `instalar.bat` faz a instalação num só passo.

---

## ✅ Testes

Os testes correm sempre num PostgreSQL real, numa base descartável criada e apagada pelo próprio teste:

```bash
python tests/testar.py         # API
python tests/testar_telas.py   # ecrãs no navegador (Playwright)
```

As duas suítes correm antes de cada entrega.

---

## 🔢 Versionamento

Formato **ano.entrega.release** (ex.: `2026.49.1`): a entrega sobe com mudanças de fundo, a release com cada correção ou melhoria. O histórico completo está no [LEIA-ME.md](LEIA-ME.md).

---

## 👨‍💻 Autor

**Gustavo Líneker**: desenvolvimento completo, do levantamento de requisitos à base de dados, servidor, site, testes, instalação e suporte aos utilizadores.

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Gustavo%20Líneker-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/gustavo-l%C3%ADneker-521bab28a)
[![Email](https://img.shields.io/badge/Email-glineker262%40gmail.com-D14836?logo=gmail&logoColor=white)](mailto:glineker262@gmail.com)

Desenvolvido com o apoio de ferramentas de IA, com todo o código revisto, testado e validado por mim.
