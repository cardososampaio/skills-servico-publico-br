# Resposta: total pago em outubro/2026 por elemento de despesa

## Por que os valores não batiam

O arquivo tem **2 linhas quebradas**. Nelas, o campo "Observação" contém um ponto e vírgula, que é o mesmo caractere usado como separador. Por isso essas linhas ficaram com **9 colunas em vez de 8**:

| Documento | Linha original (trecho) |
|---|---|
| 158000000012026OB8023 | `"PAGAMENTO NF 7023";"SALDO";"37";...;"41.355,19"` |
| 158000000012026OB8051 | `"PAGAMENTO NF 7051"; PARCELA FINAL;"30";...;"11.347,18"` |

Nessas duas linhas, cada coluna é deslocada uma posição para a direita. O "elemento" passa a ser "SALDO" ou "PARCELA FINAL", e o "valor" passa a ser o nome do elemento. Cada ferramenta lida com isso de um jeito: uma descarta a linha, outra soma zero, outra joga o valor numa categoria estranha. Por isso o Excel e o Python deram resultados diferentes. Só numa leitura sem correção, ficariam de fora R$ 41.355,19 do elemento 37 e R$ 11.347,18 do elemento 30.

Também conferi o resto do arquivo: 60 documentos, sem duplicatas, todos de outubro/2026, UG 158000, codificação Latin-1, decimal com vírgula.

## Correção aplicada

Juntei o pedaço da observação que tinha se separado ("PAGAMENTO NF 7023; SALDO" e "PAGAMENTO NF 7051; PARCELA FINAL"). Com isso todas as linhas ficaram com 8 colunas. O arquivo corrigido está em `pagamentos_ug_out2026_corrigido.csv` (UTF-8, todos os campos entre aspas) e o script que fez a correção e a soma está em `corrigir_e_somar.py`, ambos nesta pasta.

## Total pago em outubro/2026 por elemento

| Elemento | Docs | Pagamentos (R$) | Valores negativos (R$) | **Total líquido (R$)** |
|---|---|---|---|---|
| 30 – Material de Consumo | 20 | 260.377,26 | 0,00 | **260.377,26** |
| 37 – Locação de Mão-de-Obra | 20 | 377.636,50 | -42.933,24 | **334.703,26** |
| 39 – Outros Serviços de Terceiros – PJ | 20 | 427.116,72 | 0,00 | **427.116,72** |
| **Total** | **60** | **1.065.130,48** | **-42.933,24** | **1.022.197,24** |

**Sobre os negativos:** há dois lançamentos negativos no elemento 37: OB8017 (-15.994,12, em 18/10) e OB8044 (-26.939,12, em 17/10). Parto da premissa de que são estornos ou cancelamentos de pagamento, e por isso os mantive no total líquido. Se o seu relatório usa só os pagamentos brutos, o elemento 37 fica em R$ 377.636,50 e o total em R$ 1.065.130,48. Diga qual critério usou.

**Dica para o Excel:** importe pelo menu *Dados > De Texto/CSV*, escolhendo origem "1252: Europeu Ocidental" e delimitador ";". Antes de somar, confira se alguma linha tem coluna a mais. Outra opção é usar direto o arquivo corrigido.
