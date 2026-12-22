# Histórico de versões

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/) e [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [3.2.1] – 22/12/2026
### Corrigido (revisão da coordenação)
- Territórios: sigilo não vira mais zero nos gráficos de especialização (QL) e trajetória; grupos sob sigilo são listados como "sem dado (sigilo)" e valores parciais marcados como mínimos.
- RAIS: aviso e gráfico da quebra na escolaridade a partir de 2023 (30,7% → 42,1% com superior completo no recorte SIIC).
- RAIS: remuneração média suprimida em células com menos de 3 vínculos (inclusive no CSV publicado); médias agregadas ponderadas só pelas células divulgadas.
- Texto: a visão alternativa tem 12 segmentos (não 13).

## [3.2.0] – 21/12/2026
### Alterado
- Nova identidade visual: tipografia editorial (Fraunces + Inter), paleta própria (petróleo, terracota, ocre, marinho), barra lateral escura com logotipo, cartões de indicadores e gráficos em cartões, tema Plotly "observatorio", rodapé com créditos em todas as páginas.

## [3.1.1] – 21/12/2026
### Alterado
- Créditos corrigidos: realização da Frente de Dados e Sistematização do OBEC (TED OBEC · IFB / SEC-MinC); extração e revisão dos dados pela equipe da Frente de Dados; painel, versionamento e publicação por Edvaldo Pinto Maninho Júnior.
- Aviso de versão de trabalho (não é publicação oficial do OBEC/MinC).

## [3.1.0] – 21/12/2026
### Adicionado
- **RAIS/MTE 2019–2025** (microdados via Base dos Dados/BigQuery): vínculos, estabelecimentos, mulheres, superior completo e remuneração por município × classe CNAE, sem sigilo.
- Página **Trabalho formal (RAIS)**; RAIS como fonte padrão do mapa municipal; vínculos RAIS ao lado do CEMPRE no perfil territorial.
- Tabela `dim_ipca` (IPCA anual até 2025) para deflacionar a RAIS.
- Teste de consistência da RAIS.

## [3.0.0] – 21/12/2026
### Alterado
- **Recorte oficial passa a ser o do SIIC/IBGE:** 72 classes CNAE 2.0 (Notas técnicas 2013–2024, Quadro 1), com domínio cultural e classificação central/periférica.
- As 5 classes próprias (confecção, calçados, P&D, pesquisa de mercado) viram **ampliação BDNEC**, marcadas e fora do total oficial.
- Filtro padrão por **domínio cultural do SIIC**; 4 áreas/13 segmentos viram visão alternativa.
- Botão "Somente atividades nucleares" substituído por **"Somente atividades centrais (SIIC)"**.
- Municípios sob sigilo aparecem como **"sem dado (sigilo)"** (mapa e tabelas), nunca como zero.
- Visões `vw_indicadores_uf` e `vw_indicadores_dominio` calculadas só sobre o recorte SIIC.
### Adicionado
- 41 classes do SIIC reextraídas do CEMPRE (2019–2024) para Brasil, UF e município.
- Tabela de equivalência classe × domínio × área; nota sobre ano-base 2023 para comparações.
- Testes: 72 classes SIIC (48 centrais, 24 periféricas).

## [2.1.0] – 19/12/2026
### Adicionado
- Valores reais: deflator IPCA (tab. 1737) no banco e opção no painel (padrão: R$ do último ano).
- Análise **shift-share** por UF (efeitos nacional, estrutural e regional/competitivo).
- Página *Sobre e como citar* (ABNT e BibTeX).
- Atualização automática mensal via GitHub Actions (`atualizar-dados.yml`).
- Prints do painel e selos no README.
### Alterado
- Projeto apresentado como trabalho independente; taxonomia renomeada para BDNEC v1.
- `extrair_ibge.py --anos 2019-auto` detecta o último ano disponível no IBGE.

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
- Taxonomia BDNEC v1 (proposta): 4 áreas, 13 segmentos, 36 classes CNAE 2.0.
- Pipeline de extração da RAIS via Base dos Dados (BigQuery).
- Dados sintéticos de demonstração para fatos e organizações.
- Painel Streamlit com 8 páginas, mapas, downloads e consulta SQL.
- Dicionário de dados, metadados (DCAT), relatório técnico, testes e CI.
