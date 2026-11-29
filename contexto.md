# Contexto do projeto

## Objetivo
Medir a qualidade do cadastro público (Open Food Facts) dos produtos Nestlé vendidos no Brasil, com regras de dados mestres, e dizer o que corrigir primeiro. Peça de portfólio para vagas do NBS (Nestlé Business Services) de Ribeirão Preto, em especial Master Data e BI.

## Público
Supervisor de Master Data, gestor de BI e recrutador. Linguagem de negócio, sem jargão estatístico.

## Perguntas
- Q1: qual é a qualidade do cadastro, e onde ela é pior (marca, categoria)?
- Q2: a Nestlé está melhor ou pior que as concorrentes, com as mesmas regras?
- Q3: quantos produtos dá para verificar contra a lupa da ANVISA, e quais teriam selo "alto em"?
- Q4: o que corrigir primeiro (gravidade × popularidade)?

## Dados
Postgres local (`scripts/db.sh start`, porta 5433, banco `off_nestle`). Snapshot 1: 23/11/2026.

| Tabela | Grão | Colunas principais |
|---|---|---|
| `dw.dim_produto` | código de barras | `code`, `prefixo_gs1`, `prefixo_brasil`, `prefixo_nestle` |
| `dw.fato_produto_snapshot` | produto × snapshot | `nome`, `e_grupo_nestle`, `empresa`, `categoria_final`, `n_categorias`, `quantidade_valor`, `e_liquido`, `tem_ingredientes`, `scans_n`, `criado_em`, `modificado_em` |
| `dw.dim_marca` | tag de marca | `marca_tag`, `empresa`, `e_grupo_nestle`, `exige_prefixo_nestle`, `decisao` |
| `dw.ponte_produto_marca` | produto × marca | `ordem` |
| `dw.fato_nutriente` | produto × nutriente | `valor_100` (por 100 g ou 100 ml, como vendido), `unidade` |
| `dw.fato_tag` | produto × tag | `tipo` (pais, categoria, estado, erro_off, aviso_off, nome_idioma), `valor` |
| `dw.dim_regra` / `dw.fato_resultado_regra` | produto × regra × snapshot | `passou` (nulo = não se aplica), `valor_observado` |
| `dw.vw_resultado`, `dw.vw_dqi_produto` | produto × regra / produto | `grupo` (Nestlé, concorrente ou Demais marcas), `passa_criticas` |
| `dw.vw_benchmark_regra`, `dw.vw_benchmark_dqi` | grupo × regra / grupo | `avaliados`, `reprovados`, `pct_reprovados`, `dqi` |
| `dw.vw_lupa` | produto | `aplica_lupa`, `verificavel`, `alto_acucar_adic`, `alto_gord_sat`, `alto_sodio`, `motivo_isencao` |
| `dw.vw_fila_correcao` | produto com regra reprovada (sem alertas) | `regras_reprovadas`, `pontos_gravidade`, `prioridade`, `posicao`, `tipo_correcao`, `acao_principal`, `link_off` |
| `dw.ref_acao_regra` | regra | `tipo_correcao`, `acao` (o que fazer quando a regra reprova) |

Entregas da semana 3: `projetos/excel/solicitacao-correcao.xlsx` (`projetos/python/pipeline/relatorio_semanal.py`) e `projetos/powerbi/nestle-master-data-audit.pbix` (`projetos/python/pipeline/exporta_powerbi.py` + `projetos/python/pipeline/visuais_powerbi.py`; ver `projetos/powerbi/construcao.md`).

Notebook: `projetos/python/01_limpeza_dados.ipynb` faz a limpeza com pandas básico (nível júnior, demonstração para o portfólio) e confere os 1.158 produtos Nestlé contra o pipeline em SQL. Para abrir: `uv run --group notebook jupyter lab projetos/python/`. Estrutura de pastas segue o template de portfólio (projetos/excel, sql, powerbi, python). Ao ler `marcas_grupo.csv` com pandas, use `keep_default_na=False`: a tag `nan` (marca NAN) vira vazio no padrão.

Sódio no OFF está em **gramas** por 100 g. Multiplique por 1.000 para comparar com os limites em mg.

## Decisões
Ver [docs/decisoes.md](docs/decisoes.md). As principais:
- Nestlé = marca do grupo; nas marcas ambíguas, também exige prefixo GS1 da Nestlé.
- DQI = % de produtos que passam em todas as regras **Críticas** (R01, R03, R04, R08). Nestlé 26,2% no snapshot 1.
- R06 (tabela nutricional) é "Alta", fora do DQI: o que falta é sobretudo trans e fibra, provavelmente "0 g" não digitado.
- Itens novos da RDC 429 (açúcares totais e adicionados) ficam na R12, separados da R06.
- R07–R10 gravam `passou` nulo quando não se aplicam; o percentual é sobre os avaliados.
- R07 reprova 184 produtos Nestlé, quase todos com gordura digitada como 0 g.
