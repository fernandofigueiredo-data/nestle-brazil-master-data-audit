-- Schema do projeto. Idempotente: o staging é recriado a cada carga; o dw só é criado se não existir.

DROP SCHEMA IF EXISTS staging CASCADE;
CREATE SCHEMA staging;
CREATE SCHEMA IF NOT EXISTS dw;

-- Staging: espelho dos CSVs gerados por projetos/python/pipeline/extrai.py, tudo como texto.
CREATE TABLE staging.produto (
    code                  text,
    nome                  text,
    lang                  text,
    brands                text,
    quantity              text,
    product_quantity      text,
    product_quantity_unit text,
    serving_size          text,
    nutrition_data_per    text,
    nutriscore_grade      text,
    nova_group            text,
    ingredients_n         text,
    tem_ingredientes      text,
    scans_n               text,
    unique_scans_n        text,
    rev                   text,
    created_t             text,
    last_modified_t       text,
    obsolete              text,
    owner                 text
);

CREATE TABLE staging.produto_marca (
    code      text,
    ordem     text,
    marca_tag text
);

-- tipo: pais | categoria | estado | erro_off | aviso_off | nome_idioma
CREATE TABLE staging.produto_tag (
    code  text,
    tipo  text,
    ordem text,
    valor text
);

CREATE TABLE staging.produto_nutriente (
    code       text,
    nutriente  text,
    valor_100  text,
    unidade    text
);

CREATE TABLE staging.marca_grupo (
    marca_tag            text,
    empresa              text,
    e_grupo_nestle       text,
    exige_prefixo_nestle text,
    decisao              text,
    observacao           text
);

-- DW
CREATE TABLE IF NOT EXISTS dw.dim_snapshot (
    snapshot_data   date PRIMARY KEY,
    fonte           text NOT NULL,
    dump_modificado timestamptz,
    carregado_em    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS dw.dim_marca (
    marca_id             serial PRIMARY KEY,
    marca_tag            text NOT NULL UNIQUE,
    empresa              text,
    e_grupo_nestle       boolean NOT NULL DEFAULT false,
    exige_prefixo_nestle boolean NOT NULL DEFAULT false,
    decisao              text,
    observacao           text
);

-- Atributos estáveis do código de barras. O resto muda entre snapshots e fica no fato.
CREATE TABLE IF NOT EXISTS dw.dim_produto (
    produto_id        serial PRIMARY KEY,
    code              text NOT NULL UNIQUE,
    prefixo_gs1       text,
    prefixo_brasil    boolean NOT NULL,
    prefixo_nestle    boolean NOT NULL,
    primeiro_snapshot date NOT NULL
);

CREATE TABLE IF NOT EXISTS dw.fato_produto_snapshot (
    produto_id          int  NOT NULL REFERENCES dw.dim_produto,
    snapshot_data       date NOT NULL REFERENCES dw.dim_snapshot,
    nome                text,
    idioma              text,
    marca_principal_id  int REFERENCES dw.dim_marca,
    e_grupo_nestle      boolean NOT NULL,
    empresa             text,
    categoria_final     text,
    n_categorias        int NOT NULL,
    quantidade_txt      text,
    quantidade_valor    numeric,
    quantidade_unidade  text,
    e_liquido           boolean,
    nutricao_por        text,
    nutriscore          text,
    nova                smallint,
    ingredientes_n      int,
    tem_ingredientes    boolean NOT NULL,
    scans_n             int,
    rev                 int,
    criado_em           timestamptz,
    modificado_em       timestamptz,
    obsoleto            boolean NOT NULL,
    cadastro_fabricante boolean NOT NULL,
    PRIMARY KEY (produto_id, snapshot_data)
);

CREATE TABLE IF NOT EXISTS dw.ponte_produto_marca (
    produto_id    int  NOT NULL,
    snapshot_data date NOT NULL,
    marca_id      int  NOT NULL REFERENCES dw.dim_marca,
    ordem         int  NOT NULL,
    PRIMARY KEY (produto_id, snapshot_data, marca_id),
    FOREIGN KEY (produto_id, snapshot_data) REFERENCES dw.fato_produto_snapshot ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS dw.fato_tag (
    produto_id    int  NOT NULL,
    snapshot_data date NOT NULL,
    tipo          text NOT NULL,
    valor         text NOT NULL,
    PRIMARY KEY (produto_id, snapshot_data, tipo, valor),
    FOREIGN KEY (produto_id, snapshot_data) REFERENCES dw.fato_produto_snapshot ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS dw.fato_nutriente (
    produto_id    int  NOT NULL,
    snapshot_data date NOT NULL,
    nutriente     text NOT NULL,
    valor_100     numeric,
    unidade       text,
    PRIMARY KEY (produto_id, snapshot_data, nutriente),
    FOREIGN KEY (produto_id, snapshot_data) REFERENCES dw.fato_produto_snapshot ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS dw.dim_regra (
    regra_id     text PRIMARY KEY,
    descricao    text NOT NULL,
    dimensao     text NOT NULL,
    severidade   text NOT NULL CHECK (severidade IN ('Crítica', 'Alta', 'Média', 'Alerta')),
    padrao       text NOT NULL
);

CREATE TABLE IF NOT EXISTS dw.fato_resultado_regra (
    produto_id      int  NOT NULL,
    snapshot_data   date NOT NULL,
    regra_id        text NOT NULL REFERENCES dw.dim_regra,
    passou          boolean,          -- nulo = não se aplica (ex.: R07 sem os macronutrientes)
    valor_observado text,
    PRIMARY KEY (produto_id, snapshot_data, regra_id),
    FOREIGN KEY (produto_id, snapshot_data) REFERENCES dw.fato_produto_snapshot ON DELETE CASCADE
);

-- Semana 2: regras de consistência podem não se aplicar a um produto (passou nulo).
ALTER TABLE dw.fato_resultado_regra ALTER COLUMN passou DROP NOT NULL;

CREATE EXTENSION IF NOT EXISTS unaccent;

-- Nome para comparar duplicados (R10): minúsculas, sem acento, só letras e dígitos separados por espaço.
CREATE OR REPLACE FUNCTION dw.nome_normalizado(nome text) RETURNS text
LANGUAGE sql STABLE AS $$
  SELECT nullif(trim(regexp_replace(lower(public.unaccent(nome)), '[^a-z0-9]+', ' ', 'g')), '')
$$;

-- Dígito verificador GS1 (EAN-8, UPC-12, EAN-13, GTIN-14)
CREATE OR REPLACE FUNCTION dw.gtin_valido(code text) RETURNS boolean
LANGUAGE sql IMMUTABLE AS $$
  SELECT CASE
    WHEN code !~ '^(\d{8}|\d{12,14})$' THEN false
    ELSE (10 - (SELECT sum(substr(lpad(code, 14, '0'), i, 1)::int
                           * CASE WHEN i % 2 = 1 THEN 3 ELSE 1 END)
                FROM generate_series(1, 13) AS i) % 10) % 10
         = right(code, 1)::int
  END
$$;

-- Prefixo de país GS1: 3 primeiros dígitos do GTIN-13 (o UPC-12 vira 0 + código; o EAN-8 usa os próprios 3 primeiros)
CREATE OR REPLACE FUNCTION dw.prefixo_gs1(code text) RETURNS text
LANGUAGE sql IMMUTABLE AS $$
  SELECT CASE length(code)
    WHEN 8  THEN left(code, 3)
    WHEN 12 THEN '0' || left(code, 2)
    WHEN 13 THEN left(code, 3)
    WHEN 14 THEN substr(code, 2, 3)
  END
$$;
