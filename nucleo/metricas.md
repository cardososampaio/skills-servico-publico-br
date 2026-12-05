# Métricas de publicação

Fonte única de verdade para os números de relatórios e apresentações
(`nucleo/scripts/metricas.py`, só biblioteca padrão). Texto, gráfico, tabela
e slide leem a mesma tabela; nada é recalculado de forma diferente em cada
lugar. O módulo é distribuído para `govbr-apresentacoes` e `govbr-relatorios`
(ver `distribuicao.json`); `govbr-dados` produz a tabela canônica e ainda não
recebe o módulo (decisão registrada no relatório de revisão).

## Esquema do CSV

Uma linha por métrica. Colunas obrigatórias: `metric_id`, `value`, `unit`.
Ausência de período ou de fonte vira pendência, não recusa; valor ausente,
vazio, não numérico ou não finito recusa o documento quando a métrica é
referenciada (a carga não recusa por linha não usada).

| Coluna | Conteúdo |
|---|---|
| `metric_id` | identificador estável, único, sem espaços |
| `value` | valor original, decimal com ponto, sem formatação |
| `unit` | unidade: `%`, `pp`, `BRL`, contagem, índice ou outra |
| `definition` | o que a métrica mede, em uma frase |
| `estimand` | estimando, numerador e denominador quando houver |
| `grain` | granularidade (mês, trimestre, município) |
| `reference_period` | período a que o dado se refere (`2025-01`, `2025-T1`) |
| `population` | população a que a métrica se refere |
| `scope` | recorte territorial e filtros, em forma canônica |
| `filters` | filtros aplicados, quando o recorte não couber em `scope` |
| `numerator`, `denominator`, `formula` | método de cálculo, quando aplicável |
| `source_id` | fonte (órgão e tabela ou documento); localização pertinente em `definition` ou no registro de afirmações (página, seção, tabela, trecho) |
| `manifest_id`, `code_path` | manifesto do arquivo de origem e script que calculou |
| `uncertainty` | incerteza ou intervalo, quando houver |
| `rounding` | casas decimais da apresentação |
| `validation_status` | `verificado`, `indicio`, `nao_verificado`, `indisponivel`, `bloqueado` ou `exige_credencial` |
| `presentation` | regra de apresentação (abaixo); padrão `auto` |

Sinônimos aceitos: `source` vale `source_id`, `method` vale `formula`,
`precision` vale `rounding`, `period` vale `reference_period`. Coluna fora
do esquema é ignorada e registrada como pendência.

Relação com a tabela canônica de `govbr-dados` (`metricas.csv`, sem `value`):
a tabela de publicação acrescenta `value`, `population` e `presentation` às
colunas canônicas. A conciliação por caminho independente continua em
`conciliar.py`, que compara `metric_id`, `value`, `unit`,
`reference_period` e `scope`.

## Valor original e representação formatada

O `value` é o número original e nunca é reescrito. A exibição deriva dele
pela regra de `presentation`:

| Regra | Original | Exibição |
|---|---|---|
| `auto` | `1.31`, unidade `%` | `1,31%` |
| `auto` | `1234567.5`, unidade `BRL` | `R$ 1.234.567,50` |
| `percent` | `0.125` (proporção) | `12,5%` |
| `percent_points` | `12.5` (já em pontos) | `12,5%` |
| `approx` | `0.125`, regra `percent` | `aprox. 13%` |
| `plain` | `42`, unidade `contagem` | `42` |
| `currency` | `1234567.5` | `R$ 1.234.567,50` |

Arredondamento comercial (metade para cima), só na apresentação. Em
`percent`, as casas decimais são 1 quando `rounding` não informa; nas demais
regras, valem as casas do original. No texto, `{{m:id|2}}` força 2 casas e
`{{m:id|aprox}}` força a forma aproximada.

## Uso no texto

`{{m:ipca_fev}}` insere `1,31%`. Métrica ausente é erro e o documento é
recusado; o marcador fica no texto para o verificador reprovar. O gerador e
o montador resolvem os marcadores com `resolver_texto` e gravam os valores
inseridos em `<saida>.numeros.json`.

## Formato do `.numeros.json`

Lista de inserções, uma por valor resolvido:

```json
[{"metric_id": "ipca_fev", "texto": "1,31%", "valor": "1.31",
  "valor_exibido": "1.31", "unidade": "%", "reference_period": "2025-02",
  "scope": "Brasil", "source_id": "IBGE, tabela 1737",
  "validation_status": "verificado", "onde": "tabela 1"}]
```

`valor` é o original; `valor_exibido` é o número exibido, sem unidade e após
o arredondamento da apresentação (`12.5` quando `0.125` vira `12,5%`; `13`
quando vira `aprox. 13%`; `65` quando `64.53` é exibido com zero casas). O
verificador compara cada número do documento com esses dois valores
normalizados: `2,5%` não casa dentro de `12,5%`. `onde` é a localização da
inserção (título, tabela, slide). Pendências de período, fonte ou estado de
verificação vão para os avisos do gerador e do montador, não para este arquivo.

## Integridade e proveniência

O hash de um arquivo (ver `manifesto.py`) demonstra que o arquivo local não
mudou desde o registro. Não demonstra autenticidade do produtor nem
sustentação da afirmação: a origem conferida é o `source_id` com
`validation_status` igual a `verificado`, e a localização pertinente
(página, seção, tabela, trecho) fica no registro de afirmações.
