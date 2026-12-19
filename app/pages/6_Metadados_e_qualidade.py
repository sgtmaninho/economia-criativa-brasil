import json

import pandas as pd
import streamlit as st

from utils import RAIZ, br, cabecalho, consultar

cabecalho("Metodologia, Fontes e Qualidade", "Como os dados são produzidos, seus limites e as verificações automáticas")

meta = json.loads((RAIZ / "docs" / "metadados.json").read_text(encoding="utf-8"))
t1, t2, t3, t4 = st.tabs(["Metodologia", "Fontes", "Qualidade", "Histórico de cargas"])

with t1:
    st.markdown("""
#### Recorte da economia criativa
A economia criativa é medida pelas **36 classes CNAE 2.0** da taxonomia BDNEC v1, agrupadas em **13 segmentos** e
**4 áreas** (Consumo, Cultura, Mídias e Tecnologia). Cada classe é marcada como *nuclear* (finalidade criativa principal)
ou *relacionada* (dependente de insumo criativo, como confecção e calçados). Os indicadores podem ser calculados com ou
sem as relacionadas.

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

#### Quebra de série em 2022
O IBGE passou a divulgar o CEMPRE em nova tabela (9528) a partir de 2022, com mudança de cobertura do cadastro.
O número de unidades locais criativas salta de 271 mil (2021) para 460 mil (2022), o que reflete a metodologia e não
crescimento econômico. Por isso o painel marca a quebra nos gráficos e calcula crescimento só dentro de cada série.

#### Sigilo estatístico
O IBGE omite valores ("X") quando poucas empresas permitiriam identificar informantes. Para Brasil e UF são usadas as
tabelas desses níveis (quase sem sigilo); nos municípios, os totais exibidos são **valores mínimos**.
""")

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
- **Atividade principal:** cada unidade entra pela CNAE principal; profissionais criativos em empresas de outros setores não são captados (recorte por ocupação – CBO – previsto na fase 2).
- **Taxonomia em validação:** a lista de CNAEs é proposta v1 e pode mudar após validação com o SNIIC.
- **Deflator único:** o IPCA mede a inflação ao consumidor; não há deflator setorial específico para a economia criativa.
- **População 2022–2023:** usa o Censo 2022, que difere das estimativas anteriores.
""")

with t4:
    st.dataframe(consultar("SELECT * FROM meta_carga ORDER BY id_carga"), hide_index=True, width="stretch")
