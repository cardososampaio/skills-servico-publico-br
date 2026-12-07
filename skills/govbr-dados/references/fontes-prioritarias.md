# Fontes prioritárias: o que conferir em cada uma

Notas de uso das fontes mais pedidas no Executivo federal. O status de acesso muda com o tempo e com a rede: antes de usar, confira a linha correspondente em [fontes-oficiais.csv](fontes-oficiais.csv) e repita o teste na data de uso. As regras de coleta e paginação estão em [ingestao-e-api.md](ingestao-e-api.md).

## Conteúdo

1. PNCP
2. Portal da Transparência
3. Transferegov e Obrasgov
4. IBGE e SIDRA
5. Banco Central
6. Conecta gov.br e Base dos Dados
7. Resultado do teste de acesso de 2 de dezembro de 2026

## 1. PNCP

- Endereço de consulta pública: https://pncp.gov.br/api/consulta/swagger-ui/index.html . Não confunda com a API de integração, que é de escrita.
- O manual de consulta está em https://www.gov.br/pncp/pt-br/pncp/manuais . O manual de integração vigente (https://pncp.gov.br/manual/pt-br/latest/singlehtml/) serve de referência e não deve ser confundido com o de consulta.
- Exemplos anteriores usam datas no formato AAAAMMDD, `pagina` iniciando em 1 e `dataInicial`/`dataFinal`. O endpoint de plano de contratações pode usar `dataInicio`/`dataFim`.
- Limites de página citados em documentação secundária variam por endpoint. Não trate nenhum deles como contrato universal: inspecione o Swagger e o manual vigentes e teste.
- HTTP 204 pode indicar ausência de conteúdo. Se ocorrer em página intermediária, investigue.
- Portal e API podem falhar de modo independente. Não use espelho não oficial sem documentar e validar.
- Contratação, item, ata, contrato e instrumento de cobrança têm granularidades distintas. Preserve o número de controle do PNCP como texto.
- Filtre esfera, modalidade, status e período de publicação, de inclusão ou de atualização conforme a pergunta.

## 2. Portal da Transparência

- Documentação da API: https://api.portaldatransparencia.gov.br/swagger-ui/index.html . Download de dados: https://portaldatransparencia.gov.br/download-de-dados/ .
- A API pode exigir chave e aplicar paginação e limites. Para séries extensas, prefira os arquivos.
- Confira periodicidade e universo de cada conjunto (pessoal, despesas, sanções, emendas, benefícios). Não suponha que toda a Administração Pública federal e todos os Poderes estejam incluídos.
- Dado público nominal não vai ao modelo; com a avaliação do servidor, script local pode agregá-lo. Não combine remuneração de servidor com outros identificadores para traçar perfil individual (ver [governanca-e-dados.md](governanca-e-dados.md)).

## 3. Transferegov e Obrasgov

- Página de dados abertos: https://www.gov.br/transferegov/pt-br/ferramentas-gestao/dados-abertos . Página do novo ambiente de API: https://www.gov.br/transferegov/pt-br/ferramentas-gestao/api-de-dados-abertos-transferegov.br .
- Houve migração das APIs em 2026, com novos módulos e documentação e desativação dos ambientes antigos de integração. Confirme a distinção entre a API de dados abertos e a de integração autenticada, inclusive para transferência a título gratuito (TED) e Fundo a Fundo. Não reutilize endereço antigo sem conferir.
- Não some o valor global do convênio com as parcelas de desembolso. Diferencie proposta, instrumento, empenho, liberação, prestação de contas e situação.
- No Obrasgov, o local da obra e a execução física são campos distintos da execução financeira (ver [indicadores-e-comparacoes.md](indicadores-e-comparacoes.md)).

## 4. IBGE e SIDRA

- Para recuperar e validar tabelas do IBGE, prefira a skill `govbr-ibge`, que confere cobertura territorial, divide consultas grandes e registra a procedência.
- Documentação da API Agregados: https://servicodados.ibge.gov.br/api/docs/ . API do SIDRA: https://apisidra.ibge.gov.br/ .
- Antes de consultar valores, leia os descritores da tabela em `apisidra.ibge.gov.br/DescritoresTabela/t/<tabela>`. Eles trazem o nome, as variáveis, os períodos disponíveis e as casas decimais.
- Em cada consulta, confirme tabela, variável, classificação ou categoria, nível territorial, período e unidade. Símbolo de ausência ou de supressão não é número.
- Na API Agregados, separe os períodos com `%7C`.

## 5. Banco Central

- Portal de dados abertos: https://dadosabertos.bcb.gov.br/ .
- Use os metadados da série (SGS e Olinda): frequência, unidade, revisão e intervalo máximo documentado.
- Não confunda variação mensal com variação acumulada. Para o IPCA, use a série oficial e confira a tabela do índice em vez de supor o código da série.

## 6. Conecta gov.br e Base dos Dados

- O catálogo Conecta tem acesso misto. Não chame SIAPE, Fala.BR (tratamento de manifestações), RNDS nem outros serviços restritos. Exportação desses sistemas que o servidor já tenha segue a regra de [arquivos locais](arquivos-locais.md).
- A Base dos Dados exige projeto no BigQuery e pode gerar custo. Use a simulação de custo (`dry-run`), o limite de bytes e a autorização do órgão. Não exporte dado pessoal para serviço externo.
- Registre a consulta SQL, o projeto (redigido se necessário), a tabela, a partição, a versão e a origem. A Base dos Dados é intermediária independente: cite o produtor original.

## 7. Resultado do teste de acesso de 2 de dezembro de 2026

Testes feitos em 2 de dezembro de 2026, sem credencial. Repita na data de uso e atualize o registro se o resultado mudar.

| Fonte | Resultado observado |
|---|---|
| IBGE, API Agregados (versão 3) | respondeu. A tabela 1737 (IPCA) foi consultada com a variável 63 (variação mensal) e com os períodos separados por `%7C` |
| IBGE, descritores do SIDRA | responderam em `apisidra.ibge.gov.br/DescritoresTabela/t/1737` |
| IBGE, API de valores do SIDRA | respondeu em 2026-12-07 com `/values/t/1737/n1/all/v/63/p/202501-202503`; HTTP 400 indica sintaxe, nível incompatível ou mais de 100 mil valores |
| Banco Central, API do SGS | respondeu com data e valor |
| PNCP, API de consulta | HTTP 403 neste ambiente; a página do Swagger carregou |
| Portal da Transparência, API | exige chave (HTTP 401 sem chave) |
| Transferegov, API | não verificada: o endereço base devolveu página HTML; o caminho precisa ser confirmado na página de dados abertos |
