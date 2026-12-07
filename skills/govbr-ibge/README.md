# govbr-ibge

> **Em fase de testes.** Observe as regras de uso de IA do seu órgão e revise tudo antes de usar.
> Não sabe instalar? [Veja o tutorial para iniciantes](../../README.md#tutorial-para-iniciantes).

Encontra, consulta e valida tabelas oficiais do IBGE no SIDRA: Censo, estimativas de população,
PNAD Contínua, IPCA, PIB dos municípios, produção agropecuária e outras pesquisas. Confere, antes
de prometer o número, se a tabela tem dado para o município, a UF ou o período pedido.

As instruções que o agente segue estão em [SKILL.md](SKILL.md).

## Quando usar

- Obter população, desocupação, inflação, PIB ou produção com tabela, período e data da consulta.
- Saber se um indicador existe por município antes de montar uma nota ou um painel.
- Preparar uma série oficial para a `govbr-dados` cruzar e calcular.

Para cruzar com outras bases, deflacionar ou calcular indicadores, use `govbr-dados`.

## Exemplos de pedido

- "Qual a população de cada município de Pernambuco no Censo 2022 e na estimativa mais recente?"
- "Quero a taxa de desocupação da PNAD Contínua para os municípios do Agreste."
- "Qual foi o IPCA acumulado no primeiro trimestre de 2025?"
- "Monte a série de população estimada de todos os municípios desde 2001."

## Como trabalha

1. Encontra a tabela no catálogo do IBGE e lê os metadados: variáveis, unidades, níveis e períodos.
2. Confere quais localidades têm dado na tabela. A PNAD Contínua, por exemplo, só tem capitais.
3. Converte nomes de municípios em códigos e pede a UF quando o nome existe em mais de um estado.
4. Consulta o SIDRA em lotes abaixo do limite de 100 mil valores e confere se tudo voltou.
5. Entrega os dados com dicionário, validação e manifesto, e declara cada lacuna.

## Scripts

Execute a partir da pasta `scripts/`. Só usam a biblioteca padrão do Python (openpyxl, se
instalado, gera também a planilha). Precisam de rede para `servicodados.ibge.gov.br` e
`apisidra.ibge.gov.br`.

| Script | Para quê |
|---|---|
| `tabelas.py` | Buscar tabelas, ler metadados e conferir cobertura territorial |
| `localidades.py` | Resolver nomes de municípios em códigos e contar municípios |
| `consultar.py` | Consultar valores com validação prévia, lotes e conferência de cobertura |
| `manifesto.py` | Conferir os arquivos gravados pela consulta |

```
python tabelas.py localidades 4099 N6 --codigos 2611606,2604106 --pasta projeto
python consultar.py --tabela 6579 --variaveis 9324 --periodos last --nivel N6 --localidades "in N3 26" --pasta projeto
```

Lacuna não vira zero: só o sinal `-` do IBGE é zero. Dado não disponível (`...`), omitido por
sigilo (`x`) ou localidade sem cobertura aparecem como lacuna e deixam a consulta parcial.

## O que você recebe

O número com unidade, período, território, tabela e data da consulta, ou a lacuna com o motivo e o
recorte mais próximo publicado. Para séries: `dados.csv`, `dados.xlsx`, `dicionario.md`,
`validacao.md`, `manifesto.json` e as respostas brutas em `raw/`.

## Conteúdo da pasta

- `references/`: APIs, tabelas de partida, território, interpretação, comandos, proveniência e governança.
- `scripts/` e `tests/`: código e testes (com respostas gravadas das APIs, sem rede).
- `evals/`: casos de avaliação de comportamento e registro das execuções.
