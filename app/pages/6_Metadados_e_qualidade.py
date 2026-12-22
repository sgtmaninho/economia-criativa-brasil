import json

import pandas as pd
import streamlit as st

from utils import RAIZ, br, cabecalho, consultar

cabecalho("Metodologia, Fontes e Qualidade", "Como os dados são produzidos, seus limites e as verificações automáticas")

meta = json.loads((RAIZ / "docs" / "metadados.json").read_text(encoding="utf-8"))
t1, t2, t3, t4 = st.tabs(["Metodologia", "Fontes", "Qualidade", "Histórico de cargas"])

with t1:
    st.markdown("""
#### Recorte de atividades (oficial: SIIC/IBGE)
O recorte padrão são as **72 classes CNAE 2.0 do Sistema de Informações e Indicadores Culturais (SIIC) do IBGE**
(Notas técnicas 2013–2024, Quadro 1), sem acréscimos nem retiradas. Cada classe tem **um único domínio cultural** e é
classificada pelo IBGE como **central** (48 classes) ou **periférica** (24 classes: equipamentos e materiais de apoio,
como impressão, telecomunicações, informática e software).

**Ampliação BDNEC (opcional):** 5 classes fora do SIIC – confecção (14.12-6), calçados de couro (15.31-9),
P&D (72.10-0 e 72.20-7) e pesquisa de mercado (73.20-3). Ficam **marcadas e fora do total oficial**; só entram
quando o recorte "SIIC + ampliação" é escolhido.

**Classificações disponíveis:** domínios culturais do SIIC (padrão) ou a visão alternativa em 4 áreas
(Consumo, Cultura, Mídias, Tecnologia) e 12 segmentos. A tabela de equivalência classe × domínio × área está abaixo e
em *Downloads*.

#### Indicadores
| Indicador | Fórmula |
|---|---|
| Participação no emprego | pessoal ocupado criativo ÷ pessoal ocupado total × 100 |
| Quociente locacional (QL) | participação no território ÷ participação no Brasil |
| Salário médio mensal | salários e outras remunerações ÷ (pessoal assalariado × 13) |
| Diferencial salarial | salário médio criativo ÷ salário médio da economia − 1 |
| Ocupados por mil habitantes | pessoal ocupado criativo ÷ população × 1.000 |
| Índice Herfindahl-Hirschman | Σ (participação de cada UF)² × 10.000 |
| Gini locacional | área entre a curva de Lorenz (municípios por ocupados per capita) e a diagonal |
| Crescimento médio anual | (valor final ÷ valor inicial)^(1/anos) − 1, sempre dentro da mesma série |
| Shift-share – efeito nacional | E₀ᵢᵣ × G (G = crescimento do emprego total do Brasil) |
| Shift-share – efeito estrutural | E₀ᵢᵣ × (Gᵢ − G) (Gᵢ = crescimento nacional do segmento i) |
| Shift-share – efeito regional | E₀ᵢᵣ × (gᵢᵣ − Gᵢ) (gᵢᵣ = crescimento do segmento i na UF r) |

#### Valores reais
Salários e PIB podem ser exibidos em **R$ do último ano da série**, corrigidos pela média anual do IPCA número-índice
(IBGE, tabela 1737). A média anual é usada porque salários e PIB são fluxos acumulados ao longo do ano.

#### Ano de referência para comparações
Para comparar com indicadores de ano-base **2023** (como o IMTC V10.1), selecione 2023 na barra lateral. Séries que
atravessam 2021–2022 não são diretamente comparáveis (ver quebra de série abaixo).

#### Quebra de série em 2022
O IBGE passou a divulgar o CEMPRE em nova tabela (9528) a partir de 2022, com mudança de cobertura do cadastro.
O número de unidades locais criativas salta de 271 mil (2021) para 460 mil (2022), o que reflete a metodologia e não
crescimento econômico. Por isso o painel marca a quebra nos gráficos e calcula crescimento só dentro de cada série.

#### CEMPRE × RAIS
| | CEMPRE (IBGE) | RAIS (MTE) |
|---|---|---|
| O que mede | Pessoal ocupado total (inclui sócios e proprietários) | Vínculos formais de emprego em 31/12 |
| Sigilo no município | Sim ("X") | Não (microdados públicos) |
| Variáveis extras | Salários, unidades locais | Sexo, escolaridade, remuneração |
| Anos no painel | 2019–2024 | 2019–2025 |

No município, o painel usa a RAIS para preencher o que o CEMPRE omite por sigilo. Cuidados com a RAIS:

- **2022:** problemas de declaração na transição para o eSocial – interprete a variação daquele ano com cautela.
- **Escolaridade a partir de 2023:** o % com superior completo sobe de patamar já na fonte (recorte SIIC: 30,7% em
  2022 → 42,1% em 2023). Não compare a escolaridade de 2023 em diante com anos anteriores (isso vale também para
  indicadores derivados, como vínculos criativos com superior completo).
- **Remuneração de células pequenas:** a remuneração média não é exibida quando a célula (município × atividade × ano)
  tem menos de 3 vínculos, para não expor o salário de uma pessoa. As médias agregadas consideram só as células divulgadas.

#### Sigilo estatístico
O IBGE omite valores ("X") quando poucas empresas permitiriam identificar informantes. Para Brasil e UF são usadas as
tabelas desses níveis (quase sem sigilo); nos municípios, os totais exibidos são **valores mínimos**.
""")

    st.markdown("#### Equivalência: classe CNAE × domínio do SIIC × área alternativa")
    eq = consultar("""SELECT c.cnae_classe AS "CNAE 2.0", c.descricao_cnae AS "Descrição", c.recorte AS "Recorte",
                             c.atividade_siic AS "Atividade (SIIC)", c.dominio_cultural AS "Domínio (SIIC)",
                             s.area AS "Área (BDNEC)", s.segmento AS "Segmento (BDNEC)"
                      FROM dim_cnae_criativa c JOIN dim_segmento_criativo s USING(id_segmento)
                      ORDER BY c.recorte DESC, c.dominio_cultural, c.cnae_classe""")
    st.dataframe(eq, hide_index=True, width="stretch", height=420)

with t2:
    st.dataframe(pd.DataFrame(meta["fontes"]), hide_index=True, width="stretch")
    st.markdown(f"**Cobertura:** {meta['cobertura_espacial']} · {meta['cobertura_temporal']['inicio']}–"
                f"{meta['cobertura_temporal']['fim']} · **Licença:** {meta['licenca']}")

with t3:
    checks = {
        "Fatos com CNAE fora da taxonomia": "SELECT COUNT(*) n FROM fato_criativa_municipio f LEFT JOIN dim_cnae_criativa c USING(cnae_classe) WHERE c.cnae_classe IS NULL",
        "Fatos com município inexistente": "SELECT COUNT(*) n FROM fato_criativa_municipio f LEFT JOIN dim_municipio m USING(codigo_ibge) WHERE m.codigo_ibge IS NULL",
        "Assalariados > pessoal ocupado (UF)": "SELECT COUNT(*) n FROM fato_criativa_uf WHERE pessoal_assalariado > pessoal_ocupado",
        "Emprego criativo > emprego total (UF)": """SELECT COUNT(*) n FROM (SELECT ano, codigo_uf, SUM(pessoal_ocupado) po FROM fato_criativa_uf GROUP BY 1,2) c
                                                 JOIN fato_economia_uf e USING(ano, codigo_uf) WHERE c.po > e.pessoal_ocupado""",
        "Soma das UFs diverge do Brasil em mais de 5%": """SELECT COUNT(*) n FROM (SELECT ano, cnae_classe, SUM(pessoal_ocupado) s FROM fato_criativa_uf GROUP BY 1,2) u
                                                 JOIN fato_criativa_brasil b USING(ano, cnae_classe) WHERE ABS(u.s - b.pessoal_ocupado) > 0.05 * b.pessoal_ocupado""",
    }
    linhas = []
    for nome, sql in checks.items():
        n = int(consultar(sql).n.iloc[0])
        linhas.append({"Verificação": nome, "Ocorrências": br(n), "Status": "✅ OK" if n == 0 else "⚠️ Revisar"})
    st.dataframe(pd.DataFrame(linhas), hide_index=True, width="stretch")
    sig = consultar("""SELECT 'Brasil' nivel, AVG(sigilo) s FROM fato_criativa_brasil UNION ALL
                       SELECT 'UF', AVG(sigilo) FROM fato_criativa_uf UNION ALL
                       SELECT 'Município', AVG(sigilo) FROM fato_criativa_municipio""")
    sig["% de registros com sigilo"] = (100 * sig.s).map(lambda v: br(v, 1) + "%")
    st.markdown("**Incidência de sigilo estatístico por nível**")
    st.dataframe(sig[["nivel", "% de registros com sigilo"]], hide_index=True)
    st.markdown("**Limitações**")
    st.markdown("""
- **Cobertura:** o CEMPRE cobre empresas e organizações com CNPJ; trabalho informal e autônomo sem CNPJ fica de fora.
- **Atividade principal:** cada unidade entra pela CNAE principal; profissionais criativos em empresas de outros setores não são captados.
- **Ocupações (fase 2):** o SIIC define 50 ocupações culturais na COD (pesquisas domiciliares); a RAIS usa a CBO 2002. O filtro por ocupação entra quando a correspondência COD → CBO 2002 estiver validada.
- **Deflator único:** o IPCA mede a inflação ao consumidor; não há deflator setorial específico para a economia criativa.
- **População 2022–2023:** usa o Censo 2022, que difere das estimativas anteriores.
""")

with t4:
    st.dataframe(consultar("SELECT * FROM meta_carga ORDER BY id_carga"), hide_index=True, width="stretch")
