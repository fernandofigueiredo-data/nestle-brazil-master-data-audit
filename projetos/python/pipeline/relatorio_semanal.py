"""Gera projetos/excel/solicitacao-correcao.xlsx a partir do Postgres: fila de correção, validador de
código de barras, registro de solicitações e simulador da lupa ANVISA.

Uso:
    uv run python projetos/python/pipeline/relatorio_semanal.py --snapshot 2026-11-23 [--top 100]

As colunas calculadas da planilha são fórmulas (prioridade, dígito verificador, lupa), para que
quem abrir veja a regra e possa testar outros valores.
"""

import argparse
import os
from datetime import date
from pathlib import Path

import psycopg
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

RAIZ = Path(__file__).resolve().parents[3]  # projetos/python/pipeline → raiz
URL_PADRAO = "postgresql://localhost:5433/off_nestle"

FONTE = "Arial"
AZUL_ESCURO = "1F3A5F"
F_TITULO = Font(name=FONTE, size=14, bold=True, color=AZUL_ESCURO)
F_CABECALHO = Font(name=FONTE, size=10, bold=True, color="FFFFFF")
F_NORMAL = Font(name=FONTE, size=10)
F_ENTRADA = Font(name=FONTE, size=10, color="0000FF")
F_NOTA = Font(name=FONTE, size=9, italic=True, color="555555")
F_LINK = Font(name=FONTE, size=10, color="0563C1", underline="single")
P_CABECALHO = PatternFill("solid", fgColor=AZUL_ESCURO)
P_ENTRADA = PatternFill("solid", fgColor="FFF2CC")
P_VERMELHO = PatternFill("solid", fgColor="F8CBAD")
P_VERDE = PatternFill("solid", fgColor="C6EFCE")
BORDA = Border(bottom=Side(style="thin", color="D9D9D9"))

PESOS = {"Crítica": 5, "Alta": 3, "Média": 1}
LINHAS_SOLICITACAO = 50


def consulta(cur, sql: str, params=()) -> list[tuple]:
    cur.execute(sql, params)
    return cur.fetchall()


def cabecalho(ws, linha: int, titulos: list[str], larguras: list[int]) -> None:
    for col, (titulo, largura) in enumerate(zip(titulos, larguras), start=1):
        c = ws.cell(linha, col, titulo)
        c.font, c.fill = F_CABECALHO, P_CABECALHO
        c.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(col)].width = largura
    ws.row_dimensions[linha].height = 30


def titulo(ws, texto: str, nota: str) -> None:
    ws["A1"] = texto
    ws["A1"].font = F_TITULO
    ws["A2"] = nota
    ws["A2"].font = F_NOTA


def aba_leia_me(wb, snapshot: str, n_fila: int, top: int) -> None:
    ws = wb.active
    ws.title = "Leia-me"
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 100
    titulo(ws, "Cadastro em dia · solicitação de correção",
           f"Produtos Nestlé no Brasil no Open Food Facts · snapshot de {snapshot}")
    linhas = [
        ("Aba", "O que tem"),
        ("Fila", f"Os {top} produtos mais prioritários de {n_fila} com alguma regra reprovada. "
                 "A coluna Status é para o analista preencher."),
        ("Validador", "Cole um código de barras: a planilha confere o dígito verificador GS1 e o prefixo."),
        ("Solicitações", "Registro de pedidos de correção, uma linha por pedido. Produto, regra e "
                         "prioridade são preenchidos sozinhos a partir do código e da regra."),
        ("Lupa", "Simulador da rotulagem frontal (IN 75/2020, Anexo XV): digite os nutrientes e veja os selos."),
        ("Regras", "Catálogo das 12 regras de qualidade, com severidade, padrão de origem e ação sugerida."),
        ("Produtos", "Todos os produtos Nestlé do snapshot, base das buscas da aba Solicitações."),
        ("", ""),
        ("Células para editar", "Fundo amarelo e texto azul. O resto é fórmula ou dado do snapshot."),
        ("Prioridade", "Pontos de gravidade × (1 + LN(1 + leituras)). Pontos: Crítica = 5, Alta = 3, "
                       "Média = 1 por regra reprovada. Alertas (R02) não abrem chamado."),
        ("Fonte", "Open Food Facts (licença ODbL), dump Parquet de 22/11/2026. Projeto independente, "
                  "sem vínculo com a Nestlé: mede a informação pública e colaborativa, não o cadastro interno."),
        ("Gerado por", "projetos/python/pipeline/relatorio_semanal.py (repositório nestle-brazil-master-data-audit)"),
    ]
    for i, (a, b) in enumerate(linhas, start=4):
        ws.cell(i, 1, a).font = Font(name=FONTE, size=10, bold=True) if a else F_NORMAL
        ws.cell(i, 2, b).font = F_NORMAL
        ws.cell(i, 2).alignment = Alignment(wrap_text=True, vertical="top")
    ws["A4"].font = ws["B4"].font = Font(name=FONTE, size=10, bold=True)
    ws["B12"].fill, ws["B12"].font = P_ENTRADA, F_ENTRADA


def aba_regras(wb, cur) -> int:
    ws = wb.create_sheet("Regras")
    titulo(ws, "Catálogo de regras", "Fonte: dw.dim_regra e dw.ref_acao_regra (docs/catalogo-de-regras.md)")
    cabecalho(ws, 4, ["ID", "Regra", "Dimensão", "Severidade", "Peso", "Padrão de origem",
                      "Tipo de correção", "Ação sugerida"],
              [7, 52, 14, 12, 7, 38, 20, 60])
    regras = consulta(cur, """
        SELECT r.regra_id, r.descricao, r.dimensao, r.severidade, r.padrao,
               coalesce(a.tipo_correcao, '—'), coalesce(a.acao, 'Alerta: não abre chamado')
        FROM dw.dim_regra r LEFT JOIN dw.ref_acao_regra a USING (regra_id) ORDER BY r.regra_id""")
    for i, (rid, desc, dim, sev, padrao, tipo, acao) in enumerate(regras, start=5):
        valores = [rid, desc, dim, sev, PESOS.get(sev, 0), padrao, tipo, acao]
        for col, v in enumerate(valores, start=1):
            c = ws.cell(i, col, v)
            c.font, c.border = F_NORMAL, BORDA
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A5"
    return 4 + len(regras)


def aba_produtos(wb, cur, snapshot: str) -> int:
    ws = wb.create_sheet("Produtos")
    titulo(ws, "Produtos Nestlé do snapshot", "Fonte: dw.vw_produto e dw.vw_fila_correcao")
    cabecalho(ws, 4, ["Código", "Produto", "Marca principal", "Categoria", "Leituras",
                      "Regras reprovadas", "Posição na fila"],
              [16, 48, 18, 30, 9, 26, 10])
    produtos = consulta(cur, """
        SELECT p.code, p.nome, m.marca_tag, p.categoria_final, coalesce(p.scans_n, 0),
               q.regras_reprovadas, q.posicao
        FROM dw.vw_produto p
        JOIN dw.fato_produto_snapshot f USING (produto_id, snapshot_data)
        LEFT JOIN dw.dim_marca m ON m.marca_id = f.marca_principal_id
        LEFT JOIN dw.vw_fila_correcao q ON q.code = p.code AND q.snapshot_data = p.snapshot_data
        WHERE p.e_grupo_nestle AND p.snapshot_data = %s
        ORDER BY p.code""", (snapshot,))
    for i, linha in enumerate(produtos, start=5):
        for col, v in enumerate(linha, start=1):
            c = ws.cell(i, col, v)
            c.font = F_NORMAL
        ws.cell(i, 1).number_format = "@"
    ws.auto_filter.ref = f"A4:G{4 + len(produtos)}"
    ws.freeze_panes = "A5"
    return 4 + len(produtos)


def aba_fila(wb, cur, snapshot: str, top: int) -> int:
    ws = wb.create_sheet("Fila", 1)
    titulo(ws, "Fila de correção",
           "Ordenada por prioridade. A coluna M (Prioridade) é fórmula: "
           "Pontos × (1 + LN(1 + Leituras)). Preencha Status e Responsável.")
    colunas = ["Posição", "Código", "Produto", "Marca", "Categoria", "Leituras", "Regras reprovadas",
               "Críticas", "Altas", "Médias", "Tipo de correção", "Pontos", "Prioridade",
               "Ação principal", "Página no OFF", "Status", "Responsável"]
    cabecalho(ws, 4, colunas, [8, 16, 40, 14, 24, 9, 24, 8, 7, 7, 19, 8, 10, 54, 13, 14, 16])
    fila = consulta(cur, """
        SELECT posicao, code, nome, marca_principal, categoria_final, leituras, regras_reprovadas,
               n_criticas, n_altas, n_medias, tipo_correcao, pontos_gravidade, prioridade,
               acao_principal, link_off
        FROM dw.vw_fila_correcao
        WHERE e_grupo_nestle AND snapshot_data = %s
        ORDER BY posicao LIMIT %s""", (snapshot, top))
    for i, (pos, code, nome, marca, cat, leit, regras, nc, na, nm, tipo, pts, _prio, acao, link) \
            in enumerate(fila, start=5):
        valores = [pos, code, nome or "(sem nome)", marca, cat, leit, regras, nc, na, nm, tipo,
                   f"=5*H{i}+3*I{i}+J{i}", f"=ROUND(L{i}*(1+LN(1+F{i})),2)", acao]
        for col, v in enumerate(valores, start=1):
            c = ws.cell(i, col, v)
            c.font, c.border = F_NORMAL, BORDA
        ws.cell(i, 2).number_format = "@"
        ws.cell(i, 13).number_format = "0.00"
        link_cell = ws.cell(i, 15, "abrir")
        link_cell.hyperlink, link_cell.font = link, F_LINK
        for col in (16, 17):
            c = ws.cell(i, col)
            c.fill, c.font, c.border = P_ENTRADA, F_ENTRADA, BORDA
    ultima = 4 + len(fila)
    ws.cell(5, 16, "Aberto")

    status = DataValidation(type="list", formula1='"Aberto,Em andamento,Corrigido no OFF,Descartado"',
                            allow_blank=True)
    ws.add_data_validation(status)
    status.add(f"P5:P{ultima}")
    ws.conditional_formatting.add(f"H5:H{ultima}", CellIsRule(operator="greaterThan", formula=["0"],
                                                              fill=P_VERMELHO))
    ws.conditional_formatting.add(f"M5:M{ultima}", DataBarRule(start_type="min", end_type="max",
                                                               color="5B9BD5"))
    ws.conditional_formatting.add(f"A5:Q{ultima}", FormulaRule(formula=[f'$P5="Corrigido no OFF"'],
                                                               fill=P_VERDE))
    ws.auto_filter.ref = f"A4:Q{ultima}"
    ws.freeze_panes = "D5"
    return ultima


def aba_validador(wb) -> None:
    ws = wb.create_sheet("Validador")
    titulo(ws, "Validador de código de barras (GS1)",
           "Cole o código na coluna A (amarela). Aceita EAN-8, UPC-12, EAN-13 e GTIN-14. "
           "Mesma regra da R01 (função dw.gtin_valido).")
    cabecalho(ws, 4, ["Código", "Dígitos", "Formato ok", "GTIN-14", "Soma ponderada",
                      "Dígito esperado", "Dígito informado", "Resultado (R01)", "Prefixo de país",
                      "Brasil (R02)", "Prefixo de empresa Nestlé"],
              [17, 8, 10, 17, 10, 10, 10, 15, 10, 11, 14])
    exemplos = ["7891000100103", "7891000100104", "78907492", "036000291452", "17891000100100",
                "7613034968364", "789100010010"]
    for i in range(5, 5 + 30):
        a = ws.cell(i, 1, exemplos[i - 5] if i - 5 < len(exemplos) else None)
        a.number_format = "@"
        a.fill, a.font = P_ENTRADA, F_ENTRADA
        f = {
            2: f'=IF(A{i}="","",LEN(A{i}))',
            3: f'=IF(A{i}="","",AND(ISNUMBER(-A{i}),OR(B{i}=8,B{i}=12,B{i}=13,B{i}=14)))',
            4: f'=IF(C{i}=TRUE,REPT("0",14-B{i})&A{i},"")',
            5: f'=IF(C{i}=TRUE,SUMPRODUCT(VALUE(MID(D{i},{{1,2,3,4,5,6,7,8,9,10,11,12,13}},1)),'
               f'{{3,1,3,1,3,1,3,1,3,1,3,1,3}}),"")',
            6: f'=IF(C{i}=TRUE,MOD(10-MOD(E{i},10),10),"")',
            7: f'=IF(C{i}=TRUE,VALUE(RIGHT(A{i},1)),"")',
            8: f'=IF(A{i}="","",IF(C{i}<>TRUE,"Formato inválido",IF(F{i}=G{i},"Válido","Dígito errado")))',
            9: f'=IF(C{i}<>TRUE,"",IF(B{i}=8,LEFT(A{i},3),IF(B{i}=12,"0"&LEFT(A{i},2),'
               f'IF(B{i}=13,LEFT(A{i},3),MID(A{i},2,3)))))',
            10: f'=IF(I{i}="","",IF(OR(I{i}="789",I{i}="790"),"Sim","Não"))',
            11: f'=IF(C{i}<>TRUE,"",IF(OR(LEFT(REPT("0",MAX(0,13-B{i}))&A{i},7)="7891000",'
                f'LEFT(REPT("0",MAX(0,13-B{i}))&A{i},7)="7891008",'
                f'LEFT(REPT("0",MAX(0,13-B{i}))&A{i},6)="761303"),"Sim","Não"))',
        }
        for col, formula in f.items():
            c = ws.cell(i, col, formula)
            c.font, c.border = F_NORMAL, BORDA
    ws.conditional_formatting.add("H5:H34", CellIsRule(operator="equal", formula=['"Válido"'], fill=P_VERDE))
    ws.conditional_formatting.add("H5:H34", FormulaRule(formula=['AND($H5<>"",$H5<>"Válido")'],
                                                        fill=P_VERMELHO))
    nota = ws.cell(36, 1, "Os exemplos das linhas 5 a 11 são os mesmos dos testes do repositório "
                          "(tests/test_funcoes_sql.py). A linha 6 é a 5 com o último dígito trocado; "
                          "a linha 11 é um EAN-13 com o último dígito cortado.")
    nota.font = F_NOTA
    ws.freeze_panes = "B5"


def aba_solicitacoes(wb, ultima_produto: int, ultima_regra: int) -> None:
    ws = wb.create_sheet("Solicitações")
    titulo(ws, "Registro de solicitações de correção",
           "Preencha as colunas amarelas. Produto, posição na fila e descrição da regra vêm das abas "
           "Produtos e Regras. A linha 5 é um exemplo.")
    cabecalho(ws, 4, ["Nº", "Data", "Solicitante", "Código", "Produto (automático)",
                      "Posição na fila (automático)", "Regra", "Regra (automático)", "Campo",
                      "Valor atual", "Valor correto", "Evidência (foto ou link)", "Status",
                      "Código válido? (automático)"],
              [5, 11, 16, 16, 40, 12, 7, 44, 18, 16, 16, 30, 16, 14])
    prod = f"Produtos!$A$5:$A${ultima_produto}"
    regra = f"Regras!$A$5:$A${ultima_regra}"
    # Exemplo real do snapshot 1: biscoito recheado com 443 kcal e gordura digitada como 0 g.
    exemplo = {2: date(2026, 11, 25), 3: "Analista MDM", 4: "7891000304877", 7: "R07",
               9: "Gorduras totais", 10: "0 g por 100 g", 11: "conferir no rótulo",
               12: "foto da tabela nutricional", 13: "Aberto"}
    for i in range(5, 5 + LINHAS_SOLICITACAO):
        ws.cell(i, 1, f'=IF(D{i}="","",ROW()-4)')
        for col in (2, 3, 4, 7, 9, 10, 11, 12, 13):
            c = ws.cell(i, col, exemplo.get(col) if i == 5 else None)
            c.fill, c.font, c.border = P_ENTRADA, F_ENTRADA, BORDA
        ws.cell(i, 4).number_format = "@"
        ws.cell(i, 5, f'=IF(D{i}="","",IFERROR(INDEX(Produtos!$B$5:$B${ultima_produto},'
                      f'MATCH(D{i},{prod},0)),"código não encontrado"))')
        ws.cell(i, 6, f'=IF(D{i}="","",IFERROR(INDEX(Produtos!$G$5:$G${ultima_produto},'
                      f'MATCH(D{i},{prod},0)),""))')
        ws.cell(i, 8, f'=IF(G{i}="","",IFERROR(INDEX(Regras!$B$5:$B${ultima_regra},'
                      f'MATCH(G{i},{regra},0)),"regra inexistente"))')
        ws.cell(i, 14, f'=IF(D{i}="","",IF(AND(ISNUMBER(-D{i}),OR(LEN(D{i})=8,LEN(D{i})=12,'
                       f'LEN(D{i})=13,LEN(D{i})=14)),IF(MOD(10-MOD(SUMPRODUCT(VALUE(MID('
                       f'REPT("0",14-LEN(D{i}))&D{i},{{1,2,3,4,5,6,7,8,9,10,11,12,13}},1)),'
                       f'{{3,1,3,1,3,1,3,1,3,1,3,1,3}}),10),10)=VALUE(RIGHT(D{i},1)),"Sim","Não"),"Não"))')
        for col in (1, 5, 6, 8, 14):
            ws.cell(i, col).font, ws.cell(i, col).border = F_NORMAL, BORDA
    ultima = 4 + LINHAS_SOLICITACAO
    dv_regra = DataValidation(type="list", formula1=f"={regra}", allow_blank=True)
    dv_status = DataValidation(type="list", formula1='"Aberto,Em andamento,Corrigido no OFF,Descartado"',
                               allow_blank=True)
    dv_campo = DataValidation(type="list", allow_blank=True, formula1=(
        '"Código de barras,Nome,Categoria,Ingredientes,Conteúdo líquido,Energia,Carboidratos,'
        'Proteínas,Gorduras totais,Gorduras saturadas,Gorduras trans,Fibra,Sódio,Sal,'
        'Açúcares totais,Açúcares adicionados,Duplicado"'))
    dv_data = DataValidation(type="date", operator="greaterThan", formula1="DATE(2026,1,1)", allow_blank=True)
    for dv, faixa in ((dv_regra, f"G5:G{ultima}"), (dv_status, f"M5:M{ultima}"),
                      (dv_campo, f"I5:I{ultima}"), (dv_data, f"B5:B{ultima}")):
        ws.add_data_validation(dv)
        dv.add(faixa)
    for i in range(5, ultima + 1):
        ws.cell(i, 2).number_format = "dd/mm/yyyy"
    ws.freeze_panes = "E5"


def aba_lupa(wb) -> None:
    ws = wb.create_sheet("Lupa")
    titulo(ws, "Simulador da lupa \"ALTO EM\" (ANVISA)",
           "Digite os valores por 100 g (sólido) ou 100 ml (líquido), como vendido. "
           "Limites da IN 75/2020, Anexo XV (DOU de 09/10/2020).")
    for col, w in zip("ABCDEF", (28, 14, 16, 16, 14, 40)):
        ws.column_dimensions[col].width = w

    ws["A4"], ws["B4"] = "Produto", "Nescau (exemplo)"
    ws["A5"], ws["B5"] = "Estado físico", "Sólido"
    for ref in ("B4", "B5"):
        ws[ref].fill, ws[ref].font = P_ENTRADA, F_ENTRADA
    dv = DataValidation(type="list", formula1='"Sólido,Líquido"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add("B5")

    cabecalho(ws, 7, ["Nutriente", "Valor informado", "Limite (sólido)", "Limite (líquido)",
                      "Limite aplicado", "Resultado"], [28, 14, 16, 16, 14, 40])
    nutrientes = [("Açúcares adicionados (g)", 70, 15, 7.5),
                  ("Gorduras saturadas (g)", 1.6, 6, 3),
                  ("Sódio (mg)", 120, 600, 300)]
    for i, (nome, valor, sol, liq) in enumerate(nutrientes, start=8):
        ws.cell(i, 1, nome)
        v = ws.cell(i, 2, valor)
        v.fill, v.font = P_ENTRADA, F_ENTRADA
        ws.cell(i, 3, sol)
        ws.cell(i, 4, liq)
        ws.cell(i, 5, f'=IF($B$5="Líquido",D{i},C{i})')
        ws.cell(i, 6, f'=IF(B{i}="","sem valor: não dá para verificar",'
                      f'IF(B{i}>=E{i},"ALTO EM "&UPPER(LEFT(A{i},FIND(" (",A{i})-1)),"abaixo do limite"))')
        for col in range(1, 7):
            ws.cell(i, col).font = F_ENTRADA if col == 2 else F_NORMAL
            ws.cell(i, col).border = BORDA
        for col in (3, 4):
            ws.cell(i, col).font = Font(name=FONTE, size=10, color="0000FF")
    ws["A12"] = "Selos no rótulo"
    ws["A12"].font = Font(name=FONTE, size=10, bold=True)
    ws["B12"] = ('=IF(COUNTIF(F8:F10,"ALTO EM*")=0,"nenhum",'
                 'COUNTIF(F8:F10,"ALTO EM*")&" selo(s)")')
    ws["A13"] = "Nutrientes sem valor"
    ws["A13"].font = Font(name=FONTE, size=10, bold=True)
    ws["B13"] = '=COUNTBLANK(B8:B10)'
    ws.conditional_formatting.add("F8:F10", FormulaRule(formula=['LEFT(F8,7)="ALTO EM"'], fill=P_VERMELHO))
    notas = [
        "Os limites (colunas C e D) estão em azul porque são constantes da norma; mude só se a norma mudar.",
        "Isentos da lupa (Anexo XVI): leites, leite em pó, leites fermentados e queijos sem adição, fórmulas "
        "infantis, alimentos para controle de peso, suplementos, entre outros. Composto lácteo não é isento.",
        "Exemplo: o Nescau Lata 350 g declara 7 g de açúcar adicionado por 100 g no Open Food Facts. Um "
        "achocolatado em pó tem perto de 70 g, e com 70 g o produto teria selo. É um candidato à correção.",
    ]
    for i, n in enumerate(notas, start=15):
        c = ws.cell(i, 1, n)
        c.font = F_NOTA


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", required=True, help="AAAA-MM-DD")
    parser.add_argument("--top", type=int, default=100, help="linhas na aba Fila")
    args = parser.parse_args()

    with psycopg.connect(os.environ.get("DATABASE_URL", URL_PADRAO)) as con, con.cursor() as cur:
        n_fila = consulta(cur, "SELECT count(*) FROM dw.vw_fila_correcao "
                               "WHERE e_grupo_nestle AND snapshot_data = %s", (args.snapshot,))[0][0]
        wb = Workbook()
        aba_leia_me(wb, args.snapshot, n_fila, args.top)
        aba_fila(wb, cur, args.snapshot, args.top)
        aba_validador(wb)
        ultima_regra = aba_regras(wb, cur)
        ultima_produto = aba_produtos(wb, cur, args.snapshot)
        aba_solicitacoes(wb, ultima_produto, ultima_regra)
        aba_lupa(wb)
    wb.move_sheet("Solicitações", offset=-2)
    wb.move_sheet("Lupa", offset=-2)
    # openpyxl não grava valores calculados: o Excel recalcula tudo ao abrir.
    wb.calculation.fullCalcOnLoad = True

    destino = RAIZ / "projetos" / "excel" / "solicitacao-correcao.xlsx"
    destino.parent.mkdir(exist_ok=True)
    wb.save(destino)
    print(f"{destino.relative_to(RAIZ)}: {', '.join(wb.sheetnames)}")


if __name__ == "__main__":
    main()
