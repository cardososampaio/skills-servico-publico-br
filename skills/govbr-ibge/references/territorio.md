# Território: níveis, códigos e recortes

## Conteúdo

1. Níveis territoriais
2. Códigos e nomes
3. Recortes que não são nível do IBGE
4. Mudanças territoriais

## 1. Níveis territoriais

| Código | Nível |
|---|---|
| N1 | Brasil |
| N2 | Grande Região |
| N3 | Unidade da Federação |
| N6 | Município |
| N7 | Região Metropolitana (nas tabelas que a trazem) |
| N8, N9 | Mesorregião e microrregião geográficas |
| N14 | Região Integrada de Desenvolvimento (RIDE) |

O nível declarado nos metadados diz que a tabela usa aquele nível, não que todas as
localidades dele têm dado. Confira com `tabelas.py localidades TABELA NIVEL`.

## 2. Códigos e nomes

- Município tem código de 7 dígitos; os dois primeiros são a UF (26 = Pernambuco).
  Guarde códigos como texto.
- Nome não identifica município: 232 nomes se repetem entre UFs (por exemplo, "Bom
  Jesus" existe em PI, RN, PB, SC e RS). Use `localidades.py resolver` e peça a UF
  quando o nome for ambíguo.
- Os nomes do SIDRA vêm com a UF ("Recife (PE)" ou "Recife - PE"); a API de Localidades
  traz o nome sem a UF. Junte por código, nunca por nome.

## 3. Recortes que não são nível do IBGE

- Região metropolitana definida por lei estadual pode ter composição diferente da usada
  numa tabela. Para somar municípios de uma RM, peça ou cite a lista oficial de
  municípios e a lei; não presuma a composição.
- Agreste, sertão, territórios da cidadania e consórcios são recortes de outras
  instituições: monte a lista de municípios com fonte e some por código.
- Soma de municípios só vale para valores aditivos (população, domicílios, produção).
  Taxas, médias e índices não se somam: recalcule com numeradores e denominadores ou
  declare que não é possível.

## 4. Mudanças territoriais

- O número de municípios muda. A Divisão Territorial Brasileira de 2024 incluiu Boa
  Esperança do Norte (MT) e passou a 5.569 municípios (Agência IBGE Notícias,
  https://agenciadenoticias.ibge.gov.br/pt/agencia-noticias/43213-ibge-atualiza-estruturas-territoriais-do-pais.html ;
  a página pode recusar leitura automatizada). A API de Localidades devolvia
  5.571 registros em 7/12/2026, contando Brasília e Fernando de Noronha. Conte pela
  API na data do uso (`localidades.py contar`) e diga o que entrou na contagem.
- Município criado depois do início de uma série aparece com `...` nos anos anteriores
  à instalação (na tabela 6579, por exemplo, Aroeiras do Itaim, PI, e Balneário Rincão,
  SC, em 2001). Isso é ausência, não zero.
- Fernando de Noronha é distrito estadual de PE com código próprio. O Distrito Federal
  aparece como município (Brasília) e como UF (53).
- Em série longa, confira se desmembramentos mudaram o território comparado.
