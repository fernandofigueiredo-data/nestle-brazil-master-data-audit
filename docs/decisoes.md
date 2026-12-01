# Decisões

Cada escolha de limpeza ou de regra, com o número que a justificou. Mais recente no topo. Os números de cada seção são os da data dela; os atuais estão no README.

## Tema do painel Power BI (30/11/2026)

- **O painel ganhou o design system da apresentação** (`projetos/powerbi/tema-master-data-audit.json`), aplicado com `pbix_set_theme` no lugar do tema "Cadastro em dia". Ficaram fundo `#F4F1ED` com cartões brancos, Arial, títulos em marrom oak, números em azul e barras em cinza quente, com o que importa em azul por ponto de dado.
- **Fundo da página opaco.** O fundo era transparente e, no modo escuro do navegador, a página publicada aparecia preta, com os números quase sumindo.
- **Cinza mais escuro no painel.** O `#B5A898` dos slides tem 2,3:1 sobre branco; nas barras do painel entra o `#978A78` (3,4:1), acima do mínimo de 3:1 do WCAG para elementos gráficos.
- **Cores fixas dos cabeçalhos** trocadas pelas do tema (`#1F3A5F` → `#64513D`, `#555555` → `#6B6159`), também em `visuais_powerbi.py`.
- Conferido: `pbix_doctor` sem erros e as mesmas medidas (Produtos 1.160, DQI 26,2%, Na fila 1.115). Republicado e conferido nos prints novos de `projetos/powerbi/prints/` (mesmo dia): tema, cabeçalhos, nomes de marca e Nestlé em azul no benchmark aparecem como esperado.

## Acabamento do painel Power BI (30/11/2026)

Os prints da versão publicada (Power BI Service, "publicar na web") mostraram seis defeitos que o pbix-mcp não enxerga, porque não desenha a página. Todos foram corrigidos no `.pbix` e no código que o gera (`visuais_powerbi.py` e `exporta_powerbi.py`), sem mexer em medidas. Conferido: `pbix_doctor` sem erros, as mesmas medidas (Produtos 1.160, DQI 26,2%, Na fila 1.115) e as 25 posições iguais às do código.

- **Cabeçalho de 64 para 80 px.** O subtítulo da Visão geral cortava embaixo. O conteúdo das páginas 1, 2, 3 e 5 desceu 16 px e perdeu 16 px de altura, como já era na Lupa.
- **Sem título de eixo nem cabeçalho de segmentador.** Mostravam o nome cru do campo (`regra`, `tipo_correcao`, `dimensao`). O título de cada visual já diz o que ele mostra.
- **Rótulos das regras no Benchmark.** O gráfico perdeu largura na reorganização, e os rótulos truncavam ("R01 · Código de ba…"). O eixo de categorias ganhou mais espaço (`maxMarginFactor` 40%).
- **Tabela da fila sem rolagem horizontal.** Ganhou larguras fixas (992 de 1.024 px), quebra de linha, e o link do OFF virou ícone (coluna `WebUrl`).
- **Caminho da planilha.** O subtítulo da fila ainda citava `excel/`; passou a `projetos/excel/`.
- **Nome de exibição da marca.** O painel mostrava a tag do OFF ("nestle", "nestl", "nature-s-heart"). O exportador agora traduz por um mapa (`NOMES_MARCA`) e junta as variantes da mesma marca: 52 tags viraram 39 marcas, e "Nestlé" passou a ter 730 produtos (720 + `nestl` + `nestle5`). A marca só muda no painel; o SQL e a planilha continuam com a tag.

## Layout do painel Power BI (29/11/2026)

- **Reorganizado com a skill [powerbi-layout-agent-automation](https://github.com/fernandofigueiredo-data/powerbi-layout-agent-automation)** (v0.3.1): grid de 12 colunas em 1280×720 (unidade de 8 px, margem de 24 px, calha de 16 px) e leitura em Z. Só posição e tamanho dos 25 visuais mudaram (`compare_pbix.py`: ok). A nota de layout foi de 83,0 para 97,6. O registro está em `projetos/powerbi/layout_nestle-master-data-audit/`.
- **Dois ajustes manuais na proposta do motor.** Em "Marcas e dimensões", a tabela por marca, que responde à pergunta da página, ficou à esquerda com altura cheia; o motor a levava para a base com 256 px. Na "Fila de correção", a tabela da fila ocupa 10 colunas em altura cheia, com o filtro e o cartão na coluna da direita.
- **A versão reorganizada substituiu o `.pbix` original**, e as posições em `projetos/python/pipeline/visuais_powerbi.py` foram atualizadas para bater com ela (25 de 25 visuais iguais). Assim, montar o painel de novo pelo código não volta ao layout antigo.
- **Não conferido:** a aparência no Power BI Desktop. O pbix-mcp não desenha a página; o cartão "Produtos na fila", que ficou 48 px mais estreito, é o primeiro lugar a olhar.

## Marca `nestle-ninho` (29/11/2026)

O notebook de limpeza com pandas (`projetos/python/01_limpeza_dados.ipynb`) achou 2 produtos Ninho fora da contagem. Quem cadastrou escreveu "Nestlé Ninho" sem vírgula, e a marca virou uma tag só, `nestle-ninho`, que não estava na lista. Os dois produtos são "LEITE PO NINHO INTEGRAL" (7891000325858, prefixo da Nestlé, 16 leituras) e "Leite Nestlé Ninho Zero Lactose" (7898215157410).

- **Decisão:** `nestle-ninho` entrou em `data/ref/marcas_grupo.csv` como marca do grupo, sem exigir o prefixo GS1, como a própria `ninho`.
- **Efeito no snapshot 1:** produtos Nestlé de 1.158 para 1.160; fila de 1.114 para 1.115 (o produto novo é de "completar cadastro"); verificáveis na lupa continuam 288, mas o percentual cai de 24,9% para 24,8%. O DQI (26,2%), o 9º lugar no benchmark e a R07 (19,8%) não mudam. Nas outras regras, a taxa da Nestlé muda no máximo 0,1 ponto (R04 68,6%, R05 21,9%, R06 86,4%, R09 4,6%, R11 33,1%, R12 67,3%).
- **Refeito:** carga no Postgres (conferências zeradas), planilha, export do Power BI e as 5 tabelas do `.pbix`. No `.pbix`, as medidas conferem com o SQL: Produtos 1.160, DQI 26,2%, Na fila 1.115, R04 796 de 1.160.
- **Notebook:** a marca de cada produto agora é escolhida com `sort_values(..., kind='stable')`. Sem isso, um produto com duas marcas específicas (Garoto e Talento) podia mudar de marca entre uma execução e outra.

## Notebook de limpeza (27/11/2026)

Um notebook de aprofundamento (`notebooks/01_limpeza_explicada.ipynb`, commit 8d65618; saiu do portfólio na reorganização de 29/11/2026) mostrou cada decisão de limpeza com os dados na tela. Ele só consultava o banco e o dump: a lógica continua em `projetos/python/pipeline/extrai.py` e no SQL. Montar o notebook revelou quatro pontos novos. Nenhum muda os números já publicados.

- **A tag `nan` é uma marca.** A NAN (fórmula infantil) tem a tag `nan`, e o pandas, com as opções padrão, lê esse texto como valor vazio. Perderia 2 produtos. O notebook lê a lista com `keep_default_na=False`. A carga no Postgres não tem o problema, porque lê o CSV como texto.
- **Categorias também precisam de normalização.** Entre os produtos com `en:milks`, há 3 erros de isenção da lupa, todos vindos da categoria. A bebida láctea Nescau está isenta, porque foi cadastrada como "leite pasteurizado". O "Leite integral em pó" ficou fora da isenção, porque a categoria foi digitada à mão (`pt:Leite em pó`). O "Leite Ninho" também ficou fora, porque a categoria mais específica é a genérica "laticínios". O efeito na lupa é pequeno, mas normalizar as tags de categoria, como já é feito com as marcas, fica como melhoria.
- **Unidade só pelo campo estruturado.** 58 produtos têm o número do conteúdo e o texto com a unidade ("1 kg"), mas o campo de unidade está vazio. A carga não tenta ler a unidade do texto livre, então esses 58 contam como "sem unidade" na lupa.
- **Valor na base errada passa por todas as regras.** Quatro cadastros de Nescau em pó declaram 7 g de açúcar adicionado por 100 g, contra perto de 70 g esperados. Pegar esse tipo de erro exigiria uma faixa esperada por categoria; fica como limitação.

## Semana 3 (25/11/2026)

### Fila de correção (Q4, `dw.vw_fila_correcao`)
- **Uma linha por produto, não por regra.** Quem corrige abre a página do produto uma vez e resolve tudo o que estiver ali. A coluna `regras_reprovadas` lista todas as regras, e `acao_principal` traz a ação da mais grave (crítica antes de alta, depois pelo número da regra).
- **Alertas não abrem chamado.** A R02 (prefixo fora do Brasil) sozinha não entra na fila: importado legítimo tem prefixo de fora.
- **Prioridade = pontos × (1 + ln(1 + leituras)).** Pontos: Crítica 5, Alta 3, Média 1 por regra reprovada. As leituras (`scans_n`) vão de 0 a 27 nos produtos Nestlé, com mediana 0, então a popularidade multiplica a gravidade por no máximo 4,3. Com a leitura linear, o Nescau (27 leituras) passaria na frente de qualquer produto vazio só por ser popular.
- **1.114 dos 1.158 produtos Nestlé estão na fila.** Pela regra mais grave: completar cadastro (705), transcrever do rótulo (374), mesclar duplicado (15), revisar código (14) e corrigir valor (6). A "correção de valor" parece pequena porque a R07 é Alta e quase sempre aparece junto com uma crítica de completude, que vem primeiro.
- **O topo da fila é de produtos lidos e quase vazios**, como "Capuchino" (6 leituras, 6 regras) e "Nestlé Especialidades" (5 leituras, 6 regras).
- **Limite da fila:** ela só pega o que as regras pegam. O Nescau Lata 350 g, com 7 g de açúcar adicionado por 100 g (um achocolatado tem perto de 70 g), não reprova em nenhuma regra. Ficou como exemplo na aba Lupa da planilha.

### Planilha (`projetos/excel/solicitacao-correcao.xlsx`, gerada por `projetos/python/pipeline/relatorio_semanal.py`)
- **Fórmulas, não números colados.** Prioridade, dígito verificador, buscas de produto e regra e selos da lupa são fórmulas, para que quem abrir veja a regra e possa testar outros valores.
- **Conferida sem Excel.** Sem LibreOffice nesta máquina, as fórmulas foram calculadas com a biblioteca `formulas` (motor de Excel em Python). Resultado: zero erros; as 100 prioridades da aba Fila iguais às do banco; os 7 códigos do validador com o mesmo resultado de `dw.gtin_valido` e dos testes.
- **O Excel recalcula ao abrir** (`fullCalcOnLoad`), porque o `openpyxl` grava as fórmulas sem os valores.
- **Exemplo real na aba Solicitações:** Bono Fininho Chocolate (7891000304877), 443 kcal por 100 g com gordura de 0 g, reprovado na R07.

### Painel Power BI (`projetos/powerbi/nestle-master-data-audit.pbix`)
- **Montado sem o Power BI Desktop**, que não roda no Mac, com o editor [pbix-mcp](https://pypi.org/project/pbix-mcp/). Dados: `projetos/python/pipeline/exporta_powerbi.py`. Páginas e visuais: `projetos/python/pipeline/visuais_powerbi.py`. O `.pbix` é binário, então a especificação em código é o que se revisa no Git.
- **Modelo pequeno de propósito:** os 1.158 produtos Nestlé em detalhe (Produto, Resultado) e o resto do Brasil já agregado (Grupo, Benchmark). 15.339 linhas no total.
- **Dados embutidos, sem conexão com o Postgres.** O "Atualizar" do Power BI não busca dados novos. Para outro snapshot, rode o exportador de novo e regrave as tabelas (ver `docs/powerbi.md`).
- **Medida "Na fila" com `CALCULATE`, não `SUM`.** Com `SUM`, o gráfico por tipo de correção mostrava uma barra "(em branco)" com zero para os 44 produtos fora da fila.
- **Situação na lupa com precedência:** isento > sem unidade > falta nutriente > verificável. Os 6 produtos isentos e sem unidade contam como isentos, então os totais são 35 + 305 + 530 + 288 = 1.158. Na semana 2, a tabela somava 311 "sem unidade" porque contava esses 6 duas vezes.
- **Conferido contra o SQL** com o motor de DAX do pbix-mcp: DQI 26,2%, fila 1.114, verificáveis 288 e com selo 147 e 209; as 12 taxas por regra; o ranking das 21 empresas; as taxas por dimensão, marca e tipo de empresa. Tudo bate.
- **Achado novo do benchmark:** na R07 (energia × macronutrientes), a Nestlé reprova 19,8%, as concorrentes 21,0% e o resto do Brasil 10,7%. O problema de "gordura 0 g" é das marcas grandes de chocolate e biscoito, não só da Nestlé.
- **Não verificado:** a aparência do painel (fontes, quebras de rótulo, cortes). O arquivo passou no diagnóstico do pbix-mcp, mas não foi aberto no Power BI Desktop nem no Service.

## Semana 2 (23/11/2026)

### Regras R07–R12 (snapshot 1)
| Regra | Nestlé: reprovados ÷ avaliados | Resto do Brasil |
|---|--:|--:|
| R07 energia × macronutrientes | 184 ÷ 927 (19,8%) | 11,7% |
| R08 macronutrientes > 105 g | 13 ÷ 953 (1,4%) | 0,5% |
| R09 sal × sódio | 26 ÷ 559 (4,7%) | 2,5% |
| R10 possível duplicado | 84 ÷ 895 (9,4%) | 4,3% |
| R11 sem nome em português | 384 ÷ 1.158 (33,2%) | 53,0% |
| R12 sem açúcares totais e adicionados | 780 ÷ 1.158 (67,4%) | 74,2% |

- **"Não se aplica" virou nulo em `passou`.** Sem gordura informada, a R07 não tem como dar certo nem errado. Contar como aprovado inflaria a regra; contar como reprovado puniria duas vezes o que a R06 já cobra. A coluna `passou` deixou de ser `NOT NULL`, e a conferência 5 garante que o nulo só aparece em R07–R10.
- **R07: gordura digitada como zero.** Dos 184 produtos Nestlé reprovados, 168 declaram mais energia do que os macronutrientes explicam, e 167 têm gordura = 0 g (chocolates Talento e Alpino, biscoitos Bono, sorvetes). O zero é um valor digitado, não um campo vazio: não aparece na R06. É o achado de consistência mais forte até aqui.
- **R07: tolerância de 20% ou 5 kcal.** Os 20% são a tolerância do próprio rótulo. Os 5 kcal evitam reprovar água e bebida zero por arredondamento. Com só os 20%, seriam 186 reprovados, não 184.
- **R08 entra no DQI.** É crítica: mais de 105 g de macronutrientes em 100 g não existe. Muda pouco o índice (26,3% → 26,2%), porque quem reprova na R08 quase sempre já reprova em outra crítica.
- **R10: todos os códigos do grupo reprovam.** Qual código fica é decisão de quem conhece o produto. Os 84 produtos Nestlé formam grupos como "Chocolate ao Leite Alpino 85 g" com dois códigos e "GOODNES Postre PROTEIN 115 g" com seis. O dono é a empresa, para que um "Leite Condensado 395 g" de duas marcas diferentes não vire duplicado.
- **R11 mede o campo `pt`, não o `lang`.** O `lang` do OFF diz "en" em 146 produtos Nestlé, entre eles "Biscoito Nescau" e "Nescafé solúvel forte". A extração passou a gravar em que idiomas o nome está preenchido (`fato_tag`, tipo `nome_idioma`).
- **R12 separa rótulo antigo de cadastro incompleto.** Dos 156 produtos Nestlé com a R06 completa, 25 (16%) não têm os itens novos da RDC 429.

### DQI e benchmark (Q2)
- **DQI Nestlé: 26,2%**, contra 19,0% no resto do Brasil. Entre as 19 concorrentes da lista, a Nestlé fica no meio: 9ª de 20, empatada com a Danone. As melhores são Kraft Heinz (47,3%, 55 produtos), Italac (40,4%, 47) e Piracanjuba (39,5%, 81); as piores, Cacau Show (5,9%) e M. Dias Branco (10,2%).
- **Nas concorrentes pequenas, a diferença pode ser acaso.** Com 50 produtos, um ponto percentual é meio produto. A comparação justa (mesma categoria, intervalo de confiança) ainda não foi feita; fica como melhoria.
- **Mix de categorias pesa.** A Nestlé é forte em chocolate e biscoito; JBS e BRF, em carne. Comparar o DQI bruto entre elas mistura qualidade do cadastro com tipo de produto.

### Lupa ANVISA (Q3)
| Produtos Nestlé | n |
|---|--:|
| Total | 1.158 |
| Sem unidade (não dá para saber se é líquido) | 311 |
| Isentos (leite, leite em pó, fórmula infantil, etc.) | 35 |
| Entram na lupa | 818 |
| **Verificáveis (os três nutrientes informados)** | **288 (24,9%)** |
| Verificáveis com ao menos um selo "alto em" | 147 (51% dos verificáveis) |

- Contando também quem tem só parte dos nutrientes, 209 produtos Nestlé teriam selo: 140 por gordura saturada, 124 por açúcar adicionado e 15 por sódio.
- **O gargalo é o açúcar adicionado**: falta em 486 dos 818 produtos que entram na lupa.
- **Categoria genérica de leite isenta só quando é a mais específica.** `en:milks` também é pai de leite aromatizado. Sem esse ajuste, o "Ninho" (categoria `en:milks`) aparecia como "alto em gordura saturada". Composto lácteo (Ninho Fases, Molico Fibras) não é leite e não é isento.
- **Hipótese da RDC 429 não se confirma com força.** Produtos Nestlé cadastrados depois de 09/10/2023 têm açúcar adicionado em 38,1% dos casos; os de antes, em 33,7%. No resto do Brasil é o contrário (27,7% × 34,3%). A data de criação do cadastro no OFF não é a data do rótulo, então o teste é fraco.
- **Valores suspeitos à vista.** "Nescau Lata 350g" declara 7 g de açúcar adicionado por 100 g; um achocolatado tem perto de 70 g. Parece valor por porção preparada. Fica como candidato para a fila da semana 3.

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
