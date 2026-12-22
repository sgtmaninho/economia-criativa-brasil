"""
Extração OFICIAL – RAIS/MTE (microdados públicos) via Base dos Dados no BigQuery.

Gera, para as 77 classes do banco (72 SIIC + 5 de ampliação) e para o total da economia:
  município × classe CNAE 2.0 × ano →
    estabelecimentos, vínculos ativos em 31/12, vínculos femininos,
    vínculos com superior completo, remuneração média (R$)

Vantagem sobre o CEMPRE no recorte municipal: os microdados da RAIS não têm sigilo estatístico.

Pré-requisitos (uma vez):
    pip install google-cloud-bigquery db-dtypes pydata-google-auth
    Projeto no Google Cloud com BigQuery (o "sandbox" gratuito basta: não pede cartão)

Uso:
    python etl/extrair_rais_basedosdados.py --projeto SEU_PROJETO --estimar      # só estima o volume, custo zero
    python etl/extrair_rais_basedosdados.py --projeto SEU_PROJETO                # extrai 2019 até o último ano

Na primeira execução abre o navegador para você entrar com sua conta Google.
Saídas: data/processed/rais_criativa_municipio.csv e data/processed/rais_total_municipio.csv
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
TAB_VINC = "basedosdados.br_me_rais.microdados_vinculos"
TAB_EST = "basedosdados.br_me_rais.microdados_estabelecimentos"
COLUNAS_ESPERADAS = {
    TAB_VINC: {"ano", "id_municipio", "cnae_2", "vinculo_ativo_3112", "sexo", "grau_instrucao_apos_2005",
               "valor_remuneracao_media"},
    TAB_EST: {"ano", "id_municipio", "cnae_2", "quantidade_vinculos_ativos"},
}

SQL = """
WITH cnae AS (
  SELECT c AS cnae_classe, REGEXP_REPLACE(c, r'[^0-9]', '') AS cnae5 FROM UNNEST(@cnaes) AS c
),
vin AS (
  SELECT v.ano, CAST(v.id_municipio AS INT64) AS codigo_ibge,
         IFNULL(c.cnae_classe, 'OUTRAS') AS cnae_classe,
         COUNT(*) AS vinculos_ativos,
         COUNTIF(v.sexo = '2') AS vinculos_feminino,
         COUNTIF(SAFE_CAST(v.grau_instrucao_apos_2005 AS INT64) >= 9) AS vinculos_superior,
         ROUND(AVG(v.valor_remuneracao_media), 2) AS remuneracao_media_rs
  FROM `{vinc}` v
  LEFT JOIN cnae c ON LPAD(REGEXP_REPLACE(CAST(v.cnae_2 AS STRING), r'[^0-9]', ''), 5, '0') = c.cnae5
  WHERE v.ano BETWEEN @ini AND @fim AND CAST(v.vinculo_ativo_3112 AS STRING) = '1'
  GROUP BY 1, 2, 3
),
est AS (
  SELECT e.ano, CAST(e.id_municipio AS INT64) AS codigo_ibge,
         IFNULL(c.cnae_classe, 'OUTRAS') AS cnae_classe,
         COUNTIF(e.quantidade_vinculos_ativos > 0) AS estabelecimentos
  FROM `{est}` e
  LEFT JOIN cnae c ON LPAD(REGEXP_REPLACE(CAST(e.cnae_2 AS STRING), r'[^0-9]', ''), 5, '0') = c.cnae5
  WHERE e.ano BETWEEN @ini AND @fim
  GROUP BY 1, 2, 3
)
SELECT ano, codigo_ibge, cnae_classe,
       IFNULL(est.estabelecimentos, 0) AS estabelecimentos,
       IFNULL(vin.vinculos_ativos, 0) AS vinculos_ativos,
       vin.vinculos_feminino, vin.vinculos_superior, vin.remuneracao_media_rs
FROM vin FULL OUTER JOIN est USING (ano, codigo_ibge, cnae_classe)
"""


def cliente(projeto: str):
    import pydata_google_auth
    from google.cloud import bigquery

    cred = pydata_google_auth.get_user_credentials(["https://www.googleapis.com/auth/bigquery"])
    return bigquery.Client(project=projeto, credentials=cred), bigquery


def conferir_colunas(cli):
    for tab, esperadas in COLUNAS_ESPERADAS.items():
        cols = {f.name for f in cli.get_table(tab).schema}
        faltam = esperadas - cols
        if faltam:
            raise SystemExit(f"A tabela {tab} mudou: faltam as colunas {sorted(faltam)}. "
                             f"Confira em https://basedosdados.org/dataset/br-me-rais e ajuste o SQL.")


def ultimo_ano(cli) -> int:
    return int(next(iter(cli.query(f"SELECT MAX(ano) m FROM `{TAB_VINC}`").result())).m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--projeto", required=True, help="ID do projeto no Google Cloud")
    ap.add_argument("--ano-ini", type=int, default=2019)
    ap.add_argument("--ano-fim", type=int, default=0, help="0 = último ano disponível")
    ap.add_argument("--estimar", action="store_true", help="só estima o volume lido (dry run, sem custo)")
    a = ap.parse_args()

    cli, bq = cliente(a.projeto)
    conferir_colunas(cli)
    fim = a.ano_fim or ultimo_ano(cli)
    cnaes = pd.read_csv(RAIZ / "data/raw/taxonomia_cnae_setores_criativos.csv").cnae_classe.tolist()
    cfg = bq.QueryJobConfig(dry_run=a.estimar, use_query_cache=False, query_parameters=[
        bq.ArrayQueryParameter("cnaes", "STRING", cnaes),
        bq.ScalarQueryParameter("ini", "INT64", a.ano_ini),
        bq.ScalarQueryParameter("fim", "INT64", fim),
    ])
    job = cli.query(SQL.format(vinc=TAB_VINC, est=TAB_EST), job_config=cfg)
    if a.estimar:
        gb = job.total_bytes_processed / 1e9
        print(f"Anos {a.ano_ini}–{fim}: a consulta vai ler cerca de {gb:,.1f} GB "
              f"(cota gratuita: 1.000 GB por mês).".replace(",", "X").replace(".", ",").replace("X", "."))
        return

    df = job.to_dataframe()
    # Proteção: remuneração não é divulgada quando a célula tem menos de 3 vínculos (evita expor salário individual)
    df.loc[df.vinculos_ativos < 3, "remuneracao_media_rs"] = None
    saida = RAIZ / "data/processed"
    saida.mkdir(parents=True, exist_ok=True)
    df[df.cnae_classe != "OUTRAS"].to_csv(saida / "rais_criativa_municipio.csv", index=False)
    tot = (df.groupby(["ano", "codigo_ibge"], as_index=False)
             .agg(estabelecimentos=("estabelecimentos", "sum"), vinculos_ativos=("vinculos_ativos", "sum"),
                  vinculos_feminino=("vinculos_feminino", "sum"), vinculos_superior=("vinculos_superior", "sum")))
    tot.to_csv(saida / "rais_total_municipio.csv", index=False)
    cri = df[df.cnae_classe != "OUTRAS"]
    print(f"RAIS {a.ano_ini}–{fim}: {len(cri):,} linhas criativas · "
          f"{cri[cri.ano == fim].vinculos_ativos.sum():,.0f} vínculos criativos em {fim}".replace(",", "."))
    print("Pronto. Agora avise o Claude (ou rode python etl/build_db.py quando a integração estiver feita).")


if __name__ == "__main__":
    main()
