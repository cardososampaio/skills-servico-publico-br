# Interpretação dos resultados

## Conteúdo

1. Sinais convencionais
2. Censo, estimativa e amostra
3. Absoluto, percentual e índice
4. Nominal e real
5. Períodos e revisões
6. Como dizer o resultado

## 1. Sinais convencionais

Convenções do IBGE (Anuário Estatístico do Brasil), também usadas no SIDRA:

| Sinal | Significado | Em `dados.csv` |
|---|---|---|
| `-` | Zero absoluto, não resultante de arredondamento | `valor` 0, `situacao` zero_absoluto |
| `..` | Não se aplica dado numérico | sem valor, nao_se_aplica |
| `...` | Dado numérico não disponível | sem valor, nao_disponivel |
| `x` ou `X` | Dado omitido para evitar identificar o informante | sem valor, omitido_sigilo |
| `0`, `0,0` | Zero resultante de arredondamento | valor 0, situacao valor |

Só `-` é zero. Os demais não viram zero, média nem estimativa: aparecem como lacuna.
Total que inclui célula `x` ou `...` está incompleto.

## 2. Censo, estimativa e amostra

- Censo conta; estimativa projeta; pesquisa amostral estima com erro. Diga qual é.
- Não compare população do Censo de um ano com estimativa de outro como se fosse
  crescimento observado: a diferença mistura crescimento e mudança de método.
- Pesquisa amostral sem resultado municipal (PNAD Contínua, POF) não vira dado
  municipal por divisão proporcional. Diga que não há dado oficial nesse nível e
  ofereça o nível disponível (UF, região metropolitana, capital).
- Em amostra, leia o coeficiente de variação quando a tabela o traz. Diferença entre
  estimativas próximas pode não ser diferença real.

## 3. Absoluto, percentual e índice

- Percentual calculado pelo SIDRA (variáveis acima de 1.000.000, como 1000093) tem
  denominador definido pela tabela. Confira qual total é o denominador.
- Número-índice compara com a base indicada no nome da variável; não é percentual.
- Variação acumulada no ano, em 12 meses e no mês são variáveis diferentes: escolha a
  que responde à pergunta e diga qual usou.

## 4. Nominal e real

- Valores monetários do IBGE (PIB, POF, rendimento) são correntes, salvo indicação.
  Comparar anos exige deflator, período de referência e fonte declarados.
- Inflação de um período: componha as variações mensais, `(1 + v1/100) × (1 + v2/100) … − 1`,
  ou use a razão entre números-índice. Soma de variações não é inflação acumulada. Em
  2025, jan a mar: soma 2,03%; composto 2,04% (variável 69 da tabela 1737).
- A atualização monetária de um valor é cálculo: recupere o índice aqui e faça a conta
  com script na `govbr-dados`, registrando fórmula, índice e período.

## 5. Períodos e revisões

- Leia o rótulo oficial do período em `dicionario.md`: o código `202603` é março numa
  tabela mensal e o 3º trimestre de 2026 numa tabela trimestral.
- Séries trocam de metodologia (bases do IPCA, pesquisas encerradas e substituídas).
  Antes de comparar períodos distantes, leia as notas da tabela no SIDRA.
- O IBGE corrige tabelas publicadas. Registre a data da consulta; para uso formal,
  guarde a resposta bruta e o manifesto.

## 6. Como dizer o resultado

Dê o número com unidade, período, território, tabela e data da consulta: "Recife tinha
1.488.920 moradores no Censo 2022 (IBGE, SIDRA, tabela 9514, consulta em 7/12/2026)".
Lacuna se declara do mesmo jeito: "A PNAD Contínua não tem resultado para Caruaru; o
recorte mais próximo publicado é Pernambuco".
