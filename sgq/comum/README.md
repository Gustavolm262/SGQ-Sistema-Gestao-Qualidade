# Comum

Funcionalidades partilhadas por todos os módulos (schema «comum»): utilizadores, permissões, pessoas, áreas, setores, Reciclagem, auditoria, e-mail, importação e relatórios.

## Estrutura

`esquema.py`, `rotas.py`, `rotas_escrita.py` e `__init__.py` ficam na raiz; o resto está em subpastas por assunto (cada uma com a sua descrição no `__init__.py`):

| Pasta | O que contém |
|---|---|
| `acesso/` | utilizadores, perfis, permissões, sessões, segurança (palavras-passe) e manutenção |
| `cadastros/` | pessoas, setores, áreas, listas configuráveis, famílias/grupos |
| `entrada_dados/` | importar, importacao (Excel/CSV) |
| `registos/` | auditoria, lixeira (Reciclagem), revisão pela gestão |
| `saidas/` | relatórios/etiquetas e biblioteca de imagens |
| `personalizacao/` | aparência, preferências, cenários de colunas |
| `avisos/` | notificações e e-mail |

Importar assim: `from sgq.comum.cadastros.pessoas import ...`.
