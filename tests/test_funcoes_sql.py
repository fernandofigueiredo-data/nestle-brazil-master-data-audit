"""Testa as funções SQL de código de barras contra códigos conhecidos. Precisa do banco (scripts/db.sh start)."""

import os

import psycopg
import pytest

URL = os.environ.get("DATABASE_URL", "postgresql://localhost:5433/off_nestle")


@pytest.fixture(scope="module")
def cur():
    with psycopg.connect(URL) as con, con.cursor() as cur:
        yield cur


@pytest.mark.parametrize("code, valido", [
    ("7891000100103", True),    # EAN-13 Nestlé Brasil
    ("7891000100104", False),   # mesmo código com dígito errado
    ("4006381333931", True),    # EAN-13 de exemplo da GS1
    ("78907492", True),         # EAN-8 Garoto
    ("036000291452", True),     # UPC-12
    ("17891000100100", True),   # GTIN-14
    ("789100010010", False),    # 12 dígitos: um EAN-13 com o último dígito cortado
    ("abc", False),
])
def test_gtin_valido(cur, code, valido):
    cur.execute("SELECT dw.gtin_valido(%s)", (code,))
    assert cur.fetchone()[0] is valido


@pytest.mark.parametrize("code, prefixo", [
    ("7891000100103", "789"),
    ("78907492", "789"),
    ("036000291452", "003"),
    ("17891000100100", "789"),
])
def test_prefixo_gs1(cur, code, prefixo):
    cur.execute("SELECT dw.prefixo_gs1(%s)", (code,))
    assert cur.fetchone()[0] == prefixo


@pytest.mark.parametrize("nome, normalizado", [
    ("Chocolate ao Leite Alpino", "chocolate ao leite alpino"),
    ("Chocolate ao leite  ALPINO", "chocolate ao leite alpino"),
    ("GOODNES. Postre PROTEIN", "goodnes postre protein"),
    ("Nescafé Solúvel", "nescafe soluvel"),
    ("  ---  ", None),
])
def test_nome_normalizado(cur, nome, normalizado):
    cur.execute("SELECT dw.nome_normalizado(%s)", (nome,))
    assert cur.fetchone()[0] == normalizado
