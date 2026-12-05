# govbr-busca-academica

> **Em fase de testes.** Observe as regras de uso de IA do seu órgão e revise tudo antes de usar.
> Não sabe instalar? [Veja o tutorial para iniciantes](../../README.md#tutorial-para-iniciantes).

Busca, verifica e sintetiza estudos científicos para formulação, implementação, monitoramento e
avaliação de políticas públicas, com produção brasileira e internacional. Versão 2.0.0.

As instruções que o agente segue estão em [SKILL.md](SKILL.md). Deriva da skill
[`busca-academica`](https://github.com/cardososampaio/rcs-skills-academicas/tree/main/skills/busca-academica) (MIT).

## Quando usar

- Levantar artigos e referências sobre um tema de política pública.
- Mapear o estado da arte ou investigar uma controvérsia entre estudos.
- Reunir evidências com matriz, exportações e bibliografia verificável.

Pesquisa factual, institucional ou normativa sem corpus científico é com
`govbr-pesquisa-profunda`. Estimativas próprias são com `govbr-dados`. Revisão sistemática ou de
escopo exige protocolo próprio.

## Exemplos de pedido

- "Encontre estudos sobre transferência de renda e frequência escolar no Brasil."
- "Faça um estado da arte detalhado sobre governo digital em municípios, 2018 a 2026."
- "Estas referências existem mesmo? Confira os DOIs."

## Dois modos

| | Simples (padrão) | Aprofundado |
|---|---|---|
| Quando | Encontrar artigos, listar referências | Pesquisa profunda, estado da arte detalhado |
| Perguntas antes | Só se o tema for indeterminado | Recortes que mudem a busca |
| Texto | Em geral 500 a 1.200 palavras | 2.000 a 5.000 palavras analíticas, quando o corpus sustentar |
| Extras | CSV e BibTeX | Resumo executivo, matriz de evidências, referências comentadas, figuras e auditoria da entrega |

Se as fontes estiverem bloqueadas ou o corpus for insuficiente, a entrega é identificada como
incompleta, sem preencher a extensão com repetição ou referências inventadas. Regras completas em
[regras e modos](references/regras-e-modos.md).

## Fontes

Prioridade para OpenAlex, SciELO e DOAJ; complemento com Crossref, Semantic Scholar e bases
setoriais. Quando o portal SciELO recusa a busca, a recuperação pelo OpenAlex é identificada como
indireta. BDTD só sob pedido. Sintaxe e contingências em
[fontes e consultas](references/sources-and-queries.md).

### Chave do OpenAlex (opcional)

Sem chave, a cota diária é pequena e compartilhada por quem usa o mesmo endereço de rede. Para
buscas grandes, crie sua chave gratuita em <https://openalex.org/settings/api> e defina a variável
de ambiente `OPENALEX_API_KEY`. Não cole a chave na conversa nem a grave em arquivos.

## Scripts

Execute a partir desta pasta.

```
python scripts/academic_search.py doctor --out diagnostico
python scripts/academic_search.py search --plan plano.json --out resultados
python scripts/academic_search.py search --plan plano.json --out resultados --resume
python scripts/academic_search.py merge --inputs resultados/registros.json importados/registros.json --config plano.json --out consolidado
python scripts/preparar_verificacao.py resultados/registros.json --saida verificacao
python scripts/verificar_referencias.py verificacao/referencias_doi.csv --saida verificacao
python scripts/audit_delivery.py --directory entrega --report entrega/relatorio.md --mode deep
```

Há ainda os comandos `import` (registros de conectores, navegação ou exportações), `enrich`,
`citations` (busca por citações) e `download` (PDFs em acesso aberto, só com aprovação), além de
`visualize_corpus.py` para figuras em SVG. Veja [operação](references/operations.md).

Comece pelo modelo de plano em [assets/search-plan.json](assets/search-plan.json). Sem rede no
script, consulte pelas ferramentas do agente ou use exportação autorizada e importe os registros no
formato de [assets/record-example.json](assets/record-example.json).

## O que você recebe

Pergunta, método, síntese, limitações, matriz de evidências quando pertinente, manifesto e
exportações em CSV, BibTeX, JSON e CSL JSON, conforme a capacidade do ambiente. Bases
inacessíveis, desvios e nível de leitura são declarados.

## Limites

- Referência recuperada é candidata: a evidência depende do que foi lido.
- DOI que resolve não comprova a afirmação atribuída ao estudo.
- Contagem de citações não é medida de qualidade.
- Não há contorno de paywall, CAPTCHA ou autenticação.
- A auditoria da entrega confere a estrutura dos arquivos e não substitui `govbr-auditoria`.

## Conteúdo da pasta

- `references/`: regras e modos, revisão aprofundada, avaliação da qualidade, fontes, operação, integrações, qualidade, BDTD e SciELO via R.
- `assets/`: plano de busca, exemplo de registro e modelos de relatório.
- `scripts/` e `tests/`: motor de busca (`academic_core/`), utilitários e testes.
- `evals/`: quatro casos de avaliação, ainda sem execução registrada.
