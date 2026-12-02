# govbr-auditoria

> **Em fase de testes.** Observe as regras de uso de IA do seu órgão e revise tudo antes de usar.
> Não sabe instalar? [Veja o tutorial para iniciantes](../../README.md#tutorial-para-iniciantes).

Audita análises, planilhas, painéis e documentos do serviço público, com recálculo independente
e checagem das evidências, antes que o resultado seja usado em decisão, publicação ou prestação
de contas.

As instruções que o agente segue estão em [SKILL.md](SKILL.md).

## Quando usar

- Conferir um número, planilha, painel, relatório ou apresentação antes de circular.
- Revisar um produto feito por outra pessoa ou por outro agente.

Para produzir ou corrigir a análise original, use `govbr-dados`. A auditoria devolve os achados a
quem produziu e confere a versão corrigida.

**Dica de uso:** rode a auditoria em uma sessão separada da produção. Se o mesmo contexto ou a
mesma implementação produziu e conferiu, a skill declara a revisão como autorrevisão.

## Exemplos de pedido

- "Audite esta planilha de despesas contra a tabela de métricas."
- "O painel afirma que a coleta está completa. Dá para confiar?"
- "O relatório diz que o programa causou a queda. A evidência sustenta?"

## Como trabalha

1. Congela a versão examinada e identifica escopo, fórmulas, fontes e autoria.
2. Confere arquivos e completude pelo manifesto.
3. Recalcula as métricas centrais por caminho independente.
4. Rastreia fatos, estimativas, hipóteses e recomendações até a fonte.
5. Abre o produto final e confere valores, legibilidade, acessibilidade e filtros.
6. Registra cada achado com evidência, gravidade, consequência, correção e reteste.

## Rubrica e bloqueios

| Dimensão | Peso |
|---|---:|
| Exatidão numérica | 25 |
| Fontes e proveniência | 20 |
| Rigor metodológico | 15 |
| Integridade dos dados | 10 |
| Interpretação | 10 |
| Visualização | 10 |
| Reprodutibilidade | 5 |
| Segurança e conformidade | 5 |

Nota abaixo de 80 reprova; de 80 a menos de 90 exige revisão; a partir de 90 o produto pode seguir
para revisão humana. **Um bloqueio prevalece sobre qualquer nota**: fonte inventada, cifra central
sem rastreabilidade, coleta parcial apresentada como integral, erro material de escopo ou unidade,
causalidade sem identificação, exposição indevida ou produto crítico incoerente com os dados.
A rubrica é operacional e não tem validação psicométrica. Detalhes em
[rubrica e bloqueios](references/rubrica-e-bloqueios.md).

## Scripts

Execute a partir desta pasta. Só usam a biblioteca padrão do Python.

| Script | Para quê |
|---|---|
| `manifesto.py` | Conferir integridade e declaração de completude dos arquivos |
| `conciliar.py` | Comparar métricas do produtor e do revisor, com tolerâncias justificadas |
| `calcular_rubrica.py` | Calcular a nota e propor o encaminhamento |
| `verificar_referencias.py` | Conferir DOI, título e ano em registros bibliográficos |
| `auditar_texto.py` | Apontar prosa genérica e frases longas para revisão |

```
python scripts/manifesto.py verificar PROJETO manifesto.json --exigir-completo
python scripts/conciliar.py produtor.csv revisor.csv --tolerancias tolerancias.json
python scripts/calcular_rubrica.py parecer.json
```

Nenhum script julga se uma conclusão decorre da fonte, e repetir o mesmo código não é confirmação
independente.

## O que você recebe

Versão e escopo examinados, tipo de revisão, evidências, achados e encaminhamento. A expressão
"apto para revisão humana" só é usada quando os controles aplicáveis passaram. A aprovação cabe à
autoridade competente.

## Conteúdo da pasta

- `references/`: rubrica, procedimento e formato dos achados, casos de homologação, proveniência, fontes e governança.
- `scripts/` e `tests/`: código e testes.
- `evals/`: quatro casos de avaliação com dados sintéticos, ainda sem execução registrada.
