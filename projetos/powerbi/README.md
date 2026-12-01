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
| `tema-master-data-audit.json` | Tema do Power BI (Exibir → Temas → Procurar temas), feito a partir do design system da apresentação |
| `prints/` | Um print de cada página da versão publicada |
| `construcao.md` | Páginas, modelo, como foi montado, como atualizar e o que falta conferir |

🌐 **Painel online:** [abrir no Power BI](https://app.powerbi.com/view?r=eyJrIjoiMWVkYWI3ODItN2M4Mi00ZWM5LThlMzMtY2NiODFiZDAyYmJjIiwidCI6IjI2MGZmOWM5LTM4OGYtNDdiYi04NjlhLTc3YTk1N2JmNzA4MiJ9) (publicado na web, sem login)

## Páginas

**1 · Visão geral:** quão confiável é o cadastro?
![Visão geral](prints/1_visao_geral.png)

**2 · Marcas e dimensões:** onde estão os buracos?
![Marcas e dimensões](prints/2_marcas_e_dimensoes.png)

**3 · Benchmark:** a Nestlé está melhor ou pior que as concorrentes?
![Benchmark](prints/3_benchmark.png)

**4 · Lupa ANVISA:** dá para conferir o selo "ALTO EM"?
![Lupa ANVISA](prints/4_lupa_anvisa.png)

**5 · Fila de correção:** o que corrigir primeiro?
![Fila de correção](prints/5_fila_de_correcao.png)

Prints da versão publicada, refeitos em 30/11/2026 depois de republicar o `.pbix` com o tema e os ajustes de acabamento (1280×720, resolução 2x).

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

O layout foi reorganizado com a skill [powerbi-layout-agent-automation](https://github.com/fernandofigueiredo-data/powerbi-layout-agent-automation): grid de 12 colunas em 1280×720 (unidade de 8 px, margem de 24 px, calha de 16 px) e leitura em Z. Só posição e tamanho dos visuais mudaram, conferido com `compare_pbix.py`. A nota de layout foi de 83,0 para 97,6. Nas páginas de marcas e da fila, a tabela que responde à pergunta da página ficou com altura cheia. Depois dos primeiros prints, os cabeçalhos passaram de 64 para 80 px, e o conteúdo desceu 16 px, ainda no grid. As posições estão também em `projetos/python/pipeline/visuais_powerbi.py`.

## Tema

O painel usa o tema [tema-master-data-audit.json](tema-master-data-audit.json), feito a partir do [design system da apresentação](../apresentacao/design-system.md) e aplicado com o pbix-mcp (`pbix_set_theme`):

- **Página e cartões:** fundo `#F4F1ED`, visuais em cartões brancos com borda `#DDD5CB` e cantos arredondados, como nos slides. O fundo deixa de ser transparente: no modo escuro do navegador, a página ficava preta.
- **Texto:** Arial em tudo. Títulos em marrom oak `#64513D`, números dos cartões em azul `#0072AD` e cabeçalho das tabelas em marrom com texto branco.
- **Gráficos:** barras em cinza quente `#978A78`, e o que importa em azul: a Nestlé no DQI por empresa, "Verificável" na lupa e "Completar cadastro" na fila. No benchmark por regra, a série Nestlé é a azul. O cinza do PowerPoint (`#B5A898`) foi escurecido no painel para passar de 3:1 sobre branco (3,4:1), o contraste mínimo do WCAG para elementos gráficos.

## Acabamento

Os primeiros prints da versão publicada (30/11/2026) mostraram seis defeitos, corrigidos no `.pbix` com o pbix-mcp, sem mexer em medidas, e conferidos nos prints refeitos depois de republicar:
- cabeçalhos de 64 para 80 px, porque o subtítulo da Visão geral cortava (o conteúdo desceu 16 px);
- títulos de eixo e cabeçalhos de segmentador desligados, porque mostravam o nome cru do campo (`regra`, `tipo_correcao`);
- mais espaço para os rótulos das regras no Benchmark, que ficavam truncados;
- larguras de coluna na tabela da fila, com quebra de linha e o link do OFF como ícone: prioridade, ação e link aparecem sem rolagem;
- o caminho novo da planilha (`projetos/excel/`) no subtítulo da fila;
- nome de exibição da marca ("Nestlé", "KitKat", "Nature's Heart") no lugar da tag do Open Food Facts, juntando variantes como `nestle`, `nestl` e `nestle5`: de 52 tags para 39 marcas.

## Limitações

- **Textos ainda apertados nos prints novos:** "Transcrever do rótulo" é cortado no gráfico da Visão geral e no segmentador da fila, e na tabela da fila o código de barras e os cabeçalhos "Posição" e "Prioridade" quebram em duas linhas.
- **Dados embutidos:** o botão "Atualizar" não busca dados novos. Para outro snapshot, veja [construcao.md](construcao.md).

## Tecnologias

![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?style=flat&logo=powerbi&logoColor=black)

- Power BI (.pbix montado com pbix-mcp)
- DAX: COUNTROWS, SUM, DIVIDE, CALCULATE

## Fonte dos dados

Open Food Facts, licença ODbL. Snapshot de 23/11/2026.
https://world.openfoodfacts.org
