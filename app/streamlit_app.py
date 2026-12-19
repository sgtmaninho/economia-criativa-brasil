"""Ponto de entrada do painel BDNEC/OBEC.  Execute: streamlit run app/streamlit_app.py"""
import streamlit as st

st.set_page_config(page_title="Economia Criativa · OBEC/MinC", page_icon="🎭", layout="wide")

paginas = {
    "Painel": [
        st.Page("pages/0_Inicio.py", title="Panorama", icon="🏠", default=True),
        st.Page("pages/1_Mapa.py", title="Mapa", icon="🗺️"),
        st.Page("pages/2_Setores.py", title="Setores criativos", icon="🎭"),
        st.Page("pages/3_Territorios.py", title="Territórios", icon="📍"),
        st.Page("pages/4_Analise_economica.py", title="Análise econômica", icon="📈"),
    ],
    "Documentação": [
        st.Page("pages/5_Dicionario_de_dados.py", title="Dicionário de dados", icon="📖"),
        st.Page("pages/6_Metadados_e_qualidade.py", title="Metodologia e qualidade", icon="✅"),
        st.Page("pages/7_Downloads.py", title="Downloads e insumos", icon="⬇️"),
    ],
}
st.navigation(paginas).run()
