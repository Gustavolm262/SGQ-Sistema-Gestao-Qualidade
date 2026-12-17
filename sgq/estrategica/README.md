# Gestão Estratégica — servidor

Indicadores da qualidade, dados de base, riscos e oportunidades (SWOT/MIAR), revisão pela gestão e avisos. Esquema PostgreSQL `estrategica` (tabelas `ge_*`).

| Ficheiro | O que contém |
|---|---|
| `esquema.py` | Tabelas: `ge_processos`, `ge_indicadores`, `ge_resultados`, `ge_dados_def`, `ge_dados`, `ge_objetivos`, `ge_itens`, `ge_revisao` |
| `dados_iniciais.json` | Carga inicial (30 indicadores, 7 processos, 7 objetivos, 48 dados de base, 61 itens, histórico 2023–2026) |
| `calculo.py` | Funções puras: resultado de cada mês (fórmulas r/m/a/s/v/c/h), média anual, estado, tendência (anual e dos últimos meses), semáforo, eficácia, nível |
| `base.py` | Constantes (quadrantes, periodicidades, campos da revisão), anos, ajudas de texto e de pessoas |
| `dados.py` | Leitura (payload `/api/ge/dados`), configuração dos avisos, ligação às Pessoas, carga inicial |
| `registos.py` | Gravações (resultados e a verificação de valores fora do normal, dados de base, riscos, revisão, indicadores, processos, objetivos, anexos, fecho do ano) com auditoria e Reciclagem |
| `saidas.py` | Avisos (resumo e ciclo diário, incluindo resultados por lançar) e PDFs (revisão pela gestão e Painel) |
| `permissoes.py` | Opções «criar» e «apagar» |
| `historico.py` | Histórico de alterações dos indicadores (metas, cálculos, responsável…) |
| `relatorio.py` | Dados dos relatórios (indicadores, objetivos, riscos) e os 4 modelos iniciais |
| `rotas.py` | Rotas `/api/ge/…` |

Permissões: módulos `ge` (indicadores, dados e riscos), `gerev` (revisão) e `geadm` (administração); opções `geCriar`, `geApagar`, `geExportar`, `geDadosTodos`.
