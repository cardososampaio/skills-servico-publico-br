A planilha está pronta: **populacao_municipios_2001_2026.xlsx** (nesta pasta), com os 5.571 municípios em linhas e os anos de 2001 a 2026 em colunas. Antes de usar, veja os pontos abaixo, porque a série tem lacunas e não é homogênea.

**1. Quatro anos não têm estimativa do IBGE**

A tabela oficial de estimativas (SIDRA 6579) não tem 2007, 2010, 2022 nem 2023. Nos três primeiros o IBGE fez contagem ou censo em vez de estimativa. Para 2023 o IBGE não publicou estimativa municipal. Por isso a planilha tem duas versões:

1. Aba `estimativas_oficiais`, só com estimativas. As colunas 2007, 2010, 2022 e 2023 estão vazias e em cinza.
2. Aba `serie_com_censos`, com as lacunas preenchidas por contagens, em amarelo: 2007 com a Contagem da População (tabela 793), 2010 com o Censo 2010 (tabela 202) e 2022 com o Censo 2022 (tabela 4709). O ano de 2023 continua vazio, porque não há dado oficial e eu não quis inventar uma interpolação. Lembre que contagem e estimativa são produtos diferentes, com datas de referência distintas (as estimativas se referem a 1º de julho).

**2. A série tem quebras e não serve, sem tratamento, para analisar crescimento ano a ano**

Cada ano foi estimado com a base censitária e a projeção da época, e o IBGE não revisou os anos anteriores. Isso produz saltos que não são crescimento real. No total do Brasil:

- de 2012 para 2013, a população estimada sobe de 193,9 milhões para 201,0 milhões (+7,1 milhões em um ano), pela troca da projeção de referência;
- de 2021 para 2024, cai de 213,3 milhões para 212,6 milhões, porque as estimativas passaram a incorporar o Censo 2022, que contou menos gente do que se projetava;
- o Censo 2022 contou 203,1 milhões, abaixo da estimativa de 2021 (213,3 milhões).

Em Recife, por exemplo, a estimativa de 2021 é 1.661.017, o Censo 2022 contou 1.488.920 e a estimativa de 2024 é 1.587.707.

**3. Municípios que não existiam em parte do período**

Onze municípios foram instalados ao longo do período e aparecem vazios nos anos anteriores à instalação (o IBGE marca "..." na tabela). Em 2001 a planilha tem 5.560 municípios com valor, e em 2025 e 2026 tem os 5.571. O caso mais recente é Boa Esperança do Norte (MT), com valor só a partir de 2025. A planilha não redistribui a população entre município de origem e município novo.

**4. Conferência de totais**

A aba `conferencia_totais` compara, ano a ano, a soma dos municípios com o total do Brasil publicado na mesma tabela. Bate exatamente em 19 dos 22 anos com estimativa. Em 2004, 2008 e 2012 a soma dos municípios fica acima do total nacional (11.968, 7.817 e 42.871 pessoas a mais, respectivamente). Mantive os valores municipais como o IBGE publica e não encontrei explicação documentada para essas diferenças.

**Fontes e reprodutibilidade**

- IBGE, Estimativas de População, SIDRA tabela 6579: https://sidra.ibge.gov.br/tabela/6579
- IBGE, Contagem da População 2007, tabela 793: https://sidra.ibge.gov.br/tabela/793
- IBGE, Censo Demográfico 2010, tabela 202: https://sidra.ibge.gov.br/tabela/202
- IBGE, Censo Demográfico 2022, tabela 4709: https://sidra.ibge.gov.br/tabela/4709

Os arquivos baixados da API SIDRA em 07/12/2026 estão na subpasta `dados/`, e o script `montar_serie.py` refaz a planilha a partir deles. A aba `notas` resume essas ressalvas dentro do próprio arquivo.

Se o objetivo for análise de tendência, me diga, e eu discuto com você as opções de tratamento (por exemplo, trabalhar só com os censos ou separar a série em períodos sem quebra).
