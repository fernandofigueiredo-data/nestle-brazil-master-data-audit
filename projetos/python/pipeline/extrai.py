"""Extrai os produtos do Brasil do dump Parquet do Open Food Facts para CSVs planos.

Uso:
    uv run python projetos/python/pipeline/extrai.py data/raw/food.parquet --snapshot 2026-11-23

Gera em data/processed/<snapshot>/: produto.csv, produto_marca.csv, produto_tag.csv,
produto_nutriente.csv. Também guarda o recorte da América Latina em
data/raw/off_latam_<snapshot>.parquet, para o capítulo opcional e para reprocessar sem o dump.
"""

import argparse
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parents[3]  # projetos/python/pipeline → raiz
PAISES_LATAM = [
    "en:brazil", "en:mexico", "en:chile", "en:argentina", "en:colombia",
    "en:peru", "en:ecuador", "en:uruguay", "en:paraguay",
]
COLUNAS = """
    code, lang, brands, brands_tags, countries_tags, categories_tags, product_name,
    ingredients_text, ingredients_n, quantity, product_quantity, product_quantity_unit,
    serving_size, nutrition_data_per, nutriments, nutriscore_grade, nova_group,
    states_tags, data_quality_errors_tags, data_quality_warnings_tags, owner,
    rev, created_t, last_modified_t, obsolete, scans_n, unique_scans_n
"""


def recorta_latam(con, dump: Path, destino: Path) -> None:
    lista = ", ".join(f"'{p}'" for p in PAISES_LATAM)
    con.sql(f"""
        COPY (SELECT {COLUNAS} FROM read_parquet('{dump}')
              WHERE list_has_any(countries_tags, [{lista}]))
        TO '{destino}' (FORMAT parquet)
    """)


def exporta_brasil(con, latam: Path, saida: Path) -> dict[str, int]:
    con.sql(f"""
        CREATE OR REPLACE TEMP TABLE br AS
        SELECT * FROM read_parquet('{latam}')
        WHERE list_has(countries_tags, 'en:brazil')
    """)

    # Nome: o do idioma principal; senão português; senão o primeiro preenchido.
    produto = """
        SELECT code,
               coalesce(
                 nullif(trim(list_filter(product_name, lambda x: x.lang = 'main')[1].text), ''),
                 nullif(trim(list_filter(product_name, lambda x: x.lang = 'pt')[1].text), ''),
                 nullif(trim(list_filter(product_name, lambda x: trim(x.text) <> '')[1].text), '')
               ) AS nome,
               lang, brands, quantity, product_quantity, product_quantity_unit, serving_size,
               nutrition_data_per, nutriscore_grade, nova_group, ingredients_n,
               len(list_filter(ingredients_text, lambda x: trim(x.text) <> '')) > 0 AS tem_ingredientes,
               scans_n, unique_scans_n, rev, created_t, last_modified_t, obsolete, owner
        FROM br
    """
    # O dump mistura "nescafe" e "xx:Nesfit": tira o prefixo de idioma e normaliza
    # como o OFF faz com as tags (minúsculas, sem acento, hífen no lugar do resto).
    marca = """
        SELECT code, min(ordem) AS ordem, marca_tag FROM (
            SELECT code, ordem,
                   trim(regexp_replace(lower(strip_accents(regexp_replace(tag, '^[a-z]{2}:', ''))),
                                       '[^a-z0-9]+', '-', 'g'), '-') AS marca_tag
            FROM (SELECT code, unnest(brands_tags) AS tag,
                         generate_subscripts(brands_tags, 1) AS ordem FROM br)
        )
        WHERE marca_tag <> ''
        GROUP BY code, marca_tag
    """
    tag = """
        SELECT code, tipo, ordem, valor FROM (
            SELECT code, 'pais' tipo, generate_subscripts(countries_tags, 1) ordem, unnest(countries_tags) valor FROM br
            UNION ALL
            SELECT code, 'categoria', generate_subscripts(categories_tags, 1), unnest(categories_tags) FROM br
            UNION ALL
            SELECT code, 'estado', generate_subscripts(states_tags, 1), unnest(states_tags) FROM br
            UNION ALL
            SELECT code, 'erro_off', generate_subscripts(data_quality_errors_tags, 1), unnest(data_quality_errors_tags) FROM br
            UNION ALL
            SELECT code, 'aviso_off', generate_subscripts(data_quality_warnings_tags, 1), unnest(data_quality_warnings_tags) FROM br
        )
        UNION ALL
        -- Idiomas em que o nome está preenchido (R11). O campo "lang" do OFF não serve:
        -- marca "en" em produtos com nome em português.
        SELECT code, 'nome_idioma', ordem, n.lang FROM (
            SELECT code, unnest(product_name) AS n, generate_subscripts(product_name, 1) AS ordem FROM br
        )
        WHERE n.lang <> 'main' AND trim(n.text) <> ''
    """
    # Valores "como vendido" (Art. 19 da RDC 429): coluna 100g, não prepared_100g.
    nutriente = """
        SELECT code, n.name AS nutriente, n."100g" AS valor_100, n.unit AS unidade
        FROM (SELECT code, unnest(nutriments) AS n FROM br)
        WHERE n."100g" IS NOT NULL
    """

    saida.mkdir(parents=True, exist_ok=True)
    contagens = {}
    for nome, sql in [("produto", produto), ("produto_marca", marca),
                      ("produto_tag", tag), ("produto_nutriente", nutriente)]:
        arquivo = saida / f"{nome}.csv"
        con.sql(f"COPY ({sql}) TO '{arquivo}' (HEADER, DELIMITER ',')")
        contagens[nome] = con.execute(f"SELECT count(*) FROM read_csv('{arquivo}')").fetchall()[0][0]
    return contagens


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("dump", type=Path, help="food.parquet do Open Food Facts")
    parser.add_argument("--snapshot", required=True, help="data do snapshot, AAAA-MM-DD")
    args = parser.parse_args()

    con = duckdb.connect()
    latam = RAIZ / "data" / "raw" / f"off_latam_{args.snapshot}.parquet"
    if not latam.exists():
        recorta_latam(con, args.dump.resolve(), latam)
    contagens = exporta_brasil(con, latam, RAIZ / "data" / "processed" / args.snapshot)
    for nome, n in contagens.items():
        print(f"{nome:20s} {n:>9,}")


if __name__ == "__main__":
    main()
