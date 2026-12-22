import pandas as pd
import plotly.express as px
import streamlit as st

from utils import (ESC_DIV, indicadores_rais, rais, rais_total, tem_rais, pct as _pct, nomes, COR_AREA, br, brl, cabecalho, criativa, economia, estilo, filtrar, filtros_laterais, indicadores,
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

if tem_rais():
    rr = filtrar(rais(), areas, nucleo)
    rr = rr.query("sigla_uf == @sigla") if escolha == "— toda a UF —" else rr.query("codigo_ibge == @cod")
    if len(rr):
        ano_r = ano if ano in set(rr.ano) else int(rr.ano.max())
        tt = rais_total().query("ano == @ano_r")
        tt = tt.query("sigla_uf == @sigla") if escolha == "— toda a UF —" else tt.query("codigo_ibge == @cod")
        ir = indicadores_rais(rr.query("ano == @ano_r").assign(k=1), ["k"], tt.assign(k=1)).iloc[0]
        st.markdown(f"**Trabalho formal (RAIS {ano_r}) – sem sigilo estatístico**")
        kk = st.columns(5)
        kk[0].metric("Vínculos formais", br(ir.vinculos_ativos))
        kk[1].metric("Estabelecimentos", br(ir.estabelecimentos))
        kk[2].metric("% do emprego formal local", _pct(ir.participacao_formal, 2))
        kk[3].metric("% mulheres", _pct(ir.pct_feminino))
        kk[4].metric("% superior completo", _pct(ir.pct_superior))

e, d = st.columns(2)
with e:
    st.subheader(f"Especialização por {nomes()['grupo']} (QL)")
    soma = lambda x: x.sum(min_count=1)  # noqa: E731 – nulo (sigilo) não vira zero
    seg = cri[cri.ano == ano].groupby("segmento").agg(po=("pessoal_ocupado", soma), sig=("sigilo", "max"))
    bb = filtrar(criativa("brasil"), areas, nucleo).query("ano == @ano").groupby("segmento").pessoal_ocupado.sum() / b.pessoal_ocupado_total
    seg["QL"] = (seg.po / a.pessoal_ocupado_total) / bb if pd.notna(a.pessoal_ocupado_total) else float("nan")
    sem_dado = seg[seg.po.isna() & (seg.sig == 1)].index.tolist()
    parcial = seg[seg.po.notna() & (seg.sig == 1)].index.tolist()
    ql = seg.dropna(subset=["QL"]).reset_index()
    ql["rotulo"] = ql.segmento + ql.segmento.isin(parcial).map({True: " *", False: ""})
    if len(ql):
        ql = ql.sort_values("QL")
        f = px.bar(ql, x="QL", y="rotulo", orientation="h", color="QL", color_continuous_scale=ESC_DIV,
                   range_color=[0, 2], labels={"rotulo": ""})
        f.add_vline(x=1, line_dash="dash")
        st.plotly_chart(estilo(f, 440).update_layout(coloraxis_showscale=False), width="stretch")
    else:
        st.info("Nenhum domínio com dado divulgado neste recorte: todos estão sob sigilo estatístico no CEMPRE.")
    txt = "QL > 1: o território concentra proporcionalmente mais emprego no grupo do que o Brasil."
    if parcial:
        txt += " * Valor mínimo: parte das atividades do grupo está sob sigilo."
    if sem_dado:
        txt += f" Sem dado (sigilo), não exibidos como zero: {', '.join(sem_dado)}."
    nota(txt)
with d:
    st.subheader("Trajetória do pessoal ocupado")
    s = cri.groupby(["ano", "area"], as_index=False).agg(pessoal_ocupado=("pessoal_ocupado", soma), sigilo=("sigilo", "max"))
    anos_s = cri.groupby("ano").agg(po=("pessoal_ocupado", soma), sig=("sigilo", "max")).reset_index()
    f = px.bar(s.dropna(subset=["pessoal_ocupado"]), x="ano", y="pessoal_ocupado", color="area", color_discrete_map=COR_AREA,
               labels={"pessoal_ocupado": "Pessoal ocupado", "ano": "", "area": ""})
    ocultos = anos_s[anos_s.po.isna() & (anos_s.sig == 1)]
    if len(ocultos):
        f.add_scatter(x=ocultos.ano, y=[0] * len(ocultos), mode="markers+text", text=["sigilo"] * len(ocultos),
                      textposition="top center", marker=dict(symbol="x", size=9, color="#9AA3AE"),
                      name="Sem dado (sigilo)", hoverinfo="skip")
    f.update_xaxes(dtick=1)
    st.plotly_chart(marca_quebra(estilo(f, 440)), width="stretch")
    nt = "Fonte: IBGE – CEMPRE."
    if s.sigilo.max() == 1:
        nt += " Anos ou grupos sob sigilo não aparecem como zero: barras incompletas indicam valor mínimo; ✕ = sem dado (sigilo)."
    nota(nt)

if escolha == "— toda a UF —":
    st.subheader(f"Municípios de {nome_uf} · {ano}")
    m = indicadores(filtrar(criativa("municipio"), areas, nucleo).query("sigla_uf == @sigla and ano == @ano"),
                    economia("municipio").query("sigla_uf == @sigla and ano == @ano"), ["ano", "nome_municipio"])
    m = m[(m.pessoal_ocupado > 0) | (m.situacao == "sem dado (sigilo)")].sort_values("pessoal_ocupado", ascending=False)
    cols = ["nome_municipio", "situacao", "pessoal_ocupado"]
    if tem_rais():
        rm = filtrar(rais(), areas, nucleo).query("sigla_uf == @sigla")
        ar = ano if ano in set(rm.ano) else int(rm.ano.max())
        rm = rm.query("ano == @ar").groupby("nome_municipio", as_index=False).vinculos_ativos.sum().rename(
            columns={"vinculos_ativos": "vinculos_rais"})
        m = m.merge(rm, on="nome_municipio", how="outer")
        m["situacao"] = m.situacao.fillna("sem registro no CEMPRE")
        m = m.sort_values(["pessoal_ocupado", "vinculos_rais"], ascending=False)
        cols.append("vinculos_rais")
    st.dataframe(m[cols + ["unidades_locais", "participacao_emprego", "salario_medio",
                    "ocupados_por_mil_hab"]], hide_index=True, width="stretch", height=380, column_config={
        "nome_municipio": "Município", "situacao": "Situação do dado (CEMPRE)",
        "vinculos_rais": st.column_config.NumberColumn("Vínculos formais (RAIS, sem sigilo)", format="localized"),
        "pessoal_ocupado": st.column_config.NumberColumn("Pessoal ocupado", format="localized"),
        "unidades_locais": st.column_config.NumberColumn("Unidades locais", format="localized"),
        "participacao_emprego": st.column_config.NumberColumn("% do emprego local", format="%.2f"),
        "salario_medio": st.column_config.NumberColumn("Salário médio (R$)", format="localized"),
        "ocupados_por_mil_hab": st.column_config.NumberColumn("Por mil hab.", format="%.1f")})
    nota("Células vazias = sem dado (sigilo estatístico do IBGE), não zero. 'Valor mínimo' = parte das atividades sob sigilo.")
