# Nestlé Brazil · Master Data Audit

**O cadastro público dos produtos Nestlé vendidos no Brasil é bom o bastante para um consumidor, um varejista ou um app de nutrição confiar nele? Onde estão os buracos, e o que corrigir primeiro?**

Auditoria de qualidade de dados mestres sobre os **1.158 produtos Nestlé** (incluindo Garoto, Maggi, Nescau e Ninho) que o [Open Food Facts](https://world.openfoodfacts.org) lista no Brasil, com o mesmo método de trabalho de um time de Master Data: regras de validação em SQL, índice de qualidade, benchmark e fila de correção.

> **Projeto independente, sem vínculo com a Nestlé.** Usa apenas dados públicos do Open Food Facts (licença [ODbL](https://opendatacommons.org/licenses/odbl/1-0/)). O que se mede aqui é a qualidade da informação **pública e colaborativa** sobre os produtos: 1.157 dos 1.158 cadastros foram feitos pela comunidade, não pelo fabricante.

## Status

| Semana | Entrega | Status |
|---|---|---|
| 0 | Viabilidade | ✅ 29/10/2026 |
| 1 | Extração, modelo no Postgres, marcas revisadas, regras R01–R06, snapshot 1 | ✅ 23/11/2026 |
| 2 | Regras R07–R12, benchmark, lupa ANVISA (views no Postgres) | ✅ 23/11/2026 |
| 3 | Fila de correção, planilha Excel, painel Power BI | ✅ 25/11/2026 |
| 4 | Snapshot 2, README final em inglês | — |

## Primeiros números (snapshot de 23/11/2026)

| Indicador | Nestlé Brasil | Resto do Brasil |
|---|--:|--:|
| Produtos | 1.158 | 37.178 |
| **Passam em todas as regras críticas (DQI)** | **26,2%** | **19,0%** |
| Sem lista de ingredientes (R04) | 68,7% | 75,9% |
| Sem categoria (R03) | 57,0% | 72,3% |
| Sem conteúdo líquido legível (R05) | 21,8% | 56,7% |
| Tabela nutricional incompleta (R06) | 86,5% | 89,6% |
| Código de barras inválido (R01) | 1,2% | 1,1% |
| Sem prefixo brasileiro 789/790 (R02, alerta) | 21,5% | 24,6% |
| Sem açúcares totais e adicionados (R12) | 67,4% | 74,2% |
| Sem nome em português (R11) | 33,2% | 53,0% |
| Energia não bate com os macronutrientes (R07)¹ | 19,8% | 11,7% |
| Possível duplicado (R10)¹ | 9,4% | 4,3% |
| Sal não bate com o sódio (R09)¹ | 4,7% | 2,5% |
| Macronutrientes acima de 105 g por 100 g (R08)¹ | 1,4% | 0,5% |

¹ Sobre os produtos que têm os dados para a conta.

- **Onde a Nestlé está pior que o resto do Brasil:** consistência. Dos 184 produtos que reprovam na R07, 167 têm gordura digitada como 0 g (chocolates, biscoitos, sorvetes). As concorrentes reprovam na mesma proporção (21,0%), então é um problema das marcas grandes de chocolate e biscoito, não só da Nestlé.
- **Benchmark:** entre 19 concorrentes com a mesma régua, a Nestlé é a 9ª de 20 no DQI. Kraft Heinz (47,3%) e Italac (40,4%) lideram; Cacau Show (5,9%) fecha a lista.
- **Lupa ANVISA:** só 288 produtos Nestlé (24,9%) têm os três nutrientes e a unidade para conferir o selo "alto em". Desses, 147 teriam ao menos um selo. O que mais falta é o açúcar adicionado.

As regras estão descritas em [docs/catalogo-de-regras.md](docs/catalogo-de-regras.md), e cada escolha de limpeza, com o número que a justificou, em [docs/decisoes.md](docs/decisoes.md). O notebook [notebooks/01_limpeza_explicada.ipynb](notebooks/01_limpeza_explicada.ipynb) mostra essas escolhas com os dados na tela, das tags de marca à isenção do leite na lupa.

## O que corrigir primeiro

**1.114 dos 1.158 produtos Nestlé** reprovam em ao menos uma regra (fora alertas) e entram na fila de correção (`dw.vw_fila_correcao`). A prioridade soma a gravidade das regras reprovadas (Crítica 5, Alta 3, Média 1) e multiplica por `1 + ln(1 + leituras)`, para que produtos consultados com frequência subam sem atropelar a gravidade.

| Tipo de trabalho (regra mais grave) | Produtos |
|---|--:|
| Completar cadastro (categoria, conteúdo, nome) | 705 |
| Transcrever do rótulo (ingredientes, tabela nutricional) | 374 |
| Mesclar duplicado | 15 |
| Revisar código de barras | 14 |
| Corrigir valor (energia, sal, macronutrientes) | 6 |

## Entregas para o time de Master Data

- **[excel/solicitacao-correcao.xlsx](excel/solicitacao-correcao.xlsx):** a fila priorizada, com status e responsável; um validador de código de barras GS1; o registro de solicitações de correção, com buscas automáticas de produto e regra; e um simulador da lupa ANVISA. Tudo em fórmulas, gerado por `src/relatorio_semanal.py`.
- **[powerbi/nestle-master-data-audit.pbix](powerbi/nestle-master-data-audit.pbix):** painel em 5 páginas (visão geral, marcas e dimensões, benchmark, lupa ANVISA e fila de correção), com 17 medidas DAX. Foi montado sem o Power BI Desktop e conferido contra o SQL. Detalhes e limitações em [docs/powerbi.md](docs/powerbi.md).

## Como funciona

```
dump OFF (Parquet, 8 GB) ──► src/extrai.py (DuckDB) ──► CSVs do Brasil ──► src/carrega.py
                                                                               │
                      staging.* ──► sql/10_staging_para_dw.sql ──► dw.dim_* + dw.fato_*
                                                                               │
                                          sql/20_regras.sql ──► dw.fato_resultado_regra
                                                                               │
                  sql/30_views.sql ──► dw.vw_* (DQI, benchmark, lupa ANVISA)
                                                                               │
                                                     sql/90_conferencias.sql (falha se algo não bater)
```

- **DuckDB** só para ler o dump de 8 GB; **Postgres** para o modelo, as regras e as views.
- **Snapshots:** cada carga é datada. Rodar de novo daqui a um mês permite medir quanto a comunidade corrigiu (o Lead Time da semana 4).
- **Marcas:** [data/ref/marcas_grupo.csv](data/ref/marcas_grupo.csv) foi revisada à mão, uma decisão por tag. Nas marcas ambíguas, o produto só conta como Nestlé se o código de barras também tiver um prefixo de empresa da Nestlé (7891000, 7891008 ou 761303).

## Como reproduzir

Requisitos: [uv](https://docs.astral.sh/uv/) e PostgreSQL 16+ (os binários; o script cria um banco local na porta 5433, sem senha).

```bash
uv sync
scripts/db.sh init
curl -L -o data/raw/food.parquet https://huggingface.co/datasets/openfoodfacts/product-database/resolve/main/food.parquet
uv run python src/extrai.py data/raw/food.parquet --snapshot AAAA-MM-DD
uv run python src/carrega.py --snapshot AAAA-MM-DD
uv run python src/relatorio_semanal.py --snapshot AAAA-MM-DD
uv run python src/exporta_powerbi.py --snapshot AAAA-MM-DD
uv run pytest
```

O painel Power BI é montado a partir do que o `exporta_powerbi.py` gera; o passo a passo está em [docs/powerbi.md](docs/powerbi.md).

Para abrir o notebook de limpeza (com o banco rodando): `uv run --group notebook jupyter lab notebooks/`.

Para usar outro Postgres, defina `DATABASE_URL`. Se os binários não estiverem em `/Library/PostgreSQL/18/bin`, defina `PGBIN`.

## Estrutura

```
src/        extrai.py, carrega.py, relatorio_semanal.py, exporta_powerbi.py, visuais_powerbi.py
sql/        00_schema · 10_staging_para_dw · 20_regras · 30_views (com a fila) · 90_conferencias
data/ref/   marcas_grupo.csv (versionado); raw/ e processed/ ficam fora do Git
excel/      solicitacao-correcao.xlsx
powerbi/    nestle-master-data-audit.pbix
notebooks/  01_limpeza_explicada.ipynb (só lê; a limpeza roda em src/ e sql/)
docs/       catalogo-de-regras.md, decisoes.md, powerbi.md
tests/      funções SQL de código de barras
viabilidade/ scripts da semana 0
```
