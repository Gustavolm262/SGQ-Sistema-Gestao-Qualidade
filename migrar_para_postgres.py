#!/usr/bin/env python3
"""Copia os dados de um ficheiro SQLite (sgi.db) para o PostgreSQL.

Uso:
    python3 migrar_para_postgres.py --sqlite dados/sgi.db --banco postgresql://sgi:SENHA@servidor:5432/sgi
(ou defina SGI_DATABASE_URL / config.ini em vez de --banco)

O banco PostgreSQL deve existir e estar VAZIO (os schemas comum/documental/maquinas/rmm e as tabelas são criados aqui).
Ids, anexos (BLOB) e datas são preservados.
"""
import argparse, os, sqlite3, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from sgq.nucleo import bd, config, esquema
from sgq.nucleo.constantes import DB


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sqlite", default=DB, help="ficheiro sgi.db de origem")
    ap.add_argument("--banco", default="", help="URL do PostgreSQL de destino")
    ap.add_argument("--forcar", action="store_true", help="copia mesmo que o destino já tenha dados (não recomendado)")
    a = ap.parse_args()

    url = a.banco or config.carregar(AQUI, []).get("banco_url", "")
    if not url:
        sys.exit("Indique o destino com --banco postgresql://utilizador:senha@servidor:5432/nome")
    if not os.path.exists(a.sqlite):
        sys.exit("Ficheiro de origem não encontrado: " + a.sqlite)

    bd.configurar(url)
    destino = bd.ligar(DB)
    esquema.criar_tudo(destino)   # só cria os schemas e as tabelas vazias (sem dados iniciais)
    destino.commit()

    origem = sqlite3.connect(a.sqlite)
    origem.row_factory = sqlite3.Row
    tabelas = [r[0] for r in origem.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]

    # ordem: as tabelas «pai» (referenciadas por chaves estrangeiras) primeiro
    deps = {t: {r[2] for r in origem.execute("PRAGMA foreign_key_list(%s)" % t) if r[2] != t} for t in tabelas}
    ordem = []
    while len(ordem) < len(tabelas):
        prontas = [t for t in tabelas if t not in ordem and deps[t] <= set(ordem)]
        if not prontas:
            prontas = [t for t in tabelas if t not in ordem]
        ordem += prontas
    tabelas = ordem

    if not a.forcar:
        for t in tabelas:
            if t in ("meta",):
                continue
            try:
                n = destino.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
            except Exception:
                destino.rollback()
                continue
            if n:
                sys.exit("O destino já tem dados em '%s'. Use um banco vazio (ou --forcar)." % t)

    total = 0
    with destino:
        for t in tabelas:
            cols_pg = set(destino.colunas(t))
            if not cols_pg:
                print("  (ignorada, não existe no destino): " + t)
                continue
            cols = [r[1] for r in origem.execute("PRAGMA table_info(%s)" % t) if r[1] in cols_pg]
            linhas = origem.execute("SELECT %s FROM %s" % (",".join(cols), t)).fetchall()
            destino.execute("DELETE FROM %s" % t) if a.forcar else None
            sql = "INSERT INTO %s(%s) VALUES(%s)" % (t, ",".join(cols), ",".join("?" * len(cols)))
            if t in bd.TABELAS_COM_ID:
                sql += " ON CONFLICT DO NOTHING"
            for l in linhas:
                destino.execute(sql, tuple(l))
            total += len(linhas)
            print("  %-26s %6d linhas" % (t, len(linhas)))
        destino.reiniciar_sequencias()
    destino.close()
    origem.close()
    print("Concluído: %d linhas copiadas para %s" % (total, config.banco_sem_senha(url)))


if __name__ == "__main__":
    main()
