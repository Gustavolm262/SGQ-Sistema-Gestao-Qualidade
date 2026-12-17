# Dossiers (servidor)

| Ficheiro | O que contém |
|---|---|
| `esquema.py` | Esquema `dossiers`: `dos_dossiers` (índice em JSON) e `dos_ficheiros` (documentos, BLOB). |
| `dados.py` | Modelo de índice, numeração (capítulo, item, subitem), ficha e lista. |
| `registos.py` | Criar (com cópia de revisão), guardar (controlo de versão, validação do índice), anexar (só PDF/JPG/PNG, confere o conteúdo), mover, remover, apagar, modelo. |
| `pdf.py` | Gerador do PDF único (capa, índice, separadores, documentos juntos com `pypdf` e `Pillow`). |
| `permissoes.py` | `dos`, `dosadm`, `dosCriar`, `dosApagar`, `dosExportar`. |
| `rotas.py` | `/api/dos/...` |
| `modelo_inicial.json`, `assets/` | Índice trilingue inicial, logótipo e imagem da capa. |
