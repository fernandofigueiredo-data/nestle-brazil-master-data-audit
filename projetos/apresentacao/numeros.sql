-- Números da apresentação (nestle-master-data-audit.pptx), snapshot de 23/11/2026.
-- Rodar com: scripts/db.sh psql -At -F"|" -f projetos/apresentacao/numeros.sql

SELECT 'produtos', e_grupo_nestle::text, count(*)::text FROM dw.fato_produto_snapshot GROUP BY 2 ORDER BY 2;
SELECT 'fabricante', count(*) FILTER (WHERE cadastro_fabricante)::text, count(*)::text FROM dw.fato_produto_snapshot WHERE e_grupo_nestle;
SELECT 'dqi', e_grupo_nestle::text, round(100.0*count(*) FILTER (WHERE passa_criticas)/count(*),1)::text FROM dw.vw_dqi_produto GROUP BY 2 ORDER BY 2;
SELECT 'dqi_grupo', grupo, dqi::text||' | '||produtos FROM dw.vw_benchmark_dqi ORDER BY dqi DESC;
SELECT 'regra_'||regra_id, e_grupo_nestle::text, round(100.0*count(*) FILTER (WHERE NOT passou)/count(passou),1)::text||' = '||count(*) FILTER (WHERE NOT passou)||'/'||count(passou) FROM dw.vw_resultado GROUP BY 1,2 ORDER BY 1,2;
SELECT 'r07_grupo', CASE WHEN grupo='Nestlé' THEN 'Nestlé' WHEN grupo='Demais marcas' THEN 'Demais marcas' ELSE 'Concorrentes' END, round(100.0*count(*) FILTER (WHERE NOT passou)/count(passou),1)::text FROM dw.vw_resultado WHERE regra_id='R07' GROUP BY 2 ORDER BY 2;
SELECT 'r07_gordura0', count(*)::text, '' FROM dw.fato_resultado_regra r JOIN dw.fato_produto_snapshot f USING (produto_id, snapshot_data) JOIN dw.fato_nutriente g ON g.produto_id=r.produto_id AND g.snapshot_data=r.snapshot_data AND g.nutriente='fat' WHERE r.regra_id='R07' AND NOT r.passou AND f.e_grupo_nestle AND g.valor_100=0;
SELECT 'fila', count(*)::text, '' FROM dw.vw_fila_correcao WHERE e_grupo_nestle;
SELECT 'fila_tipo', tipo_correcao, count(*)::text FROM dw.vw_fila_correcao WHERE e_grupo_nestle GROUP BY 2 ORDER BY 3 DESC;
SELECT 'lupa_sit', CASE WHEN motivo_isencao IS NOT NULL THEN 'Isento' WHEN NOT aplica_lupa THEN 'Sem unidade' WHEN verificavel THEN 'Verificável' ELSE 'Falta nutriente' END, count(*)::text FROM dw.vw_lupa WHERE e_grupo_nestle GROUP BY 2 ORDER BY 3 DESC;
SELECT 'lupa_selo', count(*) FILTER (WHERE verificavel AND (alto_acucar_adic OR alto_gord_sat OR alto_sodio))::text, count(*) FILTER (WHERE alto_acucar_adic OR alto_gord_sat OR alto_sodio)::text FROM dw.vw_lupa WHERE e_grupo_nestle;
SELECT 'lupa_sem_acucar_adic', count(*) FILTER (WHERE aplica_lupa AND acucares_adic_g IS NULL)::text, count(*) FILTER (WHERE aplica_lupa)::text FROM dw.vw_lupa WHERE e_grupo_nestle;
