# Download oficial

Comportamento observado por script em 7 de dezembro de 2026. Endereços e situação no
[registro de fontes](fontes-oficiais.csv) (`transparencia`, `transparencia-download`) e
os conjuntos em [conjuntos.csv](conjuntos.csv). Repita a verificação na data do uso.

## Onde estão os arquivos

- A página de downloads do portal (`portaldatransparencia.gov.br/download-de-dados`)
  serve ao navegador. A pedido por script, as páginas do portal respondem HTTP 405 com
  uma página "Human Verification" (AWS WAF). Essa verificação não é contornada.
- O link de cada arquivo no portal (`/download-de-dados/<conjunto>/<período>`) responde
  302 para o repositório da CGU:
  `https://dadosabertos-download.cgu.gov.br/PortalDaTransparencia/saida/<caminho>`.
  Os scripts montam o endereço no repositório diretamente, pelo registro de conjuntos.
  O repositório não apresentou desafio.
- O redirecionamento do portal não confere se o arquivo existe: devolve o nome mesmo
  para período não publicado.

## Respostas do repositório

| Resposta | Significado |
|---|---|
| 200 com ZIP | Arquivo publicado |
| 206 com 1 byte | Sondagem de existência (`Range: bytes=0-0`) bem-sucedida |
| 403 com XML `AccessDenied` | Arquivo inexistente: período não publicado ou nome errado. Não é bloqueio |
| HTML em lugar de ZIP | Não é dado; vira `.rejeitada.txt` |

O script não lê o corpo do 403 (o núcleo descarta corpo de erro). Um 403 de bloqueio na
borda do repositório teria a mesma aparência; se um período publicado no portal voltar
403, registre e peça o arquivo ao servidor.

Arquivos já publicados são regravados: em 7/12/2026 a execução de 202610 e 202611, as
despesas de 20261127 e o CEIS do dia tinham `Last-Modified` do mesmo dia. O `.meta.json`
guarda `last_modified` e `etag`; cite-os com a data da coleta, porque outra coleta do
mesmo período pode trazer outro conteúdo. Período ainda não terminado (mês ou ano
corrente) sai com a pendência `periodo_em_curso`.

## Formato dos CSV

Conferido em despesas, execução da despesa, CEIS, CNEP e Novo Bolsa Família:

- codificação ISO-8859-1 (Latin-1), sem BOM;
- separador ponto e vírgula, todos os campos entre aspas, fim de linha CRLF;
- vírgula decimal e ponto de milhar (`1.234,56`); negativos com sinal;
- datas `DD/MM/AAAA`; meses `AAAAMM` ou `AAAA/MM`;
- um ZIP pode ter vários CSV (o de despesas diárias tem 11).

Os arquivos conferidos não tinham campo com quebra de linha nem registro com colunas a
mais; arquivo exportado ou editado por outra ferramenta pode ter. `conferir_csv.py`
trata os dois casos.

## Periodicidade e defasagem

- Diária: despesas (documentos do dia de emissão) e cadastros de sanção (retrato do
  dia). Em 7/12/2026, o último dia de despesas publicado era 30/11/2026.
- Mensal: execução da despesa, favorecidos, transferências, cartões, benefícios,
  servidores (com sufixo, por exemplo `202609_Servidores_SIAPE`), PEP, compras e notas.
- Anual: orçamento da despesa, receitas e viagens. O nome do arquivo de viagens traz a
  data de extração (`2026_20261204_Viagens.zip`), que muda.
- Única: emendas parlamentares.
- Licitações: nenhum arquivo encontrado de 2024-05 em diante nos meses testados. Para
  período recente, use a API.

A defasagem muda por conjunto: rode `conjuntos.py descobrir` e diga na entrega qual
período foi usado e por quê.

## Tamanho

O Novo Bolsa Família de 2026-10 tem ZIP de 331 MB e CSV de cerca de 2 GB; o BPC, cerca
de 195 MB. Confira o espaço em disco. A conferência lê o CSV dentro do ZIP, sem extrair,
quando ele passa de `--max-extrair-mb`.

## Arquivo fornecido pelo servidor

Quando a rede falha ou o servidor já baixou, `baixar_conjunto.py --arquivo` copia o
arquivo para `raw/<UTC>/fornecidos/`, registra como anexo e confere. O nome precisa
trazer o conjunto e o período pedidos; se não trouxer, a conferência fica pendente.
A procedência é declarada por quem baixou: registre a data e o caminho no portal.
