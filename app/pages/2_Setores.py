import plotly.express as px
import streamlit as st

from utils import (nomes, rotulo_rs, ANO_QUEBRA, COR_AREA, PALETA, br, cabecalho, cagr, consultar, criativa, economia, estilo,
                   filtrar, filtros_laterais, indicadores, marca_quebra, nota)

cabecalho("Setores Criativos", "Desempenho econômico por domínio cultural, tipo de atividade e classe CNAE 2.0")
ano, areas, nucleo = filtros_laterais()
cri = filtrar(criativa("brasil"), areas, nucleo)
eco = economia("brasil")
seg = indicadores(cri, eco, ["ano", "area", "segmento"])
atual = seg[seg.ano == ano]

e, d = st.columns(2)
with e:
    st.subheader(f"Pessoal ocupado por {nomes()['grupo']} ({ano})")
    f = px.bar(atual.sort_values("pessoal_ocupado"), x="pessoal_ocupado", y="segmento", color="area",
               orientation="h", color_discrete_map=COR_AREA, text_auto=",.0f",
               labels={"pessoal_ocupado": "Pessoal ocupado", "segmento": "", "area": ""})
    f.update_yaxes(categoryorder="total ascending")
    f.update_xaxes(tickformat=",.0f")
    st.plotly_chart(estilo(f, 480), width="stretch")
    nota()
with d:
    st.subheader(f"Tamanho × salário médio ({ano})")
    f = px.scatter(atual, x="pessoal_ocupado", y="salario_medio", size="salarios_mil_rs", color="area",
                   hover_name="segmento", color_discrete_map=COR_AREA, size_max=60, log_x=True,
                   labels={"pessoal_ocupado": "Pessoal ocupado (escala log)", "salario_medio": f"Salário médio mensal ({rotulo_rs()})",
                           "area": "", "salarios_mil_rs": "Massa salarial (R$ mil)"})
    f.add_hline(y=atual.salario_medio_economia.iloc[0], line_dash="dash", line_color="#7F8C8D",
                annotation_text="média da economia", annotation_position="bottom right")
    st.plotly_chart(estilo(f, 480), width="stretch")
    nota("Tamanho da bolha = massa salarial anual. Salário médio estimado = salários ÷ (assalariados × 13).")

st.subheader(f"Crescimento do emprego por {nomes()['grupo']}")
ult = seg.ano.max()
cres = []
for s_, g in seg.groupby("segmento"):
    g = g.set_index("ano")
    cres.append({"segmento": s_, "area": g.area.iloc[0],
                 "2019–2021": cagr(g.loc[2019, "pessoal_ocupado"], g.loc[2021, "pessoal_ocupado"], 2),
                 f"{ANO_QUEBRA}–{ult}": cagr(g.loc[ANO_QUEBRA, "pessoal_ocupado"], g.loc[ult, "pessoal_ocupado"], ult - ANO_QUEBRA)})
import pandas as pd  # noqa: E402

cr = pd.DataFrame(cres).melt(id_vars=["segmento", "area"], var_name="período", value_name="cagr")
f = px.bar(cr, x="cagr", y="segmento", color="período", barmode="group", orientation="h",
           color_discrete_sequence=["#AAB7B8", "#117A65"],
           labels={"cagr": "Crescimento médio anual do pessoal ocupado (%)", "segmento": ""})
f.add_vline(x=0, line_color="#2C3E50")
ordem = cr[cr["período"] != "2019–2021"].sort_values("cagr").segmento.tolist()
f.update_yaxes(categoryorder="array", categoryarray=ordem)
st.plotly_chart(estilo(f, 520), width="stretch")
nota("Taxas calculadas dentro de cada série do CEMPRE para não misturar metodologias.")

st.subheader(f"Evolução por {nomes()['grupo']}")
f = px.line(seg, x="ano", y="pessoal_ocupado", color="segmento", markers=True, color_discrete_sequence=PALETA,
            labels={"pessoal_ocupado": "Pessoal ocupado", "ano": "", "segmento": ""})
f.update_xaxes(dtick=1)
st.plotly_chart(marca_quebra(estilo(f, 440)), width="stretch")
nota()

st.subheader(f"Atividades CNAE ({ano})")
cl = indicadores(cri, eco, ["ano", "cnae_classe", "descricao_cnae", "dominio_cultural", "atividade_siic", "recorte", "segmento"]).query("ano == @ano")
tab = cl[["cnae_classe", "descricao_cnae", "dominio_cultural", "atividade_siic", "recorte", "unidades_locais", "pessoal_ocupado",
          "salarios_mil_rs", "salario_medio", "porte_medio"]].sort_values("pessoal_ocupado", ascending=False)
st.dataframe(tab, hide_index=True, width="stretch", height=460, column_config={
    "cnae_classe": "CNAE", "descricao_cnae": "Descrição", "dominio_cultural": "Domínio (SIIC)", "atividade_siic": "Atividade (SIIC)", "recorte": "Recorte",
    "unidades_locais": st.column_config.NumberColumn("Unidades locais", format="localized"),
    "pessoal_ocupado": st.column_config.NumberColumn("Pessoal ocupado", format="localized"),
    "salarios_mil_rs": st.column_config.NumberColumn("Salários (R$ mil)", format="localized"),
    "salario_medio": st.column_config.NumberColumn("Salário médio (R$)", format="localized"),
    "porte_medio": st.column_config.NumberColumn("Ocupados por unidade", format="%.1f")})
nota()
