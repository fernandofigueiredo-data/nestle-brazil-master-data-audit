"""Especificação das páginas e visuais do painel Power BI (projetos/powerbi/nestle-master-data-audit.pbix).

Uso:
    uv run python projetos/python/pipeline/visuais_powerbi.py > data/processed/visuais.json

Gera, para cada visual, a configuração que o pbix-mcp (pbix_add_visual) recebe: posição,
tipo, campos (prototypeQuery + projections) e ordenação. Manter a especificação em código
deixa o painel reproduzível e revisável no Git, já que o .pbix é binário.

Grade: página de 1280 × 720, margem de 24 px e calha de 16 px.
"""

import json

PAGINAS = ["Visão geral", "Marcas e dimensões", "Benchmark", "Lupa ANVISA", "Fila de correção"]


def coluna(tabela: str, nome: str) -> dict:
    return {"tipo": "Column", "tabela": tabela, "nome": nome}


def medida(tabela: str, nome: str) -> dict:
    return {"tipo": "Measure", "tabela": tabela, "nome": nome}


def lit(valor: str) -> dict:
    return {"expr": {"Literal": {"Value": valor}}}


# Formatação que corrige o que os prints do painel publicado mostraram (30/11/2026): títulos de eixo e
# cabeçalho de segmentador repetiam o nome cru do campo; os títulos dos visuais já dizem o que é.
SEM_TITULO_DE_EIXO = {"categoryAxis": [{"properties": {"showAxisTitle": lit("false")}}],
                      "valueAxis": [{"properties": {"showAxisTitle": lit("false")}}]}
SEM_TITULO_NO_VALOR = {"valueAxis": [{"properties": {"showAxisTitle": lit("false")}}]}
SEM_CABECALHO = {"header": [{"properties": {"show": lit("false")}}]}

# Tema e destaques (design system da apresentação; tema em projetos/powerbi/tema-master-data-audit.json):
# barras em cinza quente pelo tema, e só o que importa em azul.
AZUL = "#0072AD"


def destacar(entidade: str, coluna: str, valor: str) -> dict:
    """Objetos de um gráfico de uma série: eixos sem título e o ponto `valor` em azul."""
    ponto = {"properties": {"fill": {"solid": {"color": lit(f"'{AZUL}'")}}},
             "selector": {"data": [{"scopeId": {"Comparison": {
                 "ComparisonKind": 0,
                 "Left": {"Column": {"Expression": {"SourceRef": {"Entity": entidade}}, "Property": coluna}},
                 "Right": {"Literal": {"Value": f"'{valor}'"}}}}}]}}
    return {**SEM_TITULO_DE_EIXO, "dataPoint": [ponto]}


def config(tipo_visual: str, papeis: dict[str, list[dict]], nomes: dict[str, str] | None = None,
           objetos: dict | None = None) -> dict:
    """Monta singleVisual com projections e prototypeQuery a partir de {papel: [campos]}."""
    apelidos, origens, selects, projections = {}, [], [], {}
    for papel, campos in papeis.items():
        projections[papel] = []
        for campo in campos:
            tabela = campo["tabela"]
            if tabela not in apelidos:
                apelidos[tabela] = f"t{len(apelidos)}"
                origens.append({"Name": apelidos[tabela], "Entity": tabela, "Type": 0})
            ref = f"{tabela}.{campo['nome']}"
            if all(s["Name"] != ref for s in selects):
                selects.append({
                    campo["tipo"]: {"Expression": {"SourceRef": {"Source": apelidos[tabela]}},
                                    "Property": campo["nome"]},
                    "Name": ref, "NativeReferenceName": campo["nome"]})
            projections[papel].append({"queryRef": ref})
    visual = {"visualType": tipo_visual, "projections": projections,
              "prototypeQuery": {"Version": 2, "From": origens, "Select": selects}}
    if nomes:
        visual["columnProperties"] = {ref: {"displayName": nome} for ref, nome in nomes.items()}
    if objetos:
        visual["objects"] = objetos
    return {"singleVisual": visual}


def texto(linhas: list[tuple[str, int, bool]]) -> dict:
    paragrafos = [{"textRuns": [{"value": t, "textStyle": {
        "fontSize": f"{tam}pt", "fontWeight": "bold" if negrito else "normal",
        "color": "#64513D" if negrito else "#6B6159"}}]} for t, tam, negrito in linhas]
    return {"singleVisual": {"visualType": "textbox",
                             "objects": {"general": [{"properties": {"paragraphs": paragrafos}}]}}}


def visual(pagina: int, tipo: str, x, y, w, h, cfg: dict, titulo: str = "", ordenar: str = "",
           direcao: str = "desc") -> dict:
    return {"page_index": pagina, "visual_type": tipo, "x": x, "y": y, "width": w, "height": h,
            "config_json": json.dumps(cfg, ensure_ascii=False), "sort_by": ordenar,
            "sort_direction": direcao, "titulo": titulo}


def cabecalho(pagina: int, titulo: str, subtitulo: str, altura: int = 80) -> dict:
    return visual(pagina, "textbox", 24, 24, 1232, altura, texto([(titulo, 18, True), (subtitulo, 10, False)]))


def cartao(pagina: int, x: int, y: int, w: int, tabela: str, nome: str, titulo: str) -> dict:
    return visual(pagina, "card", x, y, w, 120, config("card", {"Values": [medida(tabela, nome)]}), titulo)


# Larguras da tabela da fila (somam 992 px de 1024): sem rolagem horizontal; o link vira ícone.
LARGURAS_FILA = {"Produto.posicao_fila": 56, "Produto.code": 104, "Produto.produto": 250,
                 "Produto.regras_reprovadas": 170, "Produto.prioridade": 72, "Produto.acao_principal": 250,
                 "Produto.link_off": 90}


def especificacao() -> list[dict]:
    # Posições no grid de 12 colunas (unidade 8, margem 24, calha 16), reorganizadas em 29/11/2026
    # com a skill powerbi-layout-agent-automation; ver projetos/powerbi/layout_nestle-master-data-audit/.
    v = []
    # 0 · Visão geral
    v.append(cabecalho(0, "Quão confiável é o cadastro público dos produtos Nestlé?",
                       "1.160 produtos no Brasil · Open Food Facts, snapshot de 23/11/2026 · DQI = % que passa "
                       "em todas as regras críticas (R01, R03, R04, R08)"))
    for i, (tab, nome, tit) in enumerate([
            ("Produto", "DQI", "DQI (passa nas críticas)"), ("Produto", "Produtos", "Produtos Nestlé"),
            ("Produto", "Na fila", "Produtos na fila de correção"),
            ("Produto", "% verificável na lupa", "Verificáveis na lupa ANVISA")]):
        v.append(cartao(0, 24 + i * 312, 120, 296, tab, nome, tit))
    v.append(visual(0, "clusteredBarChart", 24, 256, 712, 440,
                    config("clusteredBarChart", {"Category": [coluna("Regra", "regra")],
                                                 "Y": [medida("Resultado", "% reprovação")]}, objetos=SEM_TITULO_DE_EIXO),
                    "% de produtos reprovados por regra (sobre os avaliados)", "[% reprovação]"))
    v.append(visual(0, "clusteredBarChart", 752, 256, 504, 440,
                    config("clusteredBarChart", {"Category": [coluna("Produto", "tipo_correcao")],
                                                 "Y": [medida("Produto", "Na fila")]},
                           objetos=destacar("Produto", "tipo_correcao", "Completar cadastro")),
                    "Fila de correção por tipo de trabalho", "[Na fila]"))
    # 1 · Marcas e dimensões
    v.append(cabecalho(1, "Onde estão os buracos?",
                       "Por marca e por dimensão de qualidade. Marca com poucos produtos oscila muito: "
                       "olhe sempre a coluna Produtos."))
    v.append(visual(1, "slicer", 1064, 120, 192, 192,
                    config("slicer", {"Values": [coluna("Regra", "dimensao")]}, objetos=SEM_CABECALHO), "Dimensão de qualidade"))
    v.append(visual(1, "tableEx", 24, 120, 608, 576,
                    config("tableEx", {"Values": [coluna("Produto", "marca"), medida("Produto", "Produtos"),
                                                  medida("Produto", "DQI"), medida("Resultado", "Reprovações"),
                                                  medida("Resultado", "% reprovação")]},
                           {"Produto.marca": "Marca"}),
                    "DQI e reprovações por marca", "[Produtos]"))
    v.append(visual(1, "clusteredBarChart", 648, 120, 400, 576,
                    config("clusteredBarChart", {"Category": [coluna("Regra", "dimensao")],
                                                 "Y": [medida("Resultado", "% reprovação")]}, objetos=SEM_TITULO_DE_EIXO),
                    "% reprovado por dimensão", "[% reprovação]"))
    # 2 · Benchmark
    v.append(cabecalho(2, "A Nestlé está melhor ou pior que as concorrentes?",
                       "Mesmas regras para todas as empresas. Com 50 produtos, um ponto percentual é meio produto, "
                       "e o mix de categorias pesa: compare com cuidado."))
    v.append(visual(2, "clusteredBarChart", 24, 120, 712, 576,
                    config("clusteredBarChart", {"Category": [coluna("Grupo", "grupo")],
                                                 "Y": [medida("Grupo", "DQI do grupo")]},
                           objetos=destacar("Grupo", "grupo", "Nestlé")),
                    "DQI por empresa", "[DQI do grupo]"))
    v.append(visual(2, "clusteredBarChart", 752, 120, 504, 576,
                    config("clusteredBarChart", {"Category": [coluna("Regra", "regra")],
                                                 "Series": [coluna("Grupo", "tipo")],
                                                 "Y": [medida("Benchmark", "% reprovação (benchmark)")]},
                           objetos={"categoryAxis": [{"properties": {"showAxisTitle": lit("false"),
                                                                     "maxMarginFactor": lit("40L")}}],
                                    "valueAxis": SEM_TITULO_DE_EIXO["valueAxis"]}),
                    "% reprovado por regra: Nestlé × concorrentes × resto do Brasil"))
    # 3 · Lupa ANVISA
    v.append(cabecalho(3, "Dá para conferir a lupa \"ALTO EM\" da ANVISA?",
                       "IN 75/2020, Anexo XV: açúcares adicionados ≥ 15 g (7,5 g líquido), gordura saturada ≥ 6 g (3 g), "
                       "sódio ≥ 600 mg (300 mg) por 100 g ou ml. Isentos pelo Anexo XVI: leite, leite em pó, "
                       "fórmula infantil, suplemento, entre outros."))
    for i, (tab, nome, tit) in enumerate([
            ("Produto", "Verificáveis na lupa", "Verificáveis (unidade e 3 nutrientes)"),
            ("Produto", "% verificável na lupa", "% verificável"),
            ("Produto", "Com selo (verificáveis)", "Verificáveis com ao menos um selo"),
            ("Produto", "Com selo (qualquer)", "Com selo, contando dados parciais")]):
        v.append(cartao(3, 24 + i * 312, 120, 296, tab, nome, tit))
    v.append(visual(3, "clusteredBarChart", 24, 256, 608, 440,
                    config("clusteredBarChart", {"Category": [coluna("Produto", "lupa_situacao")],
                                                 "Y": [medida("Produto", "Produtos")]},
                           objetos=destacar("Produto", "lupa_situacao", "Verificável")),
                    "Produtos por situação na lupa", "[Produtos]"))
    v.append(visual(3, "clusteredColumnChart", 648, 256, 608, 440,
                    config("clusteredColumnChart", {"Y": [medida("Produto", "Selo açúcar adicionado"),
                                                          medida("Produto", "Selo gordura saturada"),
                                                          medida("Produto", "Selo sódio")]},
                           objetos=SEM_TITULO_NO_VALOR),
                    "Selos \"ALTO EM\" por nutriente"))
    # 4 · Fila de correção
    v.append(cabecalho(4, "O que corrigir primeiro?",
                       "Prioridade = pontos de gravidade (Crítica 5, Alta 3, Média 1 por regra) × (1 + ln(1 + leituras)). "
                       "A planilha projetos/excel/solicitacao-correcao.xlsx traz a mesma fila com status e formulário."))
    v.append(visual(4, "slicer", 1064, 120, 192, 224,
                    config("slicer", {"Values": [coluna("Produto", "tipo_correcao")]}, objetos=SEM_CABECALHO), "Tipo de correção"))
    v.append(cartao(4, 1064, 360, 192, "Produto", "Na fila", "Produtos na fila"))
    v.append(visual(4, "tableEx", 24, 120, 1024, 576,
                    config("tableEx", {"Values": [
                        coluna("Produto", "posicao_fila"), coluna("Produto", "code"), coluna("Produto", "produto"),
                        coluna("Produto", "regras_reprovadas"), coluna("Produto", "prioridade"),
                        coluna("Produto", "acao_principal"), coluna("Produto", "link_off")]},
                        {"Produto.posicao_fila": "Posição", "Produto.code": "Código", "Produto.produto": "Produto",
                         "Produto.regras_reprovadas": "Regras reprovadas", "Produto.prioridade": "Prioridade",
                         "Produto.acao_principal": "Ação principal", "Produto.link_off": "Página no OFF"},
                        {"columnWidth": [{"properties": {"value": lit(f"{w}D")}, "selector": {"metadata": ref}}
                                         for ref, w in LARGURAS_FILA.items()],
                         "values": [{"properties": {"wordWrap": lit("true"), "urlIcon": lit("true")}}]}),
                    "Fila priorizada", "Produto.prioridade"))
    return v


if __name__ == "__main__":
    print(json.dumps({"paginas": PAGINAS, "visuais": especificacao()}, ensure_ascii=False, indent=1))
