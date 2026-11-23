-- Regras de qualidade R01–R06 (semana 1). Uma linha em fato_resultado_regra por produto × regra.
-- Snapshot em: SET off.snapshot = 'AAAA-MM-DD';  Catálogo comentado em docs/catalogo-de-regras.md.

INSERT INTO dw.dim_regra (regra_id, descricao, dimensao, severidade, padrao) VALUES
  ('R01', 'Código de barras com dígito verificador válido',                     'Validade',     'Crítica', 'GS1 General Specifications'),
  ('R02', 'Produto marcado como Brasil com prefixo GS1 brasileiro (789/790)',   'Conformidade', 'Alerta',  'GS1 (faixas de prefixo por país)'),
  ('R03', 'Categoria preenchida',                                               'Completude',   'Crítica', 'Cadastro mínimo de material'),
  ('R04', 'Lista de ingredientes preenchida',                                   'Completude',   'Crítica', 'RDC 727/2022 (lista de ingredientes obrigatória)'),
  ('R05', 'Conteúdo líquido (peso ou volume) informado e legível',              'Completude',   'Alta',    'Cadastro mínimo de material'),
  ('R06', 'Tabela nutricional com os 8 itens exigidos desde a RDC 360/2003',    'Completude',   'Alta',    'RDC 429/2020, Art. 5º (itens I, II, V a X)')
ON CONFLICT (regra_id) DO UPDATE
SET descricao = EXCLUDED.descricao, dimensao = EXCLUDED.dimensao,
    severidade = EXCLUDED.severidade, padrao = EXCLUDED.padrao;

DELETE FROM dw.fato_resultado_regra
WHERE snapshot_data = current_setting('off.snapshot')::date
  AND regra_id IN ('R01', 'R02', 'R03', 'R04', 'R05', 'R06');

CREATE TEMP VIEW snap AS
SELECT f.*, d.code, d.prefixo_gs1, d.prefixo_brasil
FROM dw.fato_produto_snapshot f
JOIN dw.dim_produto d USING (produto_id)
WHERE f.snapshot_data = current_setting('off.snapshot')::date;

INSERT INTO dw.fato_resultado_regra (produto_id, snapshot_data, regra_id, passou, valor_observado)
SELECT produto_id, snapshot_data, 'R01', dw.gtin_valido(code), code FROM snap
UNION ALL
SELECT produto_id, snapshot_data, 'R02', prefixo_brasil, prefixo_gs1 FROM snap
UNION ALL
SELECT produto_id, snapshot_data, 'R03', n_categorias > 0, categoria_final FROM snap
UNION ALL
SELECT produto_id, snapshot_data, 'R04', tem_ingredientes, ingredientes_n::text FROM snap
UNION ALL
SELECT produto_id, snapshot_data, 'R05', coalesce(quantidade_valor > 0, false), quantidade_txt FROM snap;

-- R06: energia, carboidratos, proteínas, gorduras totais, saturadas, trans, fibra e sódio.
-- Açúcares totais e adicionados (itens novos da RDC 429) ficam na R12, para não punir rótulo antigo duas vezes.
-- valor_observado lista os itens que faltam.
WITH exigidos(nutriente) AS (
  VALUES ('energy-kcal'), ('carbohydrates'), ('proteins'), ('fat'),
         ('saturated-fat'), ('trans-fat'), ('fiber'), ('sodium')
), faltantes AS (
  SELECT s.produto_id, s.snapshot_data,
         array_agg(e.nutriente ORDER BY e.nutriente) FILTER (WHERE n.nutriente IS NULL) AS faltam
  FROM snap s
  CROSS JOIN exigidos e
  LEFT JOIN dw.fato_nutriente n
         ON n.produto_id = s.produto_id AND n.snapshot_data = s.snapshot_data
        AND n.nutriente = e.nutriente
  GROUP BY 1, 2
)
INSERT INTO dw.fato_resultado_regra (produto_id, snapshot_data, regra_id, passou, valor_observado)
SELECT produto_id, snapshot_data, 'R06', faltam IS NULL, array_to_string(faltam, ',')
FROM faltantes;
