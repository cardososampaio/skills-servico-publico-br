# Ingestão e contratos de API

Como coletar sem perder a rastreabilidade e sem prejudicar a fonte, e como avaliar uma integração de terceiros antes de usar.

## Conteúdo

1. Regras de coleta
2. Padrão de cliente HTTP
3. Paginação
4. O que `baixar.py` faz e não faz
5. Integrações de terceiros: candidatos, não homologados
6. Avaliação antes de aprovar uma integração

## 1. Regras de coleta

- Use cliente aprovado e consulta de leitura, com limite de tempo, de tamanho, de tentativas, de páginas e orçamento de requisições. Respeite cota e termos de uso.
- Trate autenticação, HTTP 204, 429, erros 5xx, resposta HTML inesperada, JSON inválido, cursor repetido, página vazia e os limites de cada fonte. Não contorne autenticação.
- Não confunda retorno vazio documentado com erro, nem com inexistência do fenômeno.
- Preserve os bytes brutos e os metadados de cada resposta. Quando o conector só entrega objeto já transformado, registre isso e preserve o conteúdo disponível, sem chamá-lo de original.
- O hash SHA-256 prova a integridade local, não a autenticidade do produtor. Quando o ambiente permitir, marque a pasta de coleta como somente leitura depois da coleta. Parquet é camada derivada e não substitui a preservação do original.
- Redija segredos em URLs, parâmetros e cabeçalhos. Se a resposta trouxer dados pessoais, não a exiba; grave no ambiente local e processe só com a avaliação do servidor (ver [arquivos locais](arquivos-locais.md)).
- Registre página, janela temporal, totais declarados, registros extraídos e completude. Acompanhe todos os cursores e partições e observe alterações durante a extração. Com truncamento ou falha, mantenha o manifesto parcial e não apresente agregados como universo completo.
- Reutilize arquivo já coletado só informando a data e a defasagem, e respeite a retenção institucional.

## 2. Padrão de cliente HTTP

- Acesse somente host público e endpoint de leitura autorizado, com certificado validado. Bloqueie redirecionamento não autorizado, esquema que não seja HTTPS, endereço privado, loopback, link-local e endpoint de metadados da infraestrutura. A lista de destinos permitidos fica no firewall ou proxy, não só no código. Verifique tamanho descomprimido e arquivo malicioso. Não faça raspagem de página de login.
- Defina tempo limite de conexão e de leitura, prazo global, limite de bytes e de páginas, orçamento de requisições e concorrência baixa. Em GET idempotente, 429 e 5xx transitórios permitem poucas tentativas com espera crescente e embaralhada, respeitando `Retry-After`. 401 e 403 exigem parar e revisar a autorização; 400 e 422 exigem revisar o contrato; 404 exige investigar endpoint e escopo.
- Não trate erro como zero. HTTP 204 é vazio apenas conforme a semântica documentada; não leia corpo vazio como JSON. HTTP 200 com HTML ou com payload de erro não é sucesso válido.
- Preserve, por página: bytes originais, status, horário UTC, cabeçalhos úteis e não sensíveis, URL e parâmetros redigidos, tipo MIME, codificação, tamanho e SHA-256. Verifique tipo de conteúdo, leitura do JSON, esquema, campos mínimos e totais declarados. Evite registrar segredos em log.
- Arquivo ZIP: limite de descompressão; rejeite caminho absoluto, `..`, link e executável inesperado.

## 3. Paginação

Antes de paginar, confirme a base do índice, o tamanho máximo por endpoint, se a navegação é por cursor ou por deslocamento, se a ordenação é estável e qual é o critério oficial de fim (`totalPaginas`, `totalRegistros`, `next` ou outro).

- Pare pela condição documentada, nunca por uma página vazia inesperada.
- Detecte página ou cursor repetido, ausência de progresso, divergência de totais, mudança durante a coleta e truncamento.
- Divida o intervalo em janelas sem lacuna ou sobreposição não controlada. Deduplique apenas pela chave correta e registre revisões.
- Se não houver como demonstrar a completude, declare a limitação no manifesto (`completeness` igual a `partial` ou `unknown`).
- Depois da coleta, confira os envelopes com `paginacao.py` conforme os [comandos da skill](../SKILL.md#fluxo-de-trabalho). APIs com cursor ou com 204 precisam de adaptador próprio.

## 4. O que `baixar.py` faz e não faz

O script aplica parte destas regras: só HTTPS, limites de tempo, bytes e tentativas, espera crescente, tratamento de 204 e de tipo inesperado, gravação dos bytes sem alteração e ocultação de segredo na consulta. Ele não filtra destino nem redirecionamento. Use-o somente se o ambiente autorizado restringir os destinos e redirecionamentos. No Perfil Núcleo, obtenha um arquivo público pela ferramenta autorizada ou peça a exportação oficial e processe-o localmente.

## 5. Integrações de terceiros: candidatos, não homologados

Nenhum servidor MCP ou skill de terceiros está homologado. Inspecionar o repositório não equivale a executar nem a aprovar. O status de cada candidato fica no registro [fontes-oficiais.csv](fontes-oficiais.csv), nas linhas de tipo `mcp` e `skill`.

| Projeto | O que avaliar | Onde consultar |
|---|---|---|
| MCP Brasil | descoberta e consulta multissetorial | registro, `mcp-brasil` |
| Dados Públicos MCP | ingestão e SQL local | registro, `dados-publicos-mcp` |
| MCP Dados BR | alternativa enxuta | registro, `mcp-dados-br` |
| Lake Brasil | alternativa de consulta | registro, `lakebrasil-mcp` |
| Gov Skills | referência de implementação para PNCP e Compras | registro, `gov-skills` |
| Awesome MCP Brasil | descoberta; não é autoridade | https://github.com/daniel-filius/awesome-mcp-brasil |
| Base dos Dados MCP | SQL no BigQuery; avaliar o projeto oficial | https://github.com/basedosdados/mcp |
| Base dos Dados SDK | tabelas tratadas | https://github.com/basedosdados/sdk |
| MCP comunitário Base dos Dados | candidato alternativo; confirmar se existe | https://github.com/JoaoCarabetta/basedosdados-mcp |
| MCP Portal da Transparência | candidato a partir do Swagger; confirmar se existe | https://github.com/dutradotdev/mcp-portal-transparencia |
| Playwright MCP | teste de painel local, só em ambiente isolado | https://github.com/microsoft/playwright-mcp |

O MCP Brasil documenta cinco metatools (ferramentas que listam, recomendam e planejam consultas): `listar_features`, `recomendar_tools`, `planejar_consulta`, `executar_lote` e `listar_datasets_disponiveis`. Confirme nomes, esquemas e disponibilidade em execução. Parte das funções de recomendação e de planejamento depende de modelo de linguagem opcional e de credencial. Não habilite envio a provedor adicional. Prefira um conjunto reduzido de ferramentas de leitura. Antes de `executar_lote`, examine as chamadas planejadas, os destinos, as cotas e o escopo. Não habilite opção que libere dado pessoal. Não instale todos os servidores indiscriminadamente.

## 6. Avaliação antes de aprovar uma integração

1. Inspecione o repositório: origem, versão ou commit, licença, dependências transitivas, scripts de instalação e vulnerabilidades conhecidas.
2. Verifique o que o componente faz: acesso a arquivos, variáveis de ambiente, subprocessos, destinos de rede e telemetria. Não confie em anotação "somente leitura" sem ler o código e as permissões reais.
3. Depois da aprovação da área de tecnologia e segurança, fixe versão e hashes. Execute primeiro em máquina virtual ou contêiner, com usuário limitado, sem segredo e com saída de rede restrita.
4. Teste uma operação não sensível e compare o resultado com a API oficial. Valide esquema e completude e registre as falhas.
5. Use transporte e autenticação documentados. Nunca execute comando devolvido por um servidor MCP.
6. Desabilite o que escreve em sistema externo, a ferramenta genérica de shell sem isolamento e o compartilhamento indiscriminado de arquivos.
7. Guarde token em cofre ou variável de ambiente aprovada, separado por origem e com privilégio mínimo. Não o exponha ao modelo.

Se o componente não for homologado, não instale: use o acesso direto autorizado.
