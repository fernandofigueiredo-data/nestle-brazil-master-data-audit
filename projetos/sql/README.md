# Regras de qualidade do cadastro em SQL (PostgreSQL)

## Resumo

Modelo dimensional no PostgreSQL com os 38.336 produtos do Brasil no Open Food Facts, e 12 regras de qualidade de dados mestres escritas em SQL. Cada regra grava uma linha por produto (passou, reprovou ou "não se aplica"). Por cima delas, as views calculam o índice de qualidade (DQI), o benchmark contra 19 concorrentes, a checagem da lupa "ALTO EM" da ANVISA e a fila de correção priorizada.

## Objetivos

- Modelar o cadastro em tabelas de dimensão e fato, com um snapshot datado por carga
- Escrever as regras de validação como consultas, com o padrão de origem de cada uma (GS1, RDC 429, IN 75)
- Separar "reprovou" de "não se aplica", para não inflar nem punir duas vezes
- Comparar a Nestlé com as concorrentes usando a mesma régua
- Parar a carga se algum número não bater (conferências)

## Principais resultados

- **DQI da Nestlé: 26,2%** dos produtos passam em todas as regras críticas, contra 19,0% no resto do Brasil. A Nestlé fica em 9º entre 20 empresas.
- **R07 (energia × macronutrientes) reprova 19,8%** dos produtos Nestlé avaliados: 167 dos 184 têm gordura digitada como 0 g.
- **1.115 produtos na fila de correção**, priorizada por gravidade × (1 + ln(1 + leituras)).
- **Só 288 produtos Nestlé (24,8%)** têm os dados para conferir a lupa da ANVISA; 147 deles teriam ao menos um selo "alto em".

## Arquivos

| Arquivo | Descrição |
|---|---|
| `00_schema.sql` | Schemas `staging` e `dw`, tabelas e funções (`gtin_valido`, `prefixo_gs1`, `nome_normalizado`) |
| `10_staging_para_dw.sql` | Carga do staging para o modelo: produto, marca (com a regra do prefixo GS1), tags e nutrientes |
| `20_regras.sql` | As 12 regras (R01–R12) em `dw.fato_resultado_regra` |
| `30_views.sql` | Views de leitura: DQI, benchmark, lupa ANVISA e fila de correção |
| `90_conferencias.sql` | Conferências pós-carga; a carga falha se uma conferência "deve ser zero" não der zero |

O que cada regra mede, e por quê, está em [docs/catalogo-de-regras.md](../../docs/catalogo-de-regras.md).

## Modelo

```
dim_marca ◄── ponte_produto_marca ──► dim_produto ◄── fato_produto_snapshot ──► dim_snapshot
                                          │
                     fato_tag ◄───────────┼───────────► fato_nutriente
                                          │
                              fato_resultado_regra ──► dim_regra
```

## Como executar

Os arquivos rodam em ordem pelo `carrega.py`, que também copia os CSVs para o staging:

```bash
scripts/db.sh init
uv run python projetos/python/pipeline/carrega.py --snapshot AAAA-MM-DD
scripts/db.sh psql -c "SELECT * FROM dw.vw_benchmark_dqi ORDER BY dqi DESC"
```

## Tecnologias

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=flat&logo=postgresql&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-025E8C?style=flat)

- PostgreSQL 18 (banco local criado por `scripts/db.sh`)
- DuckDB, só para ler o arquivo de 8 GB na extração
- Conceitos: modelo dimensional, JOINs, GROUP BY com FILTER, CTEs, window functions, views, funções SQL, `DISTINCT ON`

## Fonte dos dados

Open Food Facts, licença ODbL. Dump Parquet de 22/11/2026.
https://world.openfoodfacts.org
