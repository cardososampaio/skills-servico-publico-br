# Comandos

Execute a partir da pasta `scripts/` da skill, com Python 3.10 ou superior e acesso à
rede para `servicodados.ibge.gov.br` e `apisidra.ibge.gov.br`. Todos os comandos gravam
as respostas brutas em `PROJETO/raw/` e imprimem um resumo JSON no contrato de saída
(`execution_status`, `coverage_status`, `blocking_issues`, `next_action`). Use
`--modo diagnostico` para receber o resumo com código 0 mesmo com pendências declaradas.

## Encontrar e descrever a tabela

| Comando | O que faz |
|---|---|
| `python tabelas.py buscar "taxa de desocupação" --pasta PROJETO` | Procura nas tabelas e pesquisas do catálogo; todas as palavras precisam aparecer |
| `python tabelas.py metadados 4099 --pasta PROJETO` | Variáveis com unidade, níveis, períodos, classificações e categorias |
| `python tabelas.py localidades 4099 N6 --codigos 2611606,2604106 --pasta PROJETO` | Quantas localidades do nível têm dado e quais das informadas não têm |

Busca sem resultado não prova que o dado não existe: tente sinônimos e o portal SIDRA.

## Resolver território

| Comando | O que faz |
|---|---|
| `python localidades.py resolver Recife "Bom Jesus" --pasta PROJETO` | Códigos dos nomes; ambíguo volta com as UFs; ausente volta com sugestões |
| `python localidades.py resolver "Bom Jesus" --uf PI --pasta PROJETO` | Resolve o nome dentro de uma UF |
| `python localidades.py contar --uf PE --pasta PROJETO` | Conta registros da API de Localidades e indica registros especiais |

## Consultar valores

```
python consultar.py --tabela 6579 --variaveis 9324 --periodos last --nivel N6 \
    --localidades "in N3 26" --pasta PROJETO
```

| Parâmetro | Valores |
|---|---|
| `--tabela` | número da tabela |
| `--variaveis` | códigos com vírgula, conferidos nos metadados |
| `--periodos` | `last`, `last 12`, `first`, `all`, lista ou faixa nos códigos da tabela |
| `--nivel` | `N1`, `N2`, `N3`, `N6`, `N7` e outros declarados na tabela |
| `--localidades` | `all`, `in N3 26` (ou `in N3 PE`) ou códigos com vírgula |
| `--classificacao` | `c2/all`, `c81/2702`; uma vez por classificação; sem ela vale o total |
| `--decimais` | `s` (padrão da tabela), `m` (máximo) ou `0` a `9` |

Saídas em `PROJETO/`: `dados.csv` (formato longo), `dados_largo.csv` (uma linha por
localidade e uma coluna por período, só com uma variável e sem classificação),
`dados.xlsx` (com openpyxl), `dicionario.md`, `validacao.md`, `manifesto.json` e `raw/`
com as respostas e seus `.meta.json`. Cada execução de qualquer script grava em
`PROJETO/raw/<data e hora UTC>/`, então a descoberta e a consulta podem usar a mesma
pasta. Uma segunda consulta na mesma pasta é recusada (já existe `dados.csv`). O
`manifesto.json` da consulta registra todo o `raw/`, inclusive a descoberta anterior.

## Ler o resultado

| `blocking_issues` | Significado | O que fazer |
|---|---|---|
| `variavel_inexistente_na_tabela`, `nivel_indisponivel_na_tabela`, `classificacao_inexistente:cX`, `categoria_inexistente:cX/Y`, `classificacao_repetida:cX`, `classificacao_mal_formada:...`, `localidade_mae_invalida` | Pedido incompatível com os metadados | Ajuste o pedido; a lista do que existe vem em `dados` |
| `nivel_com_cobertura_parcial` | "all" num nível que a tabela cobre só em parte (PNAD em município: 27 capitais) | Diga quantas localidades têm dado e ofereça o nível publicado |
| `consulta_grande_demais_por_periodo` | Nem um período por lote cabe em 100 mil valores | Peça menos variáveis ou categorias |
| `linhas_fora_do_recorte` | Voltaram localidades que não foram pedidas | Pare e confira a resposta bruta |
| `periodo_indisponivel` | Algum período pedido não existe na tabela | Diga quais faltam; não substitua por outro ano sem avisar |
| `localidades_sem_dado_na_tabela` | A tabela não cobre essas localidades no nível | Declare a lacuna e ofereça o nível publicado |
| `lista_de_localidades_vazia_na_api`, `universo_de_localidades_desconhecido` | A API não lista as localidades do nível (N7, N14) | Consulte por código e confira o que voltou; não trate como ausência |
| `pasta_ja_contem_consulta` | A pasta já tem uma consulta | Use outra pasta; a anterior é evidência |
| `combinacoes_ausentes`, `lote_falhou:i.j` | Parte da consulta não voltou | Cobertura parcial; não some o que veio como total |
| `valores_nao_disponiveis`, `valores_omitidos_por_sigilo` | Células `...` ou `x` | Lacuna, não zero |
| `linhas_duplicadas`, `valores_nao_numericos` | Resposta fora do esperado | Pare e confira a resposta bruta |

`coverage_status: completa` só quando toda combinação pedida voltou com valor ou zero
absoluto. Para conferir os arquivos depois, use
`python manifesto.py verificar PROJETO PROJETO/manifesto.json --conferir-pasta`.
