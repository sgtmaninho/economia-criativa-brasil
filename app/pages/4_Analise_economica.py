import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from utils import (COR_AREA, br, cabecalho, criativa, economia, estilo, filtrar, filtros_laterais, indicadores,
                   marca_quebra, nota, pct)

cabecalho("Análise Econômica", "Concentração, desenvolvimento regional, salários e estrutura produtiva")
ano, areas, nucleo = filtros_laterais()

t1, t2, t3, t4 = st.tabs(["Concentração territorial", "Desenvolvimento e economia criativa",
                          "Salários", "Estrutura produtiva"])

# ------------------------------------------------------------ 1. Concentração
with t1:
    uf_all = indicadores(filtrar(criativa("uf"), areas, nucleo), economia("uf"), ["ano", "sigla_uf", "nome_uf", "regiao"])
    conc = []
    for a, g in uf_all.groupby("ano"):
        s = g.pessoal_ocupado / g.pessoal_ocupado.sum()
        se = g.pessoal_ocupado_total / g.pessoal_ocupado_total.sum()
        conc.append({"ano": a, "HHI economia criativa": 10000 * (s ** 2).sum(),
                     "HHI emprego total": 10000 * (se ** 2).sum(),
                     "Top 5 UFs (%)": 100 * s.nlargest(5).sum()})
    conc = pd.DataFrame(conc)
    c = conc[conc.ano == ano].iloc[0]
    k = st.columns(3)
    k[0].metric("Índice Herfindahl-Hirschman (UFs)", br(c["HHI economia criativa"]))
    k[1].metric("HHI do emprego total (referência)", br(c["HHI emprego total"]))
    k[2].metric("Participação das 5 maiores UFs", pct(c["Top 5 UFs (%)"]))
    st.caption("HHI varia de 0 a 10.000; quanto maior, mais concentrado. Acima de 1.500 indica concentração moderada.")
    e, d = st.columns(2)
    with e:
        f = px.line(conc.melt(id_vars="ano", value_vars=["HHI economia criativa", "HHI emprego total"]),
                    x="ano", y="value", color="variable", markers=True,
                    color_discrete_sequence=["#117A65", "#AAB7B8"], labels={"value": "HHI", "ano": "", "variable": ""})
        f.update_xaxes(dtick=1)
        st.plotly_chart(marca_quebra(estilo(f, 380)), width="stretch")
    with d:
        g = uf_all[uf_all.ano == ano].sort_values("pessoal_ocupado", ascending=False)
        g["acum"] = 100 * g.pessoal_ocupado.cumsum() / g.pessoal_ocupado.sum()
        f = px.bar(g, x="sigla_uf", y="pessoal_ocupado", color="regiao",
                   labels={"pessoal_ocupado": "Pessoal ocupado", "sigla_uf": "", "regiao": ""},
                   color_discrete_sequence=["#1B4F72", "#C0392B", "#D4AC0D", "#117A65", "#7D3C98"])
        st.plotly_chart(estilo(f, 380), width="stretch")
    st.markdown("**Curva de Lorenz – distribuição do emprego criativo entre municípios**")
    m = indicadores(filtrar(criativa("municipio"), areas, nucleo).query("ano == @ano"),
                    economia("municipio").query("ano == @ano"), ["ano", "codigo_ibge"])
    pop = economia("municipio").query("ano == @ano")[["codigo_ibge", "populacao"]]
    lz = pop.merge(m[["codigo_ibge", "pessoal_ocupado"]], on="codigo_ibge", how="left").fillna({"pessoal_ocupado": 0})
    lz = lz.dropna(subset=["populacao"])
    lz["pc"] = lz.pessoal_ocupado / lz.populacao
    lz = lz.sort_values("pc")
    x = np.concatenate([[0], lz.populacao.cumsum() / lz.populacao.sum()])
    y = np.concatenate([[0], lz.pessoal_ocupado.cumsum() / lz.pessoal_ocupado.sum()])
    gini = 1 - np.sum((x[1:] - x[:-1]) * (y[1:] + y[:-1]))
    f = px.area(x=100 * x, y=100 * y, labels={"x": "% acumulado da população", "y": "% acumulado do emprego criativo"})
    f.add_scatter(x=[0, 100], y=[0, 100], mode="lines", line=dict(dash="dash", color="#7F8C8D"), name="igualdade")
    f.update_traces(line_color="#117A65", fillcolor="rgba(17,122,101,0.25)", selector=0)
    e, d = st.columns([2, 1])
    e.plotly_chart(estilo(f, 380, False).update_layout(showlegend=False), width="stretch")
    d.metric("Coeficiente de Gini locacional", br(gini, 3))
    d.markdown(f"Metade da população brasileira vive em municípios que reúnem apenas "
               f"**{pct(100 * np.interp(0.5, x, y), 1)}** do emprego criativo formal.")
    nota("Fonte: IBGE – CEMPRE e Estimativas de População. Municípios ordenados por ocupados criativos per capita. "
         "Como os valores municipais sob sigilo ficam de fora, a desigualdade pode estar levemente superestimada.")

# ------------------------------------------------------------ 2. Desenvolvimento
with t2:
    anos_pib = sorted(economia("municipio").dropna(subset=["pib_mil_rs"]).ano.unique())
    ano_pib = ano if ano in anos_pib else anos_pib[-1]
    if ano_pib != ano:
        st.info(f"PIB municipal disponível até {anos_pib[-1]}; esta aba usa {ano_pib}.")
    m = indicadores(filtrar(criativa("municipio"), areas, nucleo).query("ano == @ano_pib"),
                    economia("municipio").query("ano == @ano_pib"),
                    ["ano", "codigo_ibge", "nome_municipio", "sigla_uf", "regiao", "capital"])
    m["pib_per_capita"] = 1000 * m.pib_mil_rs / m.populacao
    min_pop = st.select_slider("População mínima do município", [10_000, 20_000, 50_000, 100_000, 500_000], 50_000,
                               format_func=lambda v: br(v))
    m = m[(m.populacao >= min_pop) & (m.pessoal_ocupado > 0)].dropna(subset=["pib_per_capita"])
    r = np.corrcoef(np.log(m.pib_per_capita), np.log(m.participacao_emprego))[0, 1]
    k = st.columns(3)
    k[0].metric("Municípios analisados", br(len(m)))
    k[1].metric("Correlação (log PIB per capita × log participação)", br(r, 2))
    k[2].metric("Ano do PIB", str(ano_pib))
    f = px.scatter(m, x="pib_per_capita", y="participacao_emprego", size="populacao", color="regiao",
                   hover_name="nome_municipio", log_x=True, log_y=True, size_max=45, trendline="ols",
                   trendline_scope="overall", trendline_color_override="#2C3E50",
                   hover_data={"sigla_uf": True, "pessoal_ocupado": ":,.0f"},
                   labels={"pib_per_capita": "PIB per capita (R$, escala log)",
                           "participacao_emprego": "Emprego criativo / emprego total (%, log)", "regiao": ""})
    st.plotly_chart(estilo(f, 560), width="stretch")
    st.markdown(f"<div class='insight'>Municípios mais ricos tendem a ter economias criativas proporcionalmente "
                f"{'maiores' if r > 0 else 'menores'} (correlação {br(r, 2)}). A relação ajuda a separar polos "
                f"criativos genuínos (acima da linha) de municípios com potencial a desenvolver (abaixo dela).</div>",
                unsafe_allow_html=True)
    nota("Fonte: IBGE – CEMPRE, PIB dos Municípios (tab. 5938) e População. Linha: regressão MQO em escala log.")

# ------------------------------------------------------------ 3. Salários
with t3:
    uf = indicadores(filtrar(criativa("uf"), areas, nucleo).query("ano == @ano"),
                     economia("uf").query("ano == @ano"), ["ano", "sigla_uf", "nome_uf"]).sort_values("diferencial_salarial")
    f = px.bar(uf, x="diferencial_salarial", y="nome_uf", orientation="h", color="diferencial_salarial",
               color_continuous_scale="RdBu", color_continuous_midpoint=0,
               labels={"diferencial_salarial": "Diferença do salário médio criativo vs. economia local (%)", "nome_uf": ""})
    st.plotly_chart(estilo(f, 720).update_layout(coloraxis_showscale=False), width="stretch")
    nota("Salário médio mensal estimado = salários e outras remunerações ÷ (pessoal assalariado × 13).")
    seg = indicadores(filtrar(criativa("brasil"), areas, nucleo), economia("brasil"), ["ano", "area", "segmento"])
    f = px.line(seg, x="ano", y="salario_medio", color="segmento", markers=True,
                labels={"salario_medio": "Salário médio mensal nominal (R$)", "ano": "", "segmento": ""})
    f.update_xaxes(dtick=1)
    st.plotly_chart(marca_quebra(estilo(f, 460)), width="stretch")
    nota("Valores nominais, sem correção pela inflação.")

# ------------------------------------------------------------ 4. Estrutura
with t4:
    seg = indicadores(filtrar(criativa("brasil"), areas, nucleo).query("ano == @ano"),
                      economia("brasil").query("ano == @ano"), ["ano", "area", "segmento"])
    e, d = st.columns(2)
    with e:
        f = px.bar(seg.sort_values("taxa_assalariamento"), x="taxa_assalariamento", y="segmento", color="area",
                   orientation="h", color_discrete_map=COR_AREA,
                   labels={"taxa_assalariamento": "Assalariados / pessoal ocupado (%)", "segmento": "", "area": ""})
        st.plotly_chart(estilo(f, 460), width="stretch")
        nota("Quanto menor, maior o peso de sócios, proprietários e trabalho não assalariado.")
    with d:
        f = px.bar(seg.sort_values("porte_medio"), x="porte_medio", y="segmento", color="area", orientation="h",
                   color_discrete_map=COR_AREA, labels={"porte_medio": "Pessoal ocupado por unidade local", "segmento": "", "area": ""})
        st.plotly_chart(estilo(f, 460), width="stretch")
        nota("Porte médio dos empreendimentos de cada segmento.")
