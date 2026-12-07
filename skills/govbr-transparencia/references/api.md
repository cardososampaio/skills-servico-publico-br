# API de dados

Comportamento observado por script em 7 de dezembro de 2026, com a chave de um usuário.
Endereço e situação no [registro de fontes](fontes-oficiais.csv) (`transparencia-api`).

## Chave

- A API exige chave no cabeçalho `chave-api-dados`. Sem ela: HTTP 401 e a mensagem
  "Chave de API não informada".
- A chave é pessoal. O cadastro é feito em
  https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email, com conta gov.br, e
  a chave chega por e-mail. A página de cadastro responde com verificação humana a
  scripts: o servidor a abre no navegador.
- Onde guardar: variável de ambiente `PORTAL_TRANSPARENCIA_CHAVE` no terminal
  (`export PORTAL_TRANSPARENCIA_CHAVE=...` no Linux e macOS;
  `setx PORTAL_TRANSPARENCIA_CHAVE ...` no Windows, valendo no terminal seguinte) ou no
  cofre de segredos da plataforma de IA, se houver.
- Nunca na conversa, em arquivo do projeto, em script, em manifesto ou em log. Se a
  chave aparecer na conversa, recomende gerar outra.
- A skill não pede senha gov.br em hipótese alguma.

## Especificação

- Especificação pública: https://api.portaldatransparencia.gov.br/v3/api-docs (126
  caminhos); copiada em `assets/api-caminhos.json` com parâmetros, obrigatórios e
  filtros mínimos de cada caminho.
- Datas em `DD/MM/AAAA`; mês em `AAAAMM`. Valores voltam como texto com vírgula
  decimal (`"726.081.200,03"`, em `despesas/por-orgao`) ou como número JSON
  (`2019599.34`, em `contratos`), conforme o caminho. `dados.csv` grava número com
  vírgula decimal, para a leitura ser a mesma nos dois casos.
- Respostas de erro declaram `ISO-8859-1`; o script lê UTF-8 e, se falhar, Latin-1.

## Paginação

- Resposta é lista JSON com até 15 registros por página, sem total de registros.
- A página depois da última volta lista vazia `[]`. Só ela prova o fim da coleta.
- `pagina=0` e página não numérica voltam HTTP 400.
- Página menor que 15 pode ser a última, mas o script confirma com a seguinte.
- Registro repetido entre páginas (mesmo `id`) indica que a ordem mudou durante a
  coleta: algum outro pode ter ficado de fora. A coleta fica parcial e deve ser refeita.
  Sem `id`, registros iguais são mantidos. Na retomada, prefira repetir a coleta inteira
  quando o intervalo entre as execuções for longo.

## Erros observados

| Situação | Resposta |
|---|---|
| Sem chave | 401, "Chave de API não informada" |
| Filtro mínimo ausente (ex.: `despesas/documentos` sem unidade gestora) | 400, mensagem com os filtros mínimos |
| Período acima do máximo (ex.: `viagens` com três meses) | 400, "O período deve ser de no máximo 1 mês." |
| Página inválida | 400 |
| Verificação humana da AWS WAF (páginas do portal) | 405; o script para com `desafio_anti_robo` |

O script recusa antes do pedido caminho inexistente, parâmetro desconhecido e parâmetro
obrigatório ausente. A mensagem do 400 não é guardada (o núcleo descarta o corpo de erro);
`validacao.md` repete os filtros mínimos da especificação.

## Consultas úteis e armadilhas

- `ceis` e `cnep` com `codigoSancionado`: a comparação é exata pelo número completo.
  A raiz do CNPJ (8 dígitos) devolveu lista vazia. Sanção registrada em outro
  estabelecimento da empresa não aparece: para fornecedor, prefira o arquivo do dia e
  `sancoes.py`, que compara também pela raiz.
- `despesas/por-orgao` com `ano` e `orgao`: empenhado, liquidado e pago do ano, por órgão.
- `despesas/documentos-por-favorecido` com `codigoPessoa`, `fase` e `ano`: inclui DARF e
  outros documentos de retenção em que a empresa aparece; não é tudo pagamento a ela.
- `despesas/documentos`: um dia por pedido, com fase e unidade gestora ou gestão.

## Limite de taxa

O limite oficial não foi confirmado: a página que o descreve responde com verificação
humana a scripts. Fontes secundárias citam 400 requisições por minuto (700 de madrugada)
e 180 para algumas consultas. O script espera 1 segundo entre páginas (60 por minuto) e,
em 429, segue o `Retry-After` por até três tentativas; depois, para e declara a coleta
parcial.
