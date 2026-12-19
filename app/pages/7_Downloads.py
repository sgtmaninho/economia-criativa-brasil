import streamlit as st

from utils import DB, RAIZ, cabecalho, consultar

cabecalho("Downloads e Insumos Estatísticos", "Tabelas prontas para pesquisas do OBEC, IMTC, relatórios, publicações e formação")

st.markdown("Arquivos em **CSV (UTF-8 com BOM, separador `;`, decimal `,`)** — abrem direto no Excel em português.")

TABELAS = {
    "Indicadores por UF e ano": "SELECT * FROM vw_indicadores_uf ORDER BY ano, sigla_uf",
    "Indicadores por segmento e ano (Brasil)": "SELECT * FROM vw_indicadores_segmento ORDER BY ano, area, segmento",
    "Economia criativa por UF × CNAE × ano": "SELECT * FROM vw_criativa_uf",
    "Economia criativa por município × CNAE × ano": "SELECT * FROM vw_criativa_municipio",
    "Economia total, PIB e população por município": "SELECT * FROM fato_economia_municipio",
    "Taxonomia CNAE × segmento": "SELECT * FROM dim_cnae_criativa JOIN dim_segmento_criativo USING(id_segmento)",
}
cols = st.columns(2)
for i, (nome, sql) in enumerate(TABELAS.items()):
    with cols[i % 2]:
        with st.container(border=True):
            df = consultar(sql)
            st.markdown(f"**{nome}** · {len(df):,} linhas".replace(",", "."))
            st.download_button("Baixar CSV", df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                               file_name=nome.lower().replace(" ", "_").replace("×", "x") + ".csv",
                               mime="text/csv", key=f"dl{i}")

st.divider()
c1, c2 = st.columns(2)
c1.download_button("⬇️ Banco completo (SQLite)", DB.read_bytes(), "obec_bdnec.db", "application/octet-stream")
c2.download_button("⬇️ Metadados (JSON)", (RAIZ / "docs/metadados.json").read_bytes(), "metadados_bdnec.json", "application/json")

st.subheader("Consulta SQL livre (somente leitura)")
sql = st.text_area("SQL", "SELECT regiao, SUM(ocupados_criativos) AS ocupados\nFROM vw_indicadores_uf WHERE ano = 2024\nGROUP BY regiao ORDER BY 2 DESC")
if st.button("Executar"):
    if not sql.strip().lower().startswith(("select", "with")):
        st.error("Apenas consultas SELECT são permitidas.")
    else:
        try:
            st.dataframe(consultar(sql), width="stretch", hide_index=True)
        except Exception as e:  # noqa: BLE001
            st.error(f"Erro na consulta: {e}")
