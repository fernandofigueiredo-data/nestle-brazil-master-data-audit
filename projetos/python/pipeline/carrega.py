"""Carrega um snapshot extraído (data/processed/<snapshot>/) no Postgres e roda as regras.

Uso:
    uv run python projetos/python/pipeline/carrega.py --snapshot 2026-11-23 [--dump-modificado "2026-11-22T03:10:00Z"]

Conexão: variável DATABASE_URL, padrão postgresql://localhost:5433/off_nestle (scripts/db.sh).
"""

import argparse
import os
from pathlib import Path

import psycopg

RAIZ = Path(__file__).resolve().parents[3]  # projetos/python/pipeline → raiz
URL_PADRAO = "postgresql://localhost:5433/off_nestle"
CSVS = {
    "staging.produto": "produto.csv",
    "staging.produto_marca": "produto_marca.csv",
    "staging.produto_tag": "produto_tag.csv",
    "staging.produto_nutriente": "produto_nutriente.csv",
}


def copia_csv(cur, tabela: str, arquivo: Path) -> int:
    with open(arquivo, "rb") as f, cur.copy(f"COPY {tabela} FROM STDIN (FORMAT csv, HEADER)") as cp:
        while bloco := f.read(1 << 20):
            cp.write(bloco)
    return cur.rowcount


def roda_sql(cur, nome: str) -> None:
    cur.execute((RAIZ / "projetos" / "sql" / nome).read_text())


def confere(cur) -> None:
    texto = "\n".join(l for l in (RAIZ / "projetos" / "sql" / "90_conferencias.sql").read_text().splitlines()
                      if not l.lstrip().startswith("--"))
    for consulta in filter(str.strip, texto.split(";")):
        cur.execute(consulta)
        colunas = [c.name for c in cur.description]
        linhas = cur.fetchall()
        print("\n" + " | ".join(colunas))
        for linha in linhas:
            print(" | ".join(str(v) for v in linha))
        if "deve_ser_zero" in colunas and any(l[colunas.index("deve_ser_zero")] for l in linhas):
            raise SystemExit(f"conferência falhou: {linhas}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", required=True, help="AAAA-MM-DD")
    parser.add_argument("--dump-modificado", default="", help="Last-Modified do dump, se conhecido")
    args = parser.parse_args()

    pasta = RAIZ / "data" / "processed" / args.snapshot
    with psycopg.connect(os.environ.get("DATABASE_URL", URL_PADRAO)) as con, con.cursor() as cur:
        roda_sql(cur, "00_schema.sql")
        for tabela, arquivo in CSVS.items():
            print(f"{tabela:28s} {copia_csv(cur, tabela, pasta / arquivo):>9,}")
        print(f"{'staging.marca_grupo':28s} "
              f"{copia_csv(cur, 'staging.marca_grupo', RAIZ / 'data' / 'ref' / 'marcas_grupo.csv'):>9,}")

        cur.execute("SELECT set_config('off.snapshot', %s, false), "
                    "set_config('off.dump_modificado', %s, false)",
                    (args.snapshot, args.dump_modificado))
        roda_sql(cur, "10_staging_para_dw.sql")
        roda_sql(cur, "20_regras.sql")
        roda_sql(cur, "30_views.sql")
        confere(cur)
    print("\ncarga concluída")


if __name__ == "__main__":
    main()
