import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from utils import (ESC_DIV, rotulo_rs, ANO_QUEBRA, COR_AREA, br, cabecalho, criativa, economia, estilo, filtrar, filtros_laterais, indicadores,
                   marca_quebra, nota, pct)

cabecalho("Análise Econômica", "Concentração, desenvolvimento regional, salários e estrutura produtiva")
ano, areas, nucleo = filtros_laterais()

t1, t5, t2, t3, t4 = st.tabs(["Concentração territorial", "Shift-share (dinâmica regional)",
                              "Desenvolvimento e economia criativa", "Salários", "Estrutura produtiva"])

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
                    color_discrete_sequence=["#0E6E66", "#C9C2B4"], labels={"value": "HHI", "ano": "", "variable": ""})
        f.update_xaxes(dtick=1)
        st.plotly_chart(marca_quebra(estilo(f, 380)), width="stretch")
    with d:
        g = uf_all[uf_all.ano == ano].sort_values("pessoal_ocupado", ascending=False)
        g["acum"] = 100 * g.pessoal_ocupado.cumsum() / g.pessoal_ocupado.sum()
        f = px.bar(g, x="sigla_uf", y="pessoal_ocupado", color="regiao",
                   labels={"pessoal_ocupado": "Pessoal ocupado", "sigla_uf": "", "regiao": ""},
                   color_discrete_sequence=["#1D3557", "#C2562C", "#D9A21B", "#0E6E66", "#6D3B6E"])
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
    f.add_scatter(x=[0, 100], y=[0, 100], mode="lines", line=dict(dash="dash", color="#8A8F98"), name="igualdade")
    f.update_traces(line_color="#0E6E66", fillcolor="rgba(14,110,102,0.22)", selector=0)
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
                   trendline_scope="overall", trendline_color_override="#1B2533",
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
               color_continuous_scale=ESC_DIV, color_continuous_midpoint=0,
               labels={"diferencial_salarial": "Diferença do salário médio criativo vs. economia local (%)", "nome_uf": ""})
    st.plotly_chart(estilo(f, 720).update_layout(coloraxis_showscale=False), width="stretch")
    nota("Salário médio mensal estimado = salários e outras remunerações ÷ (pessoal assalariado × 13).")
    seg = indicadores(filtrar(criativa("brasil"), areas, nucleo), economia("brasil"), ["ano", "area", "segmento"])
    f = px.line(seg, x="ano", y="salario_medio", color="segmento", markers=True,
                labels={"salario_medio": f"Salário médio mensal ({rotulo_rs()})", "ano": "", "segmento": ""})
    f.update_xaxes(dtick=1)
    st.plotly_chart(marca_quebra(estilo(f, 460)), width="stretch")
    nota(f"Valores em {rotulo_rs()}.")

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

# ------------------------------------------------------------ 5. Shift-share
with t5:
    st.markdown("A análise **shift-share** decompõe a variação do emprego criativo de cada UF em três efeitos: "
                "**nacional** (quanto teria crescido acompanhando o emprego total do país), **estrutural** "
                "(vantagem ou desvantagem por concentrar atividades que crescem mais ou menos no Brasil) e "
                "**regional/competitivo** (desempenho próprio da UF em cada segmento, além do esperado).")
    anos_all = sorted(criativa("brasil").ano.unique())
    ult = anos_all[-1]
    opcoes = {f"{ANO_QUEBRA}–{ult} (série atual)": (ANO_QUEBRA, ult), "2019–2021 (série anterior)": (2019, 2021)}
    per = st.radio("Período", list(opcoes), horizontal=True)
    a0, a1 = opcoes[per]
    base = filtrar(criativa("uf"), areas, nucleo)
    base = base[base.ano.isin([a0, a1])].groupby(["ano", "sigla_uf", "nome_uf", "segmento"]).pessoal_ocupado.sum().unstack("ano").fillna(0)
    base.columns = ["e0", "e1"]
    base = base.reset_index()
    nac_tot = economia("brasil").set_index("ano").pessoal_ocupado
    G = nac_tot[a1] / nac_tot[a0] - 1                                      # emprego total do Brasil
    seg_br = base.groupby("segmento")[["e0", "e1"]].sum()
    Gi = (seg_br.e1 / seg_br.e0 - 1).rename("Gi")                          # crescimento nacional do segmento
    base = base.merge(Gi, left_on="segmento", right_index=True)
    base["gir"] = np.where(base.e0 > 0, base.e1 / base.e0.where(base.e0 > 0) - 1, 0)
    base["nacional"] = base.e0 * G
    base["estrutural"] = base.e0 * (base.Gi - G)
    base["regional"] = base.e0 * (base.gir - base.Gi)
    # unidades novas (e0 = 0) entram integralmente no efeito regional
    base.loc[base.e0 == 0, "regional"] = base.loc[base.e0 == 0, "e1"]
    ss = base.groupby(["sigla_uf", "nome_uf"])[["e0", "e1", "nacional", "estrutural", "regional"]].sum().reset_index()
    ss["variacao"] = ss.e1 - ss.e0
    for c in ["nacional", "estrutural", "regional", "variacao"]:
        ss[f"{c}_pct"] = 100 * ss[c] / ss.e0
    ss = ss.sort_values("regional_pct")
    k = st.columns(3)
    k[0].metric("Crescimento do emprego total (Brasil)", pct(100 * G, 1, True))
    k[1].metric("Crescimento do emprego criativo (Brasil)", pct(100 * (ss.e1.sum() / ss.e0.sum() - 1), 1, True))
    melhor = ss.iloc[-1]
    k[2].metric("Maior efeito competitivo", melhor.nome_uf, pct(melhor.regional_pct, 1, True) + " do emprego inicial")
    longo = ss.melt(id_vars=["nome_uf"], value_vars=["nacional_pct", "estrutural_pct", "regional_pct"],
                    var_name="efeito", value_name="valor")
    longo["efeito"] = longo.efeito.map({"nacional_pct": "Nacional", "estrutural_pct": "Estrutural", "regional_pct": "Regional/competitivo"})
    f = px.bar(longo, x="valor", y="nome_uf", color="efeito", orientation="h", barmode="relative",
               color_discrete_map={"Nacional": "#C9C2B4", "Estrutural": "#D9A21B", "Regional/competitivo": "#0E6E66"},
               labels={"valor": f"Contribuição para a variação do emprego criativo {a0}–{a1} (% do emprego em {a0})", "nome_uf": ""})
    f.add_scatter(x=ss.variacao_pct, y=ss.nome_uf, mode="markers", marker=dict(symbol="diamond", size=9, color="#1B2533"),
                  name="Variação total")
    f.update_yaxes(categoryorder="array", categoryarray=ss.nome_uf.tolist())
    st.plotly_chart(estilo(f, 760), width="stretch")
    st.markdown(f"<div class='insight'>Ordenado pelo efeito <b>regional/competitivo</b>: UFs no topo ganharam emprego criativo "
                f"acima do que sua estrutura setorial e o crescimento nacional explicariam. "
                f"<b>{melhor.nome_uf}</b> lidera; <b>{ss.iloc[0].nome_uf}</b> tem o pior desempenho relativo.</div>",
                unsafe_allow_html=True)
    tab = ss.sort_values("regional", ascending=False)[["nome_uf", "e0", "e1", "variacao", "nacional", "estrutural", "regional"]]
    st.dataframe(tab, hide_index=True, width="stretch", height=380, column_config={
        "nome_uf": "UF", "e0": st.column_config.NumberColumn(f"Emprego {a0}", format="localized"),
        "e1": st.column_config.NumberColumn(f"Emprego {a1}", format="localized"),
        "variacao": st.column_config.NumberColumn("Variação", format="localized"),
        "nacional": st.column_config.NumberColumn("Efeito nacional", format="localized"),
        "estrutural": st.column_config.NumberColumn("Efeito estrutural", format="localized"),
        "regional": st.column_config.NumberColumn("Efeito regional", format="localized")})
    nota("Fonte: IBGE – CEMPRE. Setores = grupos da classificação escolhida (domínios do SIIC ou segmentos); crescimento nacional de referência = emprego total do Brasil. "
         "Valores de UF sob sigilo tratados como zero.")
