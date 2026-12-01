"""Exporta as tabelas do painel Power BI a partir das views do Postgres.

Uso:
    uv run python projetos/python/pipeline/exporta_powerbi.py --snapshot 2026-11-23

Grava em data/processed/<snapshot>/powerbi/ um NDJSON por tabela (uma linha JSON por registro,
o formato que o pbix-mcp lê com "rows_path") e modelo.json com colunas, tipos, relações e medidas.
O painel fica pequeno de propósito: os produtos Nestlé em detalhe e o resto do Brasil já agregado.
"""

import argparse
import json
import os
from decimal import Decimal
from pathlib import Path

import psycopg

RAIZ = Path(__file__).resolve().parents[3]  # projetos/python/pipeline → raiz
URL_PADRAO = "postgresql://localhost:5433/off_nestle"

ROTULOS_REGRA = {
    "R01": "R01 · Código de barras", "R02": "R02 · Prefixo do Brasil", "R03": "R03 · Categoria",
    "R04": "R04 · Ingredientes", "R05": "R05 · Conteúdo líquido", "R06": "R06 · Tabela nutricional",
    "R07": "R07 · Energia × macros", "R08": "R08 · Macros > 105 g", "R09": "R09 · Sal × sódio",
    "R10": "R10 · Duplicado", "R11": "R11 · Nome em português", "R12": "R12 · Açúcares (RDC 429)",
}

# Nome de exibição da marca no painel. A tag do Open Food Facts traz variantes da mesma marca
# ("nestle", "nestl", "nestle5"; "kit-kat" e "kitkat"), que aqui viram um nome só. Tag fora do mapa:
# hífen vira espaço e cada palavra ganha maiúscula.
NOMES_MARCA = {
    "nestle": "Nestlé", "nestl": "Nestlé", "nestle5": "Nestlé",
    "garoto": "Garoto", "chocolates-garoto": "Garoto", "garoto-talento": "Talento", "talento": "Talento",
    "nescafe": "Nescafé", "nescafe-dolce-gusto": "Nescafé Dolce Gusto", "dolce-gusto": "Nescafé Dolce Gusto",
    "nescau": "Nescau", "nestle-nescau": "Nescau", "natures-heart": "Nature's Heart",
    "nature-s-heart": "Nature's Heart", "mucilon": "Mucilon", "nestle-mucilon": "Mucilon",
    "nestle-savory": "Nestlé Savory", "ninho": "Ninho", "nestle-ninho": "Ninho", "moca": "Moça",
    "nestle-moca": "Moça", "nestle-naturnes": "Naturnes", "nestle-health-science": "Nestlé Health Science",
    "chandelle": "Chandelle", "nestle-chandelle": "Chandelle", "kit-kat": "KitKat", "kitkat": "KitKat",
    "nestle-goodnes": "Goodnes", "goodnes": "Goodnes", "nan": "NAN", "prestigio": "Prestígio",
    "nestle-professional": "Nestlé Professional",
}


# Categoria de dados da coluna no Power BI: o link do OFF vira ícone clicável na tabela da fila.
CATEGORIAS = {("Produto", "link_off"): "WebUrl"}


def nome_marca(tag: str) -> str:
    if tag in NOMES_MARCA:
        return NOMES_MARCA[tag]
    return " ".join(p.capitalize() for p in tag.split("-")) if tag and not tag.startswith("(") else tag


# Ordem de precedência da situação na lupa: isento vale mesmo sem unidade.
SQL_PRODUTO = """
SELECT p.code,
       coalesce(p.nome, '(sem nome)') AS produto,
       coalesce(m.marca_tag, '(sem marca)') AS marca,
       coalesce(initcap(replace(regexp_replace(p.categoria_final, '^[a-z]{2}:', ''), '-', ' ')),
                '(sem categoria)') AS categoria,
       coalesce(p.scans_n, 0) AS leituras,
       d.passa_criticas::int AS dqi_ok,
       (q.code IS NOT NULL)::int AS na_fila,
       q.posicao::int AS posicao_fila,
       q.prioridade::float AS prioridade,
       q.regras_reprovadas,
       q.tipo_correcao,
       q.acao_principal,
       'https://world.openfoodfacts.org/product/' || p.code AS link_off,
       CASE WHEN l.motivo_isencao IS NOT NULL THEN 'Isento'
            WHEN l.e_liquido IS NULL THEN 'Sem unidade'
            WHEN l.verificavel THEN 'Verificável'
            ELSE 'Falta nutriente' END AS lupa_situacao,
       CASE l.e_liquido WHEN true THEN 'Líquido' WHEN false THEN 'Sólido' ELSE 'Sem unidade' END AS estado_fisico,
       l.motivo_isencao,
       coalesce(l.alto_acucar_adic, false)::int AS alto_acucar,
       coalesce(l.alto_gord_sat, false)::int AS alto_gord_sat,
       coalesce(l.alto_sodio, false)::int AS alto_sodio,
       (coalesce(l.alto_acucar_adic, false) OR coalesce(l.alto_gord_sat, false)
        OR coalesce(l.alto_sodio, false))::int AS tem_selo,
       (l.verificavel AND (l.alto_acucar_adic OR l.alto_gord_sat OR l.alto_sodio))::int AS tem_selo_verificavel
FROM dw.vw_produto p
JOIN dw.fato_produto_snapshot f USING (produto_id, snapshot_data)
LEFT JOIN dw.dim_marca m ON m.marca_id = f.marca_principal_id
JOIN dw.vw_dqi_produto d USING (produto_id, snapshot_data)
JOIN dw.vw_lupa l USING (produto_id, snapshot_data)
LEFT JOIN dw.vw_fila_correcao q ON q.code = p.code AND q.snapshot_data = p.snapshot_data
WHERE p.e_grupo_nestle AND p.snapshot_data = %(snap)s
ORDER BY p.code
"""

SQL_RESULTADO = """
SELECT code, regra_id,
       CASE WHEN passou IS NULL THEN 'Não se aplica' WHEN passou THEN 'Aprovado' ELSE 'Reprovado' END AS situacao,
       (passou IS FALSE)::int AS reprovado,
       (passou IS NOT NULL)::int AS avaliado
FROM dw.vw_resultado
WHERE e_grupo_nestle AND snapshot_data = %(snap)s
ORDER BY code, regra_id
"""

SQL_REGRA = """
SELECT regra_id, descricao, dimensao, severidade,
       CASE severidade WHEN 'Crítica' THEN 1 WHEN 'Alta' THEN 2 WHEN 'Média' THEN 3 ELSE 4 END AS ordem_severidade
FROM dw.dim_regra ORDER BY regra_id
"""

SQL_GRUPO = """
SELECT grupo, count(*) AS produtos, count(*) FILTER (WHERE passa_criticas) AS aprovados_criticas,
       (grupo = 'Nestlé')::int AS e_nestle,
       CASE WHEN grupo = 'Nestlé' THEN 'Nestlé' WHEN grupo = 'Demais marcas' THEN 'Resto do Brasil'
            ELSE 'Concorrente' END AS tipo
FROM dw.vw_dqi_produto
WHERE snapshot_data = %(snap)s
GROUP BY grupo ORDER BY grupo
"""

SQL_BENCHMARK = """
SELECT grupo, regra_id, avaliados, reprovados
FROM dw.vw_benchmark_regra
WHERE snapshot_data = %(snap)s
ORDER BY grupo, regra_id
"""

TABELAS = {
    "Produto": (SQL_PRODUTO, {
        "code": "String", "produto": "String", "marca": "String", "categoria": "String",
        "leituras": "Int64", "dqi_ok": "Int64", "na_fila": "Int64", "posicao_fila": "Int64",
        "prioridade": "Double", "regras_reprovadas": "String", "tipo_correcao": "String",
        "acao_principal": "String", "link_off": "String", "lupa_situacao": "String",
        "estado_fisico": "String", "motivo_isencao": "String", "alto_acucar": "Int64",
        "alto_gord_sat": "Int64", "alto_sodio": "Int64", "tem_selo": "Int64",
        "tem_selo_verificavel": "Int64"}),
    "Resultado": (SQL_RESULTADO, {
        "code": "String", "regra_id": "String", "situacao": "String",
        "reprovado": "Int64", "avaliado": "Int64"}),
    "Regra": (SQL_REGRA, {
        "regra_id": "String", "descricao": "String", "dimensao": "String", "severidade": "String",
        "ordem_severidade": "Int64", "regra": "String"}),
    "Grupo": (SQL_GRUPO, {
        "grupo": "String", "produtos": "Int64", "aprovados_criticas": "Int64", "e_nestle": "Int64",
        "tipo": "String"}),
    "Benchmark": (SQL_BENCHMARK, {
        "grupo": "String", "regra_id": "String", "avaliados": "Int64", "reprovados": "Int64"}),
}

RELACOES = [
    {"from_table": "Resultado", "from_column": "code", "to_table": "Produto", "to_column": "code"},
    {"from_table": "Resultado", "from_column": "regra_id", "to_table": "Regra", "to_column": "regra_id"},
    {"from_table": "Benchmark", "from_column": "regra_id", "to_table": "Regra", "to_column": "regra_id"},
    {"from_table": "Benchmark", "from_column": "grupo", "to_table": "Grupo", "to_column": "grupo"},
]

MEDIDAS = [
    ("Produto", "Produtos", "COUNTROWS(Produto)", "#,0"),
    ("Produto", "Aprovados nas críticas", "SUM(Produto[dqi_ok])", "#,0"),
    ("Produto", "DQI", "DIVIDE([Aprovados nas críticas], [Produtos])", "0.0%"),
    # CALCULATE em vez de SUM: fora da fila a medida fica vazia, e o gráfico por tipo não
    # mostra uma barra "(em branco)" com zero.
    ("Produto", "Na fila", "CALCULATE(COUNTROWS(Produto), Produto[na_fila] = 1)", "#,0"),
    ("Produto", "Verificáveis na lupa", "CALCULATE([Produtos], Produto[lupa_situacao] = \"Verificável\")", "#,0"),
    ("Produto", "% verificável na lupa", "DIVIDE([Verificáveis na lupa], [Produtos])", "0.0%"),
    ("Produto", "Com selo (verificáveis)", "SUM(Produto[tem_selo_verificavel])", "#,0"),
    ("Produto", "Com selo (qualquer)", "SUM(Produto[tem_selo])", "#,0"),
    ("Produto", "Selo açúcar adicionado", "SUM(Produto[alto_acucar])", "#,0"),
    ("Produto", "Selo gordura saturada", "SUM(Produto[alto_gord_sat])", "#,0"),
    ("Produto", "Selo sódio", "SUM(Produto[alto_sodio])", "#,0"),
    ("Resultado", "Reprovações", "SUM(Resultado[reprovado])", "#,0"),
    ("Resultado", "Avaliados", "SUM(Resultado[avaliado])", "#,0"),
    ("Resultado", "% reprovação", "DIVIDE([Reprovações], [Avaliados])", "0.0%"),
    ("Benchmark", "% reprovação (benchmark)", "DIVIDE(SUM(Benchmark[reprovados]), SUM(Benchmark[avaliados]))", "0.0%"),
    ("Grupo", "Produtos do grupo", "SUM(Grupo[produtos])", "#,0"),
    ("Grupo", "DQI do grupo", "DIVIDE(SUM(Grupo[aprovados_criticas]), SUM(Grupo[produtos]))", "0.0%"),
]


def para_json(valor):
    return float(valor) if isinstance(valor, Decimal) else valor


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", required=True, help="AAAA-MM-DD")
    args = parser.parse_args()

    saida = RAIZ / "data" / "processed" / args.snapshot / "powerbi"
    saida.mkdir(parents=True, exist_ok=True)
    modelo = {"tables": [], "relationships": RELACOES, "measures": [
        {"table": t, "name": n, "expression": e, "format_string": f} for t, n, e, f in MEDIDAS]}

    with psycopg.connect(os.environ.get("DATABASE_URL", URL_PADRAO)) as con, con.cursor() as cur:
        for tabela, (sql, tipos) in TABELAS.items():
            cur.execute(sql, {"snap": args.snapshot})
            nomes = [c.name for c in cur.description]
            linhas = [dict(zip(nomes, map(para_json, r))) for r in cur.fetchall()]
            if tabela == "Regra":
                for linha in linhas:
                    linha["regra"] = ROTULOS_REGRA[linha["regra_id"]]
            if tabela == "Produto":
                for linha in linhas:
                    linha["marca"] = nome_marca(linha["marca"])
            arquivo = saida / f"{tabela}.ndjson"
            with open(arquivo, "w", encoding="utf-8") as f:
                for linha in linhas:
                    f.write(json.dumps(linha, ensure_ascii=False) + "\n")
            modelo["tables"].append({
                "name": tabela,
                "columns": [{"name": c, "data_type": t, **({"data_category": CATEGORIAS[(tabela, c)]}
                                                           if (tabela, c) in CATEGORIAS else {})}
                            for c, t in tipos.items()],
                "rows_path": str(arquivo),
            })
            print(f"{tabela:10s} {len(linhas):>6,} linhas")

    (saida / "modelo.json").write_text(json.dumps(modelo, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"modelo: {(saida / 'modelo.json').relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
