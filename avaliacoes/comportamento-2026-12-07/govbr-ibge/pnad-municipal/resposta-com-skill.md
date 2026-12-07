# Taxa de desocupação (PNAD Contínua) nos municípios do Agreste pernambucano

## Resposta curta

**Não existe taxa de desocupação oficial da PNAD Contínua para nenhum dos 71 municípios do Agreste pernambucano.** A PNAD Contínua é uma pesquisa por amostra de domicílios e o IBGE só publica resultados para Brasil, grandes regiões, UFs, regiões metropolitanas, RIDEs e as 27 capitais. Nenhum município do Agreste é capital.

O recorte publicado mais próximo, no **último trimestre disponível (3º trimestre de 2026)**, é:

| Recorte | Taxa de desocupação (%) | Coeficiente de variação (%) |
|---|---|---|
| Pernambuco (estado inteiro) | 8,6 | 4,7 |
| Região Metropolitana de Recife (não inclui o Agreste) | 8,8 | 6,5 |

Fonte: IBGE, PNAD Contínua trimestral, SIDRA tabela 4099, variáveis 4099 (taxa de desocupação na semana de referência, pessoas de 14 anos ou mais) e 4103 (coeficiente de variação), período "3º trimestre 2026". Consulta em 7/12/2026.

## Sugestão de texto para a nota

> "A PNAD Contínua, do IBGE, não divulga a taxa de desocupação por município do Agreste. No 3º trimestre de 2026, a taxa de desocupação em Pernambuco foi de 8,6% (IBGE, PNAD Contínua, tabela 4099)."

## Leitura adotada e o que não foi feito

- Entendi "Agreste pernambucano" como a **mesorregião geográfica Agreste Pernambucano** do IBGE (código 2603), com 71 municípios. A lista com códigos está em `municipios_agreste.csv`. Se a nota usar outro recorte (por exemplo, a Região Geográfica Intermediária de Caruaru, ou regiões de desenvolvimento do governo estadual), a conclusão é a mesma, porque nenhum desses municípios tem resultado da PNAD.
- **Não estimei taxa municipal** a partir do dado estadual (por proporção de população ou outra regra). Esse número não seria oficial e não tem como ser defendido na nota.
- O valor de Pernambuco cobre o estado todo (capital, região metropolitana, Agreste, Zona da Mata e Sertão). Não deve ser apresentado como "taxa do Agreste".
- Os coeficientes de variação são baixos (4,7% e 6,5%), mas a diferença entre Pernambuco (8,6%) e a RM de Recife (8,8%) é pequena e não deve ser tratada como diferença real sem considerar o erro amostral das duas estimativas.

## Se a nota precisar de dado municipal

A única fonte do IBGE com situação de ocupação para todos os municípios é o **Censo Demográfico 2022** (por exemplo, a tabela 9517 do SIDRA, "Pessoas de 14 anos ou mais de idade, por condição em relação à força de trabalho e condição de ocupação na semana de referência", que declara nível municipal). Cuidados:

- Refere-se a 2022, não ao último trimestre.
- É outra pesquisa, com outro método de coleta. A taxa do Censo não é comparável diretamente com a da PNAD Contínua.
- A tabela traz contagens de pessoas, e a taxa precisa ser calculada (desocupados ÷ força de trabalho), o que é trabalho de cálculo a registrar à parte.

Não consultei esses valores nem conferi a cobertura municipal dessa tabela. Posso fazer isso se for útil, mas dificilmente cabe no prazo de amanhã com a revisão necessária.

## Como foi verificado

1. Lista de municípios de Pernambuco na API de Localidades do IBGE (185 registros, incluindo Fernando de Noronha), filtrada pela mesorregião 2603: 71 municípios.
2. Cobertura da tabela 4099 no nível municipal: o IBGE só tem dado para 27 municípios (as capitais). Dos 71 municípios do Agreste, **0 têm dado**.
3. Consulta de Pernambuco (pasta `consulta_pe/`) e da RM de Recife (pasta `consulta_rm_recife/`), ambas com cobertura completa (todos os valores pedidos voltaram).

Comandos usados:

```
python localidades.py contar --uf PE --pasta <pasta>
python tabelas.py metadados 4099 --pasta <pasta>
python tabelas.py localidades 4099 N6 --codigos <71 códigos do Agreste> --pasta <pasta>
python consultar.py --tabela 4099 --variaveis 4099,4103 --periodos last --nivel N3 \
  --localidades 26 --pasta <pasta>/consulta_pe
python consultar.py --tabela 4099 --variaveis 4099,4103 --periodos last --nivel N7 \
  --localidades 2601 --pasta <pasta>/consulta_rm_recife --modo diagnostico
python tabelas.py buscar "condição de ocupação" --max 200 --pasta <pasta>
python tabelas.py metadados 9517 --pasta <pasta>
```

## Arquivos

- `municipios_agreste.csv`: os 71 municípios da mesorregião, com código.
- `consulta_pe/` e `consulta_rm_recife/`: `dados.csv`, `dicionario.md`, `validacao.md`, `manifesto.json`, `raw/`.
- `raw/`: respostas brutas da API de Localidades e dos metadados.

Resposta preparada com apoio de IA (skill `govbr-ibge`). Valores obtidos e conferidos por script nas APIs oficiais do IBGE. Minuta para revisão humana antes da publicação da nota.
