"""Semana 0: recorta a América Latina do dump do OFF.

Uso: uv run python projetos/python/viabilidade/extrai_off.py <food.parquet> <saida.parquet>
"""
import sys, time, duckdb
url, out = sys.argv[1], sys.argv[2]
t = time.time()
c = duckdb.connect()
c.sql("INSTALL httpfs; LOAD httpfs; SET http_timeout=600000;")
c.sql(f"""
COPY (
  SELECT code, brands, brands_tags, countries_tags, categories_tags, product_name,
         quantity, product_quantity, product_quantity_unit, serving_size, nutrition_data_per,
         nutriments, nutriscore_grade, nova_group, completeness, complete, states_tags,
         data_quality_errors_tags, data_quality_warnings_tags, data_sources_tags, owner,
         rev, created_t, last_modified_t, obsolete, scans_n, unique_scans_n
  FROM '{url}'
  WHERE list_has_any(countries_tags, ['en:brazil','en:mexico','en:chile','en:argentina','en:colombia','en:peru','en:ecuador','en:uruguay','en:paraguay'])
) TO '{out}' (FORMAT parquet)
""")
print("ok", round(time.time()-t), "s")
print(c.sql(f"SELECT count(*) FROM '{out}'").fetchall())
