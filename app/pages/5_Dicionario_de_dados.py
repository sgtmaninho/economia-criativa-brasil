import pandas as pd
import streamlit as st

from utils import RAIZ, cabecalho

cabecalho("Dicionário de Dados", "Estrutura, campos, domínios e alinhamento ao SNIIC")

dic = pd.read_csv(RAIZ / "docs" / "dicionario_dados.csv").fillna("")
tabs = st.tabs(["Por tabela", "Modelo relacional", "Esquema SQL"])

with tabs[0]:
    tab = st.selectbox("Tabela", dic.tabela.unique())
    st.dataframe(dic[dic.tabela == tab].drop(columns="tabela").rename(columns={
        "campo": "Campo", "tipo": "Tipo", "obrigatorio": "Obrigatório", "chave": "Chave", "descricao": "Descrição",
        "dominio_ou_exemplo": "Domínio / exemplo", "fonte_original": "Fonte", "alinhamento_siic": "Alinhamento SNIIC"}),
        width="stretch", hide_index=True)
    st.download_button("Baixar dicionário completo (CSV)", dic.to_csv(index=False).encode("utf-8-sig"),
                       "dicionario_dados_bdnec.csv", "text/csv")

with tabs[1]:
    st.graphviz_chart("""
    digraph { rankdir=LR; node [shape=record, style=filled, fillcolor="#F2EFE8", fontname="Helvetica", fontsize=10];
      dim_uf [label="{dim_uf|codigo_uf (PK)\\lsigla_uf\\lnome_uf\\lregiao\\l}"];
      dim_municipio [label="{dim_municipio|codigo_ibge (PK)\\lnome_municipio\\lcodigo_uf (FK)\\l}"];
      dim_seg [label="{dim_segmento_criativo|id_segmento (PK)\\lsegmento\\larea\\l}"];
      dim_cnae [label="{dim_cnae_criativa|cnae_classe (PK)\\ldescricao_cnae\\lrecorte\\latividade_siic\\ldominio_cultural\\lid_segmento (FK)\\l}"];
      dim_ano [label="{dim_ano|ano (PK)\\lserie_cempre\\l}"];
      fcb [label="{fato_criativa_brasil|ano, cnae_classe\\lunidades, ocupados,\\lassalariados, salários\\l}", fillcolor="#FBEDE4"];
      fcu [label="{fato_criativa_uf|ano, codigo_uf, cnae_classe\\l…\\l}", fillcolor="#FBEDE4"];
      fcm [label="{fato_criativa_municipio|ano, codigo_ibge, cnae_classe\\l… + sigilo\\l}", fillcolor="#FBEDE4"];
      feu [label="{fato_economia_uf / _municipio / _brasil|totais CEMPRE\\lpib_mil_rs\\lpopulacao\\l}", fillcolor="#E6F1EF"];
      dim_municipio -> dim_uf; dim_cnae -> dim_seg;
      fcb -> dim_cnae; fcb -> dim_ano; fcu -> dim_cnae; fcu -> dim_uf; fcm -> dim_cnae; fcm -> dim_municipio;
      feu -> dim_uf; feu -> dim_municipio; feu -> dim_ano; }
    """, width="stretch")

with tabs[2]:
    st.code((RAIZ / "db" / "schema.sql").read_text(encoding="utf-8"), language="sql")
