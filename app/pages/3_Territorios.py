import plotly.express as px
import streamlit as st

from utils import (nomes, COR_AREA, br, brl, cabecalho, criativa, economia, estilo, filtrar, filtros_laterais, indicadores,
                   marca_quebra, nota, pct)

cabecalho("Perfil Territorial", "Especialização, salários e trajetória da economia criativa em cada UF e município")
ano, areas, nucleo = filtros_laterais()

ufs = economia("uf")[["sigla_uf", "nome_uf"]].drop_duplicates().sort_values("nome_uf")
c1, c2 = st.columns(2)
nome_uf = c1.selectbox("Unidade da Federação", ufs.nome_uf, index=list(ufs.nome_uf).index("Distrito Federal"))
sigla = ufs.set_index("nome_uf").loc[nome_uf, "sigla_uf"]
muns = economia("municipio").query("sigla_uf == @sigla")[["codigo_ibge", "nome_municipio"]].drop_duplicates().sort_values("nome_municipio")
escolha = c2.selectbox("Município (opcional)", ["— toda a UF —"] + muns.nome_municipio.tolist())

if escolha == "— toda a UF —":
    cri = filtrar(criativa("uf"), areas, nucleo).query("sigla_uf == @sigla")
    eco = economia("uf").query("sigla_uf == @sigla")
    rotulo, chaves = nome_uf, ["ano"]
else:
    cod = int(muns.set_index("nome_municipio").loc[escolha, "codigo_ibge"])
    cri = filtrar(criativa("municipio"), areas, nucleo).query("codigo_ibge == @cod")
    eco = economia("municipio").query("codigo_ibge == @cod")
    rotulo, chaves = f"{escolha} ({sigla})", ["ano"]

serie = indicadores(cri, eco, chaves).set_index("ano")
brs = indicadores(filtrar(criativa("brasil"), areas, nucleo), economia("brasil"), ["ano"]).set_index("ano")
if ano not in serie.index:
    st.info("Sem atividade criativa registrada (ou dados sob sigilo) para este recorte.")
    st.stop()
a, b = serie.loc[ano], brs.loc[ano]

st.markdown(f"#### {rotulo} · {ano}")
k = st.columns(5)
k[0].metric("Pessoal ocupado criativo", br(a.pessoal_ocupado))
k[1].metric("Participação no emprego local", pct(a.participacao_emprego, 2), f"Brasil: {pct(b.participacao_emprego, 2)}", delta_color="off")
k[2].metric("Quociente locacional", br(a.participacao_emprego / b.participacao_emprego, 2),
            "especializado" if a.participacao_emprego > b.participacao_emprego else "abaixo da média", delta_color="off")
k[3].metric("Salário médio criativo", brl(a.salario_medio, 0), f"economia local: {brl(a.salario_medio_economia, 0)}", delta_color="off")
k[4].metric("Ocupados por mil habitantes", br(a.ocupados_por_mil_hab, 1), f"Brasil: {br(b.ocupados_por_mil_hab, 1)}", delta_color="off")
if escolha != "— toda a UF —" and cri.query("ano == @ano").sigilo.any():
    st.caption("⚠️ Parte das atividades deste município está sob sigilo estatístico do IBGE: os valores mostrados "
               "são mínimos, e um traço (–) significa **sem dado (sigilo)**, não zero.")

e, d = st.columns(2)
with e:
    st.subheader(f"Especialização por {nomes()['grupo']} (QL)")
    seg_l = cri[cri.ano == ano].groupby("segmento").pessoal_ocupado.sum() / a.pessoal_ocupado_total
    bb = filtrar(criativa("brasil"), areas, nucleo).query("ano == @ano").groupby("segmento").pessoal_ocupado.sum() / b.pessoal_ocupado_total
    ql = (seg_l / bb).dropna().rename("QL").reset_index().sort_values("QL")
    f = px.bar(ql, x="QL", y="segmento", orientation="h", color="QL", color_continuous_scale="RdYlGn",
               range_color=[0, 2], labels={"segmento": ""})
    f.add_vline(x=1, line_dash="dash")
    st.plotly_chart(estilo(f, 440).update_layout(coloraxis_showscale=False), width="stretch")
    nota("QL > 1: o território concentra proporcionalmente mais emprego no segmento do que o Brasil.")
with d:
    st.subheader("Trajetória do pessoal ocupado")
    s = cri.groupby(["ano", "area"], as_index=False).pessoal_ocupado.sum()
    f = px.bar(s, x="ano", y="pessoal_ocupado", color="area", color_discrete_map=COR_AREA,
               labels={"pessoal_ocupado": "Pessoal ocupado", "ano": "", "area": ""})
    f.update_xaxes(dtick=1)
    st.plotly_chart(marca_quebra(estilo(f, 440)), width="stretch")
    nota()

if escolha == "— toda a UF —":
    st.subheader(f"Municípios de {nome_uf} · {ano}")
    m = indicadores(filtrar(criativa("municipio"), areas, nucleo).query("sigla_uf == @sigla and ano == @ano"),
                    economia("municipio").query("sigla_uf == @sigla and ano == @ano"), ["ano", "nome_municipio"])
    m = m[(m.pessoal_ocupado > 0) | (m.situacao == "sem dado (sigilo)")].sort_values("pessoal_ocupado", ascending=False)
    st.dataframe(m[["nome_municipio", "situacao", "pessoal_ocupado", "unidades_locais", "participacao_emprego", "salario_medio",
                    "ocupados_por_mil_hab"]], hide_index=True, width="stretch", height=380, column_config={
        "nome_municipio": "Município", "situacao": "Situação do dado",
        "pessoal_ocupado": st.column_config.NumberColumn("Pessoal ocupado", format="localized"),
        "unidades_locais": st.column_config.NumberColumn("Unidades locais", format="localized"),
        "participacao_emprego": st.column_config.NumberColumn("% do emprego local", format="%.2f"),
        "salario_medio": st.column_config.NumberColumn("Salário médio (R$)", format="localized"),
        "ocupados_por_mil_hab": st.column_config.NumberColumn("Por mil hab.", format="%.1f")})
    nota("Células vazias = sem dado (sigilo estatístico do IBGE), não zero. 'Valor mínimo' = parte das atividades sob sigilo.")
