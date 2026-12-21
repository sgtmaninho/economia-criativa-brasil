-- =====================================================================
-- Banco de Dados Nacional sobre Economia Criativa (BDNEC)
-- Esquema relacional (modelo estrela) – SQLite / compatível com PostgreSQL
-- Versão do esquema: 3.1.0
-- Recorte oficial: 72 classes CNAE 2.0 do SIIC/IBGE (Notas técnicas 2013–2024, Quadro 1)
-- + 5 classes de ampliação do BDNEC, marcadas e fora do total oficial
-- Fontes: IBGE – CEMPRE (tab. 6450 e 9528), PIB dos Municípios (tab. 5938),
--         Estimativas de População (tab. 6579), Censo 2022 (tab. 4709), IPCA (tab. 1737)
-- =====================================================================
PRAGMA foreign_keys = ON;

-- ------------------------------------------------------------------ DIMENSÕES
CREATE TABLE IF NOT EXISTS dim_uf (
    codigo_uf  INTEGER PRIMARY KEY,
    sigla_uf   TEXT NOT NULL UNIQUE,
    nome_uf    TEXT NOT NULL,
    regiao     TEXT NOT NULL CHECK (regiao IN ('Norte','Nordeste','Centro-Oeste','Sudeste','Sul')),
    latitude   REAL,
    longitude  REAL
);

CREATE TABLE IF NOT EXISTS dim_municipio (
    codigo_ibge    INTEGER PRIMARY KEY,
    nome_municipio TEXT NOT NULL,
    codigo_uf      INTEGER NOT NULL REFERENCES dim_uf(codigo_uf),
    capital        INTEGER NOT NULL DEFAULT 0 CHECK (capital IN (0,1)),
    latitude       REAL,
    longitude      REAL
);

CREATE TABLE IF NOT EXISTS dim_segmento_criativo (
    id_segmento TEXT PRIMARY KEY,
    segmento    TEXT NOT NULL,
    area        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_cnae_criativa (
    cnae_classe      TEXT PRIMARY KEY,
    descricao_cnae   TEXT NOT NULL,
    recorte          TEXT NOT NULL CHECK (recorte IN ('SIIC','Ampliação BDNEC')),
    atividade_siic   TEXT CHECK (atividade_siic IN ('Central','Periférica')),   -- nulo na ampliação
    dominio_cultural TEXT NOT NULL,                                              -- domínio do SIIC/IBGE
    id_segmento      TEXT NOT NULL REFERENCES dim_segmento_criativo(id_segmento) -- visão alternativa (4 áreas)
);

CREATE TABLE IF NOT EXISTS dim_ano (
    ano          INTEGER PRIMARY KEY,
    serie_cempre TEXT NOT NULL,            -- 'Tab. 6450 (até 2021)' | 'Tab. 9528 (2022+)'
    nota         TEXT,
    ipca_indice_medio REAL,                -- média anual do IPCA número-índice (dez/1993 = 100)
    fator_real   REAL                      -- multiplica valores nominais do ano para R$ do último ano
);

CREATE TABLE IF NOT EXISTS dim_ipca (
    ano INTEGER PRIMARY KEY,
    ipca_indice_medio REAL NOT NULL        -- média anual do IPCA número-índice (anos completos)
);

-- --------------------------------------------- FATOS – ECONOMIA CRIATIVA (CEMPRE)
-- Variáveis comuns:
--   unidades_locais      nº de unidades locais (empreendimentos)
--   pessoal_ocupado      pessoal ocupado total em 31/12 (trabalhadores)
--   pessoal_assalariado  pessoal ocupado assalariado em 31/12
--   salarios_mil_rs      salários e outras remunerações no ano (R$ mil, nominais)
--   sigilo               1 = ao menos uma variável omitida pelo IBGE (sigilo estatístico)

CREATE TABLE IF NOT EXISTS fato_criativa_brasil (
    ano INTEGER NOT NULL REFERENCES dim_ano(ano),
    cnae_classe TEXT NOT NULL REFERENCES dim_cnae_criativa(cnae_classe),
    unidades_locais REAL, pessoal_ocupado REAL, pessoal_assalariado REAL, salarios_mil_rs REAL,
    sigilo INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (ano, cnae_classe)
);

CREATE TABLE IF NOT EXISTS fato_criativa_uf (
    ano INTEGER NOT NULL REFERENCES dim_ano(ano),
    codigo_uf INTEGER NOT NULL REFERENCES dim_uf(codigo_uf),
    cnae_classe TEXT NOT NULL REFERENCES dim_cnae_criativa(cnae_classe),
    unidades_locais REAL, pessoal_ocupado REAL, pessoal_assalariado REAL, salarios_mil_rs REAL,
    sigilo INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (ano, codigo_uf, cnae_classe)
);

CREATE TABLE IF NOT EXISTS fato_criativa_municipio (
    ano INTEGER NOT NULL REFERENCES dim_ano(ano),
    codigo_ibge INTEGER NOT NULL REFERENCES dim_municipio(codigo_ibge),
    cnae_classe TEXT NOT NULL REFERENCES dim_cnae_criativa(cnae_classe),
    unidades_locais REAL, pessoal_ocupado REAL, pessoal_assalariado REAL, salarios_mil_rs REAL,
    sigilo INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (ano, codigo_ibge, cnae_classe)
);

-- ------------------------------------- FATOS – ECONOMIA TOTAL (denominadores)
CREATE TABLE IF NOT EXISTS fato_economia_brasil (
    ano INTEGER PRIMARY KEY REFERENCES dim_ano(ano),
    unidades_locais REAL, pessoal_ocupado REAL, pessoal_assalariado REAL, salarios_mil_rs REAL,
    pib_mil_rs REAL, populacao REAL
);

CREATE TABLE IF NOT EXISTS fato_economia_uf (
    ano INTEGER NOT NULL REFERENCES dim_ano(ano),
    codigo_uf INTEGER NOT NULL REFERENCES dim_uf(codigo_uf),
    unidades_locais REAL, pessoal_ocupado REAL, pessoal_assalariado REAL, salarios_mil_rs REAL,
    pib_mil_rs REAL, populacao REAL,
    PRIMARY KEY (ano, codigo_uf)
);

CREATE TABLE IF NOT EXISTS fato_economia_municipio (
    ano INTEGER NOT NULL REFERENCES dim_ano(ano),
    codigo_ibge INTEGER NOT NULL REFERENCES dim_municipio(codigo_ibge),
    unidades_locais REAL, pessoal_ocupado REAL, pessoal_assalariado REAL, salarios_mil_rs REAL,
    pib_mil_rs REAL, populacao REAL,
    PRIMARY KEY (ano, codigo_ibge)
);

-- ------------------------------------- FATOS – TRABALHO FORMAL (RAIS/MTE)
-- Microdados públicos via Base dos Dados (BigQuery). Sem sigilo estatístico no recorte municipal.
-- Ano não restrito a dim_ano: a RAIS pode estar um ano à frente do CEMPRE.
CREATE TABLE IF NOT EXISTS fato_rais_municipio (
    ano INTEGER NOT NULL,
    codigo_ibge INTEGER NOT NULL REFERENCES dim_municipio(codigo_ibge),
    cnae_classe TEXT NOT NULL REFERENCES dim_cnae_criativa(cnae_classe),
    estabelecimentos INTEGER,          -- estabelecimentos com ao menos 1 vínculo ativo em 31/12
    vinculos_ativos INTEGER,           -- vínculos ativos em 31/12
    vinculos_feminino INTEGER,
    vinculos_superior INTEGER,         -- superior completo ou mais
    remuneracao_media_rs REAL,         -- média da remuneração média mensal dos vínculos (R$ correntes)
    PRIMARY KEY (ano, codigo_ibge, cnae_classe)
);

CREATE TABLE IF NOT EXISTS fato_rais_total_municipio (
    ano INTEGER NOT NULL,
    codigo_ibge INTEGER NOT NULL REFERENCES dim_municipio(codigo_ibge),
    estabelecimentos INTEGER, vinculos_ativos INTEGER, vinculos_feminino INTEGER, vinculos_superior INTEGER,
    remuneracao_media_rs REAL,
    PRIMARY KEY (ano, codigo_ibge)
);

-- ----------------------------------------------- ORGANIZAÇÕES (fase 2)
CREATE TABLE IF NOT EXISTS organizacao_criativa (
    id_organizacao TEXT PRIMARY KEY,
    nome TEXT NOT NULL,
    tipo_organizacao TEXT NOT NULL,
    id_segmento TEXT REFERENCES dim_segmento_criativo(id_segmento),
    codigo_ibge INTEGER NOT NULL REFERENCES dim_municipio(codigo_ibge),
    latitude REAL, longitude REAL, ano_referencia INTEGER,
    fonte TEXT NOT NULL
);

-- ----------------------------------------------- GOVERNANÇA
CREATE TABLE IF NOT EXISTS meta_carga (
    id_carga INTEGER PRIMARY KEY AUTOINCREMENT,
    tabela TEXT NOT NULL, fonte TEXT NOT NULL, registros INTEGER NOT NULL,
    natureza_dado TEXT NOT NULL CHECK (natureza_dado IN ('oficial','derivado')),
    data_carga TEXT NOT NULL, versao_esquema TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_mun_uf     ON dim_municipio(codigo_uf);
CREATE INDEX IF NOT EXISTS ix_fcm_mun    ON fato_criativa_municipio(codigo_ibge);
CREATE INDEX IF NOT EXISTS ix_fcm_cnae   ON fato_criativa_municipio(cnae_classe);
CREATE INDEX IF NOT EXISTS ix_fcu_cnae   ON fato_criativa_uf(cnae_classe);
CREATE INDEX IF NOT EXISTS ix_rais_mun   ON fato_rais_municipio(codigo_ibge);

-- ================================================= VISÕES ANALÍTICAS
-- Salário médio mensal estimado = salários / (assalariados × 13)  [13 inclui o 13º salário]

CREATE VIEW IF NOT EXISTS vw_criativa_uf AS
SELECT f.ano, u.codigo_uf, u.sigla_uf, u.nome_uf, u.regiao,
       f.cnae_classe, c.descricao_cnae, c.recorte, c.atividade_siic, c.dominio_cultural, s.id_segmento, s.segmento, s.area,
       f.unidades_locais, f.pessoal_ocupado, f.pessoal_assalariado, f.salarios_mil_rs, f.sigilo
FROM fato_criativa_uf f
JOIN dim_uf u USING (codigo_uf)
JOIN dim_cnae_criativa c USING (cnae_classe)
JOIN dim_segmento_criativo s USING (id_segmento);

CREATE VIEW IF NOT EXISTS vw_criativa_municipio AS
SELECT f.ano, m.codigo_ibge, m.nome_municipio, u.sigla_uf, u.nome_uf, u.regiao, m.capital,
       m.latitude, m.longitude,
       f.cnae_classe, c.descricao_cnae, c.recorte, c.atividade_siic, c.dominio_cultural, s.id_segmento, s.segmento, s.area,
       f.unidades_locais, f.pessoal_ocupado, f.pessoal_assalariado, f.salarios_mil_rs, f.sigilo
FROM fato_criativa_municipio f
JOIN dim_municipio m USING (codigo_ibge)
JOIN dim_uf u USING (codigo_uf)
JOIN dim_cnae_criativa c USING (cnae_classe)
JOIN dim_segmento_criativo s USING (id_segmento);

CREATE VIEW IF NOT EXISTS vw_rais_municipio AS
SELECT r.ano, m.codigo_ibge, m.nome_municipio, u.sigla_uf, u.nome_uf, u.regiao, m.capital, m.latitude, m.longitude,
       r.cnae_classe, c.descricao_cnae, c.recorte, c.atividade_siic, c.dominio_cultural, s.id_segmento, s.segmento, s.area,
       r.estabelecimentos, r.vinculos_ativos, r.vinculos_feminino, r.vinculos_superior, r.remuneracao_media_rs
FROM fato_rais_municipio r
JOIN dim_municipio m USING (codigo_ibge)
JOIN dim_uf u USING (codigo_uf)
JOIN dim_cnae_criativa c USING (cnae_classe)
JOIN dim_segmento_criativo s USING (id_segmento);

CREATE VIEW IF NOT EXISTS vw_criativa_brasil AS
SELECT f.ano, f.cnae_classe, c.descricao_cnae, c.recorte, c.atividade_siic, c.dominio_cultural, s.id_segmento, s.segmento, s.area,
       f.unidades_locais, f.pessoal_ocupado, f.pessoal_assalariado, f.salarios_mil_rs
FROM fato_criativa_brasil f
JOIN dim_cnae_criativa c USING (cnae_classe)
JOIN dim_segmento_criativo s USING (id_segmento);

-- Indicadores-síntese por UF (insumo estatístico)
CREATE VIEW IF NOT EXISTS vw_indicadores_uf AS
WITH cri AS (
  SELECT ano, codigo_uf, SUM(unidades_locais) ul, SUM(pessoal_ocupado) po,
         SUM(pessoal_assalariado) pa, SUM(salarios_mil_rs) sal
  FROM fato_criativa_uf JOIN dim_cnae_criativa USING (cnae_classe)
  WHERE recorte = 'SIIC' GROUP BY ano, codigo_uf
), br AS (
  SELECT b.ano, SUM(c.pessoal_ocupado) * 1.0 / b.pessoal_ocupado AS part_br
  FROM fato_criativa_brasil c JOIN dim_cnae_criativa d USING (cnae_classe) JOIN fato_economia_brasil b USING (ano)
  WHERE d.recorte = 'SIIC' GROUP BY b.ano
)
SELECT cri.ano, u.sigla_uf, u.nome_uf, u.regiao,
       cri.ul AS unidades_locais_criativas,
       cri.po AS ocupados_criativos,
       cri.sal AS salarios_criativos_mil_rs,
       ROUND(100.0 * cri.po / e.pessoal_ocupado, 2)                    AS participacao_emprego_pct,
       ROUND((cri.po * 1.0 / e.pessoal_ocupado) / br.part_br, 2)       AS quociente_locacional,
       ROUND(1000.0 * cri.sal / NULLIF(cri.pa * 13, 0), 2)             AS salario_medio_criativo_rs,
       ROUND(1000.0 * e.salarios_mil_rs / NULLIF(e.pessoal_assalariado * 13, 0), 2) AS salario_medio_economia_rs,
       ROUND(1000.0 * cri.po / NULLIF(e.populacao, 0), 2)              AS ocupados_por_mil_hab,
       e.pib_mil_rs, e.populacao
FROM cri
JOIN dim_uf u USING (codigo_uf)
JOIN fato_economia_uf e ON e.ano = cri.ano AND e.codigo_uf = cri.codigo_uf
JOIN br ON br.ano = cri.ano;

-- Indicadores por domínio cultural do SIIC (recorte oficial)
CREATE VIEW IF NOT EXISTS vw_indicadores_dominio AS
SELECT c.ano, d.dominio_cultural, d.atividade_siic,
       SUM(c.unidades_locais) AS unidades_locais,
       SUM(c.pessoal_ocupado) AS pessoal_ocupado,
       SUM(c.salarios_mil_rs) AS salarios_mil_rs,
       ROUND(1000.0 * SUM(c.salarios_mil_rs) / NULLIF(SUM(c.pessoal_assalariado) * 13, 0), 2) AS salario_medio_rs,
       ROUND(100.0 * SUM(c.pessoal_ocupado) / MAX(e.pessoal_ocupado), 3) AS participacao_emprego_pct
FROM fato_criativa_brasil c
JOIN dim_cnae_criativa d USING (cnae_classe)
JOIN fato_economia_brasil e USING (ano)
WHERE d.recorte = 'SIIC'
GROUP BY c.ano, d.dominio_cultural, d.atividade_siic;

-- Visão alternativa: 4 áreas e 13 segmentos (inclui a ampliação, identificada por recorte)
CREATE VIEW IF NOT EXISTS vw_indicadores_segmento AS
SELECT c.ano, s.area, s.segmento, d.recorte,
       SUM(c.unidades_locais) AS unidades_locais,
       SUM(c.pessoal_ocupado) AS pessoal_ocupado,
       SUM(c.salarios_mil_rs) AS salarios_mil_rs,
       ROUND(1000.0 * SUM(c.salarios_mil_rs) / NULLIF(SUM(c.pessoal_assalariado) * 13, 0), 2) AS salario_medio_rs,
       ROUND(100.0 * SUM(c.pessoal_ocupado) / MAX(e.pessoal_ocupado), 3) AS participacao_emprego_pct
FROM fato_criativa_brasil c
JOIN dim_cnae_criativa d USING (cnae_classe)
JOIN dim_segmento_criativo s USING (id_segmento)
JOIN fato_economia_brasil e USING (ano)
GROUP BY c.ano, s.area, s.segmento, d.recorte;
