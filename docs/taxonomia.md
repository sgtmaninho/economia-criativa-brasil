# Recorte de atividades – SIIC/IBGE + ampliação BDNEC

**Versão 3.0 · 21/12/2026**

## 1. Recorte oficial: SIIC/IBGE (72 classes)

O banco adota como recorte oficial as **72 classes CNAE 2.0** definidas pelo IBGE no **Sistema de Informações e
Indicadores Culturais (SIIC) 2013–2024** – *Notas técnicas*, Quadro 1 (p. 15). Nenhum código foi acrescentado ou
retirado. É o mesmo recorte usado pelo IBGE no CEMPRE, na Demografia das Empresas e no estudo dos MEI.

Cada classe tem **um único domínio cultural** e é classificada como:

- **Central** (48 classes): atividades cuja finalidade principal é cultural ou criativa;
- **Periférica** (24 classes): equipamentos e materiais de apoio – impressão, fabricação de eletrônicos,
  telecomunicações, comércio de informática, desenvolvimento de software, hospedagem de dados.

| Domínio cultural (SIIC) | Classes |
|---|---|
| A. Patrimônio natural e cultural | 2 |
| B. Apresentações artísticas e celebrações | 8 |
| C. Artes visuais e artesanato | 5 |
| D. Livro e imprensa | 11 |
| E. Mídias audiovisuais e interativas | 13 |
| F. Design e serviços criativos | 5 |
| H. Esportes e recreação | 2 |
| Educação e capacitação | 2 |
| Equipamentos e materiais de apoio (periféricas) | 24 |

## 2. Ampliação BDNEC (5 classes, fora do total oficial)

| CNAE | Descrição | Motivo |
|---|---|---|
| 14.12-6 | Confecção de peças do vestuário, exceto roupas íntimas | Moda (presente em mapeamentos da indústria criativa) |
| 15.31-9 | Fabricação de calçados de couro | Moda |
| 72.10-0 | P&D em ciências físicas e naturais | Pesquisa e desenvolvimento |
| 72.20-7 | P&D em ciências sociais e humanas | Pesquisa e desenvolvimento |
| 73.20-3 | Pesquisas de mercado e de opinião pública | Publicidade e marketing |

Essas classes só entram quando o recorte "SIIC + ampliação" é escolhido, sempre identificadas.
Em 2024 elas somam cerca de 638 mil ocupados.

## 3. Visão alternativa: 4 áreas e 12 segmentos

Para comparação com mapeamentos da indústria criativa, cada classe também tem um segmento na visão
alternativa (Consumo, Cultura, Mídias, Tecnologia). A equivalência completa classe × domínio × área está
em `data/raw/taxonomia_cnae_setores_criativos.csv` e na página *Metodologia e qualidade*.

## 4. Pendências

1. **Ocupações:** o SIIC define 50 ocupações culturais na COD (pesquisas domiciliares). A RAIS usa CBO 2002;
   o filtro por ocupação depende da correspondência COD → CBO 2002, ainda a validar.
2. **Domínio G** (turismo, no marco da UNESCO) não tem classes no recorte de atividades do SIIC.

Fonte: IBGE. *Sistema de Informações e Indicadores Culturais 2013–2024: notas técnicas*. Rio de Janeiro: IBGE, 2025.
