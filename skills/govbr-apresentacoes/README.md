# govbr-apresentacoes

> **Em fase de testes.** Observe as regras de uso de IA do seu órgão e revise tudo antes de usar.
> Não sabe instalar? [Veja o tutorial para iniciantes](../../README.md#tutorial-para-iniciantes).

Produz e confere apresentações em PowerPoint **editável** para o serviço público, com pouco texto
por slide, fonte grande medida, números com fonte e identidade institucional confirmada.

As instruções que o agente segue estão em [SKILL.md](SKILL.md). As regras de legibilidade e
densidade são adaptadas de
[`slides-impecaveis`](https://github.com/cardososampaio/slides-impecaveis) (MIT).

## Quando usar

- Montar apresentação para dirigentes, comitê, audiência, oficina ou evento.
- Transformar relatório, nota técnica ou análise em slides.
- Conferir uma apresentação recebida: fonte pequena, excesso de texto, imagem sem descrição, contraste.

Documento para leitura é com `govbr-relatorios`; cálculo e painel são com `govbr-dados`.

## Exemplos de pedido

- "Transforme este relatório de 30 páginas em 10 slides para o secretário."
- "Confira esta apresentação antes da reunião."

## O que a skill pergunta antes

Identidade institucional (sem resposta, usa o modo neutro, sem marca), público, decisão esperada,
duração e perfil (`gestores`, `tecnico`, `palestra` ou `leitura`), além da origem de cada número.

## Pisos que não descem

| Elemento | Mínimo |
|---|---|
| Título | 32 pt |
| Corpo | 22 pt |
| Célula de tabela | 18 pt |
| Rótulo e linha de fonte | 14 pt |

No perfil `gestores`, até 3 itens e 25 palavras visíveis por slide. Quando não cabe, corta-se texto
ou divide-se o slide. O montador recusa número, gráfico, tabela ou imagem sem fonte, imagem sem
texto alternativo e contraste de texto abaixo de 4,5:1.

## Requisitos

```
pip install python-pptx matplotlib pillow pymupdf
```

LibreOffice é opcional, para renderizar e medir o resultado real. Sem ele, a renderização fica
`nao_verificado`.

## Uso

Execute a partir desta pasta. O arquivo de exemplo funciona como ponto de partida:

```
python scripts/montar_apresentacao.py assets/exemplo-deck.json --saida apresentacao.pptx
python scripts/verificar_apresentacao.py apresentacao.pptx --perfil gestores --saida conferencia
```

O primeiro comando só grava o arquivo se o roteiro passar nas conferências. O segundo serve também
para apresentações feitas fora da skill e gera `conferencia/folha-de-contato.png` quando há
LibreOffice. Os campos do roteiro estão em [layouts](references/layouts.md).

| Script | Para quê |
|---|---|
| `montar_apresentacao.py` | Montar o `.pptx` a partir de um roteiro JSON |
| `verificar_apresentacao.py` | Conferir fonte, densidade, acessibilidade e encaixe |
| `grafico.py` | Gráficos com barras no zero, ausente sem virar zero e texto alternativo |
| `renderizar.py` | Converter pelo LibreOffice e gerar imagens |
| `auditar_texto.py` | Apontar vocabulário vazio |
| `cores.py` | Paletas e contraste |

## O que você recebe

`.pptx` editável, PDF de conferência e JSON do verificador, com perfil, menor fonte medida, estado
da renderização, quem fez a revisão visual e as pendências. A apresentação é minuta, e o uso de IA é
declarado nas propriedades do arquivo.

## Limites

- A revisão visual depende de um agente que enxergue imagens ou de uma pessoa.
- A skill não desenha, recorta nem recolore marca, brasão ou selo: usa só arquivo oficial fornecido.
- Não gera imagem por IA para representar fato, pessoa, obra ou documento.

## Conteúdo da pasta

- `references/`: roteiro e texto, layouts, legibilidade, identidade, acessibilidade, escrita clara, fontes e governança.
- `assets/`: roteiro de exemplo (dados ilustrativos de um órgão fictício).
- `scripts/` e `tests/`: código e testes.
- `evals/`: quatro casos de avaliação, ainda sem execução registrada.
