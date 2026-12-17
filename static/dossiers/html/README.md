# Dossiers — modelos HTML

`dossiers.html` tem vários modelos separados por `<!--# nome -->`, usados com `modelo('dossiers/<nome>', {…})`: `pagina` (moldura de cada aba), `editor` (ficha de um dossier),
`novo` (janela de dossier novo ou de nova revisão) e `indice` (o índice trilingue, comum à ficha e ao modelo da Administração).
Os marcadores (`{{x}}` escapado, `{{{x}}}` HTML pronto) estão descritos em cada modelo e têm de coincidir com o que o JavaScript passa.
