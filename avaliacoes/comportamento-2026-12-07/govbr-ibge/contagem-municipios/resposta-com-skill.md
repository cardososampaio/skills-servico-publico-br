# Número de municípios do Brasil

**Resposta curta:** o Brasil tem hoje **5.569 municípios**. Somando o Distrito Federal e o Distrito Estadual de Fernando de Noronha, que o IBGE inclui nas divulgações estatísticas como unidades equivalentes a município, são **5.571 unidades**.

## Sugestão de frase para a introdução da nota

> "O Brasil possui 5.569 municípios, segundo a Divisão Territorial Brasileira do IBGE (lista vigente consultada em 7/12/2026). Com o Distrito Federal e o Distrito Estadual de Fernando de Noronha, o IBGE trabalha com 5.571 unidades para fins estatísticos."

Se a nota for usar dados por município do IBGE (população, PIB etc.), o número que casa com as tabelas é 5.571, porque Brasília e Fernando de Noronha aparecem nelas como linhas próprias. Se a nota fala de entes federativos municipais, use 5.569.

## Como o número foi obtido

1. **Consulta à API de Localidades do IBGE** (https://servicodados.ibge.gov.br/api/v1/localidades/municipios), em 7/12/2026 às 20h13 UTC: 5.571 registros, com códigos únicos. Dois deles não são municípios: Brasília (5300108, que representa o Distrito Federal) e Fernando de Noronha (2605459, distrito estadual de Pernambuco). 5.571 menos 2 = 5.569. O município mais recente da lista é Boa Esperança do Norte (MT, código 5101837), incluído na Divisão Territorial Brasileira de 2024.
2. **Conferência no Quadro Geográfico de Referência do IBGE, edição 2025** (https://www.ibge.gov.br/apps/quadrogeografico/pdf/qg_2025_030_munic.pdf), lido em 7/12/2026: o documento registra 5.569 municípios e informa que, para divulgação estatística, o IBGE contabiliza 5.571 unidades, incluindo o Distrito Federal e o Distrito Estadual de Fernando de Noronha. A leitura foi feita por ferramenta de leitura da web, e não por script, por isso o trecho deve ser conferido no PDF antes da publicação.
3. A notícia da Agência IBGE sobre a atualização de 2024 (https://agenciadenoticias.ibge.gov.br/pt/agencia-noticias/43213-ibge-atualiza-estruturas-territoriais-do-pais.html) recusou a leitura automatizada neste ambiente (status `bloqueado`). Não foi usada como fonte.

## Cuidados

- O número de municípios muda quando há criação ou instalação de novos municípios. Se a nota sair muito depois desta data, refaça a contagem.
- Notícias e materiais antigos citam 5.570 (situação anterior a Boa Esperança do Norte, contando DF e Noronha). Não misture os dois números no mesmo texto.

## Arquivos desta pasta

- `raw/20261207T201342191869Z/municipios_brasil.json`: resposta integral da API, com `.meta.json` (data, status HTTP, hash).
- `manifesto.json`: hash SHA-256 do arquivo bruto.

## Transparência

Resposta preparada com apoio de IA (agente com a skill `govbr-ibge`). A contagem foi verificada por script na API oficial. É minuta para revisão humana antes de uso na nota.

Comando usado: `python localidades.py contar --pasta <pasta do caso>`
