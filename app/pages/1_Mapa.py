import plotly.express as px
import streamlit as st

from utils import (br, cabecalho, criativa, economia, estilo, filtrar, filtros_laterais, geojson_uf, indicadores,
                   nota, participacao_brasil)

cabecalho("Mapa da Economia Criativa", "Distribuição territorial do emprego, dos salários e da especialização produtiva")
ano, areas, nucleo = filtros_laterais()

IND = {
    "Quociente locacional": ("ql", "RdYlGn", 2),
    "Participação no emprego (%)": ("participacao_emprego", "Teal", 2),
    "Pessoal ocupado": ("pessoal_ocupado", "Teal", 0),
    "Ocupados por mil habitantes": ("ocupados_por_mil_hab", "Teal", 1),
    "Salário médio mensal (R$)": ("salario_medio", "Purples", 0),
    "Diferencial salarial vs. economia (%)": ("diferencial_salarial", "RdBu", 1),
}
c1, c2 = st.columns([3, 1])
nome_ind = c1.radio("Indicador", list(IND), horizontal=True)
nivel = c2.radio("Nível", ["Estados", "Municípios"], horizontal=True)
campo, escala, casas = IND[nome_ind]
pb = 100 * participacao_brasil(ano, areas, nucleo)

if nivel == "Estados":
    df = indicadores(filtrar(criativa("uf"), areas, nucleo).query("ano == @ano"),
                     economia("uf").query("ano == @ano"), ["ano", "sigla_uf", "nome_uf", "regiao"])
    df["ql"] = df.participacao_emprego / pb
    meio = {"ql": 1, "diferencial_salarial": 0}.get(campo)
    fig = px.choropleth_map(
        df, geojson=geojson_uf(), locations="sigla_uf", featureidkey="properties.sigla", color=campo,
        color_continuous_scale=escala, color_continuous_midpoint=meio, hover_name="nome_uf",
        hover_data={"sigla_uf": False, "pessoal_ocupado": ":,.0f", "participacao_emprego": ":.2f", "ql": ":.2f",
                    "salario_medio": ":,.0f"},
        labels={campo: nome_ind, "pessoal_ocupado": "Ocupados", "participacao_emprego": "% do emprego",
                "ql": "QL", "salario_medio": "Salário médio (R$)"},
        map_style="carto-positron", zoom=3.1, center={"lat": -14.5, "lon": -52}, opacity=0.85)
    e, d = st.columns([3, 1])
    e.plotly_chart(estilo(fig, 640, False).update_layout(margin=dict(t=0, b=0, l=0, r=0)), width="stretch")
    with d:
        st.markdown(f"**Ranking · {nome_ind} · {ano}**")
        r = df.sort_values(campo, ascending=False)[["nome_uf", campo]].reset_index(drop=True)
        r[campo] = r[campo].map(lambda x: br(x, casas))
        r.columns = ["UF", nome_ind]
        r.index += 1
        st.dataframe(r, height=600, width="stretch")
    nota("Fonte: IBGE – CEMPRE, Estimativas de População e Censo 2022. QL = participação do emprego criativo na UF ÷ participação no Brasil.")
else:
    cri = filtrar(criativa("municipio"), areas, nucleo).query("ano == @ano")
    df = indicadores(cri, economia("municipio").query("ano == @ano"),
                     ["ano", "codigo_ibge", "nome_municipio", "sigla_uf", "latitude", "longitude"])
    df["ql"] = df.participacao_emprego / pb
    sem_dado = df[df.situacao == "sem dado (sigilo)"]
    df = df[df.pessoal_ocupado > 0]
    c1, c2 = st.columns([3, 1])
    minimo = c1.slider("Mostrar municípios com pelo menos N ocupados criativos", 0, 2000, 50, 50)
    ver_sigilo = c2.checkbox("Mostrar municípios sem dado (sigilo)", value=True)
    df = df[df.pessoal_ocupado >= minimo]
    fig = px.scatter_map(df, lat="latitude", lon="longitude", size="pessoal_ocupado", color=campo,
                         color_continuous_scale=escala, size_max=40, zoom=3.2, center={"lat": -14.5, "lon": -52},
                         hover_name="nome_municipio",
                         hover_data={"sigla_uf": True, "latitude": False, "longitude": False,
                                     "pessoal_ocupado": ":,.0f", "participacao_emprego": ":.2f", "ql": ":.2f"},
                         labels={campo: nome_ind, "pessoal_ocupado": "Ocupados", "participacao_emprego": "% do emprego",
                                 "ql": "QL"}, map_style="carto-positron",
                         range_color=[0, 3] if campo == "ql" else None)
    if ver_sigilo and len(sem_dado):
        fig.add_scattermap(lat=sem_dado.latitude, lon=sem_dado.longitude, mode="markers", name="Sem dado (sigilo)",
                           marker=dict(size=6, color="#95A5A6", opacity=0.8),
                           text=sem_dado.nome_municipio + " (" + sem_dado.sigla_uf + "): sem dado – sigilo estatístico",
                           hoverinfo="text")
        fig.update_layout(legend=dict(orientation="h", y=0.02, x=0.01, bgcolor="rgba(255,255,255,0.8)"))
    st.plotly_chart(estilo(fig, 660, False).update_layout(margin=dict(t=0, b=0, l=0, r=0)), width="stretch")
    sig = cri.sigilo.mean()
    nota(f"{br(len(df))} municípios com dado e {br(len(sem_dado))} sem dado (sigilo, em cinza). Tamanho do círculo = pessoal ocupado criativo. "
         f"Atenção: {br(100 * sig, 0)}% das combinações município × atividade têm algum valor omitido por sigilo "
         f"estatístico do IBGE, por isso os totais municipais são valores mínimos.")
