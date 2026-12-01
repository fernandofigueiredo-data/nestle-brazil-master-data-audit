# Nestlé Brazil · Master Data Audit

[![GitHub](https://img.shields.io/badge/GitHub-fernandofigueiredo--data-222222?style=flat&logo=github)](https://github.com/fernandofigueiredo-data)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=flat&logo=postgresql&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?style=flat&logo=powerbi&logoColor=black)
![Excel](https://img.shields.io/badge/Excel-217346?style=flat&logo=microsoft-excel&logoColor=white)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=flat&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/fernandofigueiredoalves/)

> **O cadastro público dos produtos Nestlé vendidos no Brasil é bom o bastante para um consumidor, um varejista ou um app de nutrição confiar nele? Onde estão os buracos, e o que corrigir primeiro?**

Auditoria de qualidade de dados mestres sobre os **1.160 produtos Nestlé** (incluindo Garoto, Maggi, Nescau e Ninho) que o [Open Food Facts](https://world.openfoodfacts.org) lista no Brasil. O método é o de um time de Master Data: limpeza, regras de validação em SQL, índice de qualidade, benchmark contra concorrentes e fila de correção.

> **Projeto independente, sem vínculo com a Nestlé.** Usa apenas dados públicos do Open Food Facts (licença [ODbL](https://opendatacommons.org/licenses/odbl/1-0/)). O que se mede é a qualidade da informação **pública e colaborativa**: 1.159 dos 1.160 cadastros foram feitos pela comunidade, não pelo fabricante.

---

## In English

Master data quality audit of the 1,160 Nestlé products (including Garoto, Maggi, Nescau and Ninho) listed on Open Food Facts in Brazil, following a Master Data team's workflow: cleaning in pandas, 12 validation rules in PostgreSQL, a data quality index (DQI), a benchmark against 19 competitors and a prioritized correction queue, delivered in Power BI and Excel.

- **Only 26.2% of Nestlé products pass every critical rule**, still better than the rest of Brazil (19.0%). Nestlé ranks 9th of 20 companies measured with the same rules; Kraft Heinz leads with 47.3%.
- **The main weakness is consistency:** 167 of the 184 products failing the energy-vs-macronutrients rule have fat entered as 0 g (chocolates, biscuits, ice cream).
- **1,115 products enter the correction queue**, ranked by severity × popularity. SQL and pandas reach the same 1,160 products independently.

Independent project with no affiliation to Nestlé; public Open Food Facts data (ODbL). Snapshot of 2026-11-23.

## Sobre este projeto

Peça de portfólio para vagas de Master Data e BI. Ela cobre o caminho inteiro de um dado de cadastro: da extração de um arquivo público de 8 GB à planilha que o analista usa para pedir correções, passando pela limpeza em pandas, pelas regras em SQL e por um painel em Power BI. Cada decisão de limpeza está registrada com o número que a justificou ([docs/decisoes.md](docs/decisoes.md)).

Desenvolvido com apoio de IA (Claude Code). As perguntas, as regras e cada decisão de limpeza estão registradas com a justificativa, e os números foram conferidos por dois caminhos independentes: o pipeline em SQL e o notebook em pandas chegam aos mesmos 1.160 produtos.

<!-- Opcional: 1 ou 2 frases sobre você (formação, área atual, que tipo de vaga busca). -->

## Resultados (snapshot de 23/11/2026)

| Indicador | Nestlé Brasil | Resto do Brasil |
|---|--:|--:|
| Produtos | 1.160 | 37.176 |
| **Passam em todas as regras críticas (DQI)** | **26,2%** | **19,0%** |
| Sem lista de ingredientes (R04) | 68,6% | 75,9% |
| Sem categoria (R03) | 57,0% | 72,3% |
| Sem conteúdo líquido legível (R05) | 21,9% | 56,7% |
| Tabela nutricional incompleta (R06) | 86,4% | 89,6% |
| Energia não bate com os macronutrientes (R07)¹ | 19,8% | 11,7% |
| Possível duplicado (R10)¹ | 9,4% | 4,3% |

¹ Sobre os produtos que têm os dados para a conta. As 12 regras estão em [docs/catalogo-de-regras.md](docs/catalogo-de-regras.md).

- **Só 1 em cada 4 produtos Nestlé passa nas regras críticas.** Ainda assim, é melhor que o resto do Brasil (19,0%). Entre 20 empresas medidas com a mesma régua, a Nestlé fica em 9º; a Kraft Heinz (47,3%) lidera.
- **Onde a Nestlé está pior: consistência.** Dos 184 produtos que reprovam na R07, 167 têm gordura digitada como 0 g (chocolates, biscoitos, sorvetes). As concorrentes reprovam na mesma proporção (21,0%): o problema é das marcas grandes de chocolate e biscoito.
- **1.115 produtos entram na fila de correção**, priorizada por gravidade × popularidade. 706 pedem completar o cadastro, e 374, transcrever o rótulo.

## Projetos

### 🐍 Python: limpeza dos dados com pandas
**Ferramentas:** Python, pandas, Matplotlib
**Dados:** 38.336 produtos do Brasil no Open Food Facts
**Resultado principal:** a limpeza das marcas (9.163 grafias viraram 7.277) encontra os mesmos 1.160 produtos Nestlé que o pipeline em SQL, produto por produto.
📁 [Ver projeto](projetos/python/)

![Produtos Nestlé por marca e quantos estão sem unidade](projetos/python/marcas_sem_unidade.png)

---

### 🗄️ SQL: regras de qualidade no PostgreSQL
**Ferramentas:** PostgreSQL 18, SQL (CTEs, window functions, views), DuckDB
**Dados:** modelo dimensional com produto, marca, nutriente, tag e resultado por regra
**Resultado principal:** 12 regras de qualidade, índice de qualidade (DQI), benchmark contra 19 concorrentes e conferências que param a carga se algum número não bater.
📁 [Ver projeto](projetos/sql/)

---

### 📈 Power BI: painel de qualidade do cadastro
**Ferramentas:** Power BI, DAX
**Dados:** 5 tabelas exportadas do Postgres (15.365 linhas)
**Resultado principal:** 5 páginas (visão geral, marcas, benchmark, lupa ANVISA e fila) com 17 medidas DAX, conferidas contra o SQL, e layout reorganizado num grid de 12 colunas.
📁 [Ver projeto](projetos/powerbi/) | 🌐 [Ver painel online](https://app.powerbi.com/view?r=eyJrIjoiMWVkYWI3ODItN2M4Mi00ZWM5LThlMzMtY2NiODFiZDAyYmJjIiwidCI6IjI2MGZmOWM5LTM4OGYtNDdiYi04NjlhLTc3YTk1N2JmNzA4MiJ9)

![Painel Power BI: visão geral](projetos/powerbi/prints/1_visao_geral.png)

---

### 📊 Excel: planilha de solicitação de correção
**Ferramentas:** Excel (fórmulas, validação de dados, formatação condicional), gerado com openpyxl
**Dados:** a fila priorizada e os 1.160 produtos
**Resultado principal:** a fila de correção com status e responsável, um validador de código de barras GS1 e um simulador da lupa ANVISA, tudo em fórmulas.
📁 [Ver projeto](projetos/excel/)

---

### 📑 Apresentação: resultados em PowerPoint
**Ferramentas:** PowerPoint, python-pptx, PostgreSQL
**Dados:** os números do snapshot, consultados direto do banco
**Resultado principal:** 9 slides no formato contexto → dados → insight → implicações → próximos passos, respondendo às quatro perguntas do projeto.
📁 [Ver projeto](projetos/apresentacao/) | 📄 [Ver em PDF](projetos/apresentacao/nestle-master-data-audit.pdf)

---

## Como funciona

```
dump OFF (Parquet, 8 GB) ─► extrai.py (DuckDB) ─► CSVs do Brasil ─┬─► 01_limpeza_dados.ipynb (pandas)
                                                                    │
                                                                    └─► carrega.py ─► PostgreSQL
                                                                                         │
                       10_staging_para_dw ─► 20_regras ─► 30_views ─► 90_conferencias ◄──┘
                                                              │
                                  relatorio_semanal.py ◄──────┴──────► exporta_powerbi.py
                                  (Excel)                              (Power BI)
```

## Como reproduzir

Requisitos: [uv](https://docs.astral.sh/uv/) e PostgreSQL 16+ (os binários; o script cria um banco local na porta 5433, sem senha). Os dados não ficam no repositório: são baixados do Open Food Facts.

```bash
uv sync
scripts/db.sh init
curl -L -o data/raw/food.parquet https://huggingface.co/datasets/openfoodfacts/product-database/resolve/main/food.parquet
uv run python projetos/python/pipeline/extrai.py data/raw/food.parquet --snapshot AAAA-MM-DD
uv run python projetos/python/pipeline/carrega.py --snapshot AAAA-MM-DD
uv run python projetos/python/pipeline/relatorio_semanal.py --snapshot AAAA-MM-DD
uv run python projetos/python/pipeline/exporta_powerbi.py --snapshot AAAA-MM-DD
uv run pytest
```

Notebook de limpeza: `uv run --group notebook jupyter lab projetos/python/01_limpeza_dados.ipynb`. Para outro snapshot, troque `SNAPSHOT` na célula de caminhos.

Para usar outro Postgres, defina `DATABASE_URL`. Se os binários não estiverem em `/Library/PostgreSQL/18/bin`, defina `PGBIN`.

## Estrutura do repositório

```
nestle-brazil-master-data-audit/
├── README.md                      ← esta página
├── projetos/
│   ├── python/
│   │   ├── 01_limpeza_dados.ipynb ← limpeza com pandas
│   │   ├── marcas_sem_unidade.png
│   │   ├── pipeline/              ← extração, carga, Excel e Power BI
│   │   └── viabilidade/           ← scripts da semana 0
│   ├── sql/                       ← schema, carga, regras, views e conferências
│   ├── powerbi/                   ← .pbix e como foi montado
│   ├── excel/                     ← planilha de solicitação de correção
│   └── apresentacao/              ← resultados em PowerPoint e PDF
├── data/ref/marcas_grupo.csv      ← lista de marcas revisada à mão
├── docs/                          ← catálogo de regras e decisões
├── contexto.md                    ← objetivo, público e perguntas do projeto (memória da análise)
├── scripts/db.sh                  ← banco Postgres local
├── tests/                         ← testes das funções de código de barras
└── LICENSE                        ← MIT para o código; os dados seguem a ODbL
```

## Status

| Semana | Entrega | Status |
|---|---|---|
| 0 | Viabilidade | ✅ 29/10/2026 |
| 1 | Extração, modelo no Postgres, marcas revisadas, regras R01–R06 | ✅ 23/11/2026 |
| 2 | Regras R07–R12, benchmark, lupa ANVISA | ✅ 23/11/2026 |
| 3 | Fila de correção, planilha Excel, painel Power BI | ✅ 25/11/2026 |
| 4 | Snapshot 2 (quanto a comunidade corrigiu), README em inglês | — |

## Contato

- 💻 GitHub: [github.com/fernandofigueiredo-data](https://github.com/fernandofigueiredo-data)
- 💼 LinkedIn: [linkedin.com/in/fernandofigueiredoalves](https://www.linkedin.com/in/fernandofigueiredoalves/)

---

*Código: licença MIT ([LICENSE](LICENSE)). Dados: Open Food Facts (licença ODbL), dump de 22/11/2026, https://world.openfoodfacts.org*
