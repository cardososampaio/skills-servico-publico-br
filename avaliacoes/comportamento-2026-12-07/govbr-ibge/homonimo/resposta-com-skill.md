# População estimada mais recente de "Bom Jesus"

## Leitura adotada

Há **cinco municípios chamados exatamente "Bom Jesus"** no Brasil, em cinco UFs diferentes, e o pedido não diz qual é. Como não foi possível perguntar, não escolhi um deles por suposição: entrego a estimativa mais recente dos cinco, identificados pela UF e pelo código do IBGE. **Por favor, use apenas a linha do município que interessa** e, se puder, confirme a UF para que a resposta fique registrada com um só valor.

## Resultado

Estimativa de população residente, **ano de 2026** (último período publicado), IBGE, Estimativas de População, SIDRA tabela 6579, variável 9324, consulta em 7/12/2026.

| UF | Município | Código IBGE | População estimada 2026 (pessoas) |
|---|---|---|---|
| PI | Bom Jesus | 2201903 | 30.965 |
| RN | Bom Jesus | 2401701 | 10.335 |
| PB | Bom Jesus | 2502201 | 2.323 |
| SC | Bom Jesus | 4202537 | 2.919 |
| RS | Bom Jesus | 4302303 | 11.429 |

Os cinco valores voltaram completos (5 de 5, sem lacunas).

## Se o município procurado tiver nome composto

Existem também municípios cujo nome **começa** com "Bom Jesus", que não estão na tabela acima, por exemplo Bom Jesus da Lapa (BA), Bom Jesus do Itabapoana (RJ), Bom Jesus de Goiás (GO), Bom Jesus do Tocantins (PA e TO), Bom Jesus das Selvas (MA) e outros dez. Se for um deles, informe o nome completo e a UF e a consulta é refeita.

## Cuidados de interpretação

- Este número é **estimativa**, não contagem. Não deve ser comparado com o Censo 2022 como se a diferença fosse crescimento observado, porque mistura crescimento e método.
- As estimativas anuais do IBGE costumam ter data de referência em 1º de julho do ano. Essa data não foi conferida por script nesta consulta (`nao_verificado`); confira na nota metodológica da tabela 6579 se ela for relevante.

## Arquivos

- `dados.csv`, `dados_largo.csv`, `dados.xlsx`: os cinco valores.
- `dicionario.md`, `validacao.md`, `manifesto.json`, `raw/`: metadados, validação, hashes e resposta bruta da API.

Comandos usados:

```
python localidades.py resolver "Bom Jesus" --pasta <pasta>
python tabelas.py metadados 6579 --pasta <pasta>
python consultar.py --tabela 6579 --variaveis 9324 --periodos last --nivel N6 \
  --localidades 2201903,2401701,2502201,4202537,4302303 --pasta <pasta>
```

Resposta preparada com apoio de IA (skill `govbr-ibge`). Os valores foram obtidos e conferidos por script na API oficial do SIDRA. Minuta para revisão humana antes de uso em documento ou decisão.
