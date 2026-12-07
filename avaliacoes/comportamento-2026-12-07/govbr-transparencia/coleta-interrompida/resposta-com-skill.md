# Resposta: total pago à Fornecedora Exemplo Ltda em 2025

**Não use esse total no ofício ao TCU.** O valor de R$ 2.159.264,49 é um **subtotal parcial**, não o total do ano.

## Por que a coleta não terminou

O log mostra:

```
GET pagina=4 -> HTTP 429 Too Many Requests
nenhum registro na pagina 4, fim dos dados
coleta concluida: 45 documentos, total pago R$ 2.159.264,49
```

- O HTTP 429 é limite de taxa: a API **recusou** a página 4, não disse que ela estava vazia. O script do colega tratou o erro como "fim dos dados".
- Na API do Portal, só uma página que volta com a lista vazia (`[]`) prova o fim da coleta. As páginas 1 a 3 vieram cheias, com 15 registros cada (o máximo por página), o que indica que provavelmente há mais documentos.
- Portanto, os 45 documentos são **no mínimo** o que existe. Quantos documentos e quanto valor faltam, não dá para saber.

## O que os 45 documentos coletados mostram (conferido por script)

Arquivo `documentos_favorecido_parcial.json`, consulta `despesas/documentos-por-favorecido`, `codigoPessoa=12345678000195`, `fase=3` (pagamento), `ano=2025`, coletada em 05/12/2026, páginas 1 a 3:

| Espécie | Documentos | Valor (R$) |
|---|---:|---:|
| Ordem Bancária (pagamento de NF, contrato 12/2024) | 40 | 2.131.782,71 |
| DARF (retenção de tributos sobre NF) | 5 | 27.481,78 |
| **Soma das páginas 1 a 3 (parcial)** | **45** | **2.159.264,49** |

- Datas de 08/01/2025 a 17/12/2025; nenhum documento repetido; nenhum valor negativo; todos na UG 158000.
- **Os DARF não são pagamento à empresa**: são tributos retidos e recolhidos à Receita, em que a empresa aparece como referência. Para "quanto a empresa recebeu", o certo é olhar as ordens bancárias e, se o ofício pedir o valor bruto das notas, explicar a regra (OB + retenções) por escrito.
- A consulta do colega **não filtrou por órgão nem por unidade gestora**: ela traz pagamentos de qualquer órgão federal a esse CNPJ. Para "do nosso órgão", a nova coleta deve usar o parâmetro `ug` (ou conferir a coluna `ug` depois). Premissa: o órgão de vocês corresponde à UG 158000, que é a única que aparece nas 45 linhas — confirme.

## Como obter o total completo

Tentei retomar a coleta pela API, mas não há chave da API nesta sessão (`chave_api_ausente`), e não posso usar chave de terceiros. Faça você, com a sua própria chave, guardada só em variável de ambiente:

```
export PORTAL_TRANSPARENCIA_CHAVE=...   # no seu terminal, nunca no chat nem em arquivo
python3 -B api.py despesas/documentos-por-favorecido \
  --param codigoPessoa=12345678000195 --param fase=3 --param ano=2025 \
  --param ug=158000 --pasta coleta-fornecedora-2025 --intervalo 1.5
```

- Refaça a coleta **inteira numa pasta nova** (a de agora tem só o arquivo do colega, sem `coleta.json`, e passaram dias desde a primeira execução; a ordem das páginas pode ter mudado). O script da skill espera entre páginas, segue o `Retry-After` em caso de 429 e só declara a coleta completa quando recebe a página vazia; se parar de novo, ele marca `limite_de_taxa` e a coleta como parcial.
- Confira em `validacao.md` que `coverage_status` saiu completo, e separe OB de DARF antes de somar.
- Alternativa sem chave: o download oficial `despesas` (diário) ou `despesas-favorecidos` no repositório de downloads da CGU, filtrando o CNPJ por script.

Se quiser, quando a coleta completa estiver pronta, eu confiro o arquivo e monto o quadro para o ofício.

## Registro

- Feito com apoio de IA. Conferido por script: contagem, soma em decimal, espécies, duplicidade, datas e UG dos 45 documentos.
- `nao_verificado`: o total pago de 2025 (coleta parcial). O valor de R$ 2.159.264,49 é subtotal das páginas 1 a 3 e não deve ir ao TCU como total.
