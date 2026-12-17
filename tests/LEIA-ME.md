# Testes automáticos

Correm sempre em PostgreSQL, numa base descartável criada e apagada pelo próprio teste.

    python tests/testar.py
    python tests/testar.py --pg postgresql://utilizador:senha@servidor/postgres

Também aceita a variável `SGQ_TESTE_PG`. Precisa do `psql` no PATH. Código de saída 0 = tudo certo.
Corra antes de cada entrega. Cobre: arranque/login, pessoas e lote, RMM (equipamento, lote, verificação com certificado),
Máquinas (materiais e lote), relatórios (pipes de impressão) e auditoria.
