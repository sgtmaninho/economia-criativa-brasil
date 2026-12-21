"""
Extração OFICIAL – IBGE (API SIDRA)

  * CEMPRE – Cadastro Central de Empresas (tabelas 6450 e 9528):
      unidades locais, pessoal ocupado total, pessoal assalariado e salários
      por município × classe CNAE 2.0 (72 classes SIIC + 5 de ampliação + total da economia)
  * PIB dos Municípios (tabela 5938) – PIB a preços correntes
  * População residente estimada (tabela 6579)

Uso:
    python etl/extrair_ibge.py --anos 2019-2024

Saídas em data/processed/: cempre_criativa.csv, cempre_total.csv, pib_municipal.csv, populacao.csv

Convenções do SIDRA tratadas aqui:
    "-"  = zero absoluto            → 0
    "X"  = dado omitido (sigilo)    → nulo, com flag sigilo=1
    ".." / "..." = não se aplica / não disponível → nulo
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
PROC = RAIZ / "data/processed"
API = "https://apisidra.ibge.gov.br/values"
CLASSIF_CNAE = 12762
CAT_TOTAL = 117897
VARS_CEMPRE = {"706": "unidades_locais", "707": "pessoal_ocupado", "708": "pessoal_assalariado", "662": "salarios_mil_rs"}


def tabela_cempre(ano: int) -> int:
    return 6450 if ano <= 2021 else 9528   # 9528 = nova série (2022 em diante)


def baixar(url: str, tentativas: int = 5) -> list[dict]:
    for i in range(tentativas):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            if i == tentativas - 1:
                raise RuntimeError(f"Falha em {url}: {e}") from e
            time.sleep(3 * (i + 1))
    return []


def valor(v: str):
    v = (v or "").strip()
    if v == "-":
        return 0.0, 0
    if v == "X":
        return None, 1
    try:
        return float(v), 0
    except ValueError:
        return None, 0


def cempre_uf_ano(uf: int, ano: int, cat_ids: dict[str, int]) -> pd.DataFrame:
    id_para_cnae = {str(v): k for k, v in cat_ids.items()} | {str(CAT_TOTAL): "TOTAL"}
    cats = ",".join(map(str, [CAT_TOTAL] + list(cat_ids.values())))
    cache = RAIZ / f"data/raw/cache_sidra/cempre_{ano}_{uf}.json"
    if cache.exists():
        dados = json.loads(cache.read_text())
    else:
        dados = []
        todas = [CAT_TOTAL] + list(cat_ids.values())
        lotes = [todas[i:i + 40] for i in range(0, len(todas), 40)]
        for vs in (["706", "707"], ["708", "662"]):   # limite SIDRA: 100 mil valores por consulta
            for lote in lotes:
                url = (f"{API}/t/{tabela_cempre(ano)}/n6/in%20n3%20{uf}/v/{','.join(vs)}"
                       f"/p/{ano}/c{CLASSIF_CNAE}/{','.join(map(str, lote))}/f/c")
                dados += baixar(url)[1:]  # 1ª linha = cabeçalho
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(dados))
    linhas = []
    for d in dados:
        v, sig = valor(d["V"])
        linhas.append({"ano": ano, "codigo_ibge": int(d["D1C"]), "id_var": d["D2C"],
                       "cnae": id_para_cnae[d["D4C"]],
                       "valor": v, "sigilo": sig})
    return pd.DataFrame(linhas)


def extrair_cempre(anos: list[int]):
    cat_ids = json.loads((RAIZ / "etl/cnae_ids_sidra.json").read_text())
    ufs = pd.read_csv(RAIZ / "data/raw/estados.csv", encoding="utf-8-sig").codigo_uf.tolist()
    tarefas = [(uf, ano) for ano in anos for uf in ufs]
    partes = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(cempre_uf_ano, uf, ano, cat_ids): (uf, ano) for uf, ano in tarefas}
        for i, f in enumerate(as_completed(futs), 1):
            partes.append(f.result())
            if i % 20 == 0:
                print(f"  CEMPRE {i}/{len(tarefas)} consultas")
    df = pd.concat(partes, ignore_index=True)
    df["variavel"] = df.id_var.map(VARS_CEMPRE)
    larga = df.pivot_table(index=["ano", "codigo_ibge", "cnae"], columns="variavel", values="valor", aggfunc="first").reset_index()
    sig = df.groupby(["ano", "codigo_ibge", "cnae"]).sigilo.max().reset_index()
    larga = larga.merge(sig, on=["ano", "codigo_ibge", "cnae"])
    larga["fonte"] = larga.ano.map(lambda a: f"IBGE/CEMPRE – Tabela {tabela_cempre(a)}")
    larga[larga.cnae == "TOTAL"].drop(columns="cnae").to_csv(PROC / "cempre_total.csv", index=False)
    cri = larga[larga.cnae != "TOTAL"].rename(columns={"cnae": "cnae_classe"})
    # mantém só combinações com atividade ou sigilo
    cri = cri[(cri[["unidades_locais", "pessoal_ocupado"]].fillna(0).sum(axis=1) > 0) | (cri.sigilo == 1)]
    cri.to_csv(PROC / "cempre_criativa.csv", index=False)
    print(f"CEMPRE: {len(cri):,} linhas criativas".replace(",", "."))


def extrair_cempre_agregado(anos: list[int], nivel: str, arquivo: str):
    """UF (n3) e Brasil (n1): menos sigilo que a soma dos municípios."""
    cat_ids = json.loads((RAIZ / "etl/cnae_ids_sidra.json").read_text())
    id_para_cnae = {str(v): k for k, v in cat_ids.items()} | {str(CAT_TOTAL): "TOTAL"}
    cats = ",".join(map(str, [CAT_TOTAL] + list(cat_ids.values())))
    linhas = []
    for ano in anos:
        url = f"{API}/t/{tabela_cempre(ano)}/{nivel}/all/v/{','.join(VARS_CEMPRE)}/p/{ano}/c{CLASSIF_CNAE}/{cats}/f/c"
        for d in baixar(url)[1:]:
            v, sig = valor(d["V"])
            linhas.append({"ano": ano, "codigo": int(d["D1C"]), "cnae": id_para_cnae[d["D4C"]],
                           "variavel": VARS_CEMPRE[d["D2C"]], "valor": v, "sigilo": sig})
    df = pd.DataFrame(linhas)
    larga = df.pivot_table(index=["ano", "codigo", "cnae"], columns="variavel", values="valor", aggfunc="first").reset_index()
    larga = larga.merge(df.groupby(["ano", "codigo", "cnae"]).sigilo.max().reset_index())
    larga.to_csv(PROC / arquivo, index=False)
    print(f"{arquivo}: {len(larga):,} linhas · sigilo em {larga.sigilo.mean():.1%}".replace(",", "."))


def extrair_simples(tabela: int, var: int, anos: list[int], nome_col: str, arquivo: str):
    partes = []
    for ano in anos:
        dados = baixar(f"{API}/t/{tabela}/n6/all/v/{var}/p/{ano}/f/c")[1:]
        for d in dados:
            v, _ = valor(d["V"])
            partes.append({"ano": int(d["D3C"]), "codigo_ibge": int(d["D1C"]), nome_col: v})
    df = pd.DataFrame(partes)
    df.to_csv(PROC / arquivo, index=False)
    print(f"{arquivo}: {len(df):,} linhas · anos {sorted(df.ano.unique())}".replace(",", "."))


def extrair_ipca(anos: list[int]):
    """IPCA – número-índice mensal (tab. 1737, var. 2266); média anual para deflacionar fluxos anuais."""
    per = ",".join(f"{a}{m:02d}" for a in anos for m in range(1, 13))
    dados = baixar(f"{API}/t/1737/n1/all/v/2266/p/{per}/f/c")[1:]
    df = pd.DataFrame([{"ano": int(d["D3C"][:4]), "mes": int(d["D3C"][4:]), "ipca_indice": float(d["V"])} for d in dados])
    anual = df.groupby("ano").agg(ipca_indice_medio=("ipca_indice", "mean"), meses=("mes", "count")).reset_index()
    anual = anual[anual.meses == 12]          # só anos completos
    anual.to_csv(PROC / "ipca.csv", index=False)
    print(f"ipca.csv: {len(anual)} anos")


def ultimo_ano_cempre() -> int:
    meta = baixar("https://servicodados.ibge.gov.br/api/v3/agregados/9528/metadados")
    return int(meta["periodicidade"]["fim"]) if isinstance(meta, dict) else 2024


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--anos", default="2019-auto", help="ex.: 2019-2024 ou 2019-auto (último ano disponível no IBGE)")
    a = ap.parse_args()
    ini, fim = a.anos.split("-")
    ini, fim = int(ini), (ultimo_ano_cempre() if fim == "auto" else int(fim))
    anos = list(range(ini, fim + 1))
    PROC.mkdir(parents=True, exist_ok=True)
    if "--so-agregados" not in __import__("sys").argv:
        extrair_cempre(anos)
    extrair_cempre_agregado(anos, "n3", "cempre_uf.csv")
    extrair_cempre_agregado(anos, "n1", "cempre_brasil.csv")
    extrair_ipca(anos + [anos[-1] + 1])     # +1: a RAIS pode ir um ano além do CEMPRE
    extrair_simples(5938, 37, [x for x in anos if x <= 2023], "pib_mil_rs", "pib_municipal.csv")
    extrair_simples(6579, 9324, [x for x in anos if x not in (2022, 2023)], "populacao", "populacao.csv")
    # 2022: Censo Demográfico (tabela 4709); 2023: sem estimativa oficial → repete o Censo 2022
    if 2022 in anos or 2023 in anos:
        extrair_simples(4709, 93, [2022], "populacao", "populacao_censo2022.csv")
        pop = pd.read_csv(PROC / "populacao.csv")
        censo = pd.read_csv(PROC / "populacao_censo2022.csv")
        extra = [censo.assign(ano=a) for a in (2022, 2023) if a in anos]
        pd.concat([pop, *extra]).sort_values(["ano", "codigo_ibge"]).to_csv(PROC / "populacao.csv", index=False)


if __name__ == "__main__":
    main()
