# govbr-dados

> **Em fase de testes.** Observe as regras de uso de IA do seu órgão e revise tudo antes de usar.
> Não sabe instalar? [Veja o tutorial para iniciantes](../../README.md#tutorial-para-iniciantes).

Localiza, valida, integra e analisa dados públicos brasileiros, produz indicadores, planilhas,
gráficos e painéis, e apoia com dados a avaliação de políticas públicas.

As instruções que o agente segue estão em [SKILL.md](SKILL.md). Este README é para quem vai
escolher, instalar e acompanhar o uso.

## Quando usar

- Consultar um valor ou uma série oficial com fonte, período, unidade e recorte.
- Baixar arquivos abertos, consultar APIs públicas de leitura, validar bases e cruzar tabelas.
- Calcular indicadores e montar planilha, gráfico ou painel com dados agregados.
- Saber o que uma pesquisa, amostra ou formulário permite afirmar.
- Analisar arquivos que você já tem, anexados ou numa pasta.
- Avaliar uma política antes da decisão (diagnóstico, público, cobertura, linha de base, custo) ou depois da implementação (resultados, impacto, retorno econômico, eficiência).

## Quando não usar

| Pedido | Use |
|---|---|
| Revisão independente de um produto pronto | `govbr-auditoria` |
| Revisão de literatura científica | `govbr-busca-academica` |
| Pergunta documental ou normativa com divergência de fontes | `govbr-pesquisa-profunda` |
| Consulta autenticada, escrita em sistema, perfil individual ou decisão sobre pessoas | Canal institucional apropriado |

## Seus arquivos

Você avalia se o arquivo pode ser processado na ferramenta que está usando. Avaliando que pode, a
skill roda scripts locais sobre ele, inclusive microdados e bases internas, restritas ou com dado
pessoal, e traz para a conversa só totais. Se ela notar sinal de dado pessoal e você ainda não tiver
dito que avaliou, pergunta uma vez. Em chat na nuvem, lembre que anexar já envia o arquivo ao
fornecedor. Detalhes em [arquivos locais](references/arquivos-locais.md).

## Exemplos de pedido

- "Qual foi a variação mensal do IPCA em fevereiro de 2025? Quero a fonte."
- "Cruze estas despesas com o cadastro de municípios e me diga se o total bate."
- "Monte um painel de atendimento por município que funcione sem internet."
- "O programa melhorou a frequência escolar? Temos só os dados dos atendidos."
- "Posso dizer que a maioria dos usuários está satisfeita com base no formulário online?"
- "Minha estimativa bate com a oficial. Posso publicar meu intervalo de confiança?"
- "Calcule o custo-benefício deste projeto com várias taxas de desconto."

## Como trabalha

1. **Delimita.** Pergunta, população, período, território, unidade e o que cada linha representa.
2. **Escolhe a fonte.** Prefere o produtor oficial e confere documentação e cobertura na data de uso.
3. **Define o contrato.** Chaves, cardinalidade, tipos, ausências e controles de completude.
4. **Coleta.** Preserva o original, confere páginas e totais e registra a coleta como `complete`, `partial` ou `unknown`.
5. **Valida e integra.** Mede chaves sem par, duplicadas e totais antes e depois das junções.
6. **Calcula e concilia.** Por script, com recálculo independente das métricas centrais.
7. **Monta e confere o produto.** Texto, planilha, gráfico e painel leem a mesma tabela de métricas.

## Avaliação de políticas públicas

A abordagem é escolhida pela pergunta de quem decide: avaliação executiva, diagnóstico, desenho,
implementação, governança, resultados, impacto, retorno econômico e social ou eficiência.

- Produto entregue não é resultado; meta cumprida não é impacto; satisfação não é efetividade.
- Comparação antes e depois, ou entre atendidos e não atendidos, não é apresentada como efeito.
- Antes de propor avaliação de impacto, a skill confere se há contrafactual viável e usa critérios mínimos para planejar e para revisar estudos.
- Custo-benefício declara taxa, horizonte e premissas e mostra a sensibilidade.

Referências principais: [avaliação de políticas](references/avaliacao-de-politicas.md),
[inferência causal](references/metodos-causais.md) e
[avaliação econômica e eficiência](references/avaliacao-economica-e-eficiencia.md), baseadas nos
guias de análise *ex ante* e *ex post* da Casa Civil e do Ipea (2018). Normas e prazos citados
nesses guias precisam ter a vigência conferida na data de uso.

## Pesquisas, amostras e formulários

- **Resposta voluntária** (formulário aberto, enquete, pesquisa de satisfação) não recebe margem de erro nem é chamada de representativa. Com o cadastro da população, a skill mostra o resultado bruto e o ajustado, com diagnóstico e suposições.
- **Pesquisa com pesos replicados:** acertar a estimativa não valida o erro. A skill pede método, escala e centro da variância ao produtor e exige reproduzir o que ele publica.
- Na TIC Domicílios 2025, em medição de 2 de dezembro de 2026, a configuração do produtor reproduziu 16 de 16 margens de erro oficiais; as escalas padrão, nenhuma.

Detalhes e fontes em [amostras e pesquisas](references/amostras-e-pesquisas.md).

## Scripts

Execute a partir desta pasta. Todos devolvem código 0 quando a checagem passa e 1 quando falha.

| Script | Para quê |
|---|---|
| `baixar.py` | Baixar URL pública com limite de tamanho, tipo esperado e hash |
| `paginacao.py` | Conferir sequência, repetição e totais de páginas de API |
| `perfil_arquivo.py` | Descrever colunas e sinais de dado pessoal sem exibir registros |
| `manifesto.py` | Registrar origem e integridade de qualquer arquivo, baixado, local ou anexado |
| `replicas.py` | Estimativa e erro com pesos replicados, conferindo o publicado |
| `validar_csv.py` | Validar um CSV contra um contrato de colunas |
| `conciliar.py` | Comparar as métricas do produtor com as de um recálculo |
| `indicadores.py` | Funções de razão, deflação, variação e diagnóstico de junção |
| `grafico.py` | Gerar gráficos legíveis com texto alternativo (requer `matplotlib`) |
| `retorno_economico.py` | Valor presente, razão benefício-custo, taxa interna de retorno, pesos distributivos e diferenças em diferenças |
| `ponderacao.py` | Ajustar respostas voluntárias agregadas por pós-estratificação ou raking, com diagnósticos e cenários |

```
python scripts/validar_csv.py DADOS.csv CONTRATO.json
python scripts/conciliar.py PRODUTOR.csv REVISOR.csv --tolerancias TOLERANCIAS.json
python scripts/retorno_economico.py ENTRADA.json
python scripts/ponderacao.py ENTRADA.json
python scripts/replicas.py ENTRADA.json
python scripts/perfil_arquivo.py respostas.xlsx
python scripts/manifesto.py criar PASTA --classificacao interno
```

Exemplo de entrada do `retorno_economico.py` (números como texto decimal; a posição na lista é o ano):

```json
{"acb": {"beneficios": ["0", "100"], "custos": ["70", "0"], "taxas": ["0.02", "0.05"]},
 "dd": {"tratados_antes": "107", "tratados_depois": "120",
        "comparacao_antes": "99", "comparacao_depois": "108"}}
```

O script calcula sob as premissas informadas. Ele não escolhe a taxa de desconto, não estima
efeito causal e não testa as premissas do método.

Um exemplo completo, da coleta à planilha, está em
[exemplos/conferencia-ipca](../../exemplos/conferencia-ipca/README.md) (requer rede).

## O que você recebe

- **Consulta:** valor conferido ou a lacuna, com definição, unidade, recorte, período e fonte.
- **Análise ou produto:** arquivos permitidos, código ou consulta, contrato de dados, manifesto, tabela de métricas, registro das afirmações e instruções para reproduzir.
- Sempre: o que foi verificado, o que não foi e o que precisa de revisão humana.

## Conteúdo da pasta

- `references/`: arquivos locais, fontes oficiais, ingestão e API, qualidade e junções, métodos estatísticos, amostras e pesquisas, avaliação de políticas, semântica por domínio, painéis, acessibilidade e governança.
- `assets/`: modelos de contrato de dados e de tabela de métricas.
- `scripts/` e `tests/`: código e testes.
- `evals/`: nove casos de avaliação de comportamento. Os dois sobre amostras têm execução registrada, com e sem a skill, em `evals/registro.json`.

## Limites

Dos desenhos amostrais, a skill calcula só o de pesos replicados com escala única; linearização por estrato e conglomerado pede pacote especializado. Funções de fronteira de eficiência (DEA, SFA) e estimadores causais com inferência estatística
não estão implementados: dependem de pacotes do Perfil Estendido e de análise especializada.
A skill não declara aprovação nem conformidade.
