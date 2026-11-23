# Decisões

Cada escolha de limpeza ou de regra, com o número que a justificou. Mais recente no topo.

## Semana 1 (23/11/2026)

### Snapshot 1 (23/11/2026)
- Dump com 4.807.583 produtos; última edição em 22/11/2026. Brasil: **38.336 produtos** (37.691 em 29/10).
- **Nestlé Brasil: 1.158 produtos, não 1.032.** A diferença é toda de método. Pelo método da viabilidade, os dois snapshots dão os mesmos 1.032:

  | Passo | Produtos |
  |---|--:|
  | Método da viabilidade (29/10 e 23/11) | 1.032 |
  | + normalização de maiúsculas e acentos nas tags (`xx:Nesfit` → `nesfit`) | 1.119 |
  | + lista de marcas revisada à mão | 1.169 |
  | + prova do prefixo GS1 nas marcas ambíguas | **1.158** |

  A viabilidade subestimava em 12%. Os percentuais por regra quase não mudam.
- **R06 fica como "Alta", fora do DQI.** Ela reprova 86,5% dos produtos Nestlé, e os itens que mais faltam são gordura trans (917) e fibra (730), não os macronutrientes (cerca de 210). A explicação mais provável é que voluntários não digitam os valores "0 g". Sem olhar as fotos dos rótulos não dá para separar "0 g não digitado" de "item ausente no rótulo", então a regra não entra no índice crítico. 184 produtos não têm nenhum nutriente.
- **DQI Nestlé Brasil no snapshot 1: 26,3%** (R01, R03 e R04 juntas).

### Fonte e escopo
- **Fonte:** dump Parquet do Open Food Facts no Hugging Face (`openfoodfacts/product-database`, `food.parquet`, cerca de 8 GB). A API estava fora do ar durante a viabilidade (29/10), e o dump é reprodutível: qualquer pessoa baixa o mesmo arquivo.
- **DuckDB só na extração, Postgres no resto.** O DuckDB filtra o Parquet de 8 GB em segundos. O modelo, as regras e as views ficam no Postgres, que é o que as vagas pedem.
- **Escopo carregado:** todos os produtos marcados com o país Brasil, de todas as marcas, para permitir o benchmark. O recorte da América Latina fica guardado em `data/raw/off_latam_<snapshot>.parquet` para o capítulo opcional.
- **Banco local sem senha:** cluster Postgres 18 dentro da pasta do projeto (`.pgdata/`, porta 5433, autenticação `trust` só em localhost), criado por `scripts/db.sh init`. Não mexe na instalação do sistema.

### Marcas (`data/ref/marcas_grupo.csv`)
- **As tags de marca vêm em dois formatos no mesmo dump:** `nescafe` (normalizada) e `xx:Nesfit` (com prefixo de idioma e grafia original). A extração tira o prefixo e normaliza como o OFF faz: minúsculas, sem acento, hífen no lugar de espaço e pontuação. Na viabilidade, sem nenhuma limpeza, o filtro achou 117 produtos; só tirando o prefixo, 1.032; normalizando, 1.119.
- **Lista revisada à mão**, com uma decisão por tag (`incluir`, `excluir`, `concorrente`, `verificar`) e o motivo, a partir das 73 tags candidatas encontradas na viabilidade.
- **Prefixo GS1 de empresa como segunda prova:** a Nestlé Brasil usa `7891000`, a Garoto `7891008` e a Nestlé S.A. (Suíça) `761303`. Nas marcas ambíguas (`crunch`, `chandelle`, `starbucks`), o produto só conta como Nestlé se o código também tiver um desses prefixos. Motivo: "Crunch" aparece num sorvete de outra empresa (prefixo 7898686) e "Chandelle" num chantilly (7898755).
- **Excluídas:** `native` (Native Alimentos), `classic` (ambígua), `sensacao` (doce de leite de outra empresa), `ideal` (polpas e sucos), `momoca` (Mococa), `bold-crunch` (barra Bold), `soprole` (marca chilena).
- **A verificar:** `nestle-waters-brasil` (São Lourenço, 2 produtos). Falta confirmar se o negócio de águas no Brasil ainda é da Nestlé. Por ora, fica fora.
- **Marcas da Nestlé de outros países marcadas como Brasil** (Savory e Goodnes, do Chile e da Espanha) **entram no grupo**: são da Nestlé, e o erro de país é capturado pela R02.

### Regras
- **Limites da lupa conferidos no texto oficial** da IN 75/2020, Anexo XV (DOU, 09/10/2020): açúcares adicionados ≥ 15 g/100 g ou ≥ 7,5 g/100 ml; gorduras saturadas ≥ 6 g/100 g ou ≥ 3 g/100 ml; sódio ≥ 600 mg/100 g ou ≥ 300 mg/100 ml. Os valores das fontes secundárias da viabilidade estavam certos.
- **Exceções da lupa (IN 75, Anexo XVI):** 18 categorias, entre elas leites, leite em pó, leites fermentados sem açúcar adicionado, queijos, fórmulas infantis, alimentos para controle de peso e suplementos. Para a Nestlé, isso tira Ninho e NAN do cálculo. Entram na Q3 (semana 2).
- **A tabela nutricional tem 10 itens obrigatórios, não 7** (RDC 429/2020, Art. 5º): valor energético, carboidratos, açúcares totais, açúcares adicionados, proteínas, gorduras totais, saturadas, trans, fibra e sódio. O plano estava errado.
- **R06 cobre só os 8 itens que já eram obrigatórios antes da RDC 429** (RDC 360/2003). Açúcares totais e adicionados vão para a R12. Motivo: um produto com rótulo anterior a out/2022 não tinha como informar açúcar adicionado, e não deve ser punido duas vezes pelo mesmo motivo.
- **Datas da RDC 429:** publicada em 09/10/2020 e em vigor 24 meses depois (09/10/2022). Produtos já à venda tiveram mais 12 meses (até 09/10/2023) e podem ser vendidos até o fim da validade (Art. 50 e 51). É o marco da hipótese da Q3.
- **Valores "como vendido":** os limites valem para o alimento tal como exposto à venda (RDC 429, Art. 19). A extração usa o campo `100g` do OFF, não o `prepared_100g`.
- **Líquido × sólido:** pela unidade do conteúdo líquido (`ml` = líquido, `g` = sólido). Sem unidade, `e_liquido` fica nulo e o produto não entra na lupa.
- **R05 exige conteúdo legível**, não só texto: `product_quantity` numérico e maior que zero. Um "1 un" sem peso não passa.
- **`completeness` do OFF não vira KPI.** A mediana é 0,46 para todas as empresas, então ela não discrimina ninguém (medido na viabilidade).
