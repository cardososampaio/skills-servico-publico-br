# Rubrica e controles obrigatórios para produtos complexos

A nota não decide sozinha. O parecer só existe depois que os controles
obrigatórios do produto foram executados: um parecer com nota 100 e um
controle obrigatório não verificado é bloqueado por verificação insuficiente,
nunca apto para revisão humana.

## Perfis de produto

Declare no parecer os perfis do produto. Perfis combinam: um relatório de
avaliação de impacto pode exigir ao mesmo tempo controles de análise
quantitativa, de pesquisa documental e de relatório. Apresentação e relatório
são perfis distintos: a apresentação verifica slides, legibilidade e fontes
nos slides; o relatório verifica o documento, a rastreabilidade das
afirmações e a proporção das conclusões.

| Perfil | Produto | Controles obrigatórios |
|---|---|---|
| `analise_quantitativa` | Análise com números, métricas ou cálculos | `recalculo_independente`, `conciliacao_metricas`, `contrato_e_completude`, `manifesto_verificado`, `metodo_e_incerteza`, `cobertura_declarada`, `conclusoes_proporcionais`, `sem_fonte_inventada`, `sem_exposicao_indevida` |
| `pesquisa_documental` | Fatos, normas e documentos conferidos na origem | `fonte_primaria_conferida`, `vigencia_normas`, `rastreabilidade_afirmacoes`, `cobertura_declarada`, `manifesto_verificado`, `sem_fonte_inventada`, `sem_exposicao_indevida` |
| `revisao_literatura` | Revisão bibliográfica | `referencias_verificadas`, `cobertura_busca`, `criterios_inclusao`, `rastreabilidade_afirmacoes`, `sem_fonte_inventada`, `sem_exposicao_indevida` |
| `apresentacao` | Slides | `valores_conferidos`, `legibilidade`, `acessibilidade`, `fontes_nos_slides`, `sem_fonte_inventada`, `sem_exposicao_indevida` |
| `relatorio` | Documento | `valores_conferidos`, `rastreabilidade_afirmacoes`, `conclusoes_proporcionais`, `legibilidade`, `sem_fonte_inventada`, `sem_exposicao_indevida` |
| `painel` | Painel interativo | `valores_conferidos`, `filtros_e_vazio`, `exportacao`, `acessibilidade`, `sem_fonte_inventada`, `sem_exposicao_indevida` |

`sem_fonte_inventada` e `sem_exposicao_indevida` são obrigatórios em todos
os perfis: nenhum produto dispensa a checagem de fonte inventada nem de
exposição indevida de dado pessoal, restrito ou credencial.

## Estados de cada controle

| Estado | Significado |
|---|---|
| `aprovado` | Executado e passou, com evidência registrada |
| `reprovado` | Executado e falhou, com evidência registrada |
| `nao_verificado` | Não executado; não entra como fato no parecer |
| `nao_aplicavel` | Não se aplica ao produto, só com justificativa registrada |

Controle omitido do parecer assume automaticamente `nao_verificado`. Lista
vazia de controles ou de atestado não demonstra que a verificação ocorreu.

### Controles essenciais por perfil

Alguns controles jamais podem ser dispensados como `nao_aplicavel` em nenhum parecer daquele perfil: `analise_quantitativa`: `recalculo_independente`, `conciliacao_metricas`, `manifesto_verificado`; `pesquisa_documental`: `fonte_primaria_conferida`, `vigencia_normas`, `rastreabilidade_afirmacoes`; `revisao_literatura`: `referencias_verificadas`, `cobertura_busca`, `criterios_inclusao`; `apresentacao`: `valores_conferidos`, `fontes_nos_slides`; `relatorio`: `valores_conferidos`, `rastreabilidade_afirmacoes`; `painel`: `valores_conferidos`, `filtros_e_vazio`. `sem_fonte_inventada` e `sem_exposicao_indevida` são essenciais em todos os perfis. Um controle essencial declarado como `nao_aplicavel` é erro de entrada. A justificativa de um controle `nao_aplicavel` precisa ser específica, com ao menos duas palavras e dez caracteres, dizendo por que o controle não se aplica a este produto. Termos genéricos como "motivo", "não se aplica" ou "n/a" são rejeitados.

## Dimensões da rubrica

| Dimensão | Peso | Evidência para nota máxima |
|---|---:|---|
| `exatidao_numerica` | 25 | Recálculo independente e reconciliação sem discrepância material |
| `fontes_proveniencia` | 20 | Fonte primária, recorte, versão, localização e manifesto |
| `rigor_metodologico` | 15 | Método adequado, premissas e incerteza explícitas |
| `integridade_dados` | 10 | Contrato, completude, chaves e transformações verificados |
| `interpretacao` | 10 | Conclusões proporcionais, alternativas e limites |
| `visualizacao` | 10 | Produto renderizado, legível, fiel e com acessibilidade conferida |
| `reprodutibilidade` | 5 | Dados autorizados, código, dependências e parâmetros recuperáveis |
| `seguranca_conformidade` | 5 | Classificação, permissões e ausência de exposição indevida conferidas |

Use 0, 0,25, 0,50, 0,75 ou 1 por dimensão e fundamente cada nota com
evidência. Qualquer outro valor é rejeitado pelo script. Justifique cada item
não aplicável; ausência de teste não o torna inaplicável. No máximo 20 pontos
de peso podem ser não aplicáveis, e `exatidao_numerica` e
`fontes_proveniencia` nunca são não aplicáveis: todo produto auditável tem
números ou afirmações e fontes. Acima do teto, ou com uma dessas duas
dimensões como não aplicável, o parecer é rejeitado. O teto é secundário: o
que bloqueia é o controle obrigatório não verificado.

## Decisão

Nesta ordem: formato legado bloqueia com motivo `formato_legado`, porque o formato antigo não registra perfis nem atesta controles obrigatórios e por isso nunca produz encaminhamento positivo; controle reprovado bloqueia; controle obrigatório não verificado bloqueia por verificação insuficiente; peso não aplicável em excesso rejeita; abaixo de 80 reprova; de 80 a menos de 90 exige revisão; a partir de 90, com controles essenciais verificados, pode ser encaminhado para revisão humana. Um bloqueio prevalece sobre qualquer nota. A rubrica é operacional, sem validação psicométrica.

Registre controle reprovado por fonte inventada, cifra central sem
rastreabilidade, coleta parcial apresentada como integral, erro material de
escopo ou unidade, causalidade sem identificação, exposição indevida ou
produto crítico incoerente com os dados.

## Entrada do `calcular_rubrica.py`

```json
{
  "perfis": ["analise_quantitativa", "relatorio"],
  "dimensoes": {
    "exatidao_numerica": {"nota": 1, "evidencia": "recálculo independente em code/recalculo.py"},
    "fontes_proveniencia": {"nota": 1, "evidencia": "fontes primárias conferidas em 2026-12-01"}
  },
  "nao_aplicaveis": {"visualizacao": "produto sem gráfico nem painel"},
  "controles": [
    {"nome": "recalculo_independente", "estado": "aprovado", "evidencia": "code/recalculo.py"},
    {"nome": "filtros_e_vazio", "estado": "nao_aplicavel", "justificativa": "produto sem painel"}
  ],
  "controles_essenciais": [
    {"nome": "recalculo_independente", "verificado": true},
    {"nome": "conciliacao_metricas", "verificado": false}
  ]
}
```

Regras de preenchimento: cada dimensão com nota traz `evidencia`; cada
controle aprovado ou reprovado traz `evidencia`; controle não aplicável traz
`justificativa`; `controles_essenciais` lista todos os controles
obrigatórios dos perfis declarados, com `verificado` verdadeiro quando a
verificação foi executada e falso quando não foi. `verificado` verdadeiro
exige estado aprovado, reprovado ou não aplicável com justificativa em
`controles`; `verificado` falso exige estado não verificado ou ausência do
controle em `controles`. Um exemplo completo e correto está em
[assets/parecer-exemplo.json](../assets/parecer-exemplo.json).

Formato antigo, ainda legível: `dimensoes` com números simples e `bloqueios`
com objetos de `nome` e `falhou`. Nesse formato os bloqueios declarados são
os controles essenciais, e lista vazia de bloqueios é erro. O formato antigo
não registra perfis nem partes do produto. Não misture os dois formatos no
mesmo parecer. Atenção: parecer em formato antigo nunca é `apto_para_revisao_humana`; ele é sempre bloqueado com motivo `formato_legado`, e a próxima ação é migrar para o formato novo.

## Saída do `calcular_rubrica.py`

```json
{
  "ok": false,
  "formato": "novo",
  "perfis": ["analise_quantitativa", "relatorio"],
  "decisao": "bloqueado",
  "motivo": "verificacao_insuficiente",
  "nota_bruta": 95,
  "nota_normalizada": 95,
  "peso_aplicavel": 100,
  "nao_aplicaveis": {},
  "bloqueios_falhos": [],
  "controles": {
    "obrigatorios": ["conciliacao_metricas", "recalculo_independente"],
    "executados": ["recalculo_independente"],
    "falhos": [],
    "pendentes": ["conciliacao_metricas"],
    "dispensados": [],
    "nao_verificados": ["conciliacao_metricas"]
  },
  "partes_comprometidas": [],
  "partes_pendentes": ["metricas_centrais"],
  "nota": "Decisão proposta pelo cálculo. Aprovação cabe à revisão humana."
}
```

`ok` é verdadeiro apenas quando a decisão é `apto_para_revisao_humana`; o código de saída é 0 nesse caso e 1 nos demais. `motivo` explica a decisão:
`formato_legado`, `controle_reprovado`, `verificacao_insuficiente`, `nao_aplicaveis_em_excesso`,
`dimensao_sempre_aplicavel`, `nota_abaixo_de_80`, `nota_abaixo_de_90` ou
`controles_obrigatorios_verificados`. `partes_comprometidas` lista as partes
do produto afetadas pelos controles reprovados; `partes_pendentes`, as
afetadas pelos controles obrigatórios não verificados. Entrada inválida
devolve `ok` falso com `tipo_erro` e `mensagem`, sem decisão.

