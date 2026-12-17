# Auditorias — modelos HTML

`auditorias.html` tem vários modelos separados por `<!--# nome -->`, usados com `modelo('auditorias/<nome>', {…})`:
`pagina` (moldura de cada aba), `painel` (Resumo), `form` (janela de um registo), `extra` e `anexos` (fecho, anexos e histórico na janela), `fechar` e `reabrir` (constatações), `nota`, `matriz` (documentos obrigatórios por ano), `roteiro`, `admin`, `avisos`, `resumo-dia` e `textos` (Administração).
Cada modelo diz no comentário os marcadores que espera (`{{x}}` escapado, `{{{x}}}` HTML pronto): têm de coincidir com o que o JavaScript passa.
