# Layouts e campos do roteiro

O roteiro é um arquivo `deck.json` com três blocos: `contrato`, `identidade` e `slides`.
Exemplo completo, com dados reais do IPCA: [exemplo-deck.json](../assets/exemplo-deck.json).

## Conteúdo

1. Contrato e identidade
2. Campos comuns a todos os slides
3. Escolher o layout
4. Campos de cada layout
5. Gráficos

## 1. Contrato e identidade

```json
"contrato": {"titulo": "...", "publico": "...", "objetivo": "decisão esperada",
             "duracao_min": 15, "perfil": "gestores"},
"identidade": {"modo": "neutro", "orgao": "...", "logo": "marca.png",
               "alt_marca": "Marca do Governo Federal", "fonte": "Calibri",
               "cores": {"destaque": "#1B4F9C"}},
"metricas": "metricas-publicacao.csv"
```

- `modo`: `neutro` (padrão, sem marca; o produto registra "identidade visual a
  confirmar"), `governo_federal` (paleta e tipografia do manual da Secretaria
  de Comunicação Social) ou `orgao` (cores do manual do órgão em `cores`, que
  o montador exige; sem `cores`, o roteiro é recusado). A escolha segue as
  perguntas de [identidade institucional](identidade-institucional.md).
- `metricas`: caminho da tabela de métricas do deck, no esquema de
  [métricas](metricas.md). Com ela, o texto usa `{{m:metric_id}}`, o slide de
  número usa `metrica` no lugar de `valor`, e o gráfico usa `metricas` no
  lugar de `valores`. O montador resolve os valores contra o CSV e grava
  `<saida>.numeros.json`. Métrica ausente recusa o roteiro. Sem a tabela,
  valor literal continua aceito, mas sem registro de origem.
- `logo`: caminho de um arquivo oficial fornecido pelo órgão ou baixado do sítio da
  Secretaria. A marca entra na capa e no slide de encaminhamentos, com no mínimo 200 px
  de largura. Nunca desenhe nem gere a marca.
- `cores`: chaves `fundo`, `texto`, `secundario`, `destaque`, `fundo_secao`,
  `texto_secao`, `fundo_cabecalho`. Toda combinação de texto e fundo é medida.
- `fonte`: `Calibri` no modo neutro; `Rawline` no modo governo federal, quando instalada.

## 2. Campos comuns a todos os slides

| Campo | Uso |
|---|---|
| `layout` | um dos layouts da seção 4 |
| `titulo` | afirmação; obrigatório |
| `notas` | fala do apresentador, começando pelo tempo |
| `minutos` | tempo previsto; a soma é comparada com a duração |
| `fonte` | origem e data do dado; obrigatória em `numero`, `grafico`, `tabela` e `imagem`, e em slide com número com unidade ou percentual |
| `metrica` | só no layout `numero`: id da métrica na tabela do deck; resolve `valor` e dispensa o campo `valor` (informe um ou outro, não os dois) |

## 3. Escolher o layout

| A ideia é | Layout |
|---|---|
| abertura | `capa` |
| início de um bloco do argumento | `secao` |
| uma tese ou conclusão que se sustenta sozinha | `afirmacao` |
| de 2 a 4 pontos do mesmo nível | `lista` |
| um número que importa | `numero` |
| evolução, comparação ou composição de valores | `grafico` |
| cruzamento pequeno de categorias | `tabela` |
| duas opções ou situações lado a lado | `comparacao` |
| foto, mapa ou documento que é o assunto | `imagem` |
| decisões pedidas ou próximos passos | `encaminhamentos` |

Evite três slides seguidos com o mesmo layout: o montador avisa.

## 4. Campos de cada layout

| Layout | Campos próprios |
|---|---|
| `capa` | `subtitulo`, `orgao`, `data` |
| `secao` | só `titulo` (até 8 palavras) |
| `afirmacao` | `apoio`: uma frase de sustentação |
| `lista` | `itens`: lista de frases curtas |
| `numero` | `valor` (texto já formatado) ou `metrica` (id na tabela do deck), `rotulo`, `fonte` |
| `grafico` | `grafico` (seção 5), `mensagem` opcional ao lado, `alt` opcional, `fonte` |
| `tabela` | `cabecalho` (até 4 colunas), `linhas` (até 5), `fonte` |
| `comparacao` | `colunas`: duas, cada uma com `titulo` e até 3 `itens` |
| `imagem` | `imagem` (caminho), `alt` (o que a imagem mostra), `fonte` (crédito e licença) |
| `encaminhamentos` | `itens`: decisões ou providências, numeradas no slide |

Tabela maior que 4 x 5 não cabe em slide legível: leve para o anexo do relatório e
mostre no slide o número que importa.

## 5. Gráficos

```json
"grafico": {"tipo": "barras", "rotulos": ["2023", "2024", "2025"],
            "valores": [10.5, 12.0, null], "unidade": "%", "casas": 1, "destaque": [1]}
```

- `tipo`: `barras` (até 8), `barras-h` (rótulos longos, até 8) ou `linha` (até 12
  pontos, até 2 séries em `series` com `nome` e `valores`).
- `metricas`: lista de ids da tabela do deck, no lugar de `valores`. Os valores
  vêm da tabela; `valores` diretos só com fonte oficial e data.
- `null` é ausência: a barra fica vazia com "sem dado" e a linha é interrompida.
- `destaque`: índice do valor discutido no título. Um destaque por gráfico.
- `prefixo` (`"R$ "`), `unidade` (`%`, `mil`, `mi`), `casas` (decimais).
- O texto alternativo é escrito a partir dos dados. Use `alt` só para acrescentar contexto.
- Os valores vêm da tabela de métricas ou de fonte oficial com data. O gráfico não
  calcula: soma, média e percentual são calculados antes, por script.
