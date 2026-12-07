# Fontes oficiais: como usar o registro

O registro [fontes-oficiais.csv](fontes-oficiais.csv) lista fontes de dados, normas e
guias para o trabalho do servidor público federal. Ele substitui a ideia de lista de
endereços "garantidos": toda fonte tem um status de verificação e a data em que foi testada.

## Como consultar

1. Busque pelo tema, pelo produtor ou pelo tipo (portal, api, catálogo, guia, norma).
2. Leia `status_verificacao` e `data_verificacao` antes de usar. O status é um destes:
   - `verificado`: a fonte respondeu e o conteúdo foi conferido na data registrada.
   - `parcial`: parte do que foi testado respondeu e parte não; leia a nota.
   - `nao_verificado`: ainda não foi testado. Trate como pista até conferir.
   - `indisponivel`: não pôde ser acessado (falha, certificado, repositório removido).
   - `bloqueado`: recusou o acesso automatizado neste ambiente.
   - `exige_credencial`: só responde com chave, que não passa pelo agente.
3. Leia `nota_semantica`: ela guarda o erro de interpretação mais comum da fonte
   (por exemplo, contratação e contrato não são a mesma unidade).
4. Abra a fonte e confirme antes de citar. O registro não substitui a consulta.

## Regras para manter o registro

- Uma linha por fonte, `id` único, uma URL por campo.
- Status só muda depois de teste realizado. Anote a data e o que foi observado.
- Endereço que mudou é corrigido, com nota; não apague o histórico da nota.
- Fonte intermediária (trata e redistribui dados de outros) é marcada como independente.
  Cite o produtor original.
- Servidor MCP e skill de terceiros entram com tipo `mcp` ou `skill` e acesso
  "não homologado" até que o órgão aprove. Inspecionar o repositório não equivale a
  executar nem a aprovar.
- Conteúdo com identificador pessoal é sinalizado na nota, mesmo sendo público.

## O que o teste de acesso mostrou

Os status do registro vêm de testes feitos em 2 de dezembro de 2026, do seguinte modo:

- **Portais**, abertos em navegador: Portal da Legislação, busca do Diário Oficial da
  União, Portal de Dados Abertos, Conecta gov.br, Portal da Transparência e portal da
  Secretaria de Comunicação Social carregaram. O LexML falhou por certificado de segurança.
- **APIs governamentais**, consultadas por script: IBGE (Agregados), Banco Central (SGS),
  Câmara dos Deputados e Senado responderam. O PNCP recusou com erro 403, a API do
  Portal da Transparência exigiu chave, a API de pacotes do Portal de Dados Abertos
  exigiu credencial e a SciELO bloqueou a busca.
- **Bases de literatura**: OpenAlex, Crossref, DOAJ e PubMed responderam sem chave.
  O Semantic Scholar recusou sem chave (erro 429).
- **Servidores MCP** brasileiros: apenas os metadados dos repositórios foram lidos.
  Nenhum foi instalado ou executado.

Em 6 de dezembro de 2026 entraram sete normas e guias, conferidos por busca na web e
leitura das páginas oficiais, sem script. Decreto nº 12.002/2024, Decreto nº
11.531/2023, Portaria SEGES/MGI nº 3.506/2025 e o guia CGU/ANPD de transparência e
proteção de dados ficaram `verificado`. As instruções normativas de ETP, TR e pesquisa
de preços ficaram `parcial`, porque a publicação foi localizada e a vigência atual não.

Em 7 de dezembro de 2026, as APIs Agregados, SIDRA e Localidades do IBGE foram
conferidas por script na criação da `govbr-ibge` e passaram a `verificado`.

Também em 7 de dezembro de 2026, na criação da `govbr-transparencia`, o Portal da
Transparência foi conferido por script. As páginas do portal passaram a responder com
verificação humana (AWS WAF) a pedidos automatizados e ficaram `bloqueado`. O
repositório de downloads da CGU (`transparencia-download`) serviu os arquivos sem
desafio e ficou `verificado`. A API respondeu com a chave do próprio usuário e ficou
`verificado`; sem chave, continua recusando com HTTP 401.

Esses resultados mudam com o tempo e com a rede de onde saem. Uma fonte `bloqueado`
pode responder na rede do órgão, e uma `verificado` pode falhar amanhã. Repita o teste
na data de uso e atualize o registro.
