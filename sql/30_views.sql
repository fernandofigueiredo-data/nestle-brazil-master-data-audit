-- Views de leitura (semana 2): resultado por regra, DQI, benchmark e lupa ANVISA.
-- Não dependem de off.snapshot: trazem todos os snapshots, com a coluna snapshot_data.

-- Grupo de comparação: Nestlé, uma concorrente da lista revisada ou "Demais marcas".
CREATE OR REPLACE VIEW dw.vw_produto AS
SELECT f.produto_id, f.snapshot_data, d.code, f.nome, f.categoria_final, f.e_liquido, f.scans_n,
       f.criado_em, f.modificado_em, f.e_grupo_nestle,
       CASE WHEN f.e_grupo_nestle THEN 'Nestlé' ELSE coalesce(f.empresa, 'Demais marcas') END AS grupo
FROM dw.fato_produto_snapshot f
JOIN dw.dim_produto d USING (produto_id);

CREATE OR REPLACE VIEW dw.vw_resultado AS
SELECT p.*, r.regra_id, r.descricao, r.dimensao, r.severidade, x.passou, x.valor_observado
FROM dw.fato_resultado_regra x
JOIN dw.vw_produto p USING (produto_id, snapshot_data)
JOIN dw.dim_regra r USING (regra_id);

-- DQI: passa em todas as regras Críticas. Regra que não se aplica (nulo) não reprova.
CREATE OR REPLACE VIEW dw.vw_dqi_produto AS
SELECT produto_id, snapshot_data, grupo, e_grupo_nestle,
       coalesce(bool_and(passou), true) AS passa_criticas,
       string_agg(regra_id, ',' ORDER BY regra_id) FILTER (WHERE NOT passou) AS criticas_reprovadas
FROM dw.vw_resultado
WHERE severidade = 'Crítica'
GROUP BY 1, 2, 3, 4;

-- Benchmark (Q2): % de reprovação por grupo e regra, sobre os produtos em que a regra se aplica.
CREATE OR REPLACE VIEW dw.vw_benchmark_regra AS
SELECT snapshot_data, grupo, regra_id, descricao, severidade,
       count(*) AS produtos,
       count(passou) AS avaliados,
       count(*) FILTER (WHERE NOT passou) AS reprovados,
       round(100.0 * count(*) FILTER (WHERE NOT passou) / nullif(count(passou), 0), 1) AS pct_reprovados
FROM dw.vw_resultado
GROUP BY 1, 2, 3, 4, 5;

CREATE OR REPLACE VIEW dw.vw_benchmark_dqi AS
SELECT snapshot_data, grupo, count(*) AS produtos,
       round(100.0 * count(*) FILTER (WHERE passa_criticas) / count(*), 1) AS dqi
FROM dw.vw_dqi_produto
GROUP BY 1, 2;

-- Lupa ANVISA (Q3). Categorias do OFF que correspondem às isenções da IN 75/2020, Anexo XVI.
-- Mapeamento revisado à mão; só entra a categoria que é isenta por inteiro (leite puro, não
-- leite aromatizado; iogurte natural, não iogurte com fruta). Fica de fora o que é ambíguo no OFF:
-- "en:coffees" inclui cappuccino com açúcar. Água e café puro não teriam selo de qualquer forma.
-- so_se_final: a categoria é genérica ("en:milks" também é pai de leite aromatizado) e só isenta
-- quando é a mais específica do produto, como no Leite Ninho Integral.
DROP TABLE IF EXISTS dw.ref_lupa_isenta CASCADE;
CREATE TABLE dw.ref_lupa_isenta (
    categoria   text PRIMARY KEY,
    motivo      text NOT NULL,
    so_se_final boolean NOT NULL DEFAULT false
);
INSERT INTO dw.ref_lupa_isenta (categoria, motivo) VALUES
  ('en:uht-milks',               'leite'),
  ('en:homogenized-milks',       'leite'),
  ('en:skimmed-milks',           'leite'),
  ('en:semi-skimmed-milks',      'leite'),
  ('en:whole-milks',             'leite'),
  ('en:lactose-free-milk',       'leite'),
  ('en:milk-powders',            'leite em pó'),
  ('en:plain-yogurts',           'leite fermentado sem açúcar adicionado'),
  ('en:plain-fermented-dairy-desserts', 'leite fermentado sem açúcar adicionado'),
  ('en:cheeses',                 'queijo'),
  ('en:infant-formulas',         'fórmula infantil'),
  ('en:baby-milks',              'fórmula infantil'),
  ('en:baby-milks-in-powder',    'fórmula infantil'),
  ('en:dietary-supplements',     'suplemento alimentar'),
  ('en:meal-replacements',       'alimento para controle de peso');
INSERT INTO dw.ref_lupa_isenta (categoria, motivo, so_se_final) VALUES
  ('en:milks',                   'leite', true),
  ('en:milks-liquid-and-powder', 'leite', true);

-- Valores por 100 g (sólido) ou 100 ml (líquido), como vendido. Sódio do OFF em g → mg.
-- alto_* é nulo quando o nutriente não foi informado ou o produto não é verificável.
CREATE OR REPLACE VIEW dw.vw_lupa AS
WITH n AS (
  SELECT produto_id, snapshot_data,
         max(valor_100) FILTER (WHERE nutriente = 'added-sugars')  AS acucares_adic_g,
         max(valor_100) FILTER (WHERE nutriente = 'saturated-fat') AS gord_sat_g,
         max(valor_100) FILTER (WHERE nutriente = 'sodium') * 1000 AS sodio_mg
  FROM dw.fato_nutriente
  GROUP BY 1, 2
), isento AS (
  SELECT t.produto_id, t.snapshot_data, min(r.motivo) AS motivo_isencao
  FROM dw.fato_tag t
  JOIN dw.ref_lupa_isenta r ON r.categoria = t.valor
  JOIN dw.fato_produto_snapshot f USING (produto_id, snapshot_data)
  WHERE t.tipo = 'categoria' AND (NOT r.so_se_final OR f.categoria_final = r.categoria)
  GROUP BY 1, 2
), base AS (
  SELECT p.produto_id, p.snapshot_data, p.code, p.nome, p.grupo, p.e_grupo_nestle,
         p.categoria_final, p.e_liquido, p.scans_n, p.criado_em, i.motivo_isencao,
         n.acucares_adic_g, n.gord_sat_g, n.sodio_mg,
         p.e_liquido IS NOT NULL AND i.motivo_isencao IS NULL AS aplica_lupa
  FROM dw.vw_produto p
  LEFT JOIN n USING (produto_id, snapshot_data)
  LEFT JOIN isento i USING (produto_id, snapshot_data)
)
SELECT *,
       CASE WHEN aplica_lupa THEN acucares_adic_g >= CASE WHEN e_liquido THEN 7.5 ELSE 15 END END AS alto_acucar_adic,
       CASE WHEN aplica_lupa THEN gord_sat_g      >= CASE WHEN e_liquido THEN 3   ELSE 6  END END AS alto_gord_sat,
       CASE WHEN aplica_lupa THEN sodio_mg        >= CASE WHEN e_liquido THEN 300 ELSE 600 END END AS alto_sodio,
       aplica_lupa AND acucares_adic_g IS NOT NULL AND gord_sat_g IS NOT NULL AND sodio_mg IS NOT NULL
         AS verificavel
FROM base;
