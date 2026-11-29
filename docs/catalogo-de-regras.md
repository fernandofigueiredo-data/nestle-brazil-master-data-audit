# Catálogo de regras

Cada regra é uma consulta em `projetos/sql/20_regras.sql` e grava uma linha por produto em `dw.fato_resultado_regra` (`passou`, `valor_observado`). As dimensões seguem a linguagem usual de governança de dados.

**Índice de Qualidade do Cadastro (DQI):** % de produtos que passam em **todas** as regras de severidade Crítica (R01, R03, R04 e R08). View `dw.vw_dqi_produto`.

**"Não se aplica":** as regras de consistência e unicidade (R07 a R10) gravam `passou` nulo quando o produto não tem os dados para a conta (ex.: R07 sem gordura informada). O percentual de reprovação é sobre os produtos avaliados, e o nulo não reprova no DQI. A falta do dado já é cobrada pelas regras de completude (R05, R06).

| ID | Regra | Dimensão | Severidade | Padrão de origem | Como é medida | `valor_observado` |
|---|---|---|---|---|---|---|
| R01 | Código de barras com dígito verificador válido | Validade | Crítica | GS1 General Specifications | `dw.gtin_valido(code)`: aceita 8, 12, 13 ou 14 dígitos e confere o dígito verificador (pesos 3-1 sobre o GTIN-14) | o código |
| R02 | Produto marcado como Brasil com prefixo GS1 brasileiro | Conformidade | Alerta | Faixas de prefixo GS1 (789–790 = Brasil) | `dw.prefixo_gs1(code) IN ('789','790')`. É alerta, não erro: importados legítimos (Nespresso, Starbucks at Home) têm prefixo suíço | o prefixo |
| R03 | Categoria preenchida | Completude | Crítica | Cadastro mínimo de material | ao menos uma categoria no OFF | categoria mais específica |
| R04 | Lista de ingredientes preenchida | Completude | Crítica | RDC 727/2022 (lista de ingredientes obrigatória) | texto de ingredientes não vazio em algum idioma | nº de ingredientes reconhecidos |
| R05 | Conteúdo líquido informado e legível | Completude | Alta | Cadastro mínimo de material | `product_quantity` numérico e > 0 | o texto da quantidade |
| R06 | Tabela nutricional com os 8 itens exigidos desde a RDC 360/2003 | Completude | Alta | RDC 429/2020, Art. 5º (itens I, II e V a X) | presença de energia (kcal), carboidratos, proteínas, gorduras totais, saturadas, trans, fibra e sódio | itens que faltam |
| R07 | Energia coerente com 4·carb + 4·prot + 9·gord (tolerância de 20%) | Consistência | Alta | Fatores de Atwater (IN 75/2020, Anexo XXII) | diferença entre calculada e declarada ≤ 20% da declarada ou ≤ 5 kcal. Energia em kcal; sem kcal, kJ ÷ 4,184. Não se aplica sem energia e os três macronutrientes | razão calculada ÷ declarada |
| R08 | Carboidrato + proteína + gordura ≤ 105 g por 100 g | Consistência | Crítica | Plausibilidade física | soma dos macronutrientes informados ≤ 105. Não se aplica se nenhum foi informado | soma |
| R09 | Sal ≈ 2,5 × sódio | Consistência | Média | Conversão sódio → sal | \|sal − 2,5 × sódio\| ≤ 10% ou 0,01 g. Não se aplica sem os dois | sal ÷ sódio |
| R10 | Sem duplicado (mesmo dono, nome normalizado e mesma quantidade) | Unicidade | Alta | Cadastro mínimo de material | dono = empresa (ou a marca principal, sem empresa); nome por `dw.nome_normalizado` (minúsculas, sem acento, só letras e dígitos). Todos os códigos do grupo reprovam. Não se aplica sem nome, quantidade ou marca | até 3 códigos do mesmo grupo |
| R11 | Nome preenchido em português | Conformidade | Média | RDC 727/2022 (rótulo em língua portuguesa) | existe nome no campo `pt` do OFF. O campo `lang` não serve: marca "en" em produtos como "Biscoito Nescau" | idiomas em que há nome |
| R12 | Açúcares totais e adicionados informados (itens novos da RDC 429) | Completude | Alta | RDC 429/2020, Art. 5º (itens III e IV) | presença de `sugars` e `added-sugars` | itens que faltam |

## Por que a R06 não cobre os 10 itens da RDC 429

A RDC 429/2020 exige 10 itens na tabela nutricional (Art. 5º). Dois deles são novos: açúcares totais e açúcares adicionados. A regra entrou em vigor em 09/10/2022, com prazo de adequação até 09/10/2023. Um cadastro feito a partir de uma embalagem antiga não tinha como informar esses dois itens. Por isso a R06 cobre os 8 itens que já eram obrigatórios antes, e a R12 mede só os novos. Assim, a diferença entre as duas regras vira um achado (cadastro desatualizado), e não um erro contado duas vezes.

## Lupa ANVISA (Q3)

Limites da IN 75/2020, Anexo XV, conferidos no texto do DOU de 09/10/2020:

| Nutriente | Sólido ou semissólido (por 100 g) | Líquido (por 100 ml) |
|---|--:|--:|
| Açúcares adicionados | ≥ 15 g | ≥ 7,5 g |
| Gorduras saturadas | ≥ 6 g | ≥ 3 g |
| Sódio | ≥ 600 mg | ≥ 300 mg |

Categorias isentas (Anexo XVI) que importam para a Nestlé: leites e leite em pó (Ninho, Molico), leites fermentados sem açúcar adicionado, fórmulas infantis (NAN), alimentos para controle de peso e suplementos alimentares.

### Como a view `dw.vw_lupa` aplica a regra

- **Líquido ou sólido** pela unidade do conteúdo líquido (`e_liquido`). Sem unidade, o produto não entra.
- **Isenções** por categoria do OFF, na tabela `dw.ref_lupa_isenta` (mapeamento à mão para o Anexo XVI). Só entra a categoria isenta por inteiro: leite puro, leite em pó, iogurte natural, queijo, fórmula infantil, suplemento, substituto de refeição. As categorias genéricas `en:milks` e `en:milks-liquid-and-powder` só isentam quando são a categoria mais específica do produto, porque também são pai de leite aromatizado. **Composto lácteo não é leite** e não é isento.
- **Verificável** = entra na lupa e tem os três nutrientes (açúcares adicionados, gordura saturada, sódio). Os selos `alto_*` são calculados nutriente a nutriente; um produto sem açúcar adicionado informado ainda pode ser "alto em gordura saturada".
