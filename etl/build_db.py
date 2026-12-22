"""
Constrói o Banco de Dados Nacional sobre Economia Criativa (db/obec.db) a partir
dos arquivos oficiais em data/processed/ (gerados por etl/extrair_ibge.py).

Uso:
    python etl/extrair_ibge.py --anos 2019-2024   # só quando quiser atualizar os dados
    python etl/build_db.py
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
RAW, PROC, DB = RAIZ / "data/raw", RAIZ / "data/processed", RAIZ / "db"
VERSAO_ESQUEMA = "3.1.0"
VARS = ["unidades_locais", "pessoal_ocupado", "pessoal_assalariado", "salarios_mil_rs"]
F_CEMPRE = "IBGE – Cadastro Central de Empresas (CEMPRE), tabelas 6450 e 9528"


def conectar() -> sqlite3.Connection:
    caminho = DB / "obec.db"
    if caminho.exists():
        caminho.unlink()
    con = sqlite3.connect(caminho)
    con.executescript((DB / "schema.sql").read_text(encoding="utf-8"))
    return con


def gravar(con, df: pd.DataFrame, tabela: str, fonte: str, natureza: str = "oficial"):
    df.to_sql(tabela, con, if_exists="append", index=False)
    con.execute(
        "INSERT INTO meta_carga (tabela,fonte,registros,natureza_dado,data_carga,versao_esquema) VALUES (?,?,?,?,?,?)",
        (tabela, fonte, len(df), natureza, datetime.now().isoformat(timespec="seconds"), VERSAO_ESQUEMA))


def main():
    con = conectar()

    # ---------------- dimensões
    uf = pd.read_csv(RAW / "estados.csv", encoding="utf-8-sig").rename(columns={"uf": "sigla_uf", "nome": "nome_uf"})
    gravar(con, uf[["codigo_uf", "sigla_uf", "nome_uf", "regiao", "latitude", "longitude"]], "dim_uf", "IBGE – Divisão Territorial Brasileira")
    mun = pd.read_csv(RAW / "municipios.csv").rename(columns={"nome": "nome_municipio"})
    gravar(con, mun[["codigo_ibge", "nome_municipio", "codigo_uf", "capital", "latitude", "longitude"]], "dim_municipio", "IBGE – Divisão Territorial Brasileira")
    tax = pd.read_csv(RAW / "taxonomia_cnae_setores_criativos.csv")
    gravar(con, tax[["id_segmento", "segmento", "area"]].drop_duplicates(), "dim_segmento_criativo", "Visão alternativa BDNEC (4 áreas)", "derivado")
    gravar(con, tax[["cnae_classe", "descricao_cnae", "recorte", "atividade_siic", "dominio_cultural", "id_segmento"]],
           "dim_cnae_criativa", "IBGE – SIIC 2013–2024, Notas técnicas, Quadro 1 (72 classes) + ampliação BDNEC (5 classes)")

    cri_mun = pd.read_csv(PROC / "cempre_criativa.csv")
    anos = sorted(cri_mun.ano.unique())
    dim_ano = pd.DataFrame({"ano": anos})
    dim_ano["serie_cempre"] = dim_ano.ano.map(lambda a: "Tab. 6450 (até 2021)" if a <= 2021 else "Tab. 9528 (2022 em diante)")
    dim_ano["nota"] = dim_ano.ano.map(lambda a: "Quebra de série: nova metodologia do CEMPRE a partir de 2022" if a == 2022 else None)
    ipca = pd.read_csv(PROC / "ipca.csv")[["ano", "ipca_indice_medio"]]
    gravar(con, ipca, "dim_ipca", "IBGE – IPCA (tab. 1737), média anual", "derivado")
    dim_ano = dim_ano.merge(ipca, on="ano", how="left")
    dim_ano["fator_real"] = dim_ano.ipca_indice_medio.iloc[-1] / dim_ano.ipca_indice_medio
    gravar(con, dim_ano, "dim_ano", "IBGE – metadados CEMPRE · IPCA (tab. 1737)", "derivado")

    # ---------------- fatos criativos
    gravar(con, cri_mun[["ano", "codigo_ibge", "cnae_classe", *VARS, "sigilo"]].astype({"sigilo": int}),
           "fato_criativa_municipio", F_CEMPRE)
    cu = pd.read_csv(PROC / "cempre_uf.csv").rename(columns={"codigo": "codigo_uf", "cnae": "cnae_classe"})
    gravar(con, cu[cu.cnae_classe != "TOTAL"][["ano", "codigo_uf", "cnae_classe", *VARS, "sigilo"]], "fato_criativa_uf", F_CEMPRE)
    cb = pd.read_csv(PROC / "cempre_brasil.csv").rename(columns={"cnae": "cnae_classe"})
    gravar(con, cb[cb.cnae_classe != "TOTAL"][["ano", "cnae_classe", *VARS, "sigilo"]], "fato_criativa_brasil", F_CEMPRE)

    # ---------------- economia total (denominadores)
    pib = pd.read_csv(PROC / "pib_municipal.csv")
    pop = pd.read_csv(PROC / "populacao.csv")
    tot_mun = pd.read_csv(PROC / "cempre_total.csv")[["ano", "codigo_ibge", *VARS]]
    em = (tot_mun.merge(pib, on=["ano", "codigo_ibge"], how="outer").merge(pop, on=["ano", "codigo_ibge"], how="outer"))
    em = em[em.ano.isin(anos) & em.codigo_ibge.isin(mun.codigo_ibge)]
    gravar(con, em[["ano", "codigo_ibge", *VARS, "pib_mil_rs", "populacao"]],
           "fato_economia_municipio", "IBGE – CEMPRE (total) · PIB dos Municípios (5938) · População (6579/4709)")

    agg_mun = em.merge(mun[["codigo_ibge", "codigo_uf"]], on="codigo_ibge").groupby(["ano", "codigo_uf"])[["pib_mil_rs", "populacao"]].sum(min_count=1).reset_index()
    eu = cu[cu.cnae_classe == "TOTAL"][["ano", "codigo_uf", *VARS]].merge(agg_mun, on=["ano", "codigo_uf"], how="left")
    gravar(con, eu, "fato_economia_uf", "IBGE – CEMPRE (total UF) · PIB e população (soma municipal)")

    eb = cb[cb.cnae_classe == "TOTAL"][["ano", *VARS]].merge(
        agg_mun.groupby("ano")[["pib_mil_rs", "populacao"]].sum(min_count=1).reset_index(), on="ano", how="left")
    gravar(con, eb, "fato_economia_brasil", "IBGE – CEMPRE (total Brasil) · PIB e população (soma municipal)")

    # ---------------- RAIS (opcional: gerado por etl/extrair_rais_basedosdados.py)
    rais = PROC / "rais_criativa_municipio.csv"
    if rais.exists():
        F_RAIS = "RAIS/MTE – microdados via Base dos Dados (BigQuery)"
        r = pd.read_csv(rais)
        r = r[r.codigo_ibge.isin(mun.codigo_ibge)]
        r.loc[r.vinculos_ativos < 3, "remuneracao_media_rs"] = None   # não divulga salário de célula com 1–2 vínculos
        gravar(con, r, "fato_rais_municipio", F_RAIS)
        rt = pd.read_csv(PROC / "rais_total_municipio.csv")
        rt.loc[rt.vinculos_ativos < 3, "remuneracao_media_rs"] = None
        gravar(con, rt[rt.codigo_ibge.isin(mun.codigo_ibge)], "fato_rais_total_municipio", F_RAIS)

    org = PROC / "organizacoes.csv"
    if org.exists():
        o = pd.read_csv(org)
        gravar(con, o, "organizacao_criativa", "; ".join(o.fonte.unique()))

    con.commit()
    for t in ["dim_municipio", "dim_cnae_criativa", "fato_criativa_brasil", "fato_criativa_uf",
              "fato_criativa_municipio", "fato_economia_municipio", "fato_rais_municipio", "organizacao_criativa"]:
        print(f"{t:26s} {con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:>10,}".replace(",", "."))
    con.close()


if __name__ == "__main__":
    main()
