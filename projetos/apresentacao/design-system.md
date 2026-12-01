# Design system da apresentação

Base: o template de apresentação de dados (5 passos: problema, dados, insight, implicação, ação) e a recomendação da skill ui-ux-pro-max para relatórios de BI ("Data-Dense Dashboard": cartões de KPI, grid, contraste WCAG AA, rótulos de valor sempre visíveis). A paleta foi trocada por uma inspirada na identidade da Nestlé.

> **Projeto independente, sem vínculo com a Nestlé.** A paleta é só uma referência visual. A apresentação não usa logotipo, ninho, fonte proprietária nem qualquer elemento que sugira um documento oficial da empresa.

## Pesquisa da marca

- Não existe manual de marca público oficial. As fontes disponíveis são sites de terceiros, que discordam entre si.
- O valor mais consistente é o **marrom "oak" `#64513D`** (Pantone 7532 C). Ele substituiu o cinza do logotipo na revisão de 2018.
- Os azuis variam conforme a fonte (`#0072AD`, `#0066B3`, `#005695`). Aqui só servem de acento.
- O logotipo usa uma tipografia própria, próxima da Helvetica arredondada. Na apresentação, entra **Arial**, que é segura no Office e tem o mesmo desenho.

## Paleta (tema do PowerPoint)

| Papel no tema | Cor | Uso |
|---|---|---|
| `dk2` · marrom oak | `#64513D` | Cor dominante: fundo da capa e títulos (contraste 7,5:1 com branco) |
| `dk1` · texto | `#2E2A26` | Texto corrido, quase preto quente |
| `lt1` · branco | `#FFFFFF` | Fundo dos cartões e texto sobre o marrom |
| `lt2` · fundo | `#F4F1ED` | Fundo dos slides de conteúdo, como no template |
| `accent1` · azul | `#0072AD` | Destaque: números-chave, série "Nestlé" nos gráficos (5,2:1 com branco; 4,7:1 sobre o painel) |
| `accent2` · azul claro | `#4E9ACB` | Apoio do destaque |
| `accent3` · caramelo | `#A8742F` | Detalhes pontuais |
| `accent4` · areia | `#E3D7C6` | Texto secundário sobre o marrom (capa, 5,3:1) |
| `accent5` · borda | `#DDD5CB` | Bordas e divisões |
| `accent6` · alerta | `#B23A2E` | Reprovação e risco |
| texto auxiliar | `#6B6159` | Fontes, rótulos e legendas (6,0:1 com branco) |

**Regra de dominância:** o marrom aparece em 60 a 70% do peso visual (capa, títulos, ícones), e o azul só onde há um dado a destacar. Nenhuma outra cor compete com o azul.

## Tipografia

| Elemento | Fonte | Tamanho |
|---|---|---|
| Título do slide | Arial Bold | o do template |
| Número de destaque | Arial Bold, azul | 44 pt |
| Texto | Arial | 14 a 16 pt |
| Rótulo de cartão | Arial Bold, caixa alta | o do template |
| Fonte e nota | Arial, `#6B6159` | 10 a 11 pt |

## No Power BI

O mesmo design system virou o tema do painel: [projetos/powerbi/tema-master-data-audit.json](../powerbi/tema-master-data-audit.json). A única mudança é o cinza das barras: `#978A78` no lugar de `#B5A898`. No painel, as barras são o elemento principal e precisam de 3:1 de contraste sobre branco (3,4:1 contra 2,3:1).

## Gráficos

- Barras horizontais, ordenadas pelo valor, com no máximo 7 categorias, como pede o template. Gráficos nativos do PowerPoint, editáveis.
- A série ou a barra da Nestlé fica em azul `#0072AD`, e as demais em cinza quente `#B5A898`. A cor nunca é a única pista: todo valor tem rótulo.
- O eixo começa em zero, a grade é leve (`#E6E0D8`), e não há bordas nem efeitos.
- O título diz o que o gráfico mostra, e a fonte vem sempre embaixo.
- Todos os números saem do banco do projeto (snapshot de 23/11/2026), nunca digitados de cabeça.
