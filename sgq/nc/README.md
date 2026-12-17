# Não Conformidades e Ações (NC)

Não conformidades, reclamações (de clientes e a fornecedores), ações de melhoria e alterações de obra: registos com fases, causas, ações, eficácia, fecho e custos. Tabelas no schema `nc`. A chave de secção nas permissões e no ecrã inicial é `nc`.

| Ficheiro | O que contém |
|---|---|
| `esquema.py` | Tabelas `nc_tipos`, `nc_listas`, `nc_campos`, `nc_campo_tipos`, `nc_registos`, `nc_registo_dep`, `nc_causas`, `nc_acoes`, `nc_historico`. Campos criados pela pessoa ficam em `extras` (JSON) de cada registo/causa/ação. |
| `constantes.py` | Fases (secções), categorias dos tipos, tipos e listas de arranque, decisões de eficácia e os campos do programa (chave, rótulo, tipo, fase, em que categorias aparecem, obrigatório). É daqui que se semeia a configuração. |
| `calculo.py` | Estado de cada ação (Aberta, Atrasada, Concluída no prazo/fora do prazo) e do registo (Aberta, Atrasada, Fechada, Fechada fora do prazo, Histórico), custo total, dias, «pronto a fechar». Toda a regra de atrasos está aqui. |
| `configuracao.py` | Tipos, listas e campos: semear no primeiro arranque, ler e gravar (valida tudo antes de gravar; renomear um tipo atualiza os registos; tipos em uso não se apagam; campos do programa não se apagam; campos novos `x_…`). |
| `registos.py` | Ler, criar e gravar registos (com causas, ações e departamentos), histórico por registo, resumo para o ecrã inicial, concluir ação, fechar e arquivar. |
| `importar.py` | Importação com pré-visualização: Excel do controlo de registos (3 folhas), cópia do programa anterior (`.sqlite`) e `.json`. Cria tipos e opções em falta, corrige datas impossíveis e ajusta decisões de eficácia fora do padrão. |
| `dados_iniciais.json` | Os registos do programa anterior (205), importados sozinhos na primeira vez que o módulo arranca vazio (`importar.carregar_dados_iniciais`, marcada em `meta` para não repetir). |
| `permissoes.py` | Quem fecha/arquiva (`ncfec`) e quem importa (`ncImportar`). |
| `rotas.py` | `NcRotas`: todas as rotas `/api/nc/...`. |

Permissões (Configurações › Utilizadores/Perfis): módulos `nc` (registos, causas, ações, custos), `ncfec` (fases Eficácia e Fecho, fechar e arquivar), `nccfg` (configuração: tipos, listas e campos) e a opção extra `ncImportar` (exige `nc` em «Pode editar»). Sem `ncfec`, o servidor ignora o que vier nas fases Eficácia e Fecho mesmo que o pedido as traga.

Como acrescentar um campo do programa: ponha-o em `constantes.CAMPOS` e, se for coluna própria, em `registos.REG`/`CAUSA`/`ACAO` e no `esquema.py` (`NOVAS_COLUNAS` para bases existentes). Campos que a própria pessoa cria em Configuração não precisam de código.
