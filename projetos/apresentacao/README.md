# Apresentação de resultados (PowerPoint)

## Resumo

Apresentação de 9 slides com as respostas às quatro perguntas do projeto. Segue a estrutura de um template de apresentação de dados em cinco passos: contexto, dados, insight, implicações e próximos passos. A paleta foi inspirada na identidade da Nestlé, sem logotipo nem elementos oficiais.

[![Slide de Q1: qualidade do cadastro](previa_q1.png)](nestle-master-data-audit.pdf)

## Roteiro

| Slide | Passo | Mensagem |
|---|---|---|
| 1 | Capa | O cadastro público da Nestlé no Brasil é confiável? |
| 2 | Contexto | 1.159 dos 1.160 cadastros foram feitos por voluntários |
| 3 | Dados · Q1 | Só 1 em cada 4 produtos Nestlé passa nas regras críticas (DQI 26,2%) |
| 4 | Dados · Q2 | Com a mesma régua, a Nestlé fica em 9º entre 20 empresas |
| 5 | Insight | Gordura digitada como 0 g: a Nestlé reprova 19,8% na R07, contra 11,7% no resto do Brasil |
| 6 | Dados · Q3 | Só 288 produtos (24,8%) têm dados para conferir a lupa da ANVISA |
| 7 | Dados · Q4 | 1.115 produtos na fila de correção, 706 só precisam completar o cadastro |
| 8 | Implicações | Quem usa a base pública herda os buracos, e o zero digitado engana |
| 9 | Próximos passos | Completar o cadastro, revisar a gordura e medir no próximo snapshot |

Cada slide tem notas do apresentador com o detalhe da regra e as ressalvas.

## Arquivos

| Arquivo | Descrição |
|---|---|
| `nestle-master-data-audit.pptx` | A apresentação, com gráficos nativos e editáveis do PowerPoint |
| `nestle-master-data-audit.pdf` | A mesma apresentação em PDF, para ler direto no GitHub |
| `design-system.md` | Paleta, tipografia e regras de gráfico, com a pesquisa da marca |
| `numeros.sql` | As consultas ao Postgres que dão todos os números dos slides |
| `previa_q1.png` | Prévia do slide de Q1 |

## Como foi feita

- **Conteúdo:** os números saem do banco do projeto pelas consultas de `numeros.sql`, com o snapshot de 23/11/2026 e a marca `nestle-ninho` já incluída. Nenhum número foi digitado de cabeça.
- **Design:** o ponto de partida foi a skill ui-ux-pro-max ("Data-Dense Dashboard": cartões de KPI, contraste WCAG AA, rótulos sempre visíveis), com a paleta trocada pelo marrom "oak" e um azul de destaque. Detalhes em [design-system.md](design-system.md).
- **Arquivo:** gerado a partir do template com `python-pptx`: tema, fontes e ícones trocados, e gráficos refeitos como barras horizontais nativas. Validado com a checagem de schema do OOXML e conferido slide a slide, exportado pelo PowerPoint.

## Tecnologias

![PowerPoint](https://img.shields.io/badge/PowerPoint-B7472A?style=flat&logo=microsoft-powerpoint&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)

- PowerPoint (template e conferência)
- python-pptx (montagem do arquivo)
- PostgreSQL (números)

## Fonte dos dados

Open Food Facts, licença ODbL. Snapshot de 23/11/2026.
https://world.openfoodfacts.org
