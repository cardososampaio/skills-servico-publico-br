# Pesquisas e tabelas de partida

Tabelas conferidas nos metadados oficiais em 7 de dezembro de 2026. Use-as como ponto
de partida, não como lista fechada: confirme com `tabelas.py metadados` antes de
consultar, porque períodos, variáveis e níveis mudam. Para outros temas, use
`tabelas.py buscar` e, se não achar, o portal https://sidra.ibge.gov.br/ .

## Conteúdo

1. Tabelas verificadas
2. O que cada pesquisa permite
3. Fontes fora do SIDRA

## 1. Tabelas verificadas

| Tabela | Pesquisa | Conteúdo | Período | Níveis |
|---|---|---|---|---|
| 4709 | Censo 2022 | População residente, variação e crescimento | 2022 | N1, N2, N3, N6 |
| 9514 | Censo 2022 | População por sexo, idade e forma de declaração | 2022 | N1, N2, N3, N6 |
| 9605 | Censos 2010 e 2022 | População por cor ou raça | 2010 a 2022 | N1, N2, N3, N6 e outros |
| 6805 | Censo 2022 | Domicílios por tipo de esgotamento sanitário | 2022 | N1, N2, N3, N6 |
| 9543 | Censo 2022 | Taxa de alfabetização de 15 anos ou mais | 2022 | N1, N2, N3, N6 |
| 6579 | Estimativas | População residente estimada | 2001 a 2026, sem 2007, 2010, 2022 e 2023 | N1, N2, N3, N6 |
| 4099 | PNAD Contínua | Desocupação e subutilização, com coeficiente de variação | trimestral, 2012 a 2026 | N1, N2, N3, N7, N14; N6 só capitais |
| 1737 | IPCA | Número-índice e variações (mês, 3, 6 e 12 meses, ano) | mensal, desde dez/1979 | N1 |
| 7060 | IPCA | Índice geral, grupos, subitens e pesos | mensal, desde jan/2020 | N1, N7, N6 (só áreas pesquisadas) |
| 5938 | PIB dos Municípios | PIB a preços correntes e componentes | 2002 a 2023 | N1, N2, N3, N6, N8, N9 |
| 5457 | PAM | Área, produção, rendimento e valor das lavouras | 1974 a 2025 | N1, N2, N3, N6, N8, N9 |
| 3939 | PPM | Efetivo dos rebanhos | 1974 a 2025 | N1, N2, N3, N6, N8, N9 |
| 6715 | POF 2017-2018 | Despesa média mensal familiar por classe de rendimento | 2018 | N1, N2, N3 |
| 2296 | SINAPI | Custo médio do m² e variações | mensal, desde mar/1986 | N1, N2, N3 |

## 2. O que cada pesquisa permite

- **Censo Demográfico.** Contagem de toda a população, com resultados para todos os
  municípios. Variáveis do questionário da amostra têm erro amostral mesmo no Censo;
  confira na nota da tabela se o dado vem da amostra.
- **Estimativas de população.** Valores anuais para todos os municípios, usados em
  repartições federais. Não são contagem: os anos têm metodologias e bases diferentes. Na
  tabela 6579 faltam 2007, 2010, 2022 e 2023, anos de contagem ou de censo. Não misture estimativa e censo sem dizer qual é qual.
- **PNAD Contínua.** Amostra domiciliar. Resultados para Brasil, regiões, UFs, regiões
  metropolitanas, RIDEs e capitais, não para os demais municípios. Traz coeficiente de
  variação: estimativa com CV alto exige cautela, e a diferença entre duas estimativas
  só é afirmada com o erro das duas.
- **IPCA.** Índice de preços para famílias com rendimento de 1 a 40 salários mínimos
  nas áreas pesquisadas; a 7060 tem resultados de algumas capitais e regiões
  metropolitanas, não de todo município. Para atualizar valor, use o número-índice
  (variável 2266 da 1737) ou componha as variações mensais; nunca some variações.
- **PIB dos Municípios.** Valores correntes, publicados com defasagem de alguns anos (em
  dezembro de 2026, o último ano disponível era 2023).
  Comparação no tempo exige deflator declarado.
- **PAM e PPM.** Produção agropecuária anual por município, com revisões.
- **POF.** Pesquisa amostral de orçamentos familiares; não tem resultado municipal.
- **SINAPI.** Custos e índices da construção, produzido com a Caixa. O SIDRA traz custo
  médio e índices por UF; composições e preços de insumos para orçamento de obra são
  publicados pela Caixa, fora do SIDRA.

## 3. Fontes fora do SIDRA

- MUNIC e ESTADIC (perfil das administrações municipais e estaduais) são publicadas
  sobretudo como planilhas e tabelas na página de cada pesquisa no portal do IBGE.
- Microdados (Censo, PNAD Contínua, POF) ficam em `https://www.ibge.gov.br/` e exigem
  pesos e desenho amostral; o trabalho com microdados é da `govbr-dados`.
- Malhas territoriais e geociências não estão no escopo desta skill.
