import sys, duckdb
c = duckdb.connect()
MARCAS = ["nestle","nescau","ninho","molico","moca","leite-moca","kitkat","kit-kat","garoto","nescafe","nescafe-dolce-gusto","dolce-gusto","nespresso","starbucks","maggi","nesfit","alpino","bono","passatempo","prestigio","chamyto","chambinho","neston","nestogeno","nan","sollys","galak","charge","sensacao","crunch","chandelle","negresco","tostines","calipso","baton","talento","serenata-do-amor","mucilon","farinha-lactea","purina","dog-chow","cat-chow","friskies","pro-plan","suflair","lollo","nature-s-heart","nestle-ninho","nestle-nescau","garoto-nestle","nestle-brasil","nestle-brasil-ltda","chocolates-garoto"]
L = "[" + ",".join(f"'{m}'" for m in MARCAS) + "]"
c.sql(f"""CREATE TABLE p AS SELECT *, list_transform(brands_tags, lambda x: regexp_replace(x, '^[a-z]{{2}}:', '')) marcas_norm FROM '{sys.argv[1]}'""")
c.sql(f"CREATE TABLE n AS SELECT *, list_has(countries_tags,'en:brazil') br, list_intersect(marcas_norm, {L}) mn FROM p WHERE len(list_intersect(marcas_norm, {L}))>0")
def q(t, s):
    print(f"\n## {t}"); c.sql(s).show(max_width=250, max_rows=60)
q("Contagem", "SELECT count(*) latam, count(*) FILTER (br) brasil FROM n")
q("Por país", """SELECT pais, count(*) n FROM (SELECT unnest(countries_tags) pais FROM n) WHERE pais IN ('en:brazil','en:mexico','en:chile','en:argentina','en:colombia','en:peru','en:ecuador','en:uruguay','en:paraguay') GROUP BY 1 ORDER BY 2 DESC""")
q("Marcas no Brasil", "SELECT m, count(*) n FROM (SELECT unnest(mn) m FROM n WHERE br) GROUP BY 1 ORDER BY 2 DESC LIMIT 30")
q("Qualidade Nestlé Brasil", """
SELECT count(*) n, round(median(completeness),2) completude_med,
 round(100*avg((len(nutriments)>0)::INT),1) pct_tem_nutrientes,
 round(100*avg((nutriscore_grade IN ('a','b','c','d','e'))::INT),1) pct_nutriscore,
 round(100*avg(list_has(states_tags,'en:categories-completed')::INT),1) pct_categoria,
 round(100*avg(list_has(states_tags,'en:ingredients-completed')::INT),1) pct_ingredientes,
 round(100*avg(list_has(states_tags,'en:quantity-completed')::INT),1) pct_quantidade,
 round(100*avg(list_has(states_tags,'en:nutrition-facts-completed')::INT),1) pct_tabela,
 round(100*avg((len(data_quality_errors_tags)>0)::INT),1) pct_erro_off,
 count(*) FILTER (owner LIKE 'org-%') do_fabricante,
 median(rev) rev_med, round(100*avg((rev<=1)::INT),1) pct_rev1,
 max(to_timestamp(last_modified_t))::DATE ultima_edicao
FROM n WHERE br""")
q("Mesmo indicador: concorrentes no Brasil", f"""
SELECT marcas_norm[1] marca, count(*) n, round(median(completeness),2) completude_med,
 round(100*avg(list_has(states_tags,'en:nutrition-facts-completed')::INT),1) pct_tabela,
 round(100*avg(list_has(states_tags,'en:categories-completed')::INT),1) pct_categoria,
 round(100*avg(list_has(states_tags,'en:ingredients-completed')::INT),1) pct_ingred
FROM p WHERE list_has(countries_tags,'en:brazil') AND marcas_norm[1] IN ('nestle','sadia','bauducco','seara','yoki','itambe','danone','lacta','piracanjuba','vigor','italac','camil','m-dias-branco','pepsico','unilever','mondelez','garoto')
GROUP BY 1 ORDER BY 2 DESC""")
q("Nutrientes Nestlé Brasil", "SELECT x.name, count(*) n FROM (SELECT unnest(nutriments) x FROM n WHERE br) WHERE x.name IN ('energy-kcal','fat','saturated-fat','carbohydrates','sugars','added-sugars','proteins','sodium','fiber','trans-fat') GROUP BY 1 ORDER BY 2 DESC")
q("Erros de qualidade OFF (Nestlé Brasil)", "SELECT e, count(*) n FROM (SELECT unnest(data_quality_errors_tags) e FROM n WHERE br) GROUP BY 1 ORDER BY 2 DESC LIMIT 12")
q("Alertas não-ecoscore (Nestlé Brasil)", "SELECT e, count(*) n FROM (SELECT unnest(data_quality_warnings_tags) e FROM n WHERE br) WHERE e NOT LIKE '%ecoscore%' AND e NOT LIKE '%environmental%' GROUP BY 1 ORDER BY 2 DESC LIMIT 15")
q("GTIN inválido Nestlé Brasil", """WITH g AS (SELECT lpad(code,14,'0') c FROM n WHERE br AND regexp_full_match(code,'\\d{8}|\\d{12,14}'))
SELECT count(*) testados, count(*) FILTER ((10 - list_sum(list_transform(range(13), lambda i: (ascii(c[i+1])-48) * CASE WHEN i%2=0 THEN 3 ELSE 1 END)) % 10) % 10 != ascii(c[14])-48) invalidos,
 count(*) FILTER (c[2:4] = '789') prefixo_brasil FROM g""")
q("Possíveis duplicados (mesmo nome normalizado)", """SELECT count(*) grupos, sum(k) produtos FROM (
 SELECT lower(trim(list_filter(product_name, lambda x: x.lang='main')[1].text)) nm, count(*) k FROM n WHERE br GROUP BY 1 HAVING count(*)>1 AND nm IS NOT NULL)""")
q("Categorias (Nestlé Brasil)", "SELECT categories_tags[-1] cat, count(*) n FROM n WHERE br GROUP BY 1 ORDER BY 2 DESC LIMIT 15")
q("Criação por ano (Nestlé Brasil)", "SELECT year(to_timestamp(created_t)) ano, count(*) n FROM n WHERE br GROUP BY 1 ORDER BY 1")
q("Plausibilidade: macros > 100 g ou kcal incoerente (Nestlé Brasil)", """
WITH m AS (SELECT code,
  list_filter(nutriments, lambda x: x.name='carbohydrates')[1]."100g" carb,
  list_filter(nutriments, lambda x: x.name='proteins')[1]."100g" prot,
  list_filter(nutriments, lambda x: x.name='fat')[1]."100g" gord,
  list_filter(nutriments, lambda x: x.name='energy-kcal')[1]."100g" kcal
 FROM n WHERE br)
SELECT count(*) FILTER (carb IS NOT NULL AND prot IS NOT NULL AND gord IS NOT NULL AND kcal IS NOT NULL) testaveis,
 count(*) FILTER (carb+prot+gord > 105) macros_acima_100,
 count(*) FILTER (kcal > 0 AND abs((4*carb+4*prot+9*gord) - kcal)/kcal > 0.2) kcal_desvio_20pct
FROM m""")
q("Lupa ANVISA testável (Nestlé Brasil)", """
SELECT count(*) FILTER (len(list_filter(nutriments, lambda x: x.name='added-sugars'))>0) tem_acucar_adicionado,
 count(*) FILTER (len(list_filter(nutriments, lambda x: x.name='saturated-fat'))>0) tem_gord_sat,
 count(*) FILTER (len(list_filter(nutriments, lambda x: x.name='sodium'))>0) tem_sodio
FROM n WHERE br""")
c.sql(f"COPY n TO '{sys.argv[1].replace('latam','nestle')}' (FORMAT parquet)")
