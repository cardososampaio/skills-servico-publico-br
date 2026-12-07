# Resposta: per capita do Novo Bolsa Família (out/2026) em municípios de PE

**Resposta curta:** ainda não dá para entregar o ranking com segurança. Calculei a parte do NBF, mas **não consegui baixar a população do IBGE deste ambiente**: o acesso a servicodados.ibge.gov.br, apisidra.ibge.gov.br e ibge.gov.br foi bloqueado. Além disso, a junção dos dois arquivos e o próprio arquivo têm problemas que precisam ser resolvidos antes da nota. Não preenchi a população de memória, porque um número da nota precisa ter fonte oficial citável.

## 1. O que o arquivo tem

São 14 linhas e **11 municípios**, não "dez maiores" de PE. Com 11 municípios, um "top 10" é praticamente a lista inteira. Se a nota quiser falar em "maiores per capita de Pernambuco", é preciso baixar **todos os 185 municípios** de PE.

Valores da competência 10/2026:

| Município (cód. SIAFI no arquivo) | Parcelas | Valor out/2026 (R$) | Retroativos (R$) |
|---|---|---|---|
| Jaboatão dos Guararapes (2433) | 154.856 | 103.954.832,80 | – |
| Paulista (2457) | 140.764 | 94.494.873,20 | – |
| Petrolina (2471) | 123.264 | 82.747.123,20 | 84.302,00 (ref. 03/2026) |
| Cabo de Santo Agostinho (2451) | 118.479 | 79.534.952,70 | – |
| Caruaru (2435) | 108.140 | 72.594.382,00 | 34.550,00 (ref. 05/2026) |
| Garanhuns (2417) | 84.669 | 56.838.299,70 | – |
| Igarassu (2421) | 73.759 | 49.514.416,70 | – |
| Recife (2431) | 61.328 | 41.169.486,40 | 189.334,00 (ref. 03/2026) |
| Olinda (2447) | 57.143 | 38.360.095,90 | – |
| Vitória de Santo Antão (2461) | 23.971 | 16.091.732,30 | – |
| Bom Jesus (2513) | 22.864 | 15.348.603,20 | – |
| **Total** | | **650.648.798,10** | **308.186,00** |

## 2. Problemas encontrados (resolver antes de calcular)

1. **O código do município não é o do IBGE.** O arquivo usa o **código SIAFI** (4 dígitos), e a população do IBGE vem com o **código IBGE** (7 dígitos). A junção tem de passar pela **tabela oficial de correspondência SIAFI ↔ IBGE** do Tesouro Nacional. **Não junte pelo nome**: há grafias diferentes (acentos, "JABOATAO") e municípios com o mesmo nome em outras UFs.
2. **"BOM JESUS" (2513) não parece ser município de Pernambuco.** Não conheço município com esse nome em PE. Existem Bom Jesus no PI, RN, PB, RS e SC, além de Bom Conselho e Bom Jardim em PE. Pode ser erro de recorte, de UF ou de código. Confirme na fonte. Se for de outra UF, a linha sai da nota. Se a junção fosse feita por nome, a população de outro estado entraria sem ninguém perceber.
3. **Parcelas retroativas** (mês de referência 03/2026 e 05/2026, pagas em 10/2026) em Recife, Petrolina e Caruaru. Decida e declare na nota se entram. Premissa que adotei: o per capita do mês usa **só a competência 10/2026, sem retroativos**.
4. **Os números parecem incompatíveis com o tamanho dos municípios.** Pelo Censo 2022, Paulista tem cerca de 340 mil habitantes, e o arquivo traz 140.764 famílias beneficiárias, o que daria mais beneficiários do que moradores. Igarassu (cerca de 115 mil habitantes) tem 73.759 famílias. Já Recife (cerca de 1,49 milhão) tem só 61.328, muito abaixo do esperado. Além disso, o **valor médio por família é idêntico (R$ 671,30) em todos os municípios**, o que não acontece em dados reais. O nome do arquivo ("_sintetico") também indica que **não são dados reais**. **Não publique uma nota com esse arquivo.** Baixe de novo os dados oficiais (Portal da Transparência > Download de dados > Novo Bolsa Família, 202610) para todos os municípios de PE.
   *As populações citadas aqui são aproximadas e de memória. Servem só para este teste de coerência, não para cálculo.*
5. **Defina a população de referência** e cite na nota: Censo 2022 (SIDRA, tabela 4709) ou Estimativa da População 2025 (tabela 6579, a mesma que o TCU usa). Usar anos diferentes muda o ranking.

## 3. Como gerar o ranking quando tiver os dados

Deixei o script `per_capita.py` nesta pasta. Ele recebe três arquivos: o CSV do NBF, a tabela de correspondência SIAFI→IBGE e um CSV de população (`codigo_ibge;populacao`). A junção é feita **só por código** e o script **para com erro** se algum município não tiver correspondência em PE. Assim o caso do "Bom Jesus" não passa despercebido.

```bash
python3 -B per_capita.py nbf_pe_202610.csv de_para_siafi_ibge.csv populacao_ibge_2025.csv
# acrescente --com-retroativos se decidir incluir parcelas de meses anteriores
```

Per capita = valor pago na competência ÷ população total do município. Na nota, deixe claro que é **valor por habitante**, não por beneficiário.
