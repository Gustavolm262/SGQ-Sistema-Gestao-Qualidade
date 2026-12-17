# Ambiente (ISO 14001) — CSS

Estilos deste módulo (só as regras das classes que ele usa). A base partilhada (variáveis de cor, botões, tabelas, janelas, formulários, ecrãs pequenos) está em [`../../nucleo/css/`](../../nucleo/css/README.md).

| Ficheiro | O que contém |
|---|---|
| `ambiente.css` | Ambiente (ISO 14001) — estilos do módulo (ainda vazio). Use classes com o prefixo «ambiente-» para não chocar com os outros módulos. |

Os ficheiros são ligados no `static/index.html` (`<link rel="stylesheet">`), pela ordem: núcleo, comum, capa, documental, maquinas, rmm, nc. Este módulo ainda não está ligado: quando começar a usá-lo, acrescente `<link rel="stylesheet" href="ambiente/css/ambiente.css">` ao `index.html`.
