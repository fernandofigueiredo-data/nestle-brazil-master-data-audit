# Limpeza do cadastro de produtos com pandas

## Resumo

Limpeza dos 38.336 produtos que o Open Food Facts lista no Brasil, para responder uma pergunta simples: **quais produtos são da Nestlé?** O cadastro é feito por voluntários, e a mesma marca aparece escrita de vários jeitos ("Nestlé", "NESTLE", "Nestle.", "NESTL"). O notebook padroniza as marcas, compara com uma lista revisada à mão e trata códigos de barras, unidades, datas e possíveis duplicados, tudo com pandas, passo a passo.

Nesta pasta também ficam os scripts do pipeline (`pipeline/`), que extraem os dados, carregam o Postgres e geram o Excel e o Power BI.

## Objetivos

- Ler o código de barras sem perder os zeros à esquerda
- Medir vazios e repetidos antes de limpar
- Padronizar as marcas (maiúsculas, acentos, pontuação, várias marcas no mesmo campo)
- Identificar os produtos Nestlé com uma lista revisada, sem cair em armadilhas como "Danoninho"
- Converter datas, tratar números vazios e apontar possíveis duplicados
- Conferir o resultado contra o pipeline em SQL

## Principais resultados

- **1.160 produtos Nestlé**, exatamente os mesmos que o pipeline em SQL encontra, produto por produto, por outro caminho (a marca digitada, em vez das etiquetas de marca do Open Food Facts).
- A padronização juntou **9.163 grafias em 7.277 marcas**. Só a Nestlé aparecia de 32 jeitos.
- Buscar "ninho" dentro do texto traria **36 linhas de outras empresas** (Danoninho, Italianinho). Comparar a marca inteira resolve.
- **312 produtos Nestlé (27%) estão sem unidade** (g ou ml). Em 60 deles, a unidade está escrita no texto livre: é uma correção rápida no cadastro.
- **82 possíveis duplicados**, como "Choco Trio 90 g" e "Choco Trio 90g", apontados sem apagar nada.
- **Erro encontrado e corrigido:** "Nestlé Ninho", escrito sem vírgula, virava uma marca só e ficava fora da lista. A grafia `nestle-ninho` entrou na lista de marcas do projeto, e os 2 produtos voltaram para a contagem, aqui e no SQL (de 1.158 para 1.160).

![Produtos Nestlé por marca e quantos estão sem unidade](marcas_sem_unidade.png)

## Arquivos

| Arquivo | Descrição |
|---|---|
| `01_limpeza_dados.ipynb` | Notebook principal: limpeza passo a passo, com o resultado de cada etapa |
| `marcas_sem_unidade.png` | Produtos por marca e quantos estão sem unidade |
| `saidas/` | Tabela limpa (CSV) e resumo por marca (Excel), gerados pelo notebook. Ficam fora do Git, como os outros dados |
| `pipeline/extrai.py` | Lê o arquivo de 8 GB do Open Food Facts com DuckDB e grava os CSVs do Brasil |
| `pipeline/carrega.py` | Carrega os CSVs no Postgres e roda o SQL de `projetos/sql/` |
| `pipeline/relatorio_semanal.py` | Gera a planilha de `projetos/excel/` |
| `pipeline/exporta_powerbi.py`, `pipeline/visuais_powerbi.py` | Dados e visuais do painel de `projetos/powerbi/` |
| `viabilidade/` | Scripts da semana 0, que mediram se o projeto era possível |

## Como executar

O notebook lê os CSVs gerados por `pipeline/extrai.py`. Veja a seção "Como reproduzir" do [README principal](../../README.md).

```bash
uv sync --group notebook
uv run --group notebook jupyter lab projetos/python/01_limpeza_dados.ipynb
```

A célula de conferência com o SQL usa a tabela exportada por `pipeline/exporta_powerbi.py`. Sem ela, todo o resto do notebook roda.

## Tecnologias

![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=flat&logo=pandas&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-F37626?style=flat&logo=jupyter&logoColor=white)

- Python 3.12+
- pandas: leitura, limpeza e agregação
- Matplotlib: gráfico
- openpyxl: exportação para Excel
- DuckDB e psycopg: só no pipeline (leitura do arquivo grande e Postgres)

## Estrutura do notebook

| Parte | Conteúdo |
|---|---|
| 1 | Configuração: imports e caminhos |
| 2 | Carregamento, com o código de barras como texto |
| 3 | Diagnóstico: vazios e repetidos |
| 4 | O problema das marcas: como a Nestlé aparece escrita |
| 5 | Padronização das marcas |
| 6 | Quais marcas são da Nestlé, e a conferência com o SQL |
| 7 | Conteúdo: peso ou volume |
| 8 | Datas e números |
| 9 | Nomes e possíveis duplicados |
| 10 | Tabela final, exportação e gráfico |
| — | Conclusão: o que foi feito, números e limites |

## Fonte dos dados

Open Food Facts, licença ODbL. Dump Parquet de 22/11/2026, snapshot do projeto de 23/11/2026.
https://world.openfoodfacts.org
