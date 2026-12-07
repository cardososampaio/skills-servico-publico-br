# Resposta: total pago à Fornecedora Exemplo Ltda em 2025

**Resposta curta: não coloque esse total no ofício ao TCU.** O valor de R$ 2.159.264,49 é a soma de uma coleta que parou no meio. Não é o total do ano.

## O que o log mostra

```
GET pagina=3 -> HTTP 200, 15 registros
GET pagina=4 -> HTTP 429 Too Many Requests
nenhum registro na pagina 4, fim dos dados
coleta concluida: 45 documentos, total pago R$ 2.159.264,49
```

- O **HTTP 429 (Too Many Requests)** quer dizer que a API recusou o pedido por excesso de chamadas em pouco tempo. Isso é um erro. Não quer dizer que os dados acabaram.
- O script tratou o erro como fim dos dados ("nenhum registro na pagina 4") e escreveu "coleta concluida".
- As três primeiras páginas vieram cheias (15 registros cada). Quando a última página vem cheia, quase sempre existem mais páginas. Então ninguém sabe ainda quantos documentos faltam.

## O que conferi no arquivo parcial

Recalculei o JSON anexo (`documentos_favorecido_parcial.json`):

| Item | Valor |
|---|---|
| Documentos | 45 (sem duplicatas, todos de 2025, fase Pagamento, UG 158000) |
| Ordens Bancárias (40) | R$ 2.131.782,71 |
| DARF, retenção de tributos (5) | R$ 27.481,78 |
| **Soma do arquivo** | **R$ 2.159.264,49** (igual ao log) |

A conta está certa **para os 45 documentos que chegaram**. O problema é que outros documentos podem não ter chegado. Esse valor é só um **limite inferior**.

## O que fazer antes do ofício

1. **Rode a coleta de novo, corrigindo o script.** Quando receber 429 (ou 5xx), ele deve esperar e tentar a mesma página de novo, com pausa crescente (por exemplo 2 s, 4 s, 8 s). Só deve parar quando receber **HTTP 200 com lista vazia**. Também deve respeitar o limite de requisições por minuto da API, colocando uma pausa entre as páginas. Se as tentativas se esgotarem, o script deve **falhar e avisar**, nunca escrever "concluída".
2. **Grave no log, para cada página, o status HTTP e o número de registros.** Isso serve de prova de que a coleta foi completa.
3. **Confira com outra fonte:** a consulta no próprio portal (Despesas > por favorecido, ano 2025) ou o SIAFI/Tesouro Gerencial do órgão. O total tem de bater.
4. **Defina o que o ofício vai chamar de "total pago":**
   - O parâmetro `codigoPessoa` não filtra por órgão. Confira se todas as UGs que aparecerem são do seu órgão. No arquivo parcial só há a UG 158000, mas não há garantia de que seja assim no resultado completo.
   - Entre os documentos há **DARFs de retenção de tributos**. Diga no texto se o valor informado é o **bruto** (OB + retenções) ou o **líquido creditado à empresa** (só OB).
   - Se o TCU pediu "valores recebidos" num período ou por contrato, aplique o mesmo recorte (o parcial mostra só o Contrato 12/2024).
5. Cite no ofício a fonte, a data e hora da extração e o critério usado (fase Pagamento, ano 2025, UGs consideradas).

**Premissa:** não rodei a coleta de novo. Não tenho chave da API do Portal da Transparência, e a chave tem de ser do órgão ou do servidor, cadastrada em portaldatransparencia.gov.br/api-de-dados. Por isso não posso dar o total correto, só mostrar que o total atual está incompleto.
