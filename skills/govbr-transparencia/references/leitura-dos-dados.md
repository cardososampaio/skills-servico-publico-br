# Leitura dos dados

Erros de interpretação observados nos arquivos e na API em 7 de dezembro de 2026. As
regras gerais estão em [Semântica de despesa](semantica-despesa.md).

## Despesa: qual arquivo responde a qual pergunta

| Pergunta | Fonte | Cuidado |
|---|---|---|
| Quanto o órgão empenhou, liquidou ou pagou no ano | `despesas-execucao` (soma dos 12 meses) ou API `despesas/por-orgao` | Estágios em colunas separadas |
| Quais documentos foram emitidos num dia | `despesas` (diário) | Documento a documento, com retenções e extraorçamentário |
| Quanto um favorecido recebeu | `despesas-favorecidos` ou API `documentos-por-favorecido` | Retenções (DARF) não são pagamento à empresa |

## Estágios

- Empenhado, liquidado e pago são o mesmo gasto em fases. Nunca some entre si.
  "Gasto" sem qualificação: pergunte qual estágio ou entregue os três separados.
- Em `despesas-execucao`, cada linha é o movimento do mês. Negativos são anulações e
  estornos: ficam na soma. Em 2026-11 houve 8.988 linhas com empenhado negativo.
- Restos a pagar pagos são despesa de exercícios anteriores paga no período. Não somam
  ao pago do exercício sem regra declarada. Restos a pagar inscritos e cancelados
  também são colunas próprias.
- No arquivo diário, `Despesas_Liquidacao.csv` não tem valor; o valor liquidado por
  empenho está em `Liquidacao_EmpenhosImpactados.csv`. O pago por empenho está em
  `Pagamento_EmpenhosImpactados.csv`, com restos a pagar à parte.
- No arquivo diário de pagamento, a coluna `Extraorçamentário` marca movimentos fora do
  orçamento. Em 27/11/2026, 1.073 ordens bancárias extraorçamentárias somavam
  R$ -18,9 bilhões e levavam a soma do arquivo a R$ -5,3 bilhões. Separe antes de somar.
- Valor em moeda estrangeira: use a coluna `Convertido pra R$`. `Valor Original do
  Empenho` fica na moeda do empenho (303 empenhos em moeda estrangeira em 27/11/2026) e
  valor unitário não é total; o script não soma essas colunas nem a taxa de conversão.

## Sanções

- O arquivo do CEIS é o retrato do cadastro no dia e traz sanções encerradas. Em
  7/12/2026, de 23.578 registros, 564 tinham data final anterior ao dia e 2.043 não
  tinham data final.
- Situação na data de referência: início futuro é sanção que ainda não vale; data final
  anterior é encerrada; sem data final, vale por prazo indeterminado quando a categoria
  diz "sem prazo determinado" e fica a conferir nos demais casos.
- No CNEP, multa, publicação extraordinária e perdimento de bens não têm data final
  (1.817 de 1.876 registros em 7/12/2026): são registro sem vigência, não impedimento.
- Sanção vigente só em outro estabelecimento da mesma raiz de CNPJ não é do fornecedor
  pedido, mas pode alcançá-lo: vai à revisão jurídica.
- Para data passada, o arquivo de hoje não basta: sanções encerradas saem do cadastro.
- Abrangência (campo `ABRAGÊNCIA DA SANÇÃO`, grafia do arquivo): "Todas as Esferas em
  todos os Poderes", "Em todos os Poderes da Esfera do órgão sancionador", "Na Esfera e
  no Poder do órgão sancionador", "No órgão sancionador", "Em outro órgão" ou
  "Sem Informação" (9.956 registros em 7/12/2026). O alcance para o órgão contratante
  depende da abrangência, da esfera e da norma: revisão jurídica.
- CEIS e CNEP têm finalidades diferentes; consulte os dois e diga quais foram vistos.
- A ausência no arquivo só vale para aquele cadastro, aquela data e arquivo completo.
- O CEIS traz CPF sem máscara de pessoas físicas sancionadas (8.960 em 7/12/2026): dado
  pessoal, mesmo público. Leve à conversa só os códigos pedidos.

## Benefícios sociais

- Novo Bolsa Família, BPC e similares são por beneficiário, com nome e NIS. Dado
  pessoal: processe por script e leve agregados.
- O código de município do Novo Bolsa Família é o do SIAFI (4 dígitos), não o do IBGE
  (7 dígitos). Juntar com população do IBGE exige tabela de correspondência; junção por
  nome falha em homônimos e grafias sem acento.
- Mês de competência (pagamento) e mês de referência diferem em parcelas retroativas.
  "Pagamentos de outubro" pode ser um ou outro: defina antes de somar.
- CPF aparece mascarado (`***.360.413-**`) ou vazio; não reidentifique.

## Códigos

- Órgão: código SIAFI na despesa e código SIAPE em pessoal são sistemas diferentes.
  Órgão superior, órgão e unidade gestora são níveis distintos: some no nível pedido.
- Município: SIAFI nos benefícios; IBGE em outras consultas (`codigoIbge` na API).
- CNPJ: 14 dígitos; os 8 primeiros (raiz) identificam a empresa e todos os
  estabelecimentos. Códigos com 7 ou 9 dígitos aparecem no cadastro de sanções:
  compare também com zeros à esquerda.

## Datas e atualização

- Arquivo diário de despesa traz os documentos emitidos naquele dia; não é o acumulado.
- O arquivo de notas fiscais do mês corrente já existia em 7/12/2026, antes do fim do mês: trate como parcial.
- A API responde `dataReferencia` nas sanções: a data do retrato consultado.
