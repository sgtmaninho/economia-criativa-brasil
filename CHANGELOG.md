# Histórico de versões

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/) e [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [2.0.0] – 19/12/2026
### Alterado
- Dados sintéticos substituídos integralmente por **dados oficiais do IBGE** (CEMPRE 2019–2024, PIB dos Municípios, População).
- Esquema reestruturado: fatos criativos em três níveis (Brasil, UF, município) e fatos de economia total como denominadores.
- Painel reorientado para análise econômica: participação no emprego, quociente locacional, diferencial salarial, HHI, Gini locacional, relação com PIB per capita.
### Adicionado
- `etl/extrair_ibge.py`: extração automatizada via API SIDRA com cache e tratamento de sigilo.
- Página *Análise econômica* e página *Metodologia e qualidade*.
- Sinalização da quebra de série do CEMPRE em 2022.
### Removido
- Gerador de dados sintéticos e página de organizações (volta na fase 2 com dados reais).

## [1.0.0] – 19/12/2026
### Adicionado
- Esquema relacional (modelo estrela): `dim_uf`, `dim_municipio`, `dim_segmento_criativo`, `dim_cnae_criativa`, `fato_mercado_trabalho`, `organizacao_criativa`, `meta_carga`.
- Visões analíticas `vw_mercado_completo`, `vw_indicadores_uf`, `vw_indicadores_segmento`.
- Carga oficial de territórios (27 UFs, 5.571 municípios – IBGE).
- Taxonomia OBEC v1 (proposta): 4 áreas, 13 segmentos, 36 classes CNAE 2.0.
- Pipeline de extração da RAIS via Base dos Dados (BigQuery).
- Dados sintéticos de demonstração para fatos e organizações.
- Painel Streamlit com 8 páginas, mapas, downloads e consulta SQL.
- Dicionário de dados, metadados (DCAT), relatório técnico, testes e CI.
