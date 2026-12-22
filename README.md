# Economia Criativa no Brasil – Banco de Dados e Painel Analítico

[![Painel](https://img.shields.io/badge/painel-economia--criativa--brasil.streamlit.app-FF4B4B?logo=streamlit&logoColor=white)](https://economia-criativa-brasil.streamlit.app)
[![CI](https://github.com/sgtmaninho/economia-criativa-brasil/actions/workflows/ci.yml/badge.svg)](https://github.com/sgtmaninho/economia-criativa-brasil/actions/workflows/ci.yml)
[![Dados: IBGE](https://img.shields.io/badge/dados-IBGE%20CEMPRE%202019--2024-1B4F72)](https://sidra.ibge.gov.br)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT%20%7C%20CC%20BY%204.0-117A65)](LICENSE)

**Banco de Dados Nacional sobre Economia Criativa (BDNEC)** · Frente de Dados e Sistematização – Observatório Celso Furtado (OBEC) · dados oficiais do IBGE e do MTE · 2019–2025

> 🛠️ Versão de trabalho em desenvolvimento – não constitui publicação oficial do OBEC nem do Ministério da Cultura.

👉 **Acesse o painel:** https://economia-criativa-brasil.streamlit.app

![Panorama](docs/img/panorama.png)

Banco de dados relacional, documentado e versionado sobre a economia criativa brasileira, com painel interativo em Streamlit: indicadores econômicos, mapas, análise territorial e download de insumos estatísticos.

## Principais números (2024)

Recorte oficial: **72 classes CNAE 2.0 do Sistema de Informações e Indicadores Culturais (SIIC) do IBGE**.

| Indicador | Valor |
|---|---|
| Pessoal ocupado no setor cultural e criativo | 2.812.265 |
| Participação no emprego total | 4,13% |
| Massa salarial anual | R$ 118,2 bilhões |
| Salário médio mensal | R$ 5.093 (29% acima da média da economia) |
| Empreendimentos (unidades locais) | 818.948 |
| Atividades centrais / periféricas (pessoal ocupado) | 1,57 milhão / 1,24 milhão |
| UF mais especializada | Amazonas (quociente locacional 1,45) |

Fonte: IBGE – Cadastro Central de Empresas (CEMPRE) e SIIC 2013–2024 (Notas técnicas, Quadro 1).

## Painel

| Página | Conteúdo |
|---|---|
| Panorama | Indicadores-síntese, destaques gerados a partir dos dados, evolução e composição |
| Mapa | Coroplético por UF e mapa de municípios: QL, participação, salários, ocupados por mil habitantes |
| Setores criativos | Emprego, salários e crescimento por segmento e por atividade CNAE |
| Territórios | Perfil de cada UF e município: especialização (QL), salário relativo, trajetória |
| Análise econômica | Concentração (HHI, curva de Lorenz, Gini), **shift-share**, relação com PIB per capita, salários, estrutura produtiva |
| Dicionário de dados | Campos, modelo relacional e esquema SQL |
| Metodologia e qualidade | Fórmulas, fontes, quebra de série, sigilo estatístico, verificações automáticas |
| Downloads e insumos | CSVs no padrão brasileiro, banco SQLite e consulta SQL somente leitura |
| Sobre e como citar | Autoria, citação (ABNT e BibTeX), licença |

### Filtros

| Filtro | Opções |
|---|---|
| Recorte de atividades | **SIIC/IBGE – 72 classes (oficial, padrão)** · SIIC + ampliação BDNEC – 77 classes |
| Classificar por | **Domínios culturais do SIIC (padrão)** · 4 áreas criativas e 12 segmentos (visão alternativa) |
| Somente atividades centrais | Usa a classificação central/periférica do IBGE (48 centrais, 24 periféricas) |
| Valores | **R$ do último ano, corrigidos pelo IPCA (padrão)** · valores correntes |

Municípios sob sigilo estatístico no CEMPRE aparecem como **"sem dado (sigilo)"**, nunca como zero, e o painel mostra ao lado os **vínculos formais da RAIS**, que não têm sigilo. No mapa municipal, a RAIS é a fonte padrão.

<table><tr>
<td><img src="docs/img/shift_share.png" alt="Shift-share"><br><sub>Shift-share: efeitos nacional, estrutural e competitivo por UF</sub></td>
<td><img src="docs/img/desenvolvimento.png" alt="Desenvolvimento"><br><sub>Economia criativa × PIB per capita dos municípios</sub></td>
</tr><tr>
<td><img src="docs/img/setores.png" alt="Setores"><br><sub>Emprego, salários e crescimento por segmento</sub></td>
<td><img src="docs/img/territorios.png" alt="Territórios"><br><sub>Perfil territorial com quociente locacional</sub></td>
</tr></table>

## Fontes (todas oficiais)

| Fonte | Tabela SIDRA | Uso |
|---|---|---|
| IBGE – CEMPRE | 6450 (2019–2021), 9528 (2022–2024) | Unidades locais, pessoal ocupado, assalariados e salários por município × CNAE |
| IBGE – PIB dos Municípios | 5938 | PIB a preços correntes (até 2023) |
| IBGE – Estimativas de População / Censo 2022 | 6579, 4709 | Indicadores per capita |
| IBGE – IPCA | 1737 | Deflator (valores reais) |
| RAIS/MTE (microdados via Base dos Dados) | BigQuery | Vínculos formais, sexo, escolaridade e remuneração por município × CNAE, 2019–2025, sem sigilo |

Os dados são **atualizados automaticamente** todo mês por um GitHub Actions: quando o IBGE publica um novo ano do CEMPRE, o workflow baixa, testa e publica.

## Como executar

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python etl/build_db.py                                 # monta db/obec.db a partir de data/processed/
streamlit run app/streamlit_app.py
```

Para atualizar os dados direto do IBGE: `python etl/extrair_ibge.py --anos 2019-auto` e depois `python etl/build_db.py`.
Para a RAIS (precisa de projeto no Google Cloud com BigQuery sandbox, gratuito): `python etl/extrair_rais_basedosdados.py --projeto SEU_PROJETO`.

### Publicação no Streamlit Community Cloud

1. Suba este repositório no GitHub.
2. Em [share.streamlit.io](https://share.streamlit.io), clique em **Create app** → escolha o repositório.
3. Arquivo principal: `app/streamlit_app.py` · Python 3.12.
4. O banco é criado automaticamente na primeira execução.

## Estrutura

```
app/                 painel Streamlit (streamlit_app.py + pages/)
etl/                 extrair_ibge.py (API SIDRA) · build_db.py · extrair_rais_basedosdados.py (fase 2)
db/schema.sql        modelo estrela + visões analíticas
data/raw/            municípios, UFs e taxonomia CNAE × segmento
data/processed/      extrações oficiais do IBGE (CSV)
docs/                dicionário, metadados, taxonomia, relatório técnico
tests/               testes de integridade (pytest)
```

## Notas metodológicas

- **Quebra de série em 2022:** o CEMPRE mudou de tabela e de cobertura; crescimento é calculado dentro de cada série.
- **Recorte:** 72 classes do SIIC/IBGE, sem acréscimos nem retiradas; 5 classes de ampliação (confecção, calçados, P&D, pesquisa de mercado) ficam marcadas e fora do total oficial.
- **Sigilo estatístico:** dados de Brasil e UF vêm das tabelas desses níveis; no município, "sem dado (sigilo)" nunca vira zero e valores parciais são mínimos.
- **Ocupações:** filtro por ocupação (COD/CBO) previsto para a próxima fase, após validação da correspondência COD → CBO 2002.
- **Cobertura:** o CEMPRE cobre empresas e organizações com CNPJ, ou seja, a economia criativa formal.
- **Valores reais:** salários e PIB corrigidos pela média anual do IPCA (opção no painel); PIB municipal disponível até 2023.

## Como citar

> OBSERVATÓRIO CELSO FURTADO (OBEC). Frente de Dados e Sistematização. *Economia criativa no Brasil: banco de dados e painel analítico* (versão de trabalho). Brasília, 2026. Dados: IBGE – CEMPRE 2019–2024 e RAIS/MTE. Disponível em: https://economia-criativa-brasil.streamlit.app.

## Créditos e licença

- **Realização:** Frente de Dados e Sistematização do Observatório Celso Furtado (OBEC) – TED OBEC · IFB / SEC-MinC.
- **Extração, organização e revisão dos dados e filtros (SIIC, RAIS):** equipe da Frente de Dados (coordenação, revisão geral e bolsistas).
- **Painel (Streamlit), versionamento e publicação:** Edvaldo Pinto Maninho Júnior.

Código: MIT · Dados tratados e documentação: CC BY 4.0.
