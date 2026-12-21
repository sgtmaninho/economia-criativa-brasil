import plotly.express as px
import streamlit as st

from utils import (nomes, recorte, RECORTES, ANO_QUEBRA, aplicar_real, rotulo_rs, COR_AREA, bilhoes, br, brl, cabecalho, cagr, criativa, economia, estilo,
                   filtrar, filtros_laterais, indicadores, marca_quebra, nota, pct)

cabecalho("Economia Criativa no Brasil",
          "Banco de Dados Nacional sobre Economia Criativa · Frente de Dados e Sistematização – OBEC · dados oficiais do IBGE e do MTE")

ano, areas, nucleo = filtros_laterais()
cri = filtrar(criativa("brasil"), areas, nucleo)
eco = economia("brasil")
serie = indicadores(cri, eco, ["ano"]).set_index("ano")
atual = serie.loc[ano]
ant = serie.loc[ano - 1] if (ano - 1) in serie.index and ano != ANO_QUEBRA else None


def delta(col, fmt=lambda d: pct(d, 1, True), rel=True):
    if ant is None:
        return None
    d = 100 * (atual[col] / ant[col] - 1) if rel else atual[col] - ant[col]
    return fmt(d) + f" vs. {ano - 1}" if rel else (br(d, 2) if abs(d) >= 0.005 else "0,00") + " p.p."


c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Pessoal ocupado", br(atual.pessoal_ocupado), delta("pessoal_ocupado"))
c2.metric("% do emprego total", pct(atual.participacao_emprego, 2), delta("participacao_emprego", rel=False))
c3.metric("Massa salarial", bilhoes(atual.salarios_mil_rs), delta("salarios_mil_rs"))
c4.metric("Salário médio", brl(atual.salario_medio, 0), delta("salario_medio"))
c5.metric("Empreendimentos", br(atual.unidades_locais), delta("unidades_locais"))
st.caption("🛠️ Versão de trabalho em desenvolvimento – não constitui publicação oficial do OBEC nem do Ministério da Cultura.")
st.caption(f"Recorte: {RECORTES[recorte()]}. Valores monetários em {rotulo_rs()}" + (", corrigidos pelo IPCA." if "de" in rotulo_rs() else "."))
if ano == ANO_QUEBRA:
    st.caption("ℹ️ 2022 inicia nova série do CEMPRE; variações em relação a 2021 não são comparáveis.")

# ---------------------------------------------------------------- leitura automática
uf = indicadores(filtrar(criativa("uf"), areas, nucleo).query("ano == @ano"),
                 economia("uf").query("ano == @ano"), ["ano", "sigla_uf", "nome_uf"])
seg = aplicar_real(cri[cri.ano == ano]).groupby("segmento").agg(po=("pessoal_ocupado", "sum"), sal=("salarios_mil_rs", "sum"),
                                                  pa=("pessoal_assalariado", "sum"))
seg["sm"] = 1000 * seg.sal / (seg.pa * 13)
top_uf = uf.sort_values("pessoal_ocupado", ascending=False)
top_ql = uf.assign(ql=uf.participacao_emprego / atual.participacao_emprego).sort_values("ql", ascending=False).iloc[0]
conc5 = 100 * top_uf.head(5).pessoal_ocupado.sum() / top_uf.pessoal_ocupado.sum()
ultimo = serie.index.max()
cresc = cagr(serie.loc[ANO_QUEBRA, "pessoal_ocupado"], serie.loc[ultimo, "pessoal_ocupado"], ultimo - ANO_QUEBRA)
cresc_tot = cagr(serie.loc[ANO_QUEBRA, "pessoal_ocupado_total"], serie.loc[ultimo, "pessoal_ocupado_total"], ultimo - ANO_QUEBRA)

st.subheader(f"Destaques de {ano}")
e, d = st.columns(2)
with e:
    st.markdown(f"<div class='insight'>A economia criativa ocupava <b>{br(atual.pessoal_ocupado)}</b> pessoas, "
                f"<b>{pct(atual.participacao_emprego, 2)}</b> do pessoal ocupado no país, e pagou "
                f"<b>{bilhoes(atual.salarios_mil_rs)}</b> em salários ({pct(atual.participacao_salarios, 2)} da massa salarial).</div>",
                unsafe_allow_html=True)
    st.markdown(f"<div class='insight'>O salário médio criativo foi <b>{brl(atual.salario_medio, 0)}</b>, "
                f"<b>{pct(abs(atual.diferencial_salarial), 0)} {'acima' if atual.diferencial_salarial > 0 else 'abaixo'}</b> "
                f"da média da economia ({brl(atual.salario_medio_economia, 0)}). O maior salário está em "
                f"<b>{seg.sm.idxmax()}</b> ({brl(seg.sm.max(), 0)}).</div>", unsafe_allow_html=True)
with d:
    st.markdown(f"<div class='insight'><b>{top_uf.iloc[0].nome_uf}</b> concentra "
                f"{pct(100 * top_uf.iloc[0].pessoal_ocupado / top_uf.pessoal_ocupado.sum(), 1)} do emprego criativo; "
                f"as 5 maiores UFs somam <b>{pct(conc5, 1)}</b>. A maior especialização relativa é de "
                f"<b>{top_ql.nome_uf}</b> (quociente locacional {br(top_ql.ql, 2)}).</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='insight'>Entre {ANO_QUEBRA} e {ultimo}, o emprego criativo cresceu "
                f"<b>{pct(cresc, 1)} ao ano</b>, contra {pct(cresc_tot, 1)} ao ano no emprego total.</div>",
                unsafe_allow_html=True)

st.divider()
e, d = st.columns([3, 2])
with e:
    st.subheader(f"Pessoal ocupado por {nomes()['topo']}")
    s = cri.groupby(["ano", "area"], as_index=False).pessoal_ocupado.sum()
    fig = px.bar(s, x="ano", y="pessoal_ocupado", color="area", color_discrete_map=COR_AREA,
                 labels={"pessoal_ocupado": "Pessoal ocupado", "ano": "", "area": ""})
    fig.update_xaxes(dtick=1)
    st.plotly_chart(marca_quebra(estilo(fig, 400)), width="stretch")
    nota()
with d:
    st.subheader("Participação no emprego total (%)")
    fig = px.line(serie.reset_index(), x="ano", y="participacao_emprego", markers=True,
                  labels={"participacao_emprego": "%", "ano": ""})
    fig.update_traces(line_color="#117A65", line_width=3)
    fig.update_xaxes(dtick=1)
    st.plotly_chart(marca_quebra(estilo(fig, 400)), width="stretch")
    nota()

st.subheader(f"Composição por {nomes()['grupo']} ({ano})")
comp = cri[cri.ano == ano].groupby(["area", "segmento"], as_index=False).pessoal_ocupado.sum()
fig = px.treemap(comp, path=["area", "segmento"], values="pessoal_ocupado", color="area", color_discrete_map=COR_AREA)
fig.update_traces(texttemplate="<b>%{label}</b><br>%{value:,.0f}<br>%{percentRoot:.1%}")
st.plotly_chart(estilo(fig, 420, False), width="stretch")
nota()
