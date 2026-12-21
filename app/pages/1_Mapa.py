import plotly.express as px
import streamlit as st

from utils import (ESC_AZUL, ESC_DIV, ESC_ROXO, ESC_SEQ, indicadores_rais, rais, rais_total, tem_rais, br, cabecalho, criativa, economia, estilo, filtrar, filtros_laterais, geojson_uf, indicadores,
                   nota, participacao_brasil)

cabecalho("Mapa da Economia Criativa", "Distribuição territorial do emprego, dos salários e da especialização produtiva")
ano, areas, nucleo = filtros_laterais()

IND = {
    "Quociente locacional": ("ql", ESC_DIV, 2),
    "Participação no emprego (%)": ("participacao_emprego", ESC_SEQ, 2),
    "Pessoal ocupado": ("pessoal_ocupado", ESC_SEQ, 0),
    "Ocupados por mil habitantes": ("ocupados_por_mil_hab", ESC_SEQ, 1),
    "Salário médio mensal (R$)": ("salario_medio", ESC_ROXO, 0),
    "Diferencial salarial vs. economia (%)": ("diferencial_salarial", ESC_DIV, 1),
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
elif tem_rais() and st.radio("Fonte municipal", ["CEMPRE – pessoal ocupado (com sigilo)", "RAIS – vínculos formais (sem sigilo)"],
                              horizontal=True, index=1).startswith("RAIS"):
    r = filtrar(rais(), areas, nucleo)
    anos_r = sorted(r.ano.unique())
    ano_r = st.select_slider("Ano (RAIS)", anos_r, value=ano if ano in anos_r else anos_r[-1])
    tot = rais_total().query("ano == @ano_r")
    df = indicadores_rais(r.query("ano == @ano_r"), ["codigo_ibge", "nome_municipio", "sigla_uf", "latitude", "longitude"], tot)
    pbr = 100 * df.vinculos_ativos.sum() / tot.vinculos_ativos.sum()
    df["ql"] = df.participacao_formal / pbr
    IND_R = {"Quociente locacional": ("ql", ESC_DIV), "Participação no emprego formal (%)": ("participacao_formal", ESC_SEQ),
             "Vínculos formais": ("vinculos_ativos", ESC_SEQ), "% mulheres": ("pct_feminino", ESC_ROXO),
             "% superior completo": ("pct_superior", ESC_AZUL), "Remuneração média": ("remuneracao_media", ESC_ROXO)}
    nome_r = st.radio("Indicador (RAIS)", list(IND_R), horizontal=True)
    campo_r, escala_r = IND_R[nome_r]
    minimo = st.slider("Mostrar municípios com pelo menos N vínculos criativos", 0, 2000, 20, 10)
    df = df[df.vinculos_ativos >= max(minimo, 1)]
    fig = px.scatter_map(df, lat="latitude", lon="longitude", size="vinculos_ativos", color=campo_r,
                         color_continuous_scale=escala_r, size_max=40, zoom=3.2, center={"lat": -14.5, "lon": -52},
                         hover_name="nome_municipio",
                         hover_data={"sigla_uf": True, "latitude": False, "longitude": False, "vinculos_ativos": ":,.0f",
                                     "participacao_formal": ":.2f", "ql": ":.2f", "pct_feminino": ":.1f"},
                         labels={campo_r: nome_r, "vinculos_ativos": "Vínculos", "participacao_formal": "% emprego formal",
                                 "ql": "QL", "pct_feminino": "% mulheres"}, map_style="carto-positron",
                         range_color=[0, 3] if campo_r == "ql" else None)
    st.plotly_chart(estilo(fig, 660, False).update_layout(margin=dict(t=0, b=0, l=0, r=0)), width="stretch")
    nota(f"{br(len(df))} municípios exibidos. Fonte: RAIS/MTE ({ano_r}), microdados via Base dos Dados – sem sigilo estatístico. "
         "Vínculos formais ativos em 31/12; não inclui sócios e autônomos.")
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
                           marker=dict(size=6, color="#9AA3AE", opacity=0.8),
                           text=sem_dado.nome_municipio + " (" + sem_dado.sigla_uf + "): sem dado – sigilo estatístico",
                           hoverinfo="text")
        fig.update_layout(legend=dict(orientation="h", y=0.02, x=0.01, bgcolor="rgba(255,255,255,0.8)"))
    st.plotly_chart(estilo(fig, 660, False).update_layout(margin=dict(t=0, b=0, l=0, r=0)), width="stretch")
    sig = cri.sigilo.mean()
    nota(f"{br(len(df))} municípios com dado e {br(len(sem_dado))} sem dado (sigilo, em cinza). Tamanho do círculo = pessoal ocupado criativo. "
         f"Atenção: {br(100 * sig, 0)}% das combinações município × atividade têm algum valor omitido por sigilo "
         f"estatístico do IBGE, por isso os totais municipais são valores mínimos.")
