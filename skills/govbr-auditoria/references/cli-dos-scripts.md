# CLI dos scripts do fluxo de auditoria

A CLI completa dos scripts usados no procedimento de auditoria. Os scripts do núcleo imprimem JSON no contrato semântico de saída; ver [procedimento e registro](procedimento-e-registro.md) para o protocolo completo.

## CLI dos scripts do fluxo

Comandos a partir da pasta da skill (`skills/govbr-auditoria/`). Os scripts
do núcleo imprimem JSON em stdout no contrato semântico de saída
(`execution_status`, `validation_status`, `verification_status`,
`coverage_status`, `blocking_issues`, `next_action`, mais os campos próprios
de cada script). No modo padrão (`--modo estrito`), o código de saída é 0
apenas quando o resultado é favorável; com `--modo diagnostico`, o código é
0 quando o script executou e declarou as pendências em `blocking_issues`.
Código 0 nunca é, isoladamente, autorização para usar um resultado: antes
de usar, confira `verification_status`, `coverage_status` e
`blocking_issues`.

### `manifesto.py` — congela e verifica a versão examinada

```
python scripts/manifesto.py criar DADOS.csv --raiz PROJETO --url URL --periodo 2025 --consulta "parametro=valor" --classificacao publico_agregado_nao_pessoal
python scripts/manifesto.py criar ARQUIVO_OU_PASTA [--origem anexo] [--descricao "exportação do formulário"]
    [--classificacao pessoal] [--raiz PASTA] [--manifesto CAMINHO/manifesto.json] [--papel metric]
    [--completude complete --justificativa-completude "criterio de cobertura"]
python scripts/manifesto.py verificar RAIZ RAIZ/manifesto.json [--exigir-completo] [--conferir-pasta]
python scripts/manifesto.py completude RAIZ/manifesto.json --completude complete --justificativa-completude "criterio de cobertura"
```

Entrada: arquivo ou pasta; `--url` exige HTTPS sem consulta nem credencial;
`--papel` é `raw`, `connector_snapshot`, `processed`, `metric`, `code` ou
`documentation`; `--classificacao` é `publico_agregado_nao_pessoal`,
`publico_microdado_anonimizado`, `interno`, `restrito`, `pessoal`,
`sigiloso` ou `nao_informada`. Sem classificação informada, a classificação
é sempre `nao_informada`, qualquer que seja a origem, e a verificação
reprova o manifesto: nada no script presume que um arquivo é público ou não
pessoal. Declare a classificação explicitamente. Saída: JSON do contrato
com os campos próprios da verificação (`conferidos`, `problemas`,
`nao_registrados`, `completude_declarada`). Código de saída 0 no modo
estrito apenas sem problemas. `--exigir-completo` reprova manifesto com
completude diferente de `complete`; `complete` só é aceita com justificativa
registrada (critério de cobertura), pelo subcomando `completude` ou pela
flag `--completude` de `criar`. `--conferir-pasta` conta arquivos da pasta
ausentes do manifesto como problema. O hash verifica a integridade local; a
completude declarada exige auditoria.

### `conciliar.py` — compara o recálculo com os valores do produtor

```
python scripts/conciliar.py produtor.csv revisor.csv --tolerancias tolerancias.json [--modo diagnostico]
```

Entrada: dois CSV com as colunas `metric_id,value,unit,reference_period,scope`
e um JSON opcional de tolerâncias, uma por métrica, com unidade, tolerância
absoluta ou relativa, justificativa e regra de arredondamento, por exemplo:

```json
{"despesa_paga_total": {"unidade": "BRL", "tolerancia_absoluta": "0.01",
  "justificativa": "arredondamento de centavos na fonte",
  "arredondamento": "meio_para_cima", "definida_em": "2026-12-01",
  "precisao_declarada": "0.01"}}
```

Regras aplicadas antes de qualquer comparação: sem justificativa, a
tolerância é rejeitada; tolerância acima da precisão declarada no contrato,
quando existir, é rejeitada; a unidade declarada precisa ser a unidade da
métrica; informe só uma de `tolerancia_absoluta` ou `tolerancia_relativa` (a
relativa é fração do valor da esquerda); o arredondamento vale
`meio_para_cima`, `para_cima`, `para_baixo` ou `meio_par`. O formato antigo
(`{"m1": "0.01"}`) é rejeitado: não traz justificativa nem pré-registro. A
tolerância não pode ser alterada depois de conhecida a divergência: a data
de definição precisa constar do arquivo (`definida_em` ou `pre_registrada`).
Sem tolerância, exige igualdade exata. Saída: JSON do contrato com os
campos próprios (`ok`, `comparadas`, `problemas`, `avisos`, `tolerancias`).
Código de saída 0 no modo estrito apenas sem problemas. A concordância não
comprova independência do cálculo nem validade metodológica. Justifique cada
tolerância antes da comparação.

### `verificar_referencias.py` — triagem bibliográfica por DOI

```
python scripts/verificar_referencias.py referencias.csv --saida PASTA [--offline] [--email contato@orgao.gov.br] [--limite 0.85] [--modo diagnostico]
```

Entrada: CSV ou JSON com as colunas `doi,titulo,ano` (ano pode ficar vazio).
Saída: `verificacao.csv` e `verificacao.json` na pasta indicada por
`--saida`, com uma linha por referência (`doi`, `situacao`, `similaridade`,
`títulos e anos do registro`, `base`, `mensagem`); stdout traz o resumo no
contrato de saída, com `total`, contagem por situação e `resultados`. Situações: `verificada` (DOI
encontrado, título semelhante e ano exato), `parcialmente_verificada` (título
semelhante e ano com diferença de exatamente um ano; exige conferência
humana da edição antes de citar), `divergente`,
`nao_encontrada`, `doi_invalido`, `erro` e `nao_verificado` (modo
`--offline`: só a forma do DOI foi examinada; também quando título vazio ou
ano vazio ou não numérico: sem título e ano informados não há o que
conferir, por isso a referência nunca é "verificada"). Código de saída 0 no
modo estrito apenas sem divergência, ausência, DOI inválido, erro ou
referência não verificada. `ok` verdadeiro ou código 0 não significam
aprovação bibliográfica: atestam somente que o DOI existe e que título e ano
conferem com o registro consultado. Consulta Crossref e depois
OpenAlex; ausência em ambas não prova inexistência. DOI existente não prova
que a referência aponta para o documento certo nem que a afirmação atribuída
está no texto. **Condicional:** sem rede, use `--offline` e confira cada
referência pela ferramenta de busca do agente.

### `auditar_texto.py` — triagem mecânica de prosa genérica

```
python scripts/auditar_texto.py texto.md [--limite-frase 35] [--limite-paragrafo 6]
```

Entrada: arquivo de texto em português. Saída: JSON com `ok`,
`vocabulario_vazio` (termo, ocorrências e trechos), `avisos` (frases longas,
parágrafos longos, aberturas repetidas, paralelismos e adjetivos
avaliativos) e `contagens`. Código de saída 0 apenas sem vocabulário vazio;
os demais achados são avisos. Triagem mecânica: não avalia função do
parágrafo nem força do argumento, e não julga se uma conclusão decorre da
fonte. **A critério do agente:** ajustar os limites de frase e parágrafo ao
gênero do texto.

### `calcular_rubrica.py` — nota e decisão do parecer

```
python scripts/calcular_rubrica.py parecer.json
```

Entrada: parecer em JSON no formato novo (perfis, dimensões com nota e
evidência, controles por perfil e controles essenciais) ou no formato antigo
(dimensões em números e bloqueios). O formato, os perfis, os controles
obrigatórios, os estados, o teto de não aplicáveis e a ordem de decisão estão
em [rubrica-e-bloqueios.md](rubrica-e-bloqueios.md). Saída: JSON com `ok`,
`formato`, `perfis`, `decisao`, `motivo`, notas, `controles` (obrigatórios,
executados, falhos, pendentes, dispensados, não verificados),
`partes_comprometidas` e `partes_pendentes`. Código de saída 0 apenas quando
a decisão é `apto_para_revisao_humana`. Entrada inválida devolve `ok` falso
com `tipo_erro` e `mensagem`, sem decisão.

### `minimizar.py` — cópia minimizada para exame

```
python scripts/minimizar.py detectar ARQUIVO
python scripts/minimizar.py suprimir ARQUIVO --saida COPIA [--remover-colunas a,b]
```

Conta CPF, NIS, e-mail, telefone e CNPJ por coluna sem exibir valores e grava
cópia com marcadores, sem alterar o original. Nome em texto livre não é detectado.
