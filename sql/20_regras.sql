-- Regras de qualidade R01–R12 (R01–R06 na semana 1, R07–R12 na semana 2). Uma linha em fato_resultado_regra por produto × regra.
-- Snapshot em: SET off.snapshot = 'AAAA-MM-DD';  Catálogo comentado em docs/catalogo-de-regras.md.

INSERT INTO dw.dim_regra (regra_id, descricao, dimensao, severidade, padrao) VALUES
  ('R01', 'Código de barras com dígito verificador válido',                     'Validade',     'Crítica', 'GS1 General Specifications'),
  ('R02', 'Produto marcado como Brasil com prefixo GS1 brasileiro (789/790)',   'Conformidade', 'Alerta',  'GS1 (faixas de prefixo por país)'),
  ('R03', 'Categoria preenchida',                                               'Completude',   'Crítica', 'Cadastro mínimo de material'),
  ('R04', 'Lista de ingredientes preenchida',                                   'Completude',   'Crítica', 'RDC 727/2022 (lista de ingredientes obrigatória)'),
  ('R05', 'Conteúdo líquido (peso ou volume) informado e legível',              'Completude',   'Alta',    'Cadastro mínimo de material'),
  ('R06', 'Tabela nutricional com os 8 itens exigidos desde a RDC 360/2003',    'Completude',   'Alta',    'RDC 429/2020, Art. 5º (itens I, II, V a X)'),
  ('R07', 'Energia coerente com 4·carboidrato + 4·proteína + 9·gordura (±20%)', 'Consistência', 'Alta',    'Fatores de Atwater (IN 75/2020, Anexo XXII)'),
  ('R08', 'Carboidrato + proteína + gordura ≤ 105 g por 100 g',                 'Consistência', 'Crítica', 'Plausibilidade física'),
  ('R09', 'Sal ≈ 2,5 × sódio (±10%)',                                           'Consistência', 'Média',   'Conversão sódio → sal'),
  ('R10', 'Sem possível duplicado (mesmo dono, nome normalizado e quantidade)', 'Unicidade',    'Alta',    'Cadastro mínimo de material'),
  ('R11', 'Nome preenchido em português',                                       'Conformidade', 'Média',   'RDC 727/2022 (rótulo em língua portuguesa)'),
  ('R12', 'Açúcares totais e adicionados informados (itens novos da RDC 429)',  'Completude',   'Alta',    'RDC 429/2020, Art. 5º (itens III e IV)')
ON CONFLICT (regra_id) DO UPDATE
SET descricao = EXCLUDED.descricao, dimensao = EXCLUDED.dimensao,
    severidade = EXCLUDED.severidade, padrao = EXCLUDED.padrao;

DELETE FROM dw.fato_resultado_regra
WHERE snapshot_data = current_setting('off.snapshot')::date
  AND regra_id IN ('R01', 'R02', 'R03', 'R04', 'R05', 'R06',
                   'R07', 'R08', 'R09', 'R10', 'R11', 'R12');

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

-- Nutrientes do snapshot em colunas, para as regras de consistência.
CREATE TEMP TABLE nut AS
SELECT s.produto_id, s.snapshot_data,
       coalesce(max(n.valor_100) FILTER (WHERE n.nutriente = 'energy-kcal'),
                max(n.valor_100) FILTER (WHERE n.nutriente = 'energy-kj') / 4.184) AS kcal,
       max(n.valor_100) FILTER (WHERE n.nutriente = 'carbohydrates') AS carb,
       max(n.valor_100) FILTER (WHERE n.nutriente = 'proteins')      AS prot,
       max(n.valor_100) FILTER (WHERE n.nutriente = 'fat')           AS gord,
       max(n.valor_100) FILTER (WHERE n.nutriente = 'salt')          AS sal,
       max(n.valor_100) FILTER (WHERE n.nutriente = 'sodium')        AS sodio,
       bool_or(n.nutriente = 'sugars')       AS tem_acucares,
       bool_or(n.nutriente = 'added-sugars') AS tem_acucares_adic
FROM snap s
LEFT JOIN dw.fato_nutriente n USING (produto_id, snapshot_data)
GROUP BY 1, 2;

-- R07: só se aplica com energia e os três macronutrientes. Tolerância de 20% (a mesma do rótulo)
-- ou 5 kcal, para não reprovar água e bebida diet por arredondamento.
-- valor_observado = energia calculada ÷ declarada.
INSERT INTO dw.fato_resultado_regra (produto_id, snapshot_data, regra_id, passou, valor_observado)
SELECT produto_id, snapshot_data, 'R07',
       CASE WHEN kcal IS NOT NULL AND carb IS NOT NULL AND prot IS NOT NULL AND gord IS NOT NULL
            THEN abs(4 * carb + 4 * prot + 9 * gord - kcal) <= greatest(0.2 * kcal, 5) END,
       CASE WHEN kcal > 0 THEN round((4 * carb + 4 * prot + 9 * gord) / kcal, 2)::text END
FROM nut;

-- R08: soma dos macronutrientes informados; não se aplica se nenhum foi informado.
INSERT INTO dw.fato_resultado_regra (produto_id, snapshot_data, regra_id, passou, valor_observado)
SELECT produto_id, snapshot_data, 'R08',
       CASE WHEN coalesce(carb, prot, gord) IS NOT NULL
            THEN coalesce(carb, 0) + coalesce(prot, 0) + coalesce(gord, 0) <= 105 END,
       round(coalesce(carb, 0) + coalesce(prot, 0) + coalesce(gord, 0), 1)::text
FROM nut;

-- R09: tolerância de 10% ou 0,01 g (arredondamento). valor_observado = sal ÷ sódio.
INSERT INTO dw.fato_resultado_regra (produto_id, snapshot_data, regra_id, passou, valor_observado)
SELECT produto_id, snapshot_data, 'R09',
       CASE WHEN sal IS NOT NULL AND sodio IS NOT NULL
            THEN abs(sal - 2.5 * sodio) <= greatest(0.25 * sodio, 0.01) END,
       CASE WHEN sodio > 0 THEN round(sal / sodio, 2)::text END
FROM nut;

-- R10: mesmo dono (empresa ou, sem empresa, a marca principal), mesmo nome normalizado e mesma
-- quantidade. Todos os códigos do grupo reprovam: quem decide qual fica é a revisão humana.
-- Sem nome, sem quantidade ou sem marca, não dá para comparar (nulo).
-- valor_observado = os outros códigos do grupo (até 3).
CREATE TEMP TABLE chave_dup AS
SELECT s.produto_id, s.snapshot_data, s.code,
       coalesce(s.empresa, 'marca:' || s.marca_principal_id) AS dono,
       dw.nome_normalizado(s.nome) AS nome_norm,
       s.quantidade_valor, coalesce(s.quantidade_unidade, '') AS unidade
FROM snap s;

INSERT INTO dw.fato_resultado_regra (produto_id, snapshot_data, regra_id, passou, valor_observado)
SELECT a.produto_id, a.snapshot_data, 'R10',
       CASE WHEN a.dono IS NOT NULL AND a.nome_norm IS NOT NULL AND a.quantidade_valor > 0
            THEN count(b.produto_id) = 0 END,
       array_to_string((array_agg(b.code ORDER BY b.code) FILTER (WHERE b.code IS NOT NULL))[1:3], ',')
FROM chave_dup a
LEFT JOIN chave_dup b
       ON b.dono = a.dono AND b.nome_norm = a.nome_norm AND b.quantidade_valor = a.quantidade_valor
      AND b.unidade = a.unidade AND b.produto_id <> a.produto_id
GROUP BY a.produto_id, a.snapshot_data, a.dono, a.nome_norm, a.quantidade_valor;

-- R11: nome preenchido no campo em português. O campo "lang" do OFF não é confiável.
-- valor_observado = idiomas em que há nome.
INSERT INTO dw.fato_resultado_regra (produto_id, snapshot_data, regra_id, passou, valor_observado)
SELECT s.produto_id, s.snapshot_data, 'R11',
       coalesce(bool_or(t.valor = 'pt'), false),
       string_agg(t.valor, ',' ORDER BY t.valor)
FROM snap s
LEFT JOIN dw.fato_tag t
       ON t.produto_id = s.produto_id AND t.snapshot_data = s.snapshot_data AND t.tipo = 'nome_idioma'
GROUP BY 1, 2;

-- R12: açúcares totais e adicionados. valor_observado lista os itens que faltam.
INSERT INTO dw.fato_resultado_regra (produto_id, snapshot_data, regra_id, passou, valor_observado)
SELECT produto_id, snapshot_data, 'R12',
       coalesce(tem_acucares AND tem_acucares_adic, false),
       nullif(concat_ws(',', CASE WHEN tem_acucares_adic IS NOT TRUE THEN 'added-sugars' END,
                             CASE WHEN tem_acucares IS NOT TRUE THEN 'sugars' END), '')
FROM nut;
