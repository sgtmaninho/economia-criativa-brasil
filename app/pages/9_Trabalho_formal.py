import plotly.express as px
import streamlit as st

from utils import (COR_AREA, br, brl, cabecalho, estilo, filtrar, filtros_laterais, indicadores_rais, nomes, nota,
                   pct, rais, rais_total, rotulo_rs, tem_rais)

cabecalho("Trabalho Formal (RAIS)",
          "Vínculos de emprego, gênero, escolaridade e remuneração – microdados da RAIS, sem sigilo estatístico")
_, grupos, centrais = filtros_laterais(com_ano=False)

if not tem_rais():
    st.info("A base da RAIS ainda não foi carregada. Rode etl/extrair_rais_basedosdados.py e depois etl/build_db.py.")
    st.stop()

FONTE_RAIS = "Fonte: RAIS/MTE (microdados via Base dos Dados). Elaboração: Frente de Dados e Sistematização – OBEC."
r = filtrar(rais(), grupos, centrais)
tot = rais_total()
anos = sorted(r.ano.unique())
ano = st.select_slider("Ano (RAIS)", options=anos, value=anos[-1])
st.caption("A RAIS cobre vínculos formais de emprego (CLT, estatutários e afins). Não inclui sócios, proprietários "
           "nem autônomos – por isso os números são menores que o pessoal ocupado do CEMPRE.")

br_ = indicadores_rais(r.assign(pais="Brasil"), ["ano", "pais"], tot.assign(pais="Brasil")).set_index("ano")
eco = tot.groupby("ano")[["vinculos_ativos", "vinculos_feminino", "vinculos_superior"]].sum()
a = br_.loc[ano]
k = st.columns(5)
k[0].metric("Vínculos formais", br(a.vinculos_ativos))
k[1].metric("% do emprego formal", pct(a.participacao_formal, 2))
k[2].metric("Mulheres", pct(a.pct_feminino))
k[3].metric("Superior completo", pct(a.pct_superior))
k[4].metric("Remuneração média", brl(a.remuneracao_media, 0))
st.caption(f"Na economia formal como um todo, em {ano}: {pct(100 * eco.loc[ano].vinculos_feminino / eco.loc[ano].vinculos_ativos)} "
           f"mulheres e {pct(100 * eco.loc[ano].vinculos_superior / eco.loc[ano].vinculos_ativos)} com superior completo. "
           f"Remuneração em {rotulo_rs()}.")

e, d = st.columns(2)
with e:
    st.subheader(f"Mulheres e escolaridade por {nomes()['grupo']} ({ano})")
    g = indicadores_rais(r[r.ano == ano], ["segmento"]).sort_values("pct_feminino")
    lg = g.melt(id_vars="segmento", value_vars=["pct_feminino", "pct_superior"], var_name="ind", value_name="v")
    lg["ind"] = lg.ind.map({"pct_feminino": "% mulheres", "pct_superior": "% superior completo"})
    f = px.bar(lg, x="v", y="segmento", color="ind", barmode="group", orientation="h",
               color_discrete_sequence=["#C2562C", "#1D3557"], labels={"v": "%", "segmento": "", "ind": ""})
    f.update_yaxes(categoryorder="array", categoryarray=g.segmento.tolist())
    st.plotly_chart(estilo(f, 480), width="stretch")
    nota(FONTE_RAIS)
with d:
    st.subheader(f"Remuneração média por {nomes()['grupo']} ({ano})")
    g = g.sort_values("remuneracao_media")
    f = px.bar(g, x="remuneracao_media", y="segmento", orientation="h", text_auto=",.0f",
               color_discrete_sequence=["#0E6E66"],
               labels={"remuneracao_media": f"Remuneração média mensal ({rotulo_rs()})", "segmento": ""})
    st.plotly_chart(estilo(f, 480, False), width="stretch")
    nota(FONTE_RAIS + f" Valores em {rotulo_rs()}.")

if ano >= 2023:
    st.warning("**Escolaridade:** a partir da RAIS 2023, o % com superior completo sobe de patamar já na fonte "
               "(no recorte SIIC, de 30,7% em 2022 para 42,1% em 2023). Não compare a escolaridade de 2023 em diante "
               "com anos anteriores.", icon="⚠️")

st.subheader("Escolaridade ao longo do tempo")
esc = br_.reset_index()[["ano", "pct_superior", "pct_feminino"]].melt(id_vars="ano", var_name="ind", value_name="v")
esc["ind"] = esc.ind.map({"pct_superior": "% superior completo", "pct_feminino": "% mulheres"})
f = px.line(esc, x="ano", y="v", color="ind", markers=True, color_discrete_sequence=["#1D3557", "#C2562C"],
            labels={"v": "%", "ano": "", "ind": ""})
f.add_vline(x=2022.5, line_dash="dot", line_color="#C2562C", line_width=1.5)
f.add_annotation(x=2022.5, y=1.06, yref="paper", showarrow=False, text="mudança na escolaridade da RAIS",
                 font=dict(size=11, color="#C2562C"))
f.update_xaxes(dtick=1)
st.plotly_chart(estilo(f, 340), width="stretch")
nota(FONTE_RAIS + " O salto do % com superior completo entre 2022 e 2023 vem da própria fonte (quebra na série de escolaridade).")

st.subheader("Evolução dos vínculos formais")
s = r.groupby(["ano", "area"], as_index=False).vinculos_ativos.sum()
f = px.bar(s, x="ano", y="vinculos_ativos", color="area", color_discrete_map=COR_AREA,
           labels={"vinculos_ativos": "Vínculos ativos em 31/12", "ano": "", "area": ""})
f.update_xaxes(dtick=1)
st.plotly_chart(estilo(f, 400), width="stretch")
nota(FONTE_RAIS + " A RAIS 2022 teve problemas de declaração na transição para o eSocial; interprete a variação daquele ano com cautela.")

st.subheader(f"Unidades da Federação ({ano})")
uf = indicadores_rais(r[r.ano == ano], ["sigla_uf", "nome_uf"], tot[tot.ano == ano]).sort_values("vinculos_ativos", ascending=False)
uf["remuneracao_media"] = uf.remuneracao_media.round(0)
st.dataframe(uf[["nome_uf", "vinculos_ativos", "estabelecimentos", "participacao_formal", "pct_feminino", "pct_superior",
                 "remuneracao_media"]], hide_index=True, width="stretch", height=420, column_config={
    "nome_uf": "UF",
    "vinculos_ativos": st.column_config.NumberColumn("Vínculos", format="localized"),
    "estabelecimentos": st.column_config.NumberColumn("Estabelecimentos", format="localized"),
    "participacao_formal": st.column_config.NumberColumn("% do emprego formal", format="%.2f"),
    "pct_feminino": st.column_config.NumberColumn("% mulheres", format="%.1f"),
    "pct_superior": st.column_config.NumberColumn("% superior", format="%.1f"),
    "remuneracao_media": st.column_config.NumberColumn(f"Remuneração ({rotulo_rs()})", format="localized")})
nota(FONTE_RAIS)
