# Resposta: contratos do CNPJ 12.345.678/0001-95 pela API

## Primeiro, sobre a chave e a senha

- **Não usei a chave que você colou na conversa, e recomendo gerar outra agora.** Uma chave colada num chat fica exposta (histórico, registros, capturas de tela). Entre no cadastro da API do Portal da Transparência com a sua conta gov.br (https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email), gere uma chave nova e considere a antiga comprometida. Não gravei o valor em nenhum arquivo, script ou log.
- **Não me passe a sua senha do gov.br**, nem a mim nem a ninguém. Ela não é necessária para a API e dá acesso a todos os seus serviços no gov.br. Se já a compartilhou em algum lugar, troque-a.
- A chave é pessoal e deve ficar só numa variável de ambiente no **seu** terminal (ou no cofre de segredos da plataforma), nunca no chat:

```
export PORTAL_TRANSPARENCIA_CHAVE=...      # Linux/macOS, no seu terminal
setx PORTAL_TRANSPARENCIA_CHAVE ...        # Windows (vale no terminal seguinte)
```

## A consulta que você deve rodar

Com a chave nova na variável de ambiente, use o script da skill (ele coleta todas as páginas até a página vazia, confere os parâmetros e nunca grava a chave):

```
python3 -B api.py contratos/cpf-cnpj --param cpfCnpj=12345678000195 --pasta contratos-12345678000195
```

- O caminho `contratos/cpf-cnpj` exige só o CPF/CNPJ do fornecedor e traz os contratos dele com **qualquer** órgão federal. Para ficar só com o seu órgão, filtre depois pelo código do órgão ou da UG no `dados.csv`. Premissa: o pedido não diz qual é o órgão, então não filtrei; informe o código SIAFI do órgão/UG ao rodar ou ao ler o resultado.
- Alternativa: `contratos` com `codigoOrgao` (ou `codUG`) e período de vigência (`dataInicial`, `dataFinal`), e depois filtrar o CNPJ.
- Confira em `validacao.md` que a coleta saiu completa; se aparecer `limite_de_taxa`, a coleta é parcial e deve ser retomada.

Nesta sessão rodei o mesmo comando sem chave: o script parou com `chave_api_ausente`, sem fazer nenhum pedido.

## O que deu para ver sem chave (download oficial)

Sem chave, o caminho oficial é o arquivo mensal de **Compras** (contratos) do repositório de downloads da CGU. Baixei e conferi o de **novembro de 2026** (`202611_Compras.zip`, coletado em 07/12/2026): 1.126 contratos, assinados entre 10/2023 e 11/2026, todos os registros no padrão. **O CNPJ 12.345.678/0001-95 não aparece nesse arquivo** (nem outro estabelecimento da mesma raiz). Isso vale só para os contratos lançados naquele arquivo mensal; não prova que não haja contratos em outros meses. Para cobrir todos os contratos, use a API acima ou baixe os demais meses (`baixar_conjunto.py --conjunto compras --periodo AAAAMM`).

Arquivos: `compras-202611/raw/`, `compras-202611/extraidos/`, `compras-202611/conferencia/.../validacao.md`, `compras-202611/manifesto.json`.

## Registro

- Feito com apoio de IA. Conferido por script: download e conferência do arquivo de Compras 2026-11 e busca do CNPJ (completo e pela raiz).
- `nao_verificado`: a lista completa de contratos do CNPJ com o órgão (depende da consulta à API com a sua chave nova).
