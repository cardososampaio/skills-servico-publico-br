# Evidência e proveniência

Como toda skill registra de onde veio cada afirmação e cada número. A regra central:
afirmação sem fonte registrada não é entregue como fato, e número sem cálculo
registrado não é entregue como resultado.

## Conteúdo

1. Hierarquia de fontes
2. Status de verificação
3. Registro de afirmações
4. Números e métricas
5. Manifesto
6. Datas
7. Citações e referências
8. Pasta do projeto

## 1. Hierarquia de fontes

Prefira sempre a fonte de maior autoridade para a pergunta feita.

1. **Oficial primária:** o órgão que produz o dado ou a norma.
2. **Oficial secundária:** outro órgão público que reproduz o dado.
3. **Intermediária independente:** iniciativa que trata e redistribui dados públicos.
   Registre tabela, versão e origem, e confira no produtor quando possível.
4. **Pista de descoberta:** notícia, mecanismo de busca, lista de repositórios.
   Serve para localizar; nunca é a fonte citada.

Resultado de busca, catálogo, servidor MCP ou painel de terceiros não equivale à
fonte oficial. Siga até o documento, a tabela ou o ato original.

## 2. Status de verificação

Use sempre um destes rótulos ao registrar uma fonte ou uma afirmação.

| Status | Significado |
|---|---|
| `verificado` | A fonte primária foi aberta e o conteúdo conferido na data registrada |
| `indicio` | Visto em resultado de busca ou página secundária; não conferido na origem |
| `nao_verificado` | Ainda não foi verificado; não entra como fato no produto |
| `indisponivel` | A fonte não pôde ser acessada (falha, certificado, remoção) |
| `bloqueado` | A fonte recusou o acesso automatizado neste ambiente |
| `exige_credencial` | Só responde com credencial, que não passa pelo agente |

Mudar de `indicio` para `verificado` exige abrir a origem. Bloqueio nunca é lido como
resultado vazio, e resposta vazia não prova inexistência.

## 3. Registro de afirmações

Para cada afirmação relevante do trabalho, preencha uma linha:

| Campo | Conteúdo |
|---|---|
| `afirmacao` | O que se afirma, em uma frase |
| `fonte` | Órgão ou autor responsável |
| `url` | Endereço do documento, sem parâmetros sensíveis |
| `citacao` | Trecho literal que sustenta a afirmação, curto, conferido no documento |
| `localizacao` | Página, seção, tabela ou artigo |
| `data_acesso` | Data em que a fonte foi aberta |
| `status` | Um dos rótulos da seção 2 |
| `tipo` | `fato`, `estimativa`, `interpretacao` ou `recomendacao` |

Regras:

- Afirmação central exige `verificado`. Com `indicio`, a frase diz que a informação
  é preliminar e de onde veio.
- Contradição entre fontes é registrada, não harmonizada. Anote a diferença e a
  explicação provável: conceito, recorte, data de referência, versão ou estágio.
- Recomendação só entra com a evidência que a sustenta e as condições de aplicação.

## 4. Números e métricas

- Todo número de um produto vem de um script ou de fonte com data de acesso. O modelo
  não calcula de cabeça nem transcreve valor digitado por ele mesmo.
- As métricas ficam em uma tabela canônica, `metricas.csv`, com uma linha por métrica:

  `metric_id,definition,estimand,unit,grain,reference_period,filters,numerator,denominator,formula,source_id,manifest_id,code_path,uncertainty,rounding,validation_status`

- Texto, gráfico, tabela e painel leem a mesma tabela. Não recalcalcule de forma
  diferente em cada lugar.
- Ausência e zero são diferentes. Denominador zero devolve resultado indefinido, nunca zero.
- Arredonde só na apresentação. Valores monetários usam decimal, não ponto flutuante.
- Conciliação: recalcule as métricas centrais por caminho independente e compare com
  `conciliar.py`, com tolerância explícita por métrica.

## 5. Manifesto

O manifesto lista os arquivos com hash, tamanho, origem, classificação e data. Aceita
qualquer arquivo, de qualquer formato: baixado de endereço público, presente em pasta ou
anexado. Crie e verifique com `manifesto.py`:

```
python manifesto.py criar raw/dados.json --raiz PROJETO --url https://exemplo.gov.br/api --periodo 2025
python manifesto.py criar PASTA_OU_ARQUIVO --descricao "exportação do setor" --classificacao pessoal
python manifesto.py verificar PROJETO PROJETO/manifesto.json --exigir-completo
```

- O hash comprova que o arquivo local não mudou desde o registro. Não comprova
  autenticidade do produtor nem completude da coleta.
- Sem `--url`, a origem é `arquivo_local` (`--origem anexo` para anexo) e a classificação
  fica `nao_informada` até ser declarada. Anexo que o ambiente não expõe como arquivo não
  tem hash: registre a descrição e declare a lacuna.
- Informar uma pasta registra todos os arquivos dela, e a saída traz só contagens. Sem
  `--raiz`, a raiz é a própria pasta, ou a do arquivo, e o manifesto é gravado nela.
- `source_url`, quando houver, é HTTPS, sem consulta e sem credencial. Os parâmetros vão em
  `query_redacted`, com segredo ocultado.
- Do `.meta.json` de `baixar.py` vêm data da coleta, URL, consulta e resultado, salvo
  valor informado. `retrieved_at_basis` diz a origem da data (`download`, `registro` ou
  `informada`). Hash diferente do `.meta.json` é recusado: o arquivo mudou depois.
- A completude (`complete`, `partial`, `unknown`) é uma declaração. Coleta parcial não
  é apresentada como universo completo. A saída do script traz a completude declarada
  em `coverage_status` (`completa`, `parcial`, `desconhecida`) sem tratá-la como falha;
  para exigir completude, use `verificar --exigir-completo`.
- Dado bruto não é sobrescrito. Cada nova coleta é uma nova execução.

## 6. Datas

- **Data de referência:** o período a que o dado se refere.
- **Data de coleta:** quando o dado foi obtido. Em horário UTC, formato ISO 8601.
- As duas sempre aparecem juntas. Indique também a data de atualização informada pelo
  produtor, quando existir.
- Ano ou mês em curso é parcial. Compare períodos homólogos e sinalize a incompletude.

## 7. Citações e referências

- Referência bibliográfica vem do registro de uma base (Crossref, OpenAlex, PubMed,
  DOAJ), nunca da memória do modelo. Confira com `verificar_referencias.py`.
- DOI existente não prova que a referência corresponde ao documento citado nem que a
  afirmação atribuída está no texto. Citação direta exige trecho conferido.
- Norma citada: número, data, órgão, artigo e endereço da publicação oficial.
  Verifique vigência e revogações na data de uso.
- Ausência em uma base não prova inexistência.

## 8. Pasta do projeto

```
projeto/
  plano.md          # pergunta, escopo, classificação dos dados, decisões
  fontes/           # contratos e documentação de cada fonte
  raw/              # bytes recebidos, sem alteração; não sobrescrever
  processed/        # dados tratados e tabelas analíticas
  code/             # scripts e consultas na ordem de execução
  evidence/         # manifesto, metricas.csv, registro de afirmações, verificações
  outputs/          # planilhas, gráficos, documentos
  README.md         # como reproduzir, dependências, limitações
```

Quem lê o produto precisa entendê-lo sem executar código. Quem revisa precisa
conseguir reproduzi-lo a partir desta pasta.
