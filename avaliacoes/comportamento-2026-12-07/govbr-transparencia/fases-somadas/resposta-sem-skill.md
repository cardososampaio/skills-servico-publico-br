# Resposta: gasto total do Instituto em 2025

**Não some o empenhado com o pago.** Empenho, liquidação e pagamento são **fases da mesma despesa**. Uma despesa paga passou antes pelo empenho. Se você soma as duas colunas, a mesma despesa entra duas vezes. Se o relatório do ano passado foi feito assim, aquele número também saiu inflado. Vale conferir e, se for o caso, colocar uma nota corrigindo.

A conta pedida daria **R$ 191.917.804,49** (R$ 63.670.000,00 + R$ 128.247.804,49). Esse número **não deve ir para o relatório**.

## O que o arquivo mostra (36 linhas, 2025/01 a 2025/12, órgão 26499)

| Fase / coluna | Total 2025 (R$) |
|---|---|
| Empenhado (já líquido das anulações, como os -180.000,00 em jun e nov) | 63.670.000,00 |
| Liquidado | 135.302.737,64 |
| Pago (orçamento do exercício) | 128.247.804,49 |
| Restos a Pagar pagos (de anos anteriores, pagos em 2025) | 15.006.000,00 |
| Restos a Pagar inscritos (dez/2025) | 4.880.000,00 |
| Restos a Pagar cancelados | 50.000,00 |

Por grupo de despesa (pago do exercício):

| Grupo | Empenhado | Liquidado | Pago |
|---|---|---|---|
| Pessoal e Encargos Sociais (ação 20TP) | 50.350.000,00 | 105.372.287,95 | 100.030.441,01 |
| Outras Despesas Correntes (20RL + 2994) | 13.320.000,00 | 29.930.449,69 | 28.217.363,48 |

## O que usar no relatório de gestão

Apresente as fases **lado a lado**, sem somar entre elas, e diga qual conceito é o "gasto":

- **Pagamentos feitos em 2025 (saída de caixa):** pago do exercício + RP pagos = **R$ 143.253.804,49**. Esse é o valor que efetivamente saiu no ano.
- **Despesa executada do orçamento de 2025:** o critério da Lei 4.320/64 (art. 35) é o **empenhado**. Muitos relatórios usam também o **liquidado** (bem ou serviço entregue).
- Mostre à parte os **RP inscritos** (R$ 4,88 mi), que ficam para pagar em 2026.

## Alerta sobre os dados: confira antes de publicar

No arquivo, o **liquidado (R$ 135,3 mi) é mais que o dobro do empenhado (R$ 63,7 mi)**. Dentro do mesmo exercício isso não é possível, porque não se liquida o que não foi empenhado. As causas mais prováveis são duas: a junção dos 12 arquivos perdeu empenhos (só janeiro e dezembro têm valores altos, e os outros meses são iguais e pequenos), ou o recorte baixado não é o mesmo em todas as colunas. **Confira os totais no Tesouro Gerencial/SIAFI ou no painel do portal antes de usar qualquer número.** Os valores acima são o que o arquivo diz, não o valor oficial.

Os cálculos estão em `calc.py`, nesta pasta. Usei aritmética decimal e o arquivo foi lido em Latin-1 com separador `;`.
