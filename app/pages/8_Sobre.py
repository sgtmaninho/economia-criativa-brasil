import streamlit as st

from utils import anos_meta, cabecalho, consultar

cabecalho("Sobre o projeto", "Propósito, créditos, como citar e como contribuir")

versao = consultar("SELECT versao_esquema FROM meta_carga ORDER BY id_carga DESC LIMIT 1").versao_esquema.iloc[0]
anos = anos_meta().ano
ini, fim = int(anos.min()), int(anos.max())

e, d = st.columns([3, 2])
with e:
    st.markdown(f"""
### Propósito
Reunir, em uma base aberta, documentada e reprodutível, os principais indicadores econômicos da **economia criativa
no Brasil**: empreendimentos, emprego, salários e especialização produtiva, por segmento criativo, Unidade da
Federação e município, de {ini} a {fim}.

O projeto busca apoiar pesquisadores, gestores públicos, estudantes e agentes culturais com dados oficiais
tratados com rigor metodológico (quebra de série, sigilo estatístico, valores reais) e prontos para uso.

### Créditos
- **Realização:** Frente de Dados e Sistematização do Observatório Celso Furtado (OBEC) – TED OBEC · IFB / SEC-MinC.
- **Extração, organização e revisão dos dados e filtros (SIIC, RAIS):** equipe da Frente de Dados (coordenação, revisão geral e bolsistas).
- **Painel (Streamlit), versionamento e publicação:** Edvaldo Pinto Maninho Júnior.

> 🛠️ Versão de trabalho em desenvolvimento – não constitui publicação oficial do OBEC nem do Ministério da Cultura.

### Dados
Todos os números vêm de fontes oficiais e públicas do **IBGE**: Cadastro Central de Empresas (CEMPRE),
PIB dos Municípios, Estimativas de População, Censo 2022 e IPCA. O recorte de atividades é o do
**Sistema de Informações e Indicadores Culturais (SIIC/IBGE)**: 72 classes CNAE 2.0, com domínio cultural e
classificação central/periférica (ver *Metodologia e qualidade*).
""")
with d:
    st.markdown("### Como citar")
    st.code(f"OBSERVATÓRIO CELSO FURTADO (OBEC). Frente de Dados e Sistematização. Economia criativa no Brasil: "
            f"banco de dados e painel analítico (versão {versao}, versão de trabalho). Brasília, 2026. "
            f"Dados: IBGE – CEMPRE {ini}–{fim} e RAIS/MTE. Disponível em: "
            f"https://economia-criativa-brasil.streamlit.app. Acesso em: dd mmm. aaaa.", language=None, wrap_lines=True)
    st.markdown("**BibTeX**")
    st.code(f"""@misc{{economiacriativabrasil2026,
  author = {{{{Observatório Celso Furtado (OBEC) -- Frente de Dados e Sistematização}}}},
  title  = {{Economia Criativa no Brasil: banco de dados e painel analítico}},
  year   = {{2026}},
  note   = {{Versão {versao}. Dados: IBGE -- CEMPRE {ini}--{fim}; RAIS/MTE}},
  url    = {{https://github.com/sgtmaninho/economia-criativa-brasil}}
}}""", language="bibtex")
    st.markdown("### Licença")
    st.markdown("Código sob **MIT**. Dados tratados e documentação sob **CC BY 4.0**: uso livre, com citação da fonte.")
    st.markdown("### Código-fonte e contribuições")
    st.markdown("[github.com/sgtmaninho/economia-criativa-brasil](https://github.com/sgtmaninho/economia-criativa-brasil)  \n"
                "Sugestões e correções: abra uma *issue* no repositório.")
