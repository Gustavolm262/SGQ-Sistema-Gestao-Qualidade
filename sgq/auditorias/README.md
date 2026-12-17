# Auditorias (servidor)

| Ficheiro | O que contém |
|---|---|
| `esquema.py` | Esquema `auditorias` e tabelas `aut_*`. |
| `entidades.py` | Descrição de cada entidade (programa, constatações, eficácia, documentos, lacunas, roteiro, requisitos, fontes): campos, tipos, obrigatórios. |
| `dados.py` | Leitura, estados calculados (prazos, eficácia), ligações, indicadores, alertas, textos, configuração, carga inicial (`semente.json`) e migração. |
| `registos.py` | Criar, alterar e apagar genéricos (validação pelas entidades; versão; histórico; fechar e reabrir; textos; configuração dos avisos). |
| `permissoes.py` | `aut`, `autrel`, `autadm`, `autCriar`, `autApagar`, `autExportar`. |
| `anexos.py` | Anexos (evidências) de auditorias, constatações e eficácia; apagar usa a Reciclagem. |
| `saidas.py` | Avisos (resumo semanal e por responsável) e PDF do Resumo. |
| `relatorio.py` | Dados dos 4 pipelines de relatórios e os 3 modelos iniciais. |
| `rotas.py` | `/api/aut/dados`, `/api/aut/<entidade>[/id]`, fechar/reabrir constatações, histórico, anexos, PDF, avisos e textos. |
| `semente.json` | Dados do programa 2025-2027. |
