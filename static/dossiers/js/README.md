# Dossiers — JavaScript

| Ficheiro | O que contém |
|---|---|
| `dossiers.js` | Estado (`dosS`), permissões, carregamento, lista de dossiers (lista padrão), novo dossier/nova revisão, ficha (identificação e gravação em fila) e Administração (modelo de índice e Reciclagem). |
| `dos-indice.js` | O índice trilingue (capítulos e itens: ligar/desligar, mover, nível, apagar), os documentos de cada item (carregar, ordenar, remover) e o botão «Gerar PDF». |

Convenção: tudo começa por `dos` (`dosS` estado, `dosA` ações `[data-dos]`, `dosC` escolhas `[data-dosc]`).
O PDF é gerado no servidor (`sgq/dossiers/pdf.py`); aqui só se pede e se descarrega.
