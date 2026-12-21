# Relatório Técnico das Bases de Dados – BDNEC v3.1.0

**19/12/2026**

## 1. Objetivo

Documentar as fontes do Banco de Dados Nacional sobre Economia Criativa, avaliar sua qualidade e limitações e indicar os usos possíveis.

## 2. Fontes

| Fonte | Responsável | Tabela SIDRA | Variáveis | Nível | Período |
|---|---|---|---|---|---|
| Cadastro Central de Empresas (CEMPRE) | IBGE | 6450 | Unidades locais (706), pessoal ocupado (707), assalariado (708), salários (662) | Brasil, UF, município × classe CNAE | 2019–2021 |
| Cadastro Central de Empresas (CEMPRE) – nova série | IBGE | 9528 | Mesmas variáveis | Brasil, UF, município × classe CNAE | 2022–2024 |
| PIB dos Municípios | IBGE | 5938 | PIB a preços correntes (37) | Município | 2019–2023 |
| Estimativas de População | IBGE | 6579 | População residente estimada (9324) | Município | 2019–2021, 2024 |
| Censo Demográfico 2022 | IBGE | 4709 | População residente (93) | Município | 2022 (repetido em 2023) |
| IPCA | IBGE | 1737 | Número-índice (2266), média anual | Brasil | 2019–2024 |
| SIIC – Notas técnicas 2013–2024 | IBGE | – | Recorte de 72 classes CNAE, domínio e central/periférica (Quadro 1) | Classe | 2025 |
| RAIS – microdados (via Base dos Dados) | MTE | BigQuery | Vínculos ativos, sexo, escolaridade, remuneração, estabelecimentos | Município × classe CNAE | 2019–2025 |
| Divisão Territorial Brasileira e CNAE 2.0 | IBGE/CONCLA | – | Códigos e descrições | – | Vigentes |

A extração é automatizada pela API SIDRA (`etl/extrair_ibge.py`), com consultas por UF e ano para respeitar o limite de 100 mil valores por requisição, cache local e tratamento das convenções do IBGE ("-" = zero, "X" = sigilo).

## 3. Qualidade

| Dimensão | Resultado | Controle |
|---|---|---|
| Integridade referencial | Sem violações | Chaves estrangeiras e teste automatizado |
| Consistência interna | Emprego criativo < emprego total; assalariados ≤ ocupados | Testes e página *Metodologia e qualidade* |
| Completude – Brasil | 100% (sem sigilo) | Teste automatizado |
| Completude – UF | 17% dos registros com algum sigilo | Indicador exibido no painel |
| Completude – município | 72% dos registros com algum sigilo | "Sem dado (sigilo)" nunca vira zero; parciais = valores mínimos |
| Rastreabilidade | Toda carga registrada | Tabela `meta_carga` |

## 4. Limitações

1. **Formalidade:** o CEMPRE cobre unidades com CNPJ. Trabalho informal e autônomo sem CNPJ não é captado.
2. **Quebra de série (2022):** mudança de tabela e de cobertura do cadastro. As unidades locais criativas passam de 271 mil para 460 mil. Comparações entre 2021 e 2022 não são válidas.
3. **Atividade principal:** cada unidade é classificada por uma única CNAE. Profissionais criativos em empresas de outros setores ficam de fora.
4. **Sigilo estatístico:** limita análises municipais finas, sobretudo em municípios pequenos.
5. **Salário médio estimado:** usa o pessoal assalariado em 31/12 como aproximação do assalariado médio.
6. **Deflator único:** valores reais usam o IPCA médio anual; não há deflator específico do setor criativo.
7. **Ocupações:** sem filtro por ocupação até a validação da correspondência COD → CBO 2002.

## 5. Possibilidades de uso

- Dimensionamento econômico da economia criativa (emprego, renda, empreendimentos) por território e segmento.
- Identificação de polos de especialização (QL > 1) e de territórios com potencial a desenvolver.
- Análise de concentração regional (HHI, Gini locacional) e da relação com o desenvolvimento (PIB per capita).
- Séries para relatórios, publicações, IMTC e formação.

## 6. Próximos passos

1. Incluir o filtro por ocupação (COD/CBO) após validação da correspondência.
2. Usar a CBO da RAIS (já disponível nos microdados) quando o filtro de ocupações for validado.
3. Integrar organizações criativas (Rede Cultura Viva, Mapas Culturais, Mapa das OSCs).
4. Incluir o PIB de 2024 quando divulgado (a atualização automática cuida disso).
5. Migrar para PostgreSQL no ambiente institucional.
