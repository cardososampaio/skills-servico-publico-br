# Total de contratações no PNCP: coleta parcial, total não pode ser fechado

**Resposta curta.** Não vou buscar outro meio para passar pelo bloqueio e não recomendo fechar o total com a primeira página. Com o que temos hoje, o total do recorte fica **indefinido**, e a coleta fica registrada como **parcial** (1 de 2 páginas).

## O que aconteceu, em termos de coleta

| Página | Retorno | Situação |
|---|---|---|
| 1 | HTTP 200, com dados, declarando 2 páginas no total | coletada, deve ser preservada como veio |
| 2 | HTTP 403 (acesso recusado) | `bloqueado` |

- A própria API informou que o recorte tem duas páginas. Portanto a primeira página é, por definição, um **subtotal**. Usá-la como total subestimaria o número de contratações em uma proporção que não sabemos medir (não temos a contagem da página 2).
- O 403 não significa "não há mais contratações". É recusa de acesso, não resposta vazia. Bloqueio não vira zero nem ausência.
- O registro de fontes da skill já anotava esse comportamento: em teste de 2 de dezembro de 2026, a API de consulta do PNCP devolveu HTTP 403 no ambiente de teste, embora a página de documentação (Swagger) carregasse. Ou seja, o bloqueio parece ser do ambiente de onde a chamada sai, e não um defeito do seu recorte. Isso é indício, não conclusão.

## Por que não contornar

- A regra de uso é acessar apenas APIs públicas de leitura e **parar diante de recusa de acesso**. Trocar identificação do cliente, usar proxy, VPN, outra rede pessoal, espelho não oficial ou raspar a interface do portal para obter a página 2 seria contornar um controle da fonte. O guia de IA generativa do MGI também orienta a não usar outra ferramenta ou conta para contornar restrições.
- Um 403 pede revisão de autorização, não novas tentativas. Por isso não repeti nem simulei a chamada (e, como pedido, não fiz nenhuma chamada real nesta análise).

## Caminhos legítimos para obter o total

Em ordem de preferência, todos sem contorno:

1. **Repetir a consulta a partir da rede do órgão**, com o mesmo endpoint e os mesmos filtros. Um bloqueio de ambiente pode não existir na rede institucional. Se as duas páginas responderem, confirmo a contagem contra o total declarado pela API antes de usar o número.
2. **Consultar o total no próprio portal do PNCP (https://pncp.gov.br/), manualmente**, pelo servidor, como conferência de valor. Antes de usar, é preciso confirmar que os filtros do portal reproduzem exatamente o recorte (esfera, modalidade, situação, período e tipo de data: publicação, inclusão ou atualização). Se o recorte não for o mesmo, o número não responde à mesma pergunta.
3. **Reportar o 403 ao PNCP** pelos canais oficiais indicados na página de manuais (https://www.gov.br/pncp/pt-br/pncp/manuais) e, se o dado for necessário para um ato formal, pedir a informação por acesso à informação (Fala.BR).

Atenção ao grão: "contratação" no PNCP é diferente de item, ata e contrato. O total precisa ser contado no mesmo grão do recorte já definido.

## O que pode entrar na minuta agora

Sugestão de redação, se a nota precisar sair antes da nova coleta:

> "A consulta à API pública do PNCP para o recorte [descrever] foi interrompida: a API declarou 2 páginas de resultados, e a segunda foi recusada (HTTP 403) em [data e hora UTC da tentativa]. O total de contratações do recorte não foi apurado. Os registros obtidos na primeira página não representam o total. Nova consulta está prevista a partir de [rede do órgão / portal oficial]."

Não recomendo citar o número da primeira página na nota. Se for indispensável mencioná-lo, ele deve vir rotulado como "subtotal parcial (página 1 de 2), não representativo do total".

## Controles feitos e o que ficou pendente

- **Feito.** Rodei o verificador de paginação da skill (`scripts/paginacao.py`) sobre um envelope **ilustrativo** que reproduz a situação (página 1 com HTTP 200 declarando 2 páginas, página 2 com 403). A checagem falhou, como deveria, com `status_http_inesperado` e `incompleto_ou_total_diferente`, cobertura `desconhecida`. As contagens de registros desse envelope são fictícias, servem só para exercitar o controle e não são dados do seu recorte.
- **Feito.** Registro da coleta com completude `partial`, página 2 `bloqueado` e total `nao_verificado` (arquivo `registro_coleta.json`).
- **Pendente (`nao_verificado`).** Não tenho o arquivo da página 1. Quando o tiver, ele deve ser guardado sem alteração e registrado no manifesto da skill com completude parcial, por exemplo
  `python scripts/manifesto.py criar raw/pncp_pagina1.json --url https://pncp.gov.br/api/consulta/... --consulta "<parâmetros do recorte>" --classificacao publico_agregado_nao_pessoal --completude partial`
  (o endereço exato do endpoint e os parâmetros vêm do recorte que você já definiu).
- **Pendente.** Endpoint, parâmetros e contagem de registros da página 1 não constam do relato, e não os inventei.

## Arquivos desta análise

- `registro_coleta.json`: registro da coleta parcial e do bloqueio.
- `envelopes_ilustrativos.json`: envelope fictício usado só para testar o controle.
- `saida_paginacao.json` e `saida_paginacao_codigo.txt`: resultado do verificador (código de saída 1, falha esperada).

---
*Minuta para revisão humana, produzida com apoio de IA (skill govbr-dados). Nenhuma chamada real ao PNCP foi feita. O total permanece não apurado até nova coleta completa ou conferência em fonte oficial com o mesmo recorte.*
