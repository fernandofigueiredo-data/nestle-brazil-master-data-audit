# Painel Power BI

`projetos/powerbi/nestle-master-data-audit.pbix` · 5 páginas de 1280 × 720 · snapshot de 23/11/2026

## Páginas

| Página | Pergunta | Visuais |
|---|---|---|
| **Visão geral** | Quão confiável é o cadastro? | Cartões: DQI, produtos, produtos na fila, % verificável na lupa. Barras: % reprovado por regra; fila por tipo de correção |
| **Marcas e dimensões** | Onde estão os buracos? | Segmentação por dimensão de qualidade. Tabela por marca (produtos, DQI, reprovações). Barras por dimensão |
| **Benchmark** | A Nestlé está melhor ou pior que as concorrentes? | DQI das 21 empresas. % reprovado por regra: Nestlé × concorrentes × resto do Brasil |
| **Lupa ANVISA** | Dá para conferir a lupa "ALTO EM"? | Cartões: verificáveis, %, com selo. Barras por situação na lupa; selos por nutriente |
| **Fila de correção** | O que corrigir primeiro? | Segmentação por tipo de correção. Tabela priorizada com link para a página do produto no Open Food Facts |

## Modelo

```
Produto (1.160) ◄── Resultado (13.920) ──► Regra (12) ◄── Benchmark (252) ──► Grupo (21)
```

- **Produto:** um produto Nestlé por linha, com DQI, fila e lupa já calculados no Postgres.
- **Resultado:** produto × regra (`reprovado`, `avaliado`; "não se aplica" tem `avaliado` = 0).
- **Grupo** e **Benchmark:** todas as empresas, já agregadas (Nestlé, 19 concorrentes e "Demais marcas").
- **17 medidas DAX**, listadas em `projetos/python/pipeline/exporta_powerbi.py` (`MEDIDAS`). As principais:

```dax
DQI = DIVIDE([Aprovados nas críticas], [Produtos])
% reprovação = DIVIDE([Reprovações], [Avaliados])
Na fila = CALCULATE(COUNTROWS(Produto), Produto[na_fila] = 1)
Verificáveis na lupa = CALCULATE([Produtos], Produto[lupa_situacao] = "Verificável")
DQI do grupo = DIVIDE(SUM(Grupo[aprovados_criticas]), SUM(Grupo[produtos]))
```

O filtro de dimensão da página 2 muda as reprovações, mas não o DQI. O DQI é por produto (passa ou não em todas as críticas), e a relação Resultado → Produto filtra num sentido só.

## Como foi montado

Sem o Power BI Desktop, que não roda no Mac, com o editor [pbix-mcp](https://pypi.org/project/pbix-mcp/) chamado pelo Claude Code:

1. `uv run python projetos/python/pipeline/exporta_powerbi.py --snapshot 2026-11-23`: lê as views do Postgres e grava um NDJSON por tabela, mais `modelo.json` (colunas, tipos, relações e medidas), em `data/processed/<snapshot>/powerbi/`.
2. `pbix_create`, com as tabelas, as relações e as medidas do `modelo.json`.
3. `pbix_set_theme` com [tema-master-data-audit.json](tema-master-data-audit.json) (cores, Arial, fundo da página e cartões).
4. `uv run python projetos/python/pipeline/visuais_powerbi.py`: gera a configuração de cada visual (posição, campos e ordenação). Cada item vira uma chamada a `pbix_add_visual`, seguida de `pbix_format_visual` para o título.
5. `pbix_doctor`: diagnóstico de todas as camadas do arquivo (sem erros), e `pbix_evaluate_dax` para conferir as medidas contra o SQL.

## Como atualizar para um novo snapshot

Os dados estão embutidos no arquivo: não há conexão com o Postgres, então o botão "Atualizar" não traz dados novos.

1. Carregue o snapshot novo (`projetos/python/pipeline/extrai.py` e `projetos/python/pipeline/carrega.py`).
2. Rode `projetos/python/pipeline/exporta_powerbi.py --snapshot <nova data>`.
3. Regrave cada tabela com `pbix_set_table_data` (o layout e as medidas não mudam) e atualize a data nos títulos das páginas.

## O que ainda falta conferir no Power BI

- **Aparência:** conferida na versão publicada no Power BI Service, antes e depois do tema e dos ajustes de acabamento (prints em `prints/`, 30/11/2026). Os textos que ainda ficam apertados estão em "Limitações", no README desta pasta.
- **GIF para o README:** os prints das 5 páginas já estão no README; falta gravar uma navegação de 20 segundos pelas páginas.
