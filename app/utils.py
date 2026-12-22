"""Funções compartilhadas do painel BDNEC – dados oficiais IBGE."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
DB = RAIZ / "db" / "obec.db"
GEO_UF = RAIZ / "data" / "geo" / "brazil-states.geojson"

# Paleta "Observatório": verde-petróleo, terracota, ocre, azul-marinho, ameixa
TINTA, PETROLEO, TERRACOTA, OCRE, MARINHO, AMEIXA, CINZA = ("#1B2533", "#0E6E66", "#C2562C", "#D9A21B",
                                                            "#1D3557", "#6D3B6E", "#9AA3AE")
COR_AREA = {"Consumo": MARINHO, "Cultura": TERRACOTA, "Mídias": OCRE, "Tecnologia": PETROLEO,
            "Central": PETROLEO, "Periférica": OCRE, "Ampliação BDNEC": CINZA}
RECORTES = {"SIIC": "SIIC/IBGE – 72 classes (oficial)", "TODOS": "SIIC + ampliação BDNEC – 77 classes"}
CLASSIFS = {"SIIC": "Domínios culturais (SIIC)", "BDNEC": "4 áreas criativas (BDNEC)"}
PALETA = [PETROLEO, TERRACOTA, OCRE, MARINHO, AMEIXA, "#5B8C5A", "#B5838D", "#3D7EA6", "#8A6A3B",
          "#2A9D8F", "#E76F51", "#264653", CINZA]
ESC_SEQ = [[0, "#EEF4F2"], [0.5, "#5FA8A0"], [1, "#0B4F4A"]]            # sequencial (petróleo)
ESC_DIV = [[0, TERRACOTA], [0.5, "#F4EFE6"], [1, PETROLEO]]             # divergente (abaixo/acima)
ESC_ROXO = [[0, "#F3EDF3"], [1, AMEIXA]]
ESC_AZUL = [[0, "#EAF0F7"], [1, MARINHO]]

pio.templates["observatorio"] = go.layout.Template(layout=go.Layout(
    font=dict(family="Inter, -apple-system, Segoe UI, sans-serif", size=13, color=TINTA),
    colorway=PALETA, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    hoverlabel=dict(bgcolor="white", bordercolor="#E4DFD4", font=dict(family="Inter, sans-serif", size=12)),
    xaxis=dict(showgrid=False, linecolor="#CFC8BA", ticks="outside", tickcolor="#CFC8BA", title=dict(standoff=8)),
    yaxis=dict(gridcolor="#ECE7DD", zeroline=False, linecolor="rgba(0,0,0,0)"),
    legend=dict(font=dict(size=12)), colorscale=dict(sequential=ESC_SEQ, diverging=ESC_DIV),
))
pio.templates.default = "plotly+observatorio"
FONTE = "Fonte: IBGE – Cadastro Central de Empresas (CEMPRE). Elaboração: Frente de Dados e Sistematização – OBEC."
VARS = ["unidades_locais", "pessoal_ocupado", "pessoal_assalariado", "salarios_mil_rs"]
ANO_QUEBRA = 2022


# ----------------------------------------------------------------- acesso a dados
def _assinatura_entradas() -> str:
    """Hash do esquema, do script de carga e dos dados de entrada: muda quando algo precisa ser reconstruído."""
    h = hashlib.sha256()
    arquivos = [RAIZ / "db/schema.sql", RAIZ / "etl/build_db.py", *sorted((RAIZ / "data/processed").glob("*.csv")),
                *sorted((RAIZ / "data/raw").glob("*.csv"))]
    for a in arquivos:
        st_ = a.stat()
        h.update(f"{a.name}|{st_.st_size}|{st_.st_mtime_ns}".encode())
    return h.hexdigest()


def garantir_banco():
    marca = RAIZ / "db" / ".assinatura"
    assinatura = _assinatura_entradas()
    if not DB.exists() or not marca.exists() or marca.read_text() != assinatura:
        subprocess.run([sys.executable, str(RAIZ / "etl" / "build_db.py")], check=True)
        marca.write_text(assinatura)


@st.cache_data(show_spinner="Consultando o banco…")
def _consultar(sql: str, params: tuple, assinatura: str) -> pd.DataFrame:  # noqa: ARG001 – assinatura invalida o cache
    with sqlite3.connect(f"file:{DB}?mode=ro", uri=True) as con:
        return pd.read_sql_query(sql, con, params=params)


def consultar(sql: str, params: tuple = ()) -> pd.DataFrame:
    garantir_banco()
    return _consultar(sql, params, (RAIZ / "db" / ".assinatura").read_text())


@st.cache_data
def geojson_uf() -> dict:
    return json.loads(GEO_UF.read_text(encoding="utf-8"))


def criativa(nivel: str) -> pd.DataFrame:
    return consultar(f"SELECT * FROM vw_criativa_{nivel}")


def economia(nivel: str) -> pd.DataFrame:
    df = consultar(f"SELECT * FROM fato_economia_{nivel}")
    if nivel == "uf":
        df = df.merge(consultar("SELECT codigo_uf, sigla_uf, nome_uf, regiao FROM dim_uf"), on="codigo_uf")
    if nivel == "municipio":
        df = df.merge(consultar("""SELECT m.codigo_ibge, m.nome_municipio, m.capital, m.latitude, m.longitude,
                                   u.sigla_uf, u.regiao FROM dim_municipio m JOIN dim_uf u USING(codigo_uf)"""),
                      on="codigo_ibge")
    return df


def anos_meta() -> pd.DataFrame:
    return consultar("SELECT * FROM dim_ano ORDER BY ano")


def ano_base() -> int:
    return int(anos_meta().ano.max())


def em_reais() -> bool:
    return st.session_state.get("valores_reais", True)


def rotulo_rs() -> str:
    return f"R$ de {ano_base()}" if em_reais() else "R$ correntes"


def aplicar_real(df: pd.DataFrame) -> pd.DataFrame:
    """Converte colunas monetárias para R$ do último ano do CEMPRE (IPCA médio anual), se a opção estiver ativa."""
    if not em_reais() or "ano" not in df.columns:
        return df
    ipca = consultar("SELECT * FROM dim_ipca").set_index("ano").ipca_indice_medio
    fator = ipca[ano_base()] / df.ano.map(ipca)
    df = df.copy()
    for c in [c for c in df.columns if c.startswith(("salarios_mil_rs", "pib_mil_rs", "remuneracao_media_rs"))]:
        df[c] = df[c] * fator
    return df


# ----------------------------------------------------------------- RAIS (trabalho formal)
def tem_rais() -> bool:
    try:
        return int(consultar("SELECT COUNT(*) n FROM fato_rais_municipio").n.iloc[0]) > 0
    except Exception:  # noqa: BLE001
        return False


def rais() -> pd.DataFrame:
    return consultar("SELECT * FROM vw_rais_municipio")


def rais_total() -> pd.DataFrame:
    return consultar("""SELECT t.*, m.nome_municipio, u.sigla_uf, u.nome_uf, u.regiao
                        FROM fato_rais_total_municipio t JOIN dim_municipio m USING(codigo_ibge)
                        JOIN dim_uf u USING(codigo_uf)""")


def indicadores_rais(df: pd.DataFrame, chaves: list[str], total: pd.DataFrame | None = None) -> pd.DataFrame:
    """Agrega a RAIS por `chaves`; com `total`, calcula a participação no emprego formal."""
    df = aplicar_real(df).assign(massa=lambda d: d.remuneracao_media_rs * d.vinculos_ativos,
                                 vinc_rem=lambda d: d.vinculos_ativos.where(d.remuneracao_media_rs.notna()))
    g = df.groupby(chaves, as_index=False)[["estabelecimentos", "vinculos_ativos", "vinculos_feminino",
                                            "vinculos_superior", "massa", "vinc_rem"]].sum(min_count=1)
    g["pct_feminino"] = 100 * g.vinculos_feminino / g.vinculos_ativos
    g["pct_superior"] = 100 * g.vinculos_superior / g.vinculos_ativos
    # média ponderada só sobre células com remuneração divulgada (células com 1–2 vínculos são suprimidas)
    g["remuneracao_media"] = g.massa / g.vinc_rem
    if total is not None:
        tk = [c for c in chaves if c in total.columns]
        t = total.groupby(tk, as_index=False).vinculos_ativos.sum().rename(columns={"vinculos_ativos": "vinculos_total"})
        g = g.merge(t, on=tk, how="left")
        g["participacao_formal"] = 100 * g.vinculos_ativos / g.vinculos_total
    return g


def recorte() -> str:
    return st.session_state.get("recorte", "SIIC")


def classificacao() -> str:
    return st.session_state.get("classif", "SIIC")


def nomes() -> dict:
    """Rótulos que mudam com a classificação escolhida."""
    if classificacao() == "SIIC":
        return {"grupo": "domínio cultural", "grupos": "domínios culturais", "topo": "tipo de atividade (SIIC)"}
    return {"grupo": "segmento", "grupos": "segmentos", "topo": "área criativa"}


def filtrar(df: pd.DataFrame, grupos: list[str] | None = None, centrais: bool = False) -> pd.DataFrame:
    """Aplica recorte (SIIC ou SIIC + ampliação), classificação e filtros.

    Na classificação SIIC, `area` passa a ser Central/Periférica/Ampliação e `segmento` o domínio cultural;
    na classificação BDNEC, mantêm-se as 4 áreas e os 12 segmentos.
    """
    df = df.copy()
    if recorte() == "SIIC":
        df = df[df.recorte == "SIIC"]
    if classificacao() == "SIIC":
        df["area"] = df.atividade_siic.fillna("Ampliação BDNEC")
        df["segmento"] = df.dominio_cultural
        if grupos:
            df = df[df.segmento.isin(grupos)]
    elif grupos:
        df = df[df.area.isin(grupos)]
    if centrais:
        df = df[df.atividade_siic == "Central"]
    return df


def indicadores(cri: pd.DataFrame, eco: pd.DataFrame, chaves: list[str]) -> pd.DataFrame:
    """Agrega fatos criativos por `chaves` e calcula indicadores econômicos contra a economia total."""
    cri, eco = aplicar_real(cri), aplicar_real(eco)
    g = cri.groupby(chaves, as_index=False)[VARS].sum(min_count=1)
    if "sigilo" in cri.columns:
        sig = cri.groupby(chaves, as_index=False).sigilo.max()
        g = g.merge(sig, on=chaves, how="left")
        g["situacao"] = "completo"
        g.loc[(g.sigilo == 1) & g.pessoal_ocupado.notna(), "situacao"] = "valor mínimo (sigilo parcial)"
        g.loc[(g.sigilo == 1) & g.pessoal_ocupado.isna(), "situacao"] = "sem dado (sigilo)"
    eco_cols = [c for c in chaves if c in eco.columns]
    e = eco[eco_cols + VARS + ["pib_mil_rs", "populacao"]].rename(columns={v: f"{v}_total" for v in VARS})
    g = g.merge(e, on=eco_cols, how="left")
    g["participacao_emprego"] = 100 * g.pessoal_ocupado / g.pessoal_ocupado_total
    g["participacao_salarios"] = 100 * g.salarios_mil_rs / g.salarios_mil_rs_total
    g["salario_medio"] = 1000 * g.salarios_mil_rs / (g.pessoal_assalariado * 13)
    g["salario_medio_economia"] = 1000 * g.salarios_mil_rs_total / (g.pessoal_assalariado_total * 13)
    g["diferencial_salarial"] = 100 * (g.salario_medio / g.salario_medio_economia - 1)
    g["ocupados_por_mil_hab"] = 1000 * g.pessoal_ocupado / g.populacao
    g["taxa_assalariamento"] = 100 * g.pessoal_assalariado / g.pessoal_ocupado
    g["porte_medio"] = g.pessoal_ocupado / g.unidades_locais
    return g


def participacao_brasil(ano: int, areas=None, nucleo=False) -> float:
    b = filtrar(criativa("brasil"), areas, nucleo)
    e = economia("brasil")
    return b[b.ano == ano].pessoal_ocupado.sum() / e[e.ano == ano].pessoal_ocupado.iloc[0]


def cagr(v0: float, v1: float, anos: int) -> float:
    return 100 * ((v1 / v0) ** (1 / anos) - 1) if v0 and anos > 0 else float("nan")


# ----------------------------------------------------------------- formatação BR
def br(n: float, casas: int = 0) -> str:
    if n is None or pd.isna(n):
        return "–"
    s = f"{n:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def brl(n: float, casas: int = 2) -> str:
    return "R$ " + br(n, casas)


def bilhoes(mil_rs: float) -> str:
    return f"R$ {br(mil_rs / 1e6, 1)} bi"


def pct(n: float, casas: int = 1, sinal: bool = False) -> str:
    s = br(n, casas) + "%"
    return ("+" if sinal and n > 0 else "") + s


# ----------------------------------------------------------------- layout
CSS = """<style>
.block-container{padding-top:2.2rem;max-width:1360px}
/* cabeçalho editorial */
.cab{margin:0 0 1.1rem 0;padding-bottom:1rem;position:relative}
.cab .sobre{font:600 .72rem/1 Inter,sans-serif;letter-spacing:.16em;text-transform:uppercase;color:#C2562C;margin-bottom:.55rem}
.cab h1{font-family:Fraunces,Georgia,serif;font-weight:700;font-size:2.35rem;line-height:1.1;margin:0;color:#1B2533;padding:0}
.cab p{color:#5B6573;font-size:1.02rem;margin:.45rem 0 0;max-width:62rem}
.cab .barra{display:flex;height:4px;margin-top:1rem;border-radius:4px;overflow:hidden;max-width:220px}
.cab .barra span{flex:1}
/* títulos de seção */
h3{letter-spacing:-.01em}
h3:after{content:"";display:block;width:36px;height:3px;background:#C2562C;border-radius:3px;margin-top:.35rem}
/* cartões de indicadores */
div[data-testid="stMetric"]{background:#FFFFFF;border:1px solid #E4DFD4;border-radius:14px;padding:14px 12px 12px 16px;
  box-shadow:0 1px 2px rgba(27,37,51,.04);position:relative;overflow:hidden}
div[data-testid="stMetric"]:before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:#0E6E66}
div[data-testid="stMetricLabel"] p{font-size:.8rem;color:#5B6573;font-weight:500}
div[data-testid="stMetricValue"]{color:#1B2533;font-variant-numeric:tabular-nums}
/* destaques */
.insight{border:1px solid #E9DDD3;border-left:4px solid #C2562C;background:#FFFFFF;padding:12px 16px;border-radius:10px;
  margin-bottom:10px;line-height:1.5;box-shadow:0 1px 2px rgba(27,37,51,.03)}
.insight b{color:#0B4F4A}
/* notas de fonte */
.nota{font-size:.76rem;color:#7A8390;margin-top:-4px;padding-top:6px;border-top:1px dashed #E4DFD4}
/* gráficos e tabelas em cartões */
div[data-testid="stPlotlyChart"]{background:#FFFFFF;border:1px solid #EEE9DF;border-radius:14px;padding:6px 6px 0}
div[data-testid="stDataFrame"]{border-radius:12px;overflow:hidden}
/* abas */
button[data-baseweb="tab"] p{font-weight:600}
/* rodapé */
.rodape{margin-top:3rem;padding:1.2rem 0 .4rem;border-top:1px solid #E4DFD4;color:#7A8390;font-size:.78rem;line-height:1.6}
.rodape b{color:#1B2533}
</style>"""


def cabecalho(titulo: str, subtitulo: str = "", sobre: str = "Economia Criativa no Brasil · Frente de Dados OBEC"):
    st.markdown(CSS, unsafe_allow_html=True)
    barra = "".join(f"<span style='background:{c}'></span>" for c in (PETROLEO, TERRACOTA, OCRE, MARINHO))
    st.markdown(f"<div class='cab'><div class='sobre'>{sobre}</div><h1>{titulo}</h1><p>{subtitulo}</p>"
                f"<div class='barra'>{barra}</div></div>", unsafe_allow_html=True)


def rodape():
    st.markdown(
        "<div class='rodape'><b>Economia Criativa no Brasil – Banco de Dados Nacional (BDNEC)</b> · versão de trabalho, "
        "não constitui publicação oficial do OBEC nem do MinC.<br>"
        "Realização: Frente de Dados e Sistematização – Observatório Celso Furtado (OBEC), TED OBEC · IFB / SEC-MinC · "
        "Dados: IBGE (CEMPRE, SIIC, PIB dos Municípios, População, IPCA) e MTE (RAIS) · "
        "Painel, versionamento e publicação: Edvaldo Pinto Maninho Júnior · "
        "<a href='https://github.com/sgtmaninho/economia-criativa-brasil' target='_blank'>código-fonte</a></div>",
        unsafe_allow_html=True)


def nota(texto: str = FONTE):
    if texto == FONTE:
        texto += (f" Valores monetários em {rotulo_rs()}" + (" (IPCA)." if em_reais() else "."))
    st.markdown(f"<div class='nota'>{texto}</div>", unsafe_allow_html=True)


def filtros_laterais(com_ano: bool = True):
    anos = sorted(criativa("brasil").ano.unique())
    with st.sidebar:
        st.subheader("Filtros")
        ano = st.select_slider("Ano de referência", options=anos, value=anos[-1]) if com_ano else anos[-1]
        st.radio("Recorte de atividades", list(RECORTES), format_func=RECORTES.get, key="recorte",
                 help="SIIC/IBGE: 72 classes CNAE do Sistema de Informações e Indicadores Culturais (recorte oficial). "
                      "A ampliação soma 5 classes propostas pelo BDNEC (confecção, calçados, P&D e pesquisa de mercado), "
                      "fora do total oficial.")
        st.radio("Classificar por", list(CLASSIFS), format_func=CLASSIFS.get, key="classif",
                 help="Domínios culturais do IBGE (padrão) ou a visão alternativa em 4 áreas e 12 segmentos.")
        base = filtrar(criativa("brasil"))
        if classificacao() == "SIIC":
            grupos = st.multiselect("Domínios culturais", sorted(base.segmento.unique()), placeholder="Todos", key="g_siic")
        else:
            grupos = st.multiselect("Áreas criativas", sorted(base.area.unique()), placeholder="Todas", key="g_bdnec")
        centrais = st.toggle("Somente atividades centrais (SIIC)", value=False,
                             help="Classificação do IBGE: 48 atividades centrais e 24 periféricas (equipamentos, "
                                  "telecomunicações, software, impressão etc.). As classes da ampliação ficam de fora.")
        st.toggle(f"Valores em R$ de {anos[-1]} (IPCA)", value=True, key="valores_reais",
                  help="Corrige salários e PIB pela inflação (IPCA médio anual). Desligado: valores nominais.")
        st.divider()
        st.caption("**Economia Criativa no Brasil**\n\nDados oficiais: IBGE – CEMPRE, SIIC, "
                   "PIB dos Municípios, População e IPCA.")
    return ano, grupos, centrais


def estilo(fig: go.Figure, altura: int = 420, legenda_h: bool = True) -> go.Figure:
    fig.update_layout(template="plotly+observatorio", height=altura, separators=",.",
                      margin=dict(t=36, b=12, l=12, r=12), bargap=0.25)
    if legenda_h:
        fig.update_layout(legend=dict(orientation="h", y=-0.2, x=0, title_text=""))
    return fig


def marca_quebra(fig: go.Figure) -> go.Figure:
    fig.add_vline(x=ANO_QUEBRA - 0.5, line_dash="dot", line_color=TERRACOTA, line_width=1.5)
    fig.add_annotation(x=ANO_QUEBRA - 0.5, y=1.06, yref="paper", showarrow=False,
                       text="nova série CEMPRE", font=dict(size=11, color=TERRACOTA))
    return fig
