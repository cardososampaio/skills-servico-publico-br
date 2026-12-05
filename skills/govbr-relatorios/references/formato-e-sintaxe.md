# Formato do documento e sintaxe de entrada

## Conteúdo

1. Formatação aplicada
2. Cabeçalho do arquivo de entrada
3. Texto, listas e citações
4. Números da tabela de métricas
5. Tabelas, figuras e gráficos
6. Identidade visual
7. Referências bibliográficas

## 1. Formatação aplicada

`gerar_relatorio.py` aplica o padrão do Manual de Redação da Presidência da República
(seções 5.1.6 e 5.2) e recursos de acessibilidade do Word:

| Elemento | Valor |
|---|---|
| Papel e margens | A4; 3 cm à esquerda, 1,5 cm à direita, 2 cm em cima e embaixo |
| Fonte | Calibri (Carlito, métrica idêntica, onde não houver Calibri) |
| Tamanhos | corpo 12 pt; citação recuada 11 pt; tabela 11 pt; fonte e notas 10 pt |
| Parágrafo | justificado, espaçamento simples, 6 pt depois, recuo de 2,5 cm na primeira linha |
| Numeração de parágrafos | padrão em nota técnica; só com três ou mais parágrafos |
| Páginas | número centralizado no rodapé a partir da segunda |
| Títulos | estilos Título 1 a 3 do Word, em negrito, sem cor (navegação e sumário) |
| Tabelas | legenda acima ("Tabela 1 – ..."), cabeçalho repetido em cada página, linha que não se parte, números à direita, fonte abaixo |
| Figuras | legenda acima, texto alternativo obrigatório, fonte abaixo |
| Idioma e propriedades | pt-BR; título e declaração de uso de IA nas propriedades |

Destaque só em negrito. Itálico para termo estrangeiro e título de obra. Sem
sublinhado, sem cor no texto, sem caixa alta para ênfase.

## 2. Cabeçalho do arquivo de entrada

```
---
tipo: nota_tecnica            # nota_tecnica | relatorio_tecnico | diagnostico | estudo
numero: 12/2026/CGPLAN
titulo: Efeito da inflação do primeiro trimestre de 2025 sobre o custeio
orgao: Ministério ...
unidade: Coordenação-Geral de ...
processo: 00000.000000/2026-00
interessado: Secretaria-Executiva
data: 2 de dezembro de 2026
versao: 0.1
status: MINUTA – documento sujeito a revisão humana
metricas: metricas-publicacao.csv
numerar_paragrafos: sim       # padrão: sim na nota técnica, não nos demais
revisao_humana: pendente      # nome e cargo de quem revisou, na versão final
paleta: neutro                # neutro | governo_federal (cores dos gráficos)
---
```

Obrigatórios: `tipo`, `titulo`, `orgao`, `data`. Sem `status`, sai a linha de minuta.

## 3. Texto, listas e citações

- `#`, `##`, `###`: títulos de nível 1 a 3. Não salte níveis.
- Linhas seguidas formam um parágrafo; linha em branco separa parágrafos.
- `- item` ou `1. item`: listas. `> texto`: citação recuada em 11 pt.
- `**negrito**` e `*itálico*`.

## 4. Números da tabela de métricas

A tabela é o `metricas-publicacao.csv` produzido pela skill `govbr-dados`, no
esquema completo de [métricas](metricas.md): uma linha por métrica, com
`metric_id`, `value` (valor original), `unit`, `reference_period`, `scope`,
`source_id`, `formula`, `rounding`, `validation_status` e `presentation`, entre
outras. Período ou fonte ausentes viram pendência; valor ausente ou vazio
recusa o documento: ausência não vira zero.

- `{{m:ipca_fev}}` insere 1,31% (formato brasileiro, unidade da tabela).
- `{{m:participacao_fev|0}}` força zero casas: 65%.
- `{{m:proporcao|aprox}}` força a forma aproximada: aprox. 13%.
- A regra de apresentação (`presentation`) deriva a exibição do valor original:
  `percent` lê proporção (0,125 vira 12,5%); `approx` arredonda só na exibição.
- Unidade `BRL` vira "R$ "; `%` e `pp` (pontos percentuais) são grafados junto.
- Métrica ausente recusa o documento. Métrica no título é resolvida ou o
  documento é recusado; nunca sai `ok:true` com `{{m:...}}` literal no título.

Os valores inseridos ficam em `<saida>.numeros.json`, com valor original, valor
exibido, unidade, período, recorte, fonte, estado de verificação e localização.
O verificador compara os números do corpo, das tabelas e das legendas com esse
registro por valor normalizado, e reprova número sem origem: "2,5%" não casa
dentro de "12,5%". Sem o `.numeros.json`, documento com números é reprovado
com "origem dos números não conferida".

## 5. Tabelas, figuras e gráficos

~~~
Tabela: Variação mensal do IPCA, Brasil, janeiro a março de 2025
| Mês | Variação mensal |
|---|---|
| Janeiro | {{m:ipca_jan}} |
Fonte: IBGE, tabela 1737, variável 63. Consulta em 2 de dezembro de 2026.

Figura: Variação mensal do IPCA no primeiro trimestre de 2025 (%)
```grafico
{"tipo": "barras", "rotulos": ["jan", "fev", "mar"],
 "metricas": ["ipca_jan", "ipca_fev", "ipca_mar"], "unidade": "%", "casas": 2, "destaque": [1]}
```
Fonte: IBGE, tabela 1737. Elaboração própria.

Figura: Mapa das unidades atendidas
![Mapa do Brasil com 12 unidades marcadas, concentradas no Nordeste](mapa.png)
Fonte: Coordenação de Logística, 2026.
~~~

- Sem a linha "Tabela:" ou "Figura:" antes, ou sem "Fonte:" logo depois, o documento é recusado.
- No gráfico, `metricas` lê os valores da tabela de métricas; `valores` aceita números
  diretos de fonte oficial. Tipos: `barras`, `barras-h`, `linha`. Texto alternativo
  gerado a partir dos dados.
- Tabela larga ou longa vai para anexo; no corpo, mostre o recorte que sustenta a frase.

## 6. Identidade visual

Correspondência oficial usa o Brasão de Armas da República no cabeçalho, não a marca
do órgão (Manual de Redação, 5.1.1). Em relatório e nota técnica, siga o modelo do
órgão. Sem modelo, o cabeçalho é em texto (órgão e unidade). Para incluir o brasão ou
a marca fornecida pelo órgão: `cabecalho_imagem: brasao.png` e
`cabecalho_alt: Brasão de Armas da República`. Nunca desenhe nem gere brasão ou marca.
Perguntas e regras em [identidade institucional](identidade-institucional.md).

## 7. Referências bibliográficas

A lista de referências vai num CSV com as colunas `doi`, `titulo`, `ano` (o ano
pode ficar vazio). Confira com:

```
python scripts/verificar_referencias.py referencias.csv --saida verificacao
```

Sem rede (sandbox do Copilot ou do Gemini), use `--offline`: o script examina
só a forma do DOI (situação `nao_verificado`) e cada referência é conferida
pela ferramenta de busca do agente, uma por vez, no registro oficial (Crossref
ou OpenAlex). DOI existente não prova que a referência corresponde ao documento
citado nem que a afirmação atribuída está no texto.
