# Comandos

Os exemplos abaixo rodam de dentro da pasta `scripts/` da skill; da raiz da skill, use
`python scripts/NOME.py`, como no SKILL.md. Python 3.10 ou superior. Só a
biblioteca padrão. Os comandos imprimem um resumo JSON no contrato de saída
(`execution_status`, `coverage_status`, `blocking_issues`, `next_action`) e gravam
tudo na pasta do projeto. Use uma pasta por coleta.

## Descobrir e baixar arquivos oficiais

| Comando | O que faz |
|---|---|
| `python conjuntos.py listar [TERMO]` | Conjuntos registrados, com periodicidade, último período encontrado e data da verificação |
| `python conjuntos.py url ceis 20261207` | Monta o endereço, sem testar |
| `python conjuntos.py descobrir despesas --pasta PROJETO` | Testa do período mais recente para trás (até `--tentativas`, padrão 12) e para no primeiro publicado |
| `python baixar_conjunto.py --conjunto ceis --periodo 20261207 --pasta PROJETO` | Baixa, confere cada CSV, extrai e grava o manifesto |
| `python baixar_conjunto.py --conjunto cpgf --periodo 202610 --arquivo ARQ.zip --pasta PROJETO` | Confere arquivo baixado à mão pelo servidor |

Opções de `baixar_conjunto.py`: `--extracao AAAAMMDD` (viagens), `--max-mb` (padrão
500; o Novo Bolsa Família tem cerca de 331 MB), `--sem-extrair`, `--max-extrair-mb`
(padrão 1.000; acima disso a conferência lê o CSV dentro do ZIP).

Leitura da saída:

- `arquivo_nao_publicado`: o repositório respondeu 403. O período não existe ou ainda
  não saiu. Rode `descobrir` e use o período encontrado, dizendo qual.
- `desafio_anti_robo`: veio página de verificação humana. Pare; peça o arquivo ao servidor.
- `arquivo_nao_corresponde_ao_pedido`: o arquivo fornecido não traz no nome o conjunto e
  o período pedidos. Confirme antes de usar.
- `registros_fora_do_padrao`: há registros com número de campos diferente do cabeçalho;
  estão em `conferencia/<UTC>/rejeitadas*.csv` e fora das somas.

Arquivos gravados: `raw/<UTC>/` (ZIP e `.meta.json`), `extraidos/<UTC>/`,
`conferencia/<UTC>/validacao.md`, `conferencia.json`, `rejeitadas*.csv` e `manifesto.json`.

## Conferir um CSV ou ZIP avulso

```
python conferir_csv.py ARQUIVO --pasta PROJETO [--agrupar "Elemento de Despesa"] [--valor COLUNA]
```

Detecta codificação e separador, trata campo entre aspas com quebra de linha como um
registro, separa registros fora do padrão e soma em decimal as colunas cujo nome começa
por "Valor" (exceto a taxa de conversão, o valor unitário e, quando há coluna convertida
para R$, o valor original, que pode estar em moeda estrangeira; peça com `--valor`). `--agrupar` dá somas por grupo (até 500 grupos).

Avisos que mudam a leitura:

| Aviso | O que fazer |
|---|---|
| `estagios_em_colunas_separadas` | Nunca somar empenhado, liquidado e pago |
| `restos_a_pagar_separados` | Restos a pagar pagos são de exercícios anteriores |
| `valores_negativos` | Anulações e estornos; ficam na soma |
| `extraorcamentario_misturado` | Separe os registros extraorçamentários antes de falar em despesa paga |
| `liquidacao_sem_valor` | O valor liquidado está em `Liquidacao_EmpenhosImpactados` |
| `codigo_municipio_siafi` | Código SIAFI não é IBGE; junção exige correspondência |
| `referencia_diferente_da_competencia` | Parcelas retroativas; defina a regra antes de somar |
| `dados_pessoais` | Não leve linhas à conversa |
| `sancoes_exigem_vigencia` | Use `sancoes.py` |
| `colunas_de_valor_nao_somadas` | Unitário ou moeda original; use a coluna convertida |
| `periodo_em_curso` (pendência) | Período não fechado; total parcial até a republicação |
| `arquivo_nao_corresponde_ao_pedido` (pendência) | Nome ou CSV interno de outro conjunto |

## Consultar a API

```
export PORTAL_TRANSPARENCIA_CHAVE=...   # no terminal do servidor, nunca na conversa
python api.py ceis --param codigoSancionado=11222333000181 --pasta PROJETO
python api.py despesas/por-orgao --param ano=2025 --param orgao=26429 --pasta PROJETO
python api.py despesas/documentos-por-favorecido --param codigoPessoa=CNPJ --param fase=3 \
    --param ano=2025 --pasta PROJETO --intervalo 1.5
```

O caminho é o da especificação sem `/api-de-dados/` (lista em `assets/api-caminhos.json`).
`pagina` é controlada pelo script. Opções: `--pagina-inicial`, `--max-paginas` (padrão
200), `--intervalo` (segundos entre páginas, padrão 1,0).

| Rótulo | Significado |
|---|---|
| `chave_api_ausente` | Variável de ambiente sem chave; nada foi pedido |
| `chave_recusada` | HTTP 401; chave errada ou revogada |
| `pedido_recusado` | HTTP 400; filtros mínimos ou período máximo descumpridos |
| `limite_de_taxa` | HTTP 429 depois das novas tentativas; coleta parcial |
| `limite_de_paginas` | `--max-paginas` atingido antes da página vazia; coleta parcial |
| `parametro_desconhecido`, `parametro_obrigatorio_ausente` | Recusado antes do pedido |
| `registros_repetidos_entre_paginas` | Paginação deslocou; coleta parcial, refaça numa pasta nova |
| `desafio_anti_robo` | HTTP 405 ou verificação humana; não contorne |
| `chave_em_parametro` | Valor com formato de chave em `--param`; recusado sem eco |

Avisos: `registros_sem_identificador` (resposta sem `id`; registros iguais são mantidos),
`paginas_de_execucoes_diferentes` (retomada; a ordem pode ter mudado entre execuções).

Arquivos gravados: `raw/<UTC>/pagina-NNNN.json`, `coleta.json` (páginas e interrupções),
`dados.json`, `dados.csv` (campos aninhados com ponto), `validacao.md` e `manifesto.json`.

## Vigência de sanções

```
python sancoes.py ARQUIVO --data-referencia 2026-12-08 --codigos "CNPJ1;CNPJ2" --pasta PROJETO \
    [--data-arquivo 2026-11-30]
```

ARQUIVO é o CSV ou ZIP do CEIS ou do CNEP, ou o `dados.json` de `api.py ceis` ou `cnep`.
Códigos separados por vírgula, ponto e vírgula ou espaço; sem 11 ou 14 dígitos ou com
dígito verificador inválido, viram `codigo_invalido`. Situação por código:
`com_sancao_vigente`, `sancao_futura`, `so_sancoes_encerradas`, `a_conferir` (sem data
final em sanção com prazo), `registro_sem_prazo_de_vigencia` (multa, publicação
extraordinária), `sancao_so_em_outro_estabelecimento` (pendência; sanção vigente só em
CNPJ da mesma raiz) ou `ausente_no_arquivo`. Arquivo posterior à data de referência gera
`arquivo_posterior_a_referencia` (pendência); arquivo anterior à data gera o aviso
`arquivo_anterior_a_referencia` (baixe o cadastro do dia antes de decidir). Grava `sancoes_vigencia.csv` e `sancoes_vigencia.md`,
registrados no `manifesto.json` da pasta.

## Minimizar antes de compartilhar

```
python minimizar.py detectar ARQUIVO.csv
python minimizar.py suprimir ARQUIVO.csv --saida LIMPO.csv
```

## Manifesto

`python manifesto.py verificar PROJETO PROJETO/manifesto.json --conferir-pasta` confere
hash e tamanho de cada arquivo e aponta arquivo não registrado.
