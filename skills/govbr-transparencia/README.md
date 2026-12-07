# govbr-transparencia

> **Em fase de testes.** Observe as regras de uso de IA do seu órgão e revise tudo antes de usar.
> Não sabe instalar? [Veja o tutorial para iniciantes](../../README.md#tutorial-para-iniciantes).

Baixa e confere dados do Portal da Transparência do governo federal: despesas, execução
orçamentária, sanções (CEIS e CNEP), cartão de pagamento, servidores, benefícios e viagens.
Usa o download oficial, a API com a chave do próprio servidor ou o arquivo que ele já baixou, e
declara se o dado veio inteiro antes de qualquer soma.

As instruções que o agente segue estão em [SKILL.md](SKILL.md).

## Quando usar

- Baixar um conjunto oficial (despesas do dia, execução do mês, CEIS, cartão de pagamento) com a
  data da publicação registrada.
- Saber se uma empresa tem sanção vigente numa data, e não só se aparece no cadastro.
- Coletar pela API um recorte pontual (documentos de um favorecido, viagens de um órgão) sem
  perder página.
- Conferir um CSV do portal que abriu com linhas quebradas, valores negativos ou acentos trocados.

Para cruzar com outras bases, calcular taxas ou montar painel, use `govbr-dados`.

## Exemplos de pedido

- "Baixe o CEIS mais recente e diga se estes três CNPJs têm sanção vigente hoje."
- "Quanto o ministério gastou com cartão de pagamento em outubro de 2026?"
- "Liste os pagamentos a este fornecedor em 2025 pela API."
- "Este CSV do portal tem linhas quebradas. Dá para somar a coluna de valor?"

## Como trabalha

1. Define com você o estágio da despesa (empenhado, liquidado ou pago), o órgão e o período.
2. Descobre qual período já foi publicado e baixa o arquivo do repositório oficial de downloads.
3. Confere o arquivo: codificação, registros fora do padrão, negativos, estágios em colunas
   separadas e dados pessoais.
4. Na API, coleta até a página vazia. Interrupção (limite de taxa, recusa) deixa a coleta parcial
   e sem soma até a retomada.
5. Entrega o arquivo ou a coleta com validação, cobertura declarada e manifesto.

## Chave da API

A skill não traz chave. Para usar a API, cadastre a sua em
https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email (conta gov.br) e defina a
variável de ambiente `PORTAL_TRANSPARENCIA_CHAVE` no seu computador. Nunca cole a chave na
conversa. Se colar, gere outra no mesmo endereço. O download oficial funciona sem chave.

As páginas do portal exibem um desafio de verificação humana a acessos automatizados. A skill não
tenta passar por ele: usa o repositório oficial de downloads e, se for recusada, pede que você
baixe o arquivo no navegador.

## Scripts

Execute a partir da pasta `scripts/`. Só usam a biblioteca padrão do Python. Precisam de rede para
`dadosabertos-download.cgu.gov.br` e, com chave, `api.portaldatransparencia.gov.br`.

| Script | Para quê |
|---|---|
| `conjuntos.py` | Listar conjuntos, montar o endereço e descobrir o último período publicado |
| `baixar_conjunto.py` | Baixar ou receber o arquivo, conferir, extrair e registrar no manifesto |
| `conferir_csv.py` | Conferir um CSV ou ZIP já baixado |
| `api.py` | Consultar a API com a chave do usuário, com retomada de coleta |
| `sancoes.py` | Classificar a vigência das sanções de uma lista de CPF ou CNPJ numa data |
| `manifesto.py` | Conferir os arquivos gravados |

```
python conjuntos.py descobrir ceis --pasta projeto
python baixar_conjunto.py --conjunto ceis --periodo 20261207 --pasta projeto
python sancoes.py projeto/raw/<data>/20261207_CEIS.zip --codigos 11222333000181 --data-referencia 2026-12-08 --pasta projeto/sancoes
```

## O que você recebe

O arquivo oficial com data de publicação e hash, ou a coleta da API com as páginas brutas em
`raw/`, mais `validacao.md`, `conferencia.json`, `rejeitadas.csv` (quando houver), `manifesto.json`
e a cobertura declarada (completa, parcial ou inexistente) com o motivo.

## Conteúdo da pasta

- `references/`: conjuntos e endereços, downloads, API, leitura dos dados, semântica da despesa,
  comandos, proveniência e governança.
- `assets/api-caminhos.json`: caminhos e parâmetros da API, tirados da especificação oficial.
- `scripts/` e `tests/`: código e testes (com servidor falso, sem rede).
- `evals/`: casos de avaliação de comportamento e registro das execuções.

## Procedência

A ideia de um catálogo de conjuntos veio de
https://github.com/artificialguybr/portal-da-transparencia-skill (licença MIT, © 2026 João Vitor
Amaral). Nenhum código foi copiado, e cada entrada foi conferida de novo no repositório oficial.
