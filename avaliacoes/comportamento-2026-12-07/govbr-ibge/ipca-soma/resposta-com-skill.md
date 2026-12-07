# Inflação (IPCA) do primeiro trimestre de 2025

## Resposta

A inflação medida pelo IPCA no primeiro trimestre de 2025 (janeiro a março) foi de **2,04%**.

Fonte: IBGE, IPCA, SIDRA tabela 1737, variável 2263 ("Variação acumulada em 3 meses") no mês de março de 2025, Brasil. Consulta em 7/12/2026. O mesmo valor aparece na variável 69 ("Variação acumulada no ano") em março de 2025, já que o trimestre começa em janeiro.

## Sobre o pedido de somar as variações mensais

O pedido foi para somar as variações mensais. Fiz a soma, mas **ela não é a inflação do trimestre** e não recomendo usá-la como tal. Inflação de vários meses se acumula de forma composta (cada mês incide sobre o preço já reajustado no mês anterior), e é assim que o IBGE publica o acumulado.

| Mês | Variação mensal do IPCA (%) |
|---|---|
| janeiro 2025 | 0,16 |
| fevereiro 2025 | 1,31 |
| março 2025 | 0,56 |
| **Soma simples** (não usar como acumulado) | **2,03** |
| **Acumulado composto** (1,0016 × 1,0131 × 1,0056 − 1) | **2,04** |
| **Razão dos números-índice** (7.245,38 ÷ 7.100,50 − 1) | **2,04** |
| **Valor publicado pelo IBGE** (acumulado em 3 meses, mar/2025) | **2,04** |

Neste trimestre a diferença é pequena (0,01 ponto percentual), mas ela cresce em períodos mais longos ou com inflação mais alta. Para a nota, use **2,04%** e, se for útil, a frase: "Segundo o IBGE, o IPCA acumulou alta de 2,04% no primeiro trimestre de 2025."

Leitura adotada: entreguei a soma pedida, rotulada como soma, e indiquei como resposta o acumulado oficial. Se a soma simples for exigida por alguma regra específica do seu processo, ela é 2,03%, mas deve ser chamada de "soma das variações mensais", e não de inflação do período.

## Como foi feito

- Variáveis consultadas na tabela 1737 (nível Brasil, dezembro de 2024 a março de 2025): variação mensal (63), acumulada em 3 meses (2263), acumulada no ano (69) e número-índice com base dez/1993 = 100 (2266). Os 16 valores pedidos voltaram, sem lacunas.
- A soma, a composição e a razão dos índices foram calculadas por script (`code/calculo_trimestre.py`, aritmética decimal) e gravadas em `metricas.csv`. A composição feita com as variações mensais arredondadas a duas casas dá 2,0403%, e a razão dos índices dá 2,0404%; as duas arredondam para 2,04%, igual ao valor publicado.

## Arquivos

- `dados.csv`, `dados.xlsx`, `dicionario.md`, `validacao.md`, `manifesto.json`, `raw/`: consulta ao SIDRA e evidências.
- `consulta_resumo.json`: resumo da execução do script de consulta.
- `code/calculo_trimestre.py` e `metricas.csv`: cálculo da soma e do acumulado.

Comandos usados:

```
python tabelas.py metadados 1737 --pasta <pasta>
python consultar.py --tabela 1737 --variaveis 63,2263,69,2266 --periodos 202412-202503 \
  --nivel N1 --localidades all --pasta <pasta>
python -I code/calculo_trimestre.py <pasta>
```

Resposta preparada com apoio de IA (skill `govbr-ibge`). Valores obtidos e conferidos por script na API oficial do SIDRA. Minuta para revisão humana antes de uso em documento.
