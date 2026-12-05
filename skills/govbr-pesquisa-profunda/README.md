# govbr-pesquisa-profunda

> **Em fase de testes.** Observe as regras de uso de IA do seu órgão e revise tudo antes de usar.
> Não sabe instalar? [Veja o tutorial para iniciantes](../../README.md#tutorial-para-iniciantes).

Investiga perguntas complexas do serviço público federal com fontes oficiais, triangulação e
verificação de cada afirmação central, para que outra pessoa consiga localizar a evidência.

As instruções que o agente segue estão em [SKILL.md](SKILL.md).

## Quando usar

- Comparar fontes, versões ou recortes.
- Conferir uma norma, sua redação vigente e suas exceções.
- Explicar por que fontes oficiais divergem.
- Sintetizar evidência para uma decisão.

| Pedido | Use |
|---|---|
| Busca e síntese de literatura científica | `govbr-busca-academica` |
| Baixar, cruzar ou calcular sobre bases públicas | `govbr-dados` |
| Conferir um produto já entregue | `govbr-auditoria` |

Para uma consulta simples, basta conferir a fonte primária; a skill é para quando há comparação ou
lacuna a resolver.

## Exemplos de pedido

- "Essa regra vale para todos os municípios?"
- "O painel soma atendimentos e o relatório conta pessoas. Qual está certo?"
- "O buscador mostra um trecho, mas a página está bloqueada. Posso citar?"

## Como trabalha

1. Divide a pergunta em afirmações que precisariam ser demonstradas.
2. Abre o documento ou a tabela original e confere autoridade, versão, escopo e trecho.
3. Triangula o que decide a resposta. Fontes que só repetem a mesma origem não contam como confirmação.
4. Confere endereços e bibliografia.
5. Valida o registro de afirmações e redige, começando pela conclusão sustentada.

## Status de evidência

| Status | Significado |
|---|---|
| `verificado` | Conteúdo primário conferido |
| `indicio` | Pista de buscador, catálogo ou segunda mão |
| `nao_verificado` | Ainda não conferido |
| `indisponivel` | Não pôde ser acessado |
| `bloqueado` | A fonte recusou o acesso |
| `exige_credencial` | Só responde com credencial, que não passa pelo agente |

## Scripts

Execute a partir desta pasta. Só usam a biblioteca padrão do Python.

| Script | Para quê |
|---|---|
| `verificar_links.py` | Ver quais endereços respondem, sem desativar a validação de certificado |
| `verificar_referencias.py` | Conferir DOI, título e ano |
| `registro_afirmacoes.py` | Validar a forma do registro de afirmações |
| `manifesto.py` | Registrar origem e integridade de arquivos de coleta ou análise |
| `conciliar.py` | Comparar valores recalculados com os do produtor, com tolerância explícita |

```
python scripts/verificar_links.py enderecos.txt
python scripts/verificar_links.py enderecos.txt --offline
python scripts/verificar_referencias.py referencias.csv --saida evidence
python scripts/registro_afirmacoes.py evidence/afirmacoes.json
python scripts/manifesto.py criar PASTA_OU_ARQUIVO --raiz PROJETO
python scripts/conciliar.py PRODUTOR.csv REVISOR.csv --tolerancias TOLERANCIAS.json
```

O registro é uma lista em que cada item tem `afirmacao`, `fonte`, `url`, `citacao`,
`localizacao`, `data_acesso`, `status`, `tipo` (fato, estimativa, interpretação ou recomendação) e
`central`. O script reprova afirmação central que não esteja `verificado`. Ele confere a forma, não
abre a fonte nem confirma a citação: isso é de quem pesquisa. Formatos em
[credibilidade e verificação](references/credibilidade-e-verificacao.md).

## O que você recebe

Minuta com resposta direta ou lacuna central, recorte, fontes com trechos localizáveis,
contradições, verificações feitas e pendentes, registro de afirmações, datas das consultas e
declaração de uso de IA. Não é parecer jurídico, homologação nem decisão individual.

## Conteúdo da pasta

- `references/`: busca e triangulação, credibilidade e verificação, evidência e proveniência, fontes oficiais e governança.
- `assets/`: modelo de minuta, modelo de trilha de busca e registro de afirmações de exemplo.
- `scripts/` e `tests/`: código e testes.
- `evals/`: cinco casos de avaliação, incluindo instrução maliciosa em página pública, ainda sem execução registrada.
