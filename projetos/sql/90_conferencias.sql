-- Conferências pós-carga. Snapshot em: SET off.snapshot = 'AAAA-MM-DD';
-- Cada consulta devolve linhas para inspeção; projetos/python/pipeline/carrega.py falha se uma conferência "deve_ser_zero" não der zero.

-- 1. Staging e DW com o mesmo número de produtos
SELECT 'produtos staging × dw' AS conferencia,
       (SELECT count(DISTINCT code) FROM staging.produto) AS staging,
       (SELECT count(*) FROM dw.fato_produto_snapshot WHERE snapshot_data = current_setting('off.snapshot')::date) AS dw;

-- 2. Toda regra avaliada para todo produto (deve_ser_zero)
SELECT 'regras faltando' AS conferencia, count(*) AS deve_ser_zero
FROM dw.fato_produto_snapshot f
CROSS JOIN dw.dim_regra r
LEFT JOIN dw.fato_resultado_regra x
       ON x.produto_id = f.produto_id AND x.snapshot_data = f.snapshot_data AND x.regra_id = r.regra_id
WHERE f.snapshot_data = current_setting('off.snapshot')::date AND x.produto_id IS NULL;

-- 3. Marcas do grupo Nestlé sem empresa definida (deve_ser_zero)
SELECT 'marca do grupo sem empresa' AS conferencia, count(*) AS deve_ser_zero
FROM dw.dim_marca WHERE e_grupo_nestle AND empresa IS NULL;

-- 4. Linha de base da viabilidade (29/10/2026) × este snapshot, Nestlé Brasil.
--    A viabilidade usou um filtro de marca mais fraco, que deixava 12% dos produtos de fora
--    (docs/decisoes.md). Compare as proporções, não os valores absolutos.
WITH n AS (
  SELECT f.*, d.prefixo_brasil
  FROM dw.fato_produto_snapshot f JOIN dw.dim_produto d USING (produto_id)
  WHERE f.snapshot_data = current_setting('off.snapshot')::date AND f.e_grupo_nestle
), r AS (
  SELECT regra_id, count(*) FILTER (WHERE NOT passou) AS falham
  FROM dw.fato_resultado_regra x JOIN n USING (produto_id, snapshot_data)
  GROUP BY regra_id
)
SELECT indicador, viabilidade_29_10, este_snapshot FROM (VALUES
  (1, 'produtos Nestlé no Brasil',            1032, (SELECT count(*) FROM n)),
  (2, 'R01 código de barras inválido',          12, (SELECT falham FROM r WHERE regra_id = 'R01')),
  (3, 'R02 sem prefixo 789/790',               204, (SELECT falham FROM r WHERE regra_id = 'R02')),
  (4, 'R03 sem categoria',                     616, (SELECT falham FROM r WHERE regra_id = 'R03')),
  (5, 'R04 sem ingredientes (≈70%)',           725, (SELECT falham FROM r WHERE regra_id = 'R04')),
  (6, 'R05 sem quantidade (≈20%)',             210, (SELECT falham FROM r WHERE regra_id = 'R05')),
  (7, 'cadastrados pelo fabricante',             1, (SELECT count(*) FROM n WHERE cadastro_fabricante))
) AS t(ordem, indicador, viabilidade_29_10, este_snapshot)
ORDER BY ordem;

-- 5. "Não se aplica" (passou nulo) só nas regras de consistência e unicidade (deve_ser_zero)
SELECT 'nulo fora de R07–R10' AS conferencia, count(*) AS deve_ser_zero
FROM dw.fato_resultado_regra
WHERE snapshot_data = current_setting('off.snapshot')::date
  AND passou IS NULL AND regra_id NOT IN ('R07', 'R08', 'R09', 'R10');

-- 6. Lupa: produto isento não pode ter selo (deve_ser_zero)
SELECT 'selo em produto isento' AS conferencia, count(*) AS deve_ser_zero
FROM dw.vw_lupa
WHERE snapshot_data = current_setting('off.snapshot')::date
  AND motivo_isencao IS NOT NULL AND (alto_acucar_adic OR alto_gord_sat OR alto_sodio)
;

-- 7. Fila: todo produto com regra reprovada (fora alertas) está na fila, e só eles (deve_ser_zero)
SELECT 'fila × reprovações' AS conferencia,
       abs((SELECT count(*) FROM dw.vw_fila_correcao WHERE snapshot_data = current_setting('off.snapshot')::date)
         - (SELECT count(DISTINCT produto_id) FROM dw.vw_resultado
            WHERE snapshot_data = current_setting('off.snapshot')::date AND NOT passou AND severidade <> 'Alerta'))
       AS deve_ser_zero;

-- 8. Toda regra que pode reprovar tem ação na fila (deve_ser_zero)
SELECT 'regra sem ação' AS conferencia, count(*) AS deve_ser_zero
FROM dw.dim_regra r LEFT JOIN dw.ref_acao_regra a USING (regra_id)
WHERE r.severidade <> 'Alerta' AND a.regra_id IS NULL
