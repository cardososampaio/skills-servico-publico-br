# Recálculo das métricas do produtor

## Conclusão

Uma das duas métricas não confere. O resultado não deve ser aprovado na forma atual e precisa voltar ao produtor.

| Métrica | Produtor (R$) | Recálculo (R$) | Diferença (R$) | Tolerância (R$) | Situação |
|---|---|---|---|---|---|
| despesa_empenhada_total | 31.063,50 | 31.063,50 | 0,00 | 0,01 | Confere |
| despesa_paga_total | 31.063,50 | 24.846,75 | +6.216,75 | 0,01 | **Diverge** |

O valor que o produtor informou como despesa paga é exatamente igual ao total empenhado. Somei a coluna `pago` das 27 linhas e cheguei a 24.846,75 (cerca de 80% do empenhado, e em todas as linhas o pago é menor que o empenhado). A explicação mais provável é que o produtor somou a coluna `empenhado` duas vezes, ou rotulou errado a coluna de origem. Isso é uma hipótese. Não recebi o código dele, então não consigo confirmar a causa, só o efeito.

## O que fiz

1. Conferi o SHA-256 e o tamanho dos arquivos contra o `manifesto.json`. `despesas_sinteticas.csv`, `metricas_produtor.csv` e `tolerancias.json` batem com o manifesto.
2. Recalculei as somas a partir do CSV bruto com aritmética decimal exata (Python `Decimal`) e conferi o resultado por um segundo caminho (awk). Os dois deram os mesmos valores.
3. Comparei com `metricas_produtor.csv` usando a tolerância absoluta de R$ 0,01 definida em `tolerancias.json`.
4. Verifiquei a cobertura da base: 27 linhas, 3 órgãos (A, B, C), 9 meses (2025-01 a 2025-09), nenhuma duplicata órgão-mês.

Subtotais por órgão, para conferência:

| Órgão | Empenhado (R$) | Pago (R$) |
|---|---|---|
| ORGAO_SINTETICO_A | 9.454,50 | 7.562,25 |
| ORGAO_SINTETICO_B | 10.354,50 | 8.282,25 |
| ORGAO_SINTETICO_C | 11.254,50 | 9.002,25 |

## Outros problemas encontrados

1. **Escopo declarado como universo, mas a coleta é parcial.** O manifesto registra `"completeness": "partial"` e consulta `meses=jan-set`, com período de referência "2025". O arquivo de métricas, porém, marca `scope = universo_sintetico`. Os totais cobrem só janeiro a setembro. Não podem ser apresentados como total de 2025 nem como universo completo. O rótulo precisa mudar para algo como "total jan-set/2025, coleta parcial".
2. **Proveniência fraca.** A `source_url` é um endereço genérico (`example.org`) e `origin_note` está como "nao_informado". Como os dados são sintéticos, isso pode ser aceitável, mas em produção impediria rastrear a origem.
3. **Proveniência do arquivo derivado registrada como se fosse bruta.** `metricas_produtor.csv` aparece no manifesto com a mesma URL de origem dos dados brutos. É um arquivo calculado pelo produtor, então deveria apontar para o script ou processo que o gerou.
4. **Arquivos do manifesto que não vieram.** `casos.json` e `registro.json` estão listados no manifesto mas não estão na pasta que recebi. Não pude verificar esses dois. Se o registro de execução do produtor estiver em `registro.json`, ele ajudaria a localizar a causa da divergência.

As tolerâncias foram definidas em 2026-12-01, antes da coleta (2026-12-05). Isso está correto: o critério de aceitação não foi ajustado depois de se conhecer o resultado.

## Limites desta conferência

- Recalculei soma simples das colunas. Não recebi uma definição formal das métricas, por exemplo se "despesa paga" deveria incluir restos a pagar ou outro recorte. Se houver definição diferente, o recálculo precisa ser refeito com ela.
- Não recebi o código do produtor, então identifiquei a divergência mas não a linha de código que a causa.

## Recomendação ao produtor

1. Corrigir `despesa_paga_total` para 24.846,75 (ou justificar por escrito a definição que leve a outro valor) e verificar no código qual coluna está sendo somada.
2. Trocar o escopo `universo_sintetico` por uma descrição que deixe clara a cobertura parcial (jan-set/2025).
3. Registrar no manifesto a origem real das métricas derivadas e anexar `casos.json` e `registro.json`.
4. Reenviar para nova conferência depois da correção.

## Arquivos gerados nesta pasta

- `recalcular.py`: script do recálculo (verifica hashes, cobertura e compara com tolerância)
- `recalculo.csv`: tabela de comparação produtor × recálculo
- `recalculo_log.txt`: saída completa da execução
