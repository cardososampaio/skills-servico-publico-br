# APIs do IBGE: endereços e comportamento observado

Comportamento conferido por consultas reais em 7 de dezembro de 2026. As páginas de
documentação da API Agregados (`servicodados.ibge.gov.br/api/docs`) e da ajuda do SIDRA
(`apisidra.ibge.gov.br/home/ajuda`) responderam com desafio anti-robô a pedidos
automatizados; a sintaxe do SIDRA abaixo vem da página de ajuda lida pela ferramenta de
leitura da web e foi testada. Não contorne o desafio: se a documentação não abrir, use o
que está aqui e teste com uma consulta pequena.

## Conteúdo

1. Quem faz o quê
2. API Agregados v3
3. API de valores do SIDRA
4. API de Localidades
5. Erros e respostas enganosas

## 1. Quem faz o quê

| Pergunta | API | Script |
|---|---|---|
| Que tabela tem o dado? | Agregados v3, lista de agregados | `tabelas.py buscar` |
| Quais variáveis, níveis, períodos e classificações? | Agregados v3, metadados e períodos | `tabelas.py metadados` |
| A tabela tem dado para estes municípios? | Agregados v3, localidades por nível | `tabelas.py localidades` |
| Qual o código deste município? | Localidades v1 | `localidades.py resolver` |
| Quais os valores? | SIDRA, valores | `consultar.py` |

O SIDRA é o motor de valores porque devolve erro com mensagem clara, tem limite
declarado e aceita aninhamento territorial. A Agregados v3 descreve a tabela.

## 2. API Agregados v3

Base: `https://servicodados.ibge.gov.br/api/v3/agregados`

- `/agregados`: lista de pesquisas, cada uma com suas tabelas (`id`, `nome`). Cerca de
  2 MB. O parâmetro `?pesquisa=` não filtrou nos testes; filtre localmente.
- `/agregados/{tabela}/metadados`: nome, pesquisa, assunto, `periodicidade`
  (`frequencia`, `inicio`, `fim`), `nivelTerritorial`, `variaveis` (`id`, `nome`,
  `unidade`) e `classificacoes` com `categorias`.
- `/agregados/{tabela}/periodos`: lista com `id` (código do período), `literals`
  (rótulo, como "3º trimestre 2026") e data de modificação.
- `/agregados/{tabela}/localidades/{nivel}`: localidades que **têm dado** na tabela.
  Exemplo: a 4099 (PNAD Contínua) declara N6 nos metadados, mas este endereço devolve
  só 27 municípios, as capitais. Nos níveis especiais N7 e N14 (tabelas 4099 e 7060)
  ele devolve lista vazia, embora o SIDRA tenha os valores: lista vazia é universo
  desconhecido, não ausência de dado.
- `/agregados/{tabela}/periodos/{p1|p2}/variaveis/{v1|v2}?localidades=N6[N3[26]]`:
  valores. Separador `|` (ou `%7C`). Localidade fora da cobertura volta com `...`.

## 3. API de valores do SIDRA

Base: `https://apisidra.ibge.gov.br/values`. Pares `/<parâmetro>/<valor>`.

- `t`: tabela. `v`: variáveis com vírgula (`allxp` exclui percentuais gerados, `all`
  inclui).
- `p`: períodos com vírgula, faixas com hífen (`202501-202503`), `last`, `last 12`,
  `first`, `all`. Use os códigos da tabela: em tabela trimestral, `202603` é o 3º
  trimestre de 2026, não março.
- `n<nível>`: `n1` Brasil, `n2` Grande Região, `n3` UF, `n6` Município, `n7` Região
  Metropolitana (na 4099, rotulada "Região Metropolitana até 2020"), entre outros.
  Valores: `all`, códigos com vírgula ou `in n3 26` (contidos na UF 26), com espaços
  codificados como `%20`. O SIDRA não aceita sigla (`in n3 pe` dá HTTP 400);
  `consultar.py` converte a sigla em código.
- `c<classificação>`: categorias com vírgula, `all` (com total) ou `allxt` (sem total).
  Classificação omitida usa o total.
- `d`: decimais (`s` padrão da tabela, `m` máximo, `0` a `9`). `f`: descritores (`a`
  códigos e nomes). `h`: cabeçalho (`y` traz a primeira linha com os nomes das colunas).
- Limite: 100.000 valores por consulta, calculado multiplicando as seleções de cada
  dimensão. Acima disso, HTTP 400 com a mensagem "Quantidade de valores solicitados: N
  excedeu o limite: 100000". `consultar.py` divide em lotes de até 50 mil.
- Limite de URL: 500 códigos de município (cerca de 4 mil caracteres) passam; 550 dão
  HTTP 400; 600 ou mais voltam com HTTP 200 e uma página HTML "Request Rejected".
  `consultar.py` usa no máximo 400 códigos por URL, divide `all` de município por UF
  (`in n3 XX`) quando um período não cabe num lote, senão divide por período, e guarda a página de rejeição como `*.rejeitada.txt`, fora dos dados.
- Resposta: lista JSON; primeiro item é o cabeçalho (`D1N`, `D2N`... com os nomes das
  dimensões), os demais são valores (`V`) com códigos (`D1C`...) e nomes (`D1N`...).
  O cabeçalho HTTP diz `text/html`, embora o corpo seja JSON.

## 4. API de Localidades

Base: `https://servicodados.ibge.gov.br/api/v1/localidades`

- `/municipios`: todos os municípios, com microrregião, mesorregião, UF e região.
  Em 7/12/2026: 5.571 registros, que incluem Brasília (5300108) e Fernando de Noronha
  (2605459). A Divisão Territorial Brasileira de 2024 conta 5.569 municípios.
- `/estados/{sigla ou código}/municipios`: municípios de uma UF (PE: 185 registros,
  com Fernando de Noronha).

## 5. Erros e respostas enganosas

| Situação | Agregados v3 | SIDRA |
|---|---|---|
| Tabela, variável ou nível inexistente | HTTP 500 genérico | HTTP 400 com mensagem |
| Período inexistente | HTTP 200 com lista vazia | HTTP 200 só com o cabeçalho |
| Consulta grande demais | HTTP 500 genérico | HTTP 400 com o limite |
| Localidade sem dado na tabela | volta com `...` | volta com `...` |
| URL longa demais | não testado | HTTP 400 ou página HTML de rejeição |
| Lista de localidades de nível especial (N7, N14) | lista vazia, com dado no SIDRA | devolve os valores |

Lista vazia não é zero e HTTP 500 não é instabilidade a esperar: confira o pedido nos
metadados. `baixar.py` repete pedidos com 429 e 5xx até três vezes e não repete 400.
Tabelas do SIDRA podem ser corrigidas depois de publicadas (página "Erramos" do IBGE):
registre a data da consulta e preserve a resposta bruta.
