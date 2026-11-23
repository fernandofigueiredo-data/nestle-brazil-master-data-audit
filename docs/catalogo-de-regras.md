# Catálogo de regras

Cada regra é uma consulta em `sql/20_regras.sql` e grava uma linha por produto em `dw.fato_resultado_regra` (`passou`, `valor_observado`). As dimensões seguem a linguagem usual de governança de dados.

**Índice de Qualidade do Cadastro (DQI):** % de produtos que passam em **todas** as regras de severidade Crítica.

| ID | Regra | Dimensão | Severidade | Padrão de origem | Como é medida | `valor_observado` |
|---|---|---|---|---|---|---|
| R01 | Código de barras com dígito verificador válido | Validade | Crítica | GS1 General Specifications | `dw.gtin_valido(code)`: aceita 8, 12, 13 ou 14 dígitos e confere o dígito verificador (pesos 3-1 sobre o GTIN-14) | o código |
| R02 | Produto marcado como Brasil com prefixo GS1 brasileiro | Conformidade | Alerta | Faixas de prefixo GS1 (789–790 = Brasil) | `dw.prefixo_gs1(code) IN ('789','790')`. É alerta, não erro: importados legítimos (Nespresso, Starbucks at Home) têm prefixo suíço | o prefixo |
| R03 | Categoria preenchida | Completude | Crítica | Cadastro mínimo de material | ao menos uma categoria no OFF | categoria mais específica |
| R04 | Lista de ingredientes preenchida | Completude | Crítica | RDC 727/2022 (lista de ingredientes obrigatória) | texto de ingredientes não vazio em algum idioma | nº de ingredientes reconhecidos |
| R05 | Conteúdo líquido informado e legível | Completude | Alta | Cadastro mínimo de material | `product_quantity` numérico e > 0 | o texto da quantidade |
| R06 | Tabela nutricional com os 8 itens exigidos desde a RDC 360/2003 | Completude | Alta | RDC 429/2020, Art. 5º (itens I, II e V a X) | presença de energia (kcal), carboidratos, proteínas, gorduras totais, saturadas, trans, fibra e sódio | itens que faltam |
| R07 | Energia coerente com 4·carb + 4·prot + 9·gord (tolerância de 20%) | Consistência | Alta | Fatores de Atwater (IN 75/2020, Anexo XXII) | *semana 2* | razão calculada ÷ declarada |
| R08 | Carboidrato + proteína + gordura ≤ 105 g por 100 g | Consistência | Crítica | Plausibilidade física | *semana 2* | soma |
| R09 | Sal ≈ 2,5 × sódio | Consistência | Média | Conversão sódio → sal | *semana 2* | razão |
| R10 | Sem duplicado (mesmo nome normalizado e mesma quantidade) | Unicidade | Alta | Cadastro mínimo de material | *semana 2* | código do possível duplicado |
| R11 | Nome no idioma do país | Conformidade | Média | — | *semana 2* | idioma detectado |
| R12 | Açúcares totais e adicionados informados (itens novos da RDC 429) | Completude regulatória | Alta | RDC 429/2020, Art. 5º (itens III e IV) | *semana 2* | itens que faltam |

## Por que a R06 não cobre os 10 itens da RDC 429

A RDC 429/2020 exige 10 itens na tabela nutricional (Art. 5º). Dois deles são novos: açúcares totais e açúcares adicionados. A regra entrou em vigor em 09/10/2022, com prazo de adequação até 09/10/2023. Um cadastro feito a partir de uma embalagem antiga não tinha como informar esses dois itens. Por isso a R06 cobre os 8 itens que já eram obrigatórios antes, e a R12 mede só os novos. Assim, a diferença entre as duas regras vira um achado (cadastro desatualizado), e não um erro contado duas vezes.

## Lupa ANVISA (Q3, semana 2)

Limites da IN 75/2020, Anexo XV, conferidos no texto do DOU de 09/10/2020:

| Nutriente | Sólido ou semissólido (por 100 g) | Líquido (por 100 ml) |
|---|--:|--:|
| Açúcares adicionados | ≥ 15 g | ≥ 7,5 g |
| Gorduras saturadas | ≥ 6 g | ≥ 3 g |
| Sódio | ≥ 600 mg | ≥ 300 mg |

Categorias isentas (Anexo XVI) que importam para a Nestlé: leites e leite em pó (Ninho, Molico), leites fermentados sem açúcar adicionado, fórmulas infantis (NAN), alimentos para controle de peso e suplementos alimentares.
