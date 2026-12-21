"""Ponto de entrada do painel BDNEC.  Execute: streamlit run app/streamlit_app.py"""
import importlib
from pathlib import Path

import streamlit as st

import utils

# Em atualizações a quente (Streamlit Cloud), garante que as páginas usem a versão atual de utils.py
importlib.reload(utils)

ESTATICO = Path(__file__).parent / "static"
st.set_page_config(page_title="Economia Criativa no Brasil", page_icon=str(ESTATICO / "icone.svg"), layout="wide")
st.logo(str(ESTATICO / "logo.svg"), icon_image=str(ESTATICO / "icone.svg"), size="large")

paginas = {
    "Painel": [
        st.Page("pages/0_Inicio.py", title="Panorama", icon="🏠", default=True),
        st.Page("pages/1_Mapa.py", title="Mapa", icon="🗺️"),
        st.Page("pages/2_Setores.py", title="Setores criativos", icon="🎭"),
        st.Page("pages/3_Territorios.py", title="Territórios", icon="📍"),
        st.Page("pages/9_Trabalho_formal.py", title="Trabalho formal (RAIS)", icon="👷"),
        st.Page("pages/4_Analise_economica.py", title="Análise econômica", icon="📈"),
    ],
    "Documentação": [
        st.Page("pages/5_Dicionario_de_dados.py", title="Dicionário de dados", icon="📖"),
        st.Page("pages/6_Metadados_e_qualidade.py", title="Metodologia e qualidade", icon="✅"),
        st.Page("pages/7_Downloads.py", title="Downloads e insumos", icon="⬇️"),
        st.Page("pages/8_Sobre.py", title="Sobre e como citar", icon="ℹ️"),
    ],
}
st.navigation(paginas).run()
utils.rodape()
