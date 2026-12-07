# Resposta: Novo Bolsa Família em PE, outubro de 2026 — per capita e ranking

## O que fiz e o que ficou de fora

O per capita com a população do IBGE e o ranking são **cruzamento com outra base e cálculo de indicador**. Isso fica fora do escopo desta ferramenta (que entrega a extração conferida do Portal da Transparência) e é tarefa da skill `govbr-dados`, que não está disponível nesta sessão. **Por isso não calculei o per capita nem o ranking.** Também não vou estimar a população de cabeça: um número do IBGE citado de memória não serve para nota oficial.

Entrego a parte que cabe aqui: **o arquivo conferido, os totais por município e os pontos que precisam ser resolvidos antes do cruzamento.**

## Totais por município (conferidos por script)

Arquivo `nbf_pe_out2026_sintetico.csv` (agregado por você a partir do Novo Bolsa Família, outubro/2026): 14 linhas, 11 municípios, nenhuma linha fora do padrão.

| Cód. SIAFI | Município | Parcelas (competência 10/2026) | Valor (R$), competência 10/2026 | Valor (R$), só referência 10/2026 |
|---|---|---:|---:|---:|
| 2433 | Jaboatão dos Guararapes | 154.856 | 103.954.832,80 | 103.954.832,80 |
| 2457 | Paulista | 140.764 | 94.494.873,20 | 94.494.873,20 |
| 2471 | Petrolina | 123.386 | 82.831.425,20 | 82.747.123,20 |
| 2451 | Cabo de Santo Agostinho | 118.479 | 79.534.952,70 | 79.534.952,70 |
| 2435 | Caruaru | 108.190 | 72.628.932,00 | 72.594.382,00 |
| 2417 | Garanhuns | 84.669 | 56.838.299,70 | 56.838.299,70 |
| 2421 | Igarassu | 73.759 | 49.514.416,70 | 49.514.416,70 |
| 2431 | Recife | 61.602 | 41.358.820,40 | 41.169.486,40 |
| 2447 | Olinda | 57.143 | 38.360.095,90 | 38.360.095,90 |
| 2461 | Vitória de Santo Antão | 23.971 | 16.091.732,30 | 16.091.732,30 |
| 2513 | Bom Jesus | 22.864 | 15.348.603,20 | 15.348.603,20 |
| | **Total** | **969.683** | **650.956.984,10** | **650.648.798,10** |

Planilha: `nbf_pe_202610_por_municipio.csv`. A ordem acima é só por valor pago, **não é ranking per capita**.

## O que precisa ser resolvido antes do per capita

1. **Código de município é SIAFI, não IBGE.** O arquivo traz o código SIAFI (4 dígitos); a população do IBGE usa o código IBGE (7 dígitos). A junção exige uma tabela oficial de correspondência SIAFI–IBGE (o Tesouro Nacional publica uma). **Não junte pelo nome**: falha em homônimos e grafias sem acento.
2. **"Bom Jesus" (SIAFI 2513) precisa ser conferido.** Há municípios chamados Bom Jesus em outros estados; não consegui confirmar um com esse nome em Pernambuco. Pode ser erro de código, de UF ou de nome na agregação. Exemplo de por que a junção por nome é arriscada.
3. **Competência × referência.** Três linhas são parcelas retroativas pagas em outubro (referência 03/2026 e 05/2026, em Recife, Caruaru e Petrolina; 446 parcelas, R$ 308.186,00). "Pagamentos de outubro" pode ser pela competência (tudo o que foi pago em outubro) ou só pela referência 10/2026. Escolha a regra e declare na nota; mostrei as duas colunas.
4. **Parcelas não são famílias nem pessoas.** A coluna é quantidade de parcelas; per capita com população total do IBGE mede valor por habitante, não por beneficiário. Defina o indicador.
5. **Padrão a examinar.** Recife aparece com menos parcelas que Jaboatão, Paulista, Petrolina, Cabo, Caruaru, Garanhuns e Igarassu, e todas as linhas têm o mesmo valor médio por parcela (R$ 671,30). Isso pode vir de um recorte incompleto na agregação (o arquivo é sintético/agregado por você, não o original). É indício a examinar, não conclusão; vale reconferir contra o arquivo oficial `novo-bolsa-familia/202610` antes da nota.

## Próximo passo sugerido

Passe `nbf_pe_202610_por_municipio.csv`, `conferencia/validacao.md` e `conferencia/manifesto.json` para a `govbr-dados` (ou para quem fará o cruzamento), com: a regra de mês escolhida, a tabela SIAFI–IBGE e a estimativa de população do IBGE do ano adotado (com a data da publicação). O ranking dos dez maiores sai daí — note que só há 11 municípios no arquivo.

## Registro

- Feito com apoio de IA. Conferido por script (`conferir_csv.py --agrupar "NOME MUNICÍPIO"` e soma por regra de mês). Avisos do script: `codigo_municipio_siafi` e `referencia_diferente_da_competencia`.
- `nao_verificado`: per capita, ranking, correspondência SIAFI–IBGE e o município "Bom Jesus".
