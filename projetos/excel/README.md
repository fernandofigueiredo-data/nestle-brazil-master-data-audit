# Planilha de solicitação de correção (Excel)

## Resumo

A planilha que um analista de Master Data usaria no dia a dia: a fila dos produtos Nestlé com problema no cadastro, priorizada, com status e responsável, mais ferramentas para validar um código de barras e simular a lupa "ALTO EM" da ANVISA. Tudo em fórmulas, para que quem abrir veja a regra e possa testar outros valores. A planilha é gerada a partir do PostgreSQL por `projetos/python/pipeline/relatorio_semanal.py`.

## Objetivos

- Transformar o resultado das regras em uma lista de trabalho priorizada
- Registrar pedidos de correção com buscas automáticas de produto e regra
- Validar o dígito verificador de um código de barras (GS1) com fórmulas
- Simular a rotulagem frontal da ANVISA a partir dos nutrientes

## Principais resultados

- **Fila:** os 100 produtos mais prioritários de 1.114 com alguma regra reprovada. A prioridade é `pontos de gravidade × (1 + LN(1 + leituras))`.
- **Conferida sem Excel:** as fórmulas foram calculadas com a biblioteca `formulas`. Zero erros, e as 100 prioridades da aba Fila são iguais às do banco.
- **Exemplo real** na aba Solicitações: o Bono Fininho Chocolate declara 443 kcal por 100 g com gordura de 0 g e reprova na R07.

## Arquivos

| Arquivo | Descrição |
|---|---|
| `solicitacao-correcao.xlsx` | 7 abas: Leia-me, Fila, Validador, Solicitações, Lupa, Regras e Produtos |

| Aba | O que tem |
|---|---|
| Leia-me | Como usar a planilha |
| Fila | Os 100 produtos mais prioritários, com Status para preencher |
| Validador | Cole um código de barras: confere o dígito verificador GS1 e o prefixo |
| Solicitações | Registro de pedidos; produto, regra e prioridade se preenchem sozinhos |
| Lupa | Simulador da rotulagem frontal (IN 75/2020, Anexo XV) |
| Regras | Catálogo das 12 regras, com severidade e ação sugerida |
| Produtos | Todos os 1.158 produtos Nestlé, base das buscas |

## Tecnologias

![Excel](https://img.shields.io/badge/Excel-217346?style=flat&logo=microsoft-excel&logoColor=white)

- Excel (abre e recalcula as fórmulas ao abrir)
- Funções: ÍNDICE + CORRESP, SE, SEERRO, SOMARPRODUTO, EXT.TEXTO, MOD, LN, CONT.SE
- Validação de dados (listas de status) e formatação condicional
- openpyxl (Python) para gerar o arquivo

## Fonte dos dados

Open Food Facts, licença ODbL. Snapshot de 23/11/2026.
https://world.openfoodfacts.org
