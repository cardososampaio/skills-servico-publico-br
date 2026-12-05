# Credibilidade e verificação

## Endereço, identidade e conteúdo

Forneça a `scripts/verificar_links.py` um arquivo com uma URL HTTPS pública por linha, ou uma lista JSON de URLs ou objetos com `url`. Selecione endereços pertinentes à pergunta, sem dado pessoal, segredo, sessão autenticada ou parâmetros de credencial. A validação de forma não classifica o dado nem autoriza a consulta.

| Saída do teste | O que registrar |
|---|---|
| `ok` ou `redirecionado` | O endereço respondeu. Confira o destino, a origem, a versão e o conteúdo antes de marcar a fonte `verificado`; enquanto faltar a leitura, use `nao_verificado` ou `indicio` se houver pista separada. |
| `nao_verificado` | O modo offline conferiu só a forma. Use a ferramenta de busca autorizada ou arquivo exportado para conferir a fonte. |
| `indisponivel` ou `falha_de_certificado` | Registre `indisponivel` e o motivo. Preserve a validação de certificado. |
| `erro_http` | Mantenha o código observado. Registre `exige_credencial` quando o serviço pedir autenticação; `bloqueado` quando recusar acesso automatizado; `indisponivel` quando a rota estiver fora do ar ou não localizada. Verifique o contexto antes de atribuir a causa. |
| `invalida` | Corrija o localizador a partir da publicação oficial ou deixe `nao_verificado`. O script não reimprime o endereço inválido de entrada nem abre destino fora da forma exigida. |

O teste de links termina com código `0` só quando todos os endereços responderam. No modo `--offline` o código é `1` porque a disponibilidade segue sem teste; leia `resumo` e `resultados` no JSON para distinguir forma inválida de endereço ainda não aberto.

Em erro 401 ou 403, o script registra só o código HTTP e o esquema anunciado no cabeçalho `WWW-Authenticate` (campo `www_authenticate`, por exemplo `Basic realm="Area restrita"`). O corpo da resposta nunca é lido nem guardado: nenhuma citação, token ou dado pessoal de página de erro entra no registro. Parâmetros de busca comuns como `keyword` e `signal` não são tratados como credencial; a conferência casa o nome do parâmetro por partes exatas (`token`, `api_key`, `access_token`, `senha`), não por substring.

Para referências com DOI, `scripts/verificar_referencias.py` compara o título e o ano informados com o registro bibliográfico. Forneça título e ano quando disponível na base; similaridade e diferença de ano compatível com versões online e impressa pedem confirmação antes da citação. Sem DOI, confira autoria, título, data e edição na base ou publicação de origem. Nenhuma verificação de metadados substitui conferir o trecho citado no texto integral.

## Registro de afirmações

Grave a lista em UTF-8 como `evidence/afirmacoes.json`. Também é aceito um objeto com a lista em `afirmacoes`. Declare `central: true` para qualquer afirmação cuja ausência mude a conclusão. Use os tipos `fato`, `estimativa`, `interpretacao` e `recomendacao`. Exemplo sintético de uma pendência secundária:

```json
[
  {
    "afirmacao": "A série passou a contar vínculos após a revisão.",
    "fonte": "Produtor fictício",
    "url": "https://exemplo.gov.br/serie",
    "citacao": "",
    "localizacao": "",
    "data_acesso": "2026-12-02",
    "status": "nao_verificado",
    "tipo": "fato",
    "central": false
  }
]
```

Para `verificado`, preencha `citacao` com trecho literal e `localizacao` com artigo, página, seção ou tabela. `data_acesso` é a data registrada da consulta (AAAA-MM-DD); se o acesso falhar, anote que é a data da tentativa na trilha de busca. Sem fonte, URL ou data conhecidas, registre a lacuna na minuta e na trilha sem preencher campos por suposição.

Fonte sem URL pública (arquivo local ou anexo com hash no manifesto) usa `origem` `arquivo_local` e `manifesto_hash` com o SHA-256 registrado, e a `url` pode ficar vazia. Exemplo sintético:

```json
[
  {
    "afirmacao": "A planilha local registra 120 atendimentos no trimestre.",
    "fonte": "Exportação do setor, arquivo local",
    "url": "",
    "citacao": "",
    "localizacao": "planilha local, aba atendimentos",
    "data_acesso": "2026-12-02",
    "status": "indicio",
    "tipo": "fato",
    "central": false,
    "origem": "arquivo_local",
    "manifesto_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
  }
]
```

Para valores numéricos, recalcule por caminho independente e concilie com `scripts/conciliar.py` (distribuído com esta skill; tolerância explícita por métrica). O manifesto da coleta ou análise é criado e verificado com `scripts/manifesto.py`; quando houver coleta ou análise, a entrega inclui o manifesto e a evidência de validação aplicável, conforme a seção de entrega da skill.

O validador confere estrutura e consistência dos campos. Ele não lê a fonte, não detecta citações inventadas ou divergências entre fontes, e não identifica valores incompatíveis. O autor da pesquisa confere essas condições antes de citar; quem revisa deve conseguir repetir a conferência.
