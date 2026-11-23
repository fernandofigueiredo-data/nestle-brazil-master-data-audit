-- Staging -> DW para um snapshot. O snapshot vem de: SET off.snapshot = 'AAAA-MM-DD';
-- Rodar de novo para o mesmo snapshot substitui os dados dele (DELETE + INSERT).

DELETE FROM dw.fato_produto_snapshot WHERE snapshot_data = current_setting('off.snapshot')::date;

INSERT INTO dw.dim_snapshot (snapshot_data, fonte, dump_modificado)
VALUES (current_setting('off.snapshot')::date,
        'huggingface.co/datasets/openfoodfacts/product-database (food.parquet)',
        nullif(current_setting('off.dump_modificado', true), '')::timestamptz)
ON CONFLICT (snapshot_data) DO UPDATE
SET dump_modificado = EXCLUDED.dump_modificado, carregado_em = now();

-- Marcas: a tabela revisada à mão manda; marcas novas entram sem empresa.
INSERT INTO dw.dim_marca (marca_tag, empresa, e_grupo_nestle, exige_prefixo_nestle, decisao, observacao)
SELECT marca_tag, nullif(empresa, ''), e_grupo_nestle::boolean, exige_prefixo_nestle::boolean,
       decisao, nullif(observacao, '')
FROM staging.marca_grupo
ON CONFLICT (marca_tag) DO UPDATE
SET empresa = EXCLUDED.empresa, e_grupo_nestle = EXCLUDED.e_grupo_nestle,
    exige_prefixo_nestle = EXCLUDED.exige_prefixo_nestle,
    decisao = EXCLUDED.decisao, observacao = EXCLUDED.observacao;

INSERT INTO dw.dim_marca (marca_tag)
SELECT DISTINCT marca_tag FROM staging.produto_marca WHERE marca_tag <> ''
ON CONFLICT (marca_tag) DO NOTHING;

-- Prefixos de empresa GS1 da Nestlé: 7891000 (Nestlé Brasil), 7891008 (Garoto), 761303 (Nestlé S.A., Suíça)
INSERT INTO dw.dim_produto (code, prefixo_gs1, prefixo_brasil, prefixo_nestle, primeiro_snapshot)
SELECT DISTINCT code,
       dw.prefixo_gs1(code),
       coalesce(dw.prefixo_gs1(code) IN ('789', '790'), false),
       lpad(code, 13, '0') ~ '^(7891000|7891008|761303)',
       current_setting('off.snapshot')::date
FROM staging.produto
ON CONFLICT (code) DO NOTHING;

-- Um produto é do grupo Nestlé se tem ao menos uma marca do grupo; nas marcas ambíguas,
-- só conta se o código também tiver prefixo de empresa Nestlé.
CREATE TEMP TABLE tmp_grupo AS
SELECT pm.code,
       bool_or(m.e_grupo_nestle AND (NOT m.exige_prefixo_nestle OR p.prefixo_nestle)) AS e_grupo_nestle,
       (array_agg(m.empresa ORDER BY pm.ordem::int)
          FILTER (WHERE m.empresa IS NOT NULL
                    AND NOT (m.e_grupo_nestle AND m.exige_prefixo_nestle AND NOT p.prefixo_nestle)))[1] AS empresa,
       (array_agg(m.marca_id ORDER BY pm.ordem::int))[1] AS marca_principal_id
FROM staging.produto_marca pm
JOIN dw.dim_marca m USING (marca_tag)
JOIN dw.dim_produto p USING (code)
GROUP BY pm.code;

CREATE TEMP TABLE tmp_categoria AS
SELECT code, count(*) AS n_categorias,
       (array_agg(valor ORDER BY ordem::int DESC))[1] AS categoria_final
FROM staging.produto_tag WHERE tipo = 'categoria'
GROUP BY code;

INSERT INTO dw.fato_produto_snapshot
SELECT p.produto_id,
       current_setting('off.snapshot')::date,
       s.nome,
       nullif(s.lang, ''),
       g.marca_principal_id,
       coalesce(g.e_grupo_nestle, false),
       CASE WHEN g.e_grupo_nestle THEN 'Nestlé' ELSE g.empresa END,
       c.categoria_final,
       coalesce(c.n_categorias, 0),
       nullif(s.quantity, ''),
       CASE WHEN s.product_quantity ~ '^\d+(\.\d+)?$' THEN s.product_quantity::numeric END,
       nullif(lower(s.product_quantity_unit), ''),
       CASE lower(s.product_quantity_unit) WHEN 'ml' THEN true WHEN 'g' THEN false END,
       nullif(s.nutrition_data_per, ''),
       nullif(s.nutriscore_grade, ''),
       nullif(s.nova_group, '')::smallint,
       nullif(s.ingredients_n, '')::int,
       s.tem_ingredientes::boolean,
       nullif(s.scans_n, '')::int,
       nullif(s.rev, '')::int,
       to_timestamp(nullif(s.created_t, '')::bigint),
       to_timestamp(nullif(s.last_modified_t, '')::bigint),
       coalesce(nullif(s.obsolete, '')::boolean, false),
       coalesce(s.owner LIKE 'org-%', false)
FROM staging.produto s
JOIN dw.dim_produto p USING (code)
LEFT JOIN tmp_grupo g USING (code)
LEFT JOIN tmp_categoria c USING (code);

INSERT INTO dw.ponte_produto_marca
SELECT p.produto_id, current_setting('off.snapshot')::date, m.marca_id, min(pm.ordem::int)
FROM staging.produto_marca pm
JOIN dw.dim_produto p USING (code)
JOIN dw.dim_marca m USING (marca_tag)
GROUP BY 1, 2, 3;

-- Todas as tags, inclusive a hierarquia de categorias (a lupa precisa dela para as isenções).
INSERT INTO dw.fato_tag
SELECT DISTINCT p.produto_id, current_setting('off.snapshot')::date, t.tipo, t.valor
FROM staging.produto_tag t
JOIN dw.dim_produto p USING (code);

-- Duplicatas do mesmo nutriente no array do OFF: fica a primeira não nula.
INSERT INTO dw.fato_nutriente
SELECT DISTINCT ON (p.produto_id, n.nutriente)
       p.produto_id, current_setting('off.snapshot')::date, n.nutriente,
       n.valor_100::numeric, nullif(n.unidade, '')
FROM staging.produto_nutriente n
JOIN dw.dim_produto p USING (code)
WHERE n.valor_100 ~ '^-?\d+(\.\d+)?([eE][-+]?\d+)?$'
ORDER BY p.produto_id, n.nutriente;
