# Painel Power BI: qualidade do cadastro Nestlé

## Resumo

Painel em 5 páginas sobre a qualidade do cadastro público dos produtos Nestlé no Brasil. Os dados vêm das views do PostgreSQL (`projetos/sql/`), e as 17 medidas DAX foram conferidas contra o SQL. O arquivo foi montado sem o Power BI Desktop, que não roda no Mac, com o editor [pbix-mcp](https://pypi.org/project/pbix-mcp/). O passo a passo está em [construcao.md](construcao.md).

## Objetivos

- Mostrar o índice de qualidade (DQI) e onde o cadastro falha
- Comparar a Nestlé com as concorrentes usando as mesmas regras
- Mostrar quantos produtos dá para conferir contra a lupa "ALTO EM" da ANVISA
- Entregar a fila de correção priorizada, com link para cada produto

## Perguntas respondidas pelo painel

1. Quão confiável é o cadastro? (Visão geral)
2. Onde estão os buracos: em que marcas e em que dimensões de qualidade? (Marcas e dimensões)
3. A Nestlé está melhor ou pior que as concorrentes? (Benchmark)
4. Dá para conferir a lupa "ALTO EM"? (Lupa ANVISA)
5. O que corrigir primeiro? (Fila de correção)

## Principais resultados

- **DQI: 26,2%** dos produtos Nestlé passam em todas as regras críticas (resto do Brasil: 19,0%)
- **1.115 produtos na fila de correção**
- **288 produtos (24,8%) verificáveis na lupa**; 147 deles com ao menos um selo

## Arquivos

| Arquivo | Descrição |
|---|---|
| `nestle-master-data-audit.pbix` | O painel (5 páginas, 5 tabelas, 17 medidas), com o layout reorganizado em 29/11/2026 |
| `layout_nestle-master-data-audit/` | Registro da reorganização do layout: inventário antes e depois, proposta do motor e `antes_depois.html` (esquema das 5 páginas) |
| `construcao.md` | Páginas, modelo, como foi montado, como atualizar e o que falta conferir |

<!-- Coloque aqui um print do painel aberto no Power BI Desktop ou no Service:
![Visão geral do painel](dashboard_screenshot.png)
-->

## Medidas DAX criadas

```dax
Produtos = COUNTROWS(Produto)
DQI = DIVIDE([Aprovados nas críticas], [Produtos])
Na fila = CALCULATE(COUNTROWS(Produto), Produto[na_fila] = 1)
Verificáveis na lupa = CALCULATE([Produtos], Produto[lupa_situacao] = "Verificável")
% reprovação = DIVIDE([Reprovações], [Avaliados])
DQI do grupo = DIVIDE(SUM(Grupo[aprovados_criticas]), SUM(Grupo[produtos]))
```

A lista completa está em `projetos/python/pipeline/exporta_powerbi.py` (`MEDIDAS`).

## Layout

O layout foi reorganizado com a skill [powerbi-layout-agent-automation](https://github.com/fernandofigueiredo-data/powerbi-layout-agent-automation): grid de 12 colunas em 1280×720 (unidade de 8 px, margem de 24 px, calha de 16 px) e leitura em Z. Só posição e tamanho dos visuais mudaram, conferido com `compare_pbix.py`. A nota de layout foi de 83,0 para 97,6. Nas páginas de marcas e da fila, a tabela que responde à pergunta da página ficou com altura cheia. As posições estão também em `projetos/python/pipeline/visuais_powerbi.py`.

## Limitações

- **Não foi aberto no Power BI Desktop nem no Service.** O arquivo passou no diagnóstico do pbix-mcp e as medidas batem com o SQL, mas a aparência (rótulos, fontes, tamanhos) não foi conferida.
- **Dados embutidos:** o botão "Atualizar" não busca dados novos. Para outro snapshot, veja [construcao.md](construcao.md).

## Tecnologias

![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?style=flat&logo=powerbi&logoColor=black)

- Power BI (.pbix montado com pbix-mcp)
- DAX: COUNTROWS, SUM, DIVIDE, CALCULATE

## Fonte dos dados

Open Food Facts, licença ODbL. Snapshot de 23/11/2026.
https://world.openfoodfacts.org
