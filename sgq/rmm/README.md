# RMM

RMM (recursos de monitorização e medição): os RMMs, as verificações (calibrações), critérios de aceitação, padrões, plano de verificação, avisos e importação de Excel. Tabelas no schema `rmm`. Nos ecrãs diz-se «RMM» e «verificação»; no código e na base de dados mantêm-se os nomes `equipamentos` e `calibracoes`.

| Ficheiro | O que contém |
|---|---|
| `esquema.py` | Tabelas `rmm_tipos`, `rmm_criterios`, `rmm_equipamentos`, `rmm_calibracoes`, `rmm_leituras`, `rmm_movimentos`, `rmm_ficheiros`, `rmm_grupos`, `rmm_familias` e `rmm_fotos`. |
| `calculo.py` | Regras de cálculo sem base de dados: erro e resultado das leituras, resultado global (Aprovado, Não aprovado, Incompleto), próxima data e estado da verificação (Em dia, A vencer, Urgente, Vencido, Não conforme, Sem verificação, Sem periodicidade, Fora de serviço, Não sujeito). O servidor volta a calcular ao guardar. |
| `dados.py` | Leitura e gravação: RMMs (detentor = pessoa, foto, edição em lote), movimentos, tipos, critérios com versões e padrões, verificações (rascunho, concluir, anular, apagar rascunho), resumo do Painel (inclui rascunhos e padrões em risco), histórico e definições. |
| `reciclagem.py` | Reciclagem do RMM: guarda antes de apagar (RMM com foto, anexos e movimentos; rascunho de verificação com leituras e anexos; anexo, foto, tipo, família e grupo), restaura e mostra o conteúdo em «Ver». Os ecrãs são os da Reciclagem comum (`comum/registos/lixeira.py`). |
| `relatorio.py` | Dados dos dois pipelines (RMMs e verificações) para o desenhador de relatórios e etiquetas, e os modelos iniciais (etiqueta «CALIBRADO», plano de verificações e lista de RMMs). |
| `ficha_pdf.py` | Ficha do RMM em PDF: dados, situação da verificação, verificações realizadas, ficheiros e movimentos (usa o escritor de PDF do núcleo). |
| `saidas.py` | Resumo diário e avisos nas Notificações (ciclo diário a partir das 07:00), calendário `.ics` e exportações em CSV. |
| `excel.py` | Importação de Excel por tabela (RMMs, verificações, critérios, tipos): leitura, pré-visualização, validação, gravação e campos dos modelos. |
| `legado.py` | Ligação dos detentores/executantes (texto) às Pessoas e limpeza total dos dados do RMM. |
| `permissoes.py` | Quem pode anular verificações, forçar um padrão fora de validade, remover ficheiros e apagar RMMs. |
| `rotas.py` | `RmmRotas`: todas as rotas `/api/rmm/...`. |

Permissões (Configurações › Utilizadores/Perfis): módulos `rmm` (RMMs e verificações), `rmmcr` (critérios e tipos), `rmmadm` (administração) e a opção extra `rmmAnular`. Auditoria: ações `rmm_*`.

O ecrã está em [`static/rmm/`](../../static/rmm/js/README.md). O padrão usado numa verificação externa é um RMM «padrão» (campo `e_padrao`); a verificação de um padrão assume por omissão o modo Externa.
