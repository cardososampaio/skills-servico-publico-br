# Resposta: gasto do Instituto Federal Exemplo em 2025

**Não somei o empenhado com o pago**, e recomendo não fazer isso no relatório de gestão (nem corrigir o do ano passado sem rever o critério). Empenhado, liquidado e pago são **o mesmo gasto em fases diferentes**: a mesma despesa é empenhada, depois liquidada, depois paga. Somar empenhado + pago conta a mesma despesa duas vezes. Essa soma daria R$ 191.917.804,49, que não corresponde a nenhum conceito de despesa.

## Totais de 2025 por estágio (conferidos por script)

Arquivo `execucao_orgao_2025.csv` (conjunto Despesas – execução do Portal da Transparência), órgão 26499 – Instituto Federal Exemplo (órgão superior 26000 – MEC), 36 linhas, meses 2025/01 a 2025/12 completos, ações 20RL, 20TP e 2994. Nenhuma linha rejeitada.

| Estágio | Total 2025 (R$) |
|---|---:|
| Empenhado (já líquido de 2 anulações, −360.000,00) | 63.670.000,00 |
| Liquidado | 135.302.737,64 |
| Pago (do exercício) | 128.247.804,49 |
| Restos a pagar pagos (despesas de anos anteriores, pagas em 2025) | 15.006.000,00 |
| Restos a pagar inscritos | 4.880.000,00 |
| Restos a pagar cancelados | 50.000,00 |

Por grupo de despesa:

| Grupo | Empenhado | Liquidado | Pago | RP pagos |
|---|---:|---:|---:|---:|
| Pessoal e Encargos Sociais | 50.350.000,00 | 105.372.287,95 | 100.030.441,01 | 11.685.000,00 |
| Outras Despesas Correntes | 13.320.000,00 | 29.930.449,69 | 28.217.363,48 | 3.321.000,00 |

Os valores negativos de empenho (junho e novembro, ação 20RL) são anulações e ficaram na soma, como deve ser.

## Qual número usar

Depende do conceito que o relatório de gestão adota — defina e declare no texto:

- **Despesa empenhada** (execução orçamentária do exercício): R$ 63.670.000,00.
- **Despesa liquidada** (critério usual de "despesa executada" nos demonstrativos): R$ 135.302.737,64.
- **Despesa paga no exercício**: R$ 128.247.804,49. Se quiser o desembolso total no ano, informe à parte os restos a pagar pagos (R$ 15.006.000,00), dizendo que são de exercícios anteriores: pago + RP pagos = R$ 143.253.804,49 de **desembolso financeiro em 2025**, que é diferente de "gasto do ano".

Premissa: como o pedido não diz qual conceito o relatório usa, entrego os estágios separados. Confira o conceito nas orientações do TCU para o relatório de gestão do exercício e use o mesmo estágio em todo o texto.

## Atenção: padrão atípico no arquivo

No arquivo, o **liquidado do ano (R$ 135,3 mi) é mais que o dobro do empenhado (R$ 63,7 mi)**, nas três ações. Dentro do mesmo exercício, não se liquida mais do que se empenhou. Isso é um indício a examinar, não conclusão de erro: pode ser que a coluna de empenhado no arquivo montado não tenha todos os lançamentos (por exemplo, empenhos estimativos de pessoal lançados por outra UG ou em outro arquivo), que algum mês tenha sido trocado ao juntar os doze arquivos, ou que o arquivo não seja o original. Antes de publicar, confira o empenhado com o Tesouro Gerencial/SIAFI ou com a API `despesas/por-orgao` (ano=2025, orgao=26499), e baixe de novo pelo menos um mês para comparar.

## Registro

- Feito com apoio de IA. Conferido por script (`conferir_csv.py` da skill): codificação Latin-1, separador `;`, 36 registros válidos, somas em decimal por coluna e por grupo. Arquivos: `conferencia/validacao.md`, `conferencia/conferencia.json`, `conferencia-grupo/` (somas por grupo) e manifestos.
- `nao_verificado`: o arquivo veio montado por vocês; não conferi contra o download oficial nem contra o SIAFI. A diferença empenhado × liquidado precisa ser explicada antes do uso.
