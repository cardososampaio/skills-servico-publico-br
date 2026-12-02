# govbr-relatorios

> **Em fase de testes.** Observe as regras de uso de IA do seu órgão e revise tudo antes de usar.
> Não sabe instalar? [Veja o tutorial para iniciantes](../../README.md#tutorial-para-iniciantes).

Redige e confere relatórios técnicos e notas técnicas em Word, na redação e formatação do Manual
de Redação da Presidência da República, com números rastreados, sem prosa genérica e com revisão
humana declarada.

As instruções que o agente segue estão em [SKILL.md](SKILL.md).

## Quando usar

- Redigir nota técnica, relatório, diagnóstico ou estudo para decisão ou registro.
- Transformar o resultado de uma análise ou pesquisa em documento para a chefia.
- Revisar um rascunho: redação oficial, números sem origem, formatação e acessibilidade.

| Pedido | Caminho |
|---|---|
| Slides | `govbr-apresentacoes` |
| Cálculo ou tratamento de dados | `govbr-dados`, antes |
| Ofício, memorando, despacho ou ato normativo | Modelo do SEI e Manual de Redação |
| Parecer jurídico | Advocacia pública |

## Exemplos de pedido

- "Escreva uma nota técnica sobre o efeito da inflação no custeio."
- "Revise este rascunho e corte o juridiquês."
- "Confira este documento antes de eu assinar."

## Números só da tabela de métricas

No texto de entrada, o número é uma referência, nunca digitado:

```
A variação somou {{m:ipca_soma_tri}} no trimestre.
{{m:participacao_fev|2}}
```

O gerador recusa métrica ausente, figura sem texto alternativo e tabela sem fonte. O verificador
aponta números digitados à mão.

## Formatação aplicada

A4; margens de 3 cm à esquerda, 1,5 cm à direita e 2 cm em cima e embaixo; Calibri 12 no corpo;
texto justificado com recuo de 2,5 cm; paginação a partir da segunda página; destaque só em
negrito; estilos de título, cabeçalho de tabela repetido, texto alternativo e idioma pt-BR. Se o
órgão tiver modelo próprio no SEI, ele prevalece. Confira a edição vigente do Manual.

## Requisitos

```
pip install python-docx matplotlib pillow pymupdf
```

LibreOffice é opcional, para gerar PDF e imagens de conferência.

## Uso

Execute a partir desta pasta. Há um exemplo completo em
[assets/exemplo-nota-tecnica.md](assets/exemplo-nota-tecnica.md), com órgão fictício:

```
python scripts/gerar_relatorio.py assets/exemplo-nota-tecnica.md --saida nota.docx --pdf
python scripts/verificar_relatorio.py nota.docx --saida conferencia
```

Para documentos novos, parta de `assets/modelo-nota-tecnica.md` ou `assets/modelo-relatorio.md`.
A sintaxe está em [formato e sintaxe](references/formato-e-sintaxe.md).

| Script | Para quê |
|---|---|
| `gerar_relatorio.py` | Gerar o `.docx` a partir de Markdown simples e tabela de métricas |
| `verificar_relatorio.py` | Conferir pendências, títulos, acessibilidade, vocabulário e declaração de IA |
| `auditar_texto.py` | Triagem de prosa genérica |
| `verificar_referencias.py` | Conferir DOI, título e ano |
| `grafico.py`, `cores.py`, `renderizar.py` | Gráficos, paletas e renderização |

## O que você recebe

`.docx`, PDF de conferência e JSON do verificador, com o que foi verificado, o que está pendente e
as escolhas de redação a confirmar. O documento sai como minuta, com declaração de uso de IA; quem
assina revisa o conteúdo e registra a revisão antes de retirar a marca.

## Conteúdo da pasta

- `references/`: redação oficial, formato e sintaxe, escrita clara, acessibilidade, identidade, proveniência, fontes e governança.
- `assets/`: modelos de nota técnica e relatório, exemplo e tabela de métricas.
- `scripts/` e `tests/`: código e testes.
- `evals/`: cinco casos de avaliação, ainda sem execução registrada.
