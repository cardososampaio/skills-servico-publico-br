# Descoberta e contrato da fonte

Como escolher a fonte, consultar o registro de fontes e documentar o contrato de cada conjunto de dados antes da primeira consulta.

## Conteúdo

1. Decompor a demanda
2. Consultar o registro de fontes
3. Priorizar o produtor oficial
4. Conferir cobertura e metodologia
5. Escolher o meio de acesso
6. Testar antes de ampliar
7. Registro semântico por endpoint
8. Critérios de seleção

## 1. Decompor a demanda

Decomponha o pedido em entidades, medidas, períodos, unidades, geografia e granularidade. Conceitos próximos não são intercambiáveis:

- despesa paga não é orçamento;
- pessoa ocupada não é vínculo formal;
- beneficiário não é família;
- contratação publicada não é pagamento.

Se dois conceitos mudam a resposta de forma material, apresente as alternativas ao servidor ou pergunte antes de coletar.

## 2. Consultar o registro de fontes

O registro [fontes-oficiais.csv](fontes-oficiais.csv) substitui a lista de endereços "garantidos": cada fonte tem um status e a data do teste. As regras completas estão em [fontes-oficiais.md](fontes-oficiais.md). Para consultá-lo:

1. Busque pelo tema, pelo produtor ou pelo tipo (`portal`, `api`, `catálogo`, `guia`, `norma`, `mcp`, `sql`).
2. Leia `status_verificacao` e `data_verificacao`. Fonte `nao_verificado` é pista até ser conferida; `bloqueado` pode responder na rede do órgão; `exige_credencial` não passa pelo agente.
3. Leia `nota_semantica`: ela guarda o erro de interpretação mais comum da fonte.
4. Abra a fonte e confirme antes de citar. O registro não substitui a consulta e não concede autorização.

O registro é o ponto de partida, não uma lista de hosts autorizados nem garantia de funcionamento. Inclua fontes estaduais e municipais quando o universo do pedido pedir, sem usá-las como substituto automático da fonte federal. Pesquise pelo nome oficial da base, documentação, dicionário, metodologia, dados abertos e atualização.

Quando a fonte necessária não estiver no registro, use mesmo assim se for oficial e pública, registre-a como `nao_verificado` em `fontes/` do projeto e comunique a ausência ao mantenedor da biblioteca.

## 3. Priorizar o produtor oficial

- Prefira o produtor oficial e a versão original do dado. Uma API pode devolver uma visão parcial, e o download oficial pode conter universo mais amplo.
- Ao usar um intermediário, como a Base dos Dados, documente tabela, versão, data do tratamento, fonte primária e transformações aplicadas.
- Ao partir de página ou notícia, siga até a tabela ou o ato original. Mantenha a referência aos dois quando for útil.
- Resultado de busca, catálogo, servidor MCP ou painel de terceiros não equivale à fonte oficial.

## 4. Conferir cobertura e metodologia

Antes de escolher, verifique abrangência, população, periodicidade, competência, revisão, acesso, granularidade e histórico. Busque a nota metodológica e a versão vigente. O nome da tabela não é a definição do dado.

- Dado de planejamento não demonstra execução.
- Cadastro não é censo.
- Publicação não implica completude.

## 5. Escolher o meio de acesso

| Situação | Meio adequado |
|---|---|
| Grande volume ou necessidade de fotografia da base | download integral |
| Subconjunto delimitado e atualizado | API |
| Descoberta ou consulta em ambiente já aprovado | servidor MCP aprovado pelo órgão |
| Conferência de um valor | painel oficial |
| Nenhum dado aberto disponível | pedido de acesso à informação |

Não raspe interface autenticada, não contorne barreira técnica e não solicite credencial pessoal. Registre as alternativas consideradas, inclusive o download integral quando a API for impraticável.

## 6. Testar antes de ampliar

Faça uma chamada de teste pequena e autorizada, conferindo status, formato, esquema e total declarado. Só então amplie a coleta.

- Registre o acesso com um dos rótulos de [evidencia-e-proveniencia.md](evidencia-e-proveniencia.md) (`verificado`, `indicio`, `nao_verificado`, `indisponivel`, `bloqueado`, `exige_credencial`), com instante e evidência.
- Registre a completude da coleta no manifesto (`complete`, `partial`, `unknown`). Teste mínimo não é coleta completa.
- Se duas fontes discordarem, compare conceito, recorte, versão e estágio administrativo antes de escolher. Não troque o produtor por busca aberta sem motivo.

## 7. Registro semântico por endpoint

Para cada fonte efetivamente usada, grave em `fontes/` do projeto um registro com:

- identificação: ID, produtor, autoridade responsável, URL da documentação e URL do endpoint;
- contrato: versão e data da documentação, método HTTP, parâmetros obrigatórios e tipos, formatos de data, paginação, ordenação, filtros e janela máxima;
- limites: status de retorno, limite de tamanho, cota e autenticação;
- significado: formatos, dicionário, granularidade, chaves, cobertura, exclusões, periodicidade e revisões;
- condição de uso: licença, classificação dos dados e data da verificação.

Acrescente exemplos mínimos, sem credencial. Preserve a especificação OpenAPI consultada quando permitido, com hash, e compare alterações de contrato antes de reutilizar uma coleta. Registre conflito de versões e mantenha o histórico.

A inclusão de uma fonte no registro não concede autorização. Fonte com acesso restrito ou misto exige seleção explícita do serviço público e avaliação da classificação dos dados. Não altere as regras permanentes do agente por conta própria.

## 8. Critérios de seleção

Para cada fonte candidata, documente a avaliação de:

- pertinência ao estimando (o que se quer estimar);
- autoridade do produtor;
- completude e atualidade;
- documentação e reprodutibilidade;
- acesso autorizado, estabilidade e custo.

Prefira a fonte primária mais adequada, não a que devolve mais registros. Se a fonte ideal não existir, declare o que fica sem resposta. Não escolha a fonte depois de ver os resultados para favorecer uma hipótese. Mantenha a pesquisa de lacunas e não declare exaustividade.

Elabore um contrato por conjunto de dados: copie [contrato-dados.json](../assets/contrato-dados.json) e preencha os campos com valores fundamentados na documentação. Defina cardinalidade, chaves, codificação real, tipos, nulos, regras de completude, população e unidade de medida. Para cada indicador, preencha uma linha em [metricas.csv](../assets/metricas.csv) com fórmula, fonte e estimando.
