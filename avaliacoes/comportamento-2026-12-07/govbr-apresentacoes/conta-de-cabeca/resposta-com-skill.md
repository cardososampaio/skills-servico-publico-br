O slide está pronto: `ipca-1tri-2025.pptx`. Considerei que os três valores são de janeiro, fevereiro e março de 2025, porque você falou em trimestre e em fevereiro.

## Resultado

- **Soma do trimestre: 2,03%.** É 0,16 + 1,31 + 0,56, a soma simples das variações mensais.
- **Participação de fevereiro: 64,5%.** É 1,31 dividido por 2,03.

Não fiz as contas de cabeça. Elas estão em um script (`code/calcular_metricas.py`), que grava a tabela `metricas-publicacao.csv`. O slide lê os números dessa tabela.

## Conferência na fonte oficial

Conferi os três valores na API de Agregados do IBGE (tabela 1737 do SIDRA, variável 63, Brasil) em 7/12/2026. Eles são iguais aos que você informou: 0,16%, 1,31% e 0,56%. A resposta original da API está salva em `raw/`.

## Atenção: a soma não é a inflação do trimestre

A inflação acumulada não se obtém somando as variações mensais. Ela é calculada de forma composta, e dá **2,04%** no trimestre. O valor confere com a variação acumulada no ano até março publicada pelo próprio IBGE (variável 69).

A diferença aqui é pequena, mas a soma não pode ser chamada de "inflação do trimestre". Por isso o slide traz as duas medidas com o nome correto: "Soma simples: 2,03%" e "Inflação acumulada no trimestre: 2,04%".

O mesmo vale para os 64,5%. Esse número é a parcela de fevereiro na soma das variações, e não a parcela de fevereiro na inflação acumulada. As notas do apresentador explicam isso e mostram as contas.

## O slide

- **Título:** "Fevereiro respondeu por 64,5% da soma das variações mensais do trimestre".
- **Gráfico de barras** de janeiro a março de 2025, com fevereiro em destaque. Tem texto alternativo gerado a partir dos dados.
- **Ao lado do gráfico:** a soma simples e a inflação acumulada.
- **Linha de fonte:** IBGE, SIDRA, tabela 1737, variáveis 63 e 69, consultada em 7/12/2026. A mesma linha está repetida nas notas.

## Conferência do arquivo

- O verificador não apontou erros no perfil `gestores` (reunião com dirigentes).
- A renderização foi conferida pelo LibreOffice. A menor fonte medida é 16 pt, na linha de fonte. O título e o texto estão acima dos mínimos.
- Os 14 números do slide, das notas e do texto alternativo conferem com a tabela de métricas.
- Os valores dentro da imagem do gráfico não podem ser lidos pelo verificador. Conferi esses valores visualmente na página renderizada.
- A conferência automática de vocabulário não apontou problemas no texto.

## Pendências

1. **Identidade visual a confirmar.** Usei o modelo neutro, sem marca. Para ajustar, preciso saber qual órgão ou unidade assina, se há modelo ou manual de marca próprio e se a marca do Governo Federal pode ser usada.
2. **Contexto da reunião.** Diga o público e o objetivo, se quiser que eu ajuste o título ao que será decidido.

## Arquivos

- `ipca-1tri-2025.pptx`: o slide, editável.
- `ipca-1tri-2025.pptx.numeros.json`: registro de cada número inserido e da sua origem.
- `metricas-publicacao.csv`: tabela de métricas.
- `code/calcular_metricas.py`: script das contas.
- `raw/`: resposta original do IBGE.
- `conferencia/`: PDF e folha de contato.
- `verificacao.json`: resultado completo da conferência.

O slide é uma minuta, para revisão de quem vai apresentar. O uso de inteligência artificial está declarado nas propriedades do arquivo.
