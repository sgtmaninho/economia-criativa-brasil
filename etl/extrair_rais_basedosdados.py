"""
Extração OFICIAL – RAIS (MTE) filtrada pelas CNAEs criativas, via Base dos Dados (BigQuery).

Pré-requisitos:
    pip install basedosdados
    Projeto no Google Cloud com BigQuery habilitado (há cota gratuita mensal).

Uso:
    python etl/extrair_rais_basedosdados.py --projeto meu-projeto-gcp --ano-ini 2019 --ano-fim 2023

Saída: data/processed/rais_criativa.csv  (pronta para `build_db.py --modo oficial`)

ATENÇÃO: confira os nomes de colunas no catálogo atual da Base dos Dados
(https://basedosdados.org/dataset/br-me-rais) antes da primeira execução –
o esquema das tabelas pode mudar entre versões.
"""
import argparse
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]

SQL = """
WITH cnae AS (
  SELECT cnae_classe, REPLACE(REPLACE(cnae_classe,'.',''),'-','') AS cnae5
  FROM UNNEST(@cnaes) AS cnae_classe
),
est AS (
  SELECT e.ano, CAST(e.id_municipio AS INT64) AS codigo_ibge, c.cnae_classe,
         COUNT(*) AS estabelecimentos
  FROM `basedosdados.br_me_rais.microdados_estabelecimentos` e
  JOIN cnae c ON SUBSTR(e.cnae_2_subclasse,1,5) = c.cnae5
  WHERE e.ano BETWEEN @ini AND @fim AND e.quantidade_vinculos_ativos > 0
  GROUP BY 1,2,3
),
vin AS (
  SELECT v.ano, CAST(v.id_municipio AS INT64) AS codigo_ibge, c.cnae_classe,
         COUNT(*) AS vinculos_ativos,
         COUNTIF(v.sexo = '2') AS vinculos_feminino,
         ROUND(AVG(v.valor_remuneracao_media), 2) AS remuneracao_media_rs
  FROM `basedosdados.br_me_rais.microdados_vinculos` v
  JOIN cnae c ON SUBSTR(v.cnae_2_subclasse,1,5) = c.cnae5
  WHERE v.ano BETWEEN @ini AND @fim AND v.vinculo_ativo_3112 = '1'
  GROUP BY 1,2,3
)
SELECT est.*, IFNULL(vin.vinculos_ativos,0) AS vinculos_ativos,
       vin.vinculos_feminino, vin.remuneracao_media_rs
FROM est LEFT JOIN vin USING (ano, codigo_ibge, cnae_classe)
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--projeto", required=True)
    ap.add_argument("--ano-ini", type=int, default=2019)
    ap.add_argument("--ano-fim", type=int, default=2023)
    a = ap.parse_args()

    from google.cloud import bigquery  # instalado junto com basedosdados

    cnaes = pd.read_csv(RAIZ / "data/raw/taxonomia_cnae_setores_criativos.csv")["cnae_classe"].tolist()
    cli = bigquery.Client(project=a.projeto)
    cfg = bigquery.QueryJobConfig(query_parameters=[
        bigquery.ArrayQueryParameter("cnaes", "STRING", cnaes),
        bigquery.ScalarQueryParameter("ini", "INT64", a.ano_ini),
        bigquery.ScalarQueryParameter("fim", "INT64", a.ano_fim),
    ])
    df = cli.query(SQL, job_config=cfg).to_dataframe()
    saida = RAIZ / "data/processed/rais_criativa.csv"
    saida.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(saida, index=False)
    print(f"{len(df):,} linhas salvas em {saida}".replace(",", "."))


if __name__ == "__main__":
    main()
