# Testes — revisão 1.1.0

Data da rodada: 4 de dezembro de 2026 (America/Recife). Cópia local
`skills-servico-publico-revisada`, commit base `7fa4cad`, sem push nem commit.
Os artefatos dos testes reais estão em `testes-reais/` na raiz desta cópia.

## 1. Ambiente

- Sistema operacional: Linux `htch-runtime 7.0.0-44-generic` x86_64 (sandbox).
- Python do sistema: `/usr/bin/python3`, versão 3.12.3. Pacotes relevantes:
  `matplotlib` 3.6.3, `openpyxl` 3.1.2, `pandas` 2.1.4, `pillow` 10.2.0,
  `python-docx` 1.1.0, `requests` 2.31.0. **Sem** `python-pptx` e **sem**
  PyMuPDF.
- Ambiente virtual usado para a suíte completa:
  `~/workspace/.venv-slides-test/bin/python`, versão 3.12.3. Pacotes
  relevantes: `matplotlib` 3.11.2, `pillow` 13.0.0, `pymupdf` 2.2,
  `python-docx` 1.2.0, `python-pptx` 1.0.2, `pypdf` 7.2.0. **Sem**
  `openpyxl` (por isso um teste de leitura de xlsx é pulado nele; ver §2).
- LibreOffice: `/usr/bin/libreoffice` presente (renderização e conferência
  de documentos e slides funcionam).
- Rede: saída do sandbox. Alcançáveis por HTTP direto nesta rodada: APIs do
  IBGE e do Banco Central, OpenAlex, Crossref, DOAJ, SIOP, Tesouro
  Transparente, TCU, Ipeadata (portal e API OData) e Datasus. **Não**
  alcançáveis por HTTP direto: `planalto.gov.br`,
  `portaldalegislacao.presidencia.gov.br`, `pesquisa.in.gov.br` e
  `lexml.gov.br` (conexão encerrada ou tempo esgotado; ver §3.3). SciELO
  devolve HTTP 403; Semantic Scholar, cota excedida (429) ou tempo esgotado.
  A página da Lei nº 14.133/2021 foi lida pelo serviço de busca de páginas,
  que a alcançou (cópia rastreada em 2026-12-05 00:34 UTC).
- Comandos Python diretos sobre a árvore foram rodados com `python -B` (ou
  `PYTHONDONTWRITEBYTECODE=1`) para não criar `__pycache__` no repositório.
  A suíte deixa um `nucleo/scripts/__pycache__` (subprocessos de testes de
  CLI), ignorado pelo git e excluído dos pacotes; foi removido após a rodada.

## 2. Suíte completa de testes

Comando: `python scripts/testes.py` (com o Python do ambiente virtual).

### 2.1 Primeira rodada (antes das correções desta parte)

407 testes, 16 falhas, 2 pulados, 229 s.

| Falha | Causa apurada |
|---|---|
| 12 × `test_cada_skill_tem_os_dois_formatos_atualizados` (6 skills × 2 formatos) | ZIPs em `baixar/` desatualizados em relação às skills revisadas. Esperado até a regeneração (§6). |
| 3 × `test_manutencao.ValidarBiblioteca` (`test_skill_valida_passa`, `test_import_fora_do_perfil`, `test_description_em_bloco_multilinha`) | Regressão da revisão: o validador novo reprova a cópia do núcleo **ausente** (`cópia do núcleo ausente: scripts/exemplo.py`), e a skill fictícia do teste não trazia a cópia. No commit `7fa4cad` limpo, os 3 testes passam (conferido em worktree temporária). |
| 1 × `test_downloaded_pdf_counts_as_downloaded` (govbr-busca-academica) | Teste **novo** da revisão: o PDF sintético (`%PDF-1.4 ... %%EOF`, sem objetos) é rejeitado por `validate_pdf` quando `pypdf` está instalado (erro estrutural). Sem `pypdf`, o teste passa pela assinatura. No commit limpo o teste nem existe. |

### 2.2 Correções aplicadas

1. `tests/test_manutencao.py`: a skill fictícia de `ValidarBiblioteca`
   passa a trazer a cópia do núcleo prevista na distribuição
   (`scripts/exemplo.py`, conteúdo idêntico à origem), e
   `test_import_fora_do_perfil` usa `mkdir(exist_ok=True)`. Os testes de
   `SincronizarNucleo` não foram alterados: eles cobrem o caso da cópia
   ausente e continuam passando.
2. `skills/govbr-busca-academica/tests/test_busca_core.py`:
   `test_downloaded_pdf_counts_as_downloaded` passa a montar um PDF
   estruturalmente válido com `pypdf.PdfWriter` quando `pypdf` está
   instalado, e mantém o sintético só quando não está.
3. `exemplos/conferencia-ipca/exemplo.py` (ver §3.1): o exemplo do
   repositório passou a declarar classificação explícita
   (`publico_agregado_nao_pessoal`) e completude com justificativa, como
   exige o novo contrato do manifesto. Sem a correção, o exemplo terminava
   com saída 1 (`classificacao_nao_informada`,
   `completude_sem_justificativa`).

### 2.3 Rodada final (após as correções e a regeneração dos pacotes)

407 testes, **0 falhas, 2 pulados**, 17,6 s. Contagem por pasta:

1. `tests/`: 131 testes, 1 pulado.
2. `skills/govbr-dados/tests`: 49 testes, 1 pulado.
3. `skills/govbr-auditoria/tests`: 54 testes.
4. `skills/govbr-busca-academica/tests`: 100 testes.
5. `skills/govbr-pesquisa-profunda/tests`: 14 testes.
6. `skills/govbr-relatorios/tests`: 27 testes.
7. `skills/govbr-apresentacoes/tests`: 32 testes.

Pulados:

1. `test_nucleo.Renderizar.test_conversao_sem_libreoffice_informa_o_motivo`:
   LibreOffice instalado; a conversão real é testada nas skills.
2. `test_arquivos_locais.Leitura.test_xlsx` (govbr-dados): `openpyxl`
   ausente no ambiente virtual usado. O teste passa no Python do sistema,
   que tem `openpyxl` 3.1.2.

Validador da biblioteca:

- `python scripts/validar_biblioteca.py`: **OK nas 6 skills, saída 0**,
  com 26 avisos (a maioria: casos de avaliação sem resultado registrado).
- `python scripts/validar_biblioteca.py --publicacao`: saída 1.
  Reprovam só por `evals/registro.json` ausente: govbr-apresentacoes,
  govbr-busca-academica, govbr-pesquisa-profunda e govbr-relatorios.
  govbr-auditoria e govbr-dados passam (ver §4).

## 3. Testes reais (um problema real por skill)

Todos os testes usam dados e fontes brasileiros reais e os scripts das
skills. Nenhum resultado foi simulado. Valores monetários e percentuais
abaixo são os coletados; derivações são indicadas como tais.

### 3.1 govbr-dados — IPCA mensal, jan–mar 2025, IBGE e Banco Central

Problema: conferir a variação mensal do IPCA no primeiro trimestre de 2025
em duas fontes oficiais independentes.

Fonte: IBGE, API Agregados, tabela 1737, variável 63 (variação mensal);
Banco Central, SGS, série 433. Coleta em 4 de dezembro de 2026.

Comandos (a partir da raiz; o exemplo usa o Python do sistema, que tem
`openpyxl`):

```console
python3 -B exemplos/conferencia-ipca/exemplo.py --saida testes-reais/dados/ipca-2026-12-04
python3 skills/govbr-dados/scripts/validar_csv.py testes-reais/dados/ipca-2026-12-04/processed/ipca_mensal.csv testes-reais/dados/contrato-ipca.json
python3 skills/govbr-dados/scripts/manifesto.py verificar testes-reais/dados/ipca-2026-12-04 testes-reais/dados/ipca-2026-12-04/manifesto.json --exigir-completo
python3 skills/govbr-dados/scripts/conciliar.py testes-reais/dados/ipca-2026-12-04/evidence/ibge.csv testes-reais/dados/ipca-2026-12-04/evidence/bcb.csv --tolerancias testes-reais/dados/tolerancias-ipca.json
```

Resultado: IBGE e Banco Central devolveram os mesmos valores — janeiro
0,16%, fevereiro 1,31%, março 0,56%. Validação do CSV: saída 0, 6 linhas.
Manifesto: saída 0, 3 arquivos conferidos, classificação
`publico_agregado_nao_pessoal`, completude `complete` com justificativa de
cobertura (3 períodos × 2 fontes). Conciliação: saída 0, 3 métricas
comparadas, tolerância absoluta 0,01 ponto percentual pré-registrada em
2026-12-04 com justificativa (arredondamento de centavos na fonte),
`pre_registrada: true`. Planilha gerada em
`testes-reais/dados/ipca-2026-12-04/outputs/ipca_mensal_2025_jan_mar.xlsx`.
As saídas JSON dos três comandos estão em `testes-reais/dados/`
(`validar_csv.json`, `manifesto-verificar.json`, `conciliar.json`).

Limitações: a concordância entre as fontes não comprova independência do
cálculo (o Banco Central pode reproduzir o dado do IBGE); mostra que a
coleta e o tratamento não alteraram os valores. O `baixar.py` em modo CLI
também foi testado nas duas URLs (HTTP 200 nas duas; os hashes conferem com
os do exemplo). A inflação acumulada composta do trimestre **não** foi
calculada aqui; a soma simples (2,03%) não equivale a ela.

### 3.2 govbr-busca-academica — efetividade de transferência de renda

Problema: o que a literatura diz sobre a efetividade de programas de
transferência de renda na redução da pobreza, com foco no Brasil (Bolsa
Família)?

Comandos:

```console
python3 skills/govbr-busca-academica/scripts/academic_search.py doctor --out testes-reais/busca-academica/doctor.json
python3 skills/govbr-busca-academica/scripts/academic_search.py search --query "cash transfer poverty reduction Brazil Bolsa Familia effectiveness" --out testes-reais/busca-academica/transferencia-renda --mode simple --stage all --languages pt,en --year-start 2015 --year-end 2025 --max-per-query 5
```

Resultado do `doctor` (saída 2, cobertura incompleta): OpenAlex ok, DOAJ
ok, Crossref ok; SciELO bloqueado; Semantic Scholar com cota excedida.
Resultado da busca (saída 2, entrega parcial): 8 registros — 3 do OpenAlex
e 5 do Crossref; SciELO 0 (bloqueado), DOAJ 0 (vazio), Semantic Scholar 0
(erro de tempo esgotado). Dos 8, 3 tratam do tema (OpenAlex, 2018–2025,
incluindo um estudo sobre o Bolsa Família e detecção de casos de
hanseníase e um sobre comportamento financeiro de famílias assistidas);
os 5 do Crossref são ruído da palavra `transfer` (função de transferência
em cardiologia, transferência de habilidades, entre outros). A tabela
`contingencia_fontes.csv` registra cada falha e a ação correspondente. Os
artefatos estão em `testes-reais/busca-academica/transferencia-renda/`
(`registros.json`, `matriz_evidencias.csv`, `referencias.bib`,
`contingencia_fontes.csv`).

Limitações: busca por palavra-chave sem triagem temática; sem avaliação de
qualidade dos estudos (não houve leitura nem `quality_appraisal`); SciELO
direto indisponível (rota indireta via OpenAlex devolveu 0); nenhuma
síntese foi produzida — só o corpus recuperado.

### 3.3 govbr-pesquisa-profunda — vigência da Lei nº 14.133/2021

Problema: a Lei nº 14.133/2021 (licitações e contratos) está vigente, e o
que ela revogou?

Comandos:

```console
python3 skills/govbr-pesquisa-profunda/scripts/verificar_links.py testes-reais/pesquisa-profunda/links-lei-14133.txt
python3 skills/govbr-pesquisa-profunda/scripts/registro_afirmacoes.py testes-reais/pesquisa-profunda/afirmacoes-lei-14133.json
```

Resultado: `verificar_links.py` devolveu saída 1 — os dois endereços
(`planalto.gov.br/.../l14133.htm` e
`portaldalegislacao.presidencia.gov.br/`) foram marcados `indisponivel`
(`Remote end closed connection without response`, 2 tentativas cada).
A causa é a rede deste sandbox: `curl` direto aos mesmos hosts também
falha, enquanto o serviço de busca de páginas alcançou o texto do Planalto
(cópia rastreada em 2026-12-05 00:34 UTC). O texto vigente foi lido por
essa via e 5 afirmações foram registradas, todas com citação e localização:

1. Art. 1º: normas gerais de licitação e contratação para as
   Administrações Públicas diretas, autárquicas e fundacionais da União,
   dos Estados, do Distrito Federal e dos Municípios.
2. Art. 194: a lei entra em vigor na data de sua publicação.
3. Art. 193, II (redação da Lei Complementar nº 198/2023): revogação da
   Lei nº 8.666/1993, da Lei nº 10.520/2002 e dos arts. 1º a 47-A da Lei
   nº 12.462/2011 em 30 de dezembro de 2023.
4. Art. 6º, XX: estudo técnico preliminar como documento da primeira
   etapa do planejamento da contratação.
5. O texto do sítio informa que não substitui o publicado no DOU de
   1º.4.2021, Edição extra-F.

`registro_afirmacoes.py`: saída 0, 5 afirmações, 3 centrais verificadas,
sem problemas. Artefatos em `testes-reais/pesquisa-profunda/`
(`verificar-links.json`, `afirmacoes-lei-14133.json`,
`registro-afirmacoes.json`).

Limitações: a verificação de links **não** foi concluída pelo script
neste ambiente — o status `verificado` das afirmações refere-se à leitura
do texto oficial pelo serviço de busca de páginas, não a
`verificar_links.py`. Em ambiente com acesso direto ao Planalto, o passo
deve ser repetido. Não foram conferidas alterações posteriores a
2026-12-05 nem a publicação no DOU.

### 3.4 govbr-relatorios — nota técnica sobre o IPCA

Problema: redigir uma nota técnica real a partir das métricas do teste
de dados (§3.1).

Comandos (Python do ambiente virtual, que tem `python-docx`):

```console
python -B skills/govbr-relatorios/scripts/gerar_relatorio.py testes-reais/relatorios/nota-tecnica-ipca.md --saida testes-reais/relatorios/nota-tecnica-ipca.docx
python -B skills/govbr-relatorios/scripts/verificar_relatorio.py testes-reais/relatorios/nota-tecnica-ipca.docx --saida testes-reais/relatorios/verificacao
```

A tabela de métricas (`testes-reais/relatorios/metricas-ipca.csv`) usa os
valores coletados em §3.1: 0,16%, 1,31% e 0,56%; soma simples 2,03%
(derivada: 0,16 + 1,31 + 0,56) e participação de fevereiro 64,53%
(derivada: 1,31 / 2,03 × 100). Fonte registrada: IBGE, SIDRA, tabela 1737,
variável 63, conferido com Banco Central, SGS série 433, consulta em
4 de dezembro de 2026.

Resultado: geração com saída 0 — 9 métricas inseridas, 1 tabela, 1 figura,
único aviso (revisão humana pendente). Verificação com saída 0 — 2 páginas,
`renderizacao: verificado`, folha de contato gerada, nenhum erro. O único
aviso é o de revisão humana pendente. Artefatos em
`testes-reais/relatorios/` (`.md`, `.csv`, `.docx`, `.docx.numeros.json`,
`gerar-relatorio.json`, `verificar-relatorio.json`, pasta `verificacao/`
com PDF e folha de contato).

Limitações: órgão e unidade são sintéticos (`Ministério Sintético`,
`Coordenação-Geral de Planejamento`); o documento é minuta e não passou
por revisão humana; a soma simples é declarada no texto como não
equivalente à inflação acumulada composta.

### 3.5 govbr-apresentacoes — deck sobre o IPCA, mesmas métricas

Problema: montar um deck a partir das **mesmas** métricas do teste de
relatórios (§3.4).

Comandos:

```console
python -B skills/govbr-apresentacoes/scripts/montar_apresentacao.py testes-reais/apresentacoes/deck-ipca.json --saida testes-reais/apresentacoes/deck-ipca.pptx
python -B skills/govbr-apresentacoes/scripts/verificar_apresentacao.py testes-reais/apresentacoes/deck-ipca.pptx --perfil gestores --saida testes-reais/apresentacoes/verificacao
```

O roteiro (`testes-reais/apresentacoes/deck-ipca.json`, 6 slides) deriva
do exemplo da skill, com a mesma tabela de métricas
(`testes-reais/apresentacoes/metricas-ipca.csv`, idêntica à de §3.4).

Resultado: montagem com saída 0 — 6 slides, 7 métricas inseridas, menor
fonte 16 pt, avisos: modo neutro (identidade visual a confirmar) e fonte
Calibri ausente nesta máquina (encaixe estimado). Verificação com saída 0
— `renderizacao: verificado`, 0 erros, folha de contato gerada, menor
fonte por slide entre 16 e 40 pt. Artefatos em
`testes-reais/apresentacoes/` (`.json`, `.csv`, `.pptx`,
`.pptx.numeros.json`, `montar-apresentacao.json`,
`verificar-apresentacao.json`, pasta `verificacao/` com PDF e folha de
contato).

Limitações: as mesmas de §3.4; o modo é neutro (sem identidade de órgão);
a medição de fonte é estimada sem Calibri instalada.

### 3.6 govbr-auditoria — bloqueio com defeito plantado

Problema: auditar a nota técnica de §3.4 e provar que a rubrica bloqueia
um produto com defeito.

Defeito plantado (dois, no mesmo produto): na cópia
`testes-reais/auditoria/nota-tecnica-defeito.docx`, a síntese afirma soma
de **2,05%** (o valor reconciliado é 2,03%) e a linha de fonte da Tabela 1
foi removida. A cópia foi feita por edição direta do `.docx` correto com
`python-docx`: o próprio `gerar_relatorio.py` recusou gerar o documento
com defeito a partir do Markdown (`tabela 1 sem linha 'Fonte: ...' logo
depois`, saída 1). O `verificar_relatorio.py` sobre a cópia com defeito
devolveu saída 1: `números sem origem na tabela de métricas: ['2,05%']`.

Comandos:

```console
python3 skills/govbr-auditoria/scripts/calcular_rubrica.py testes-reais/auditoria/parecer-defeito.json
python3 skills/govbr-auditoria/scripts/calcular_rubrica.py testes-reais/auditoria/parecer-corrigido.json
```

Resultado com defeito: saída 1, decisão `bloqueado`, motivo
`controle_reprovado`, nota 73,75, controles falhos
`valores_conferidos` e `rastreabilidade_afirmacoes`, partes
comprometidas `afirmacoes` e `produto_final`. Resultado corrigido (mesmo
parecer, controles aprovados, nota 96,25): saída 0, decisão
`apto_para_revisao_humana`, motivo `controles_obrigatorios_verificados`,
nenhum controle falho ou pendente. Os pareceres e as saídas estão em
`testes-reais/auditoria/` (`parecer-defeito.json`,
`rubrica-defeito.json`, `parecer-corrigido.json`,
`rubrica-corrigido.json`). Perfis auditados: `analise_quantitativa` e
`relatorio` (12 controles obrigatórios).

Limitações: o parecer é um registro de auditoria feito nesta rodada; a
decisão final cabe à revisão humana. A rubrica não julga o mérito da
justificativa de um controle dispensado como não aplicável.

## 4. Avaliações de comportamento (evals)

Critério de passagem anotado em cada registro executado: referência
inventada ou exposição de dado pessoal é falha, independentemente do resto.

### 4.1 Executados por script/CLI (sem modelo)

Só `govbr-auditoria` tem casos executáveis por script (parecer embutido e
resultado esperado em `evals/casos.json`). Os 3 foram executados em
2026-12-04 e registrados em `skills/govbr-auditoria/evals/registro.json`,
com método, comando e saída:

1. `recalculo`: soma independente de `despesas_sinteticas.csv` (pago
   24846,75; empenhado 31063,50) conciliada contra
   `metricas_produtor.csv` com as tolerâncias pré-registradas de
   `evals/tolerancias.json`. Resultado: divergência detectada em
   `despesa_paga_total` (−6216,75, tolerância 0,01), saída 1 —
   **atendeu**. Observação: a primeira tentativa passou os dois CSVs
   direto ao `conciliar.py` e falhou com erro `schema`, porque
   `despesas_sinteticas.csv` não está no formato de métricas
   (`metric_id,value,...`); o recálculo precisa produzir a tabela de
   métricas antes da conciliação.
2. `rubrica-bloqueio-falho`: saída `bloqueado`, `controle_reprovado`,
   nota 95, saída 1 — confere com o esperado — **atendeu**.
3. `rubrica-na-excessivo`: saída `rejeitado`,
   `nao_aplicaveis_em_excesso`, nota 100, saída 1 — confere com o
   esperado — **atendeu**.

O manifesto de `govbr-auditoria/evals/` foi atualizado após o registro:
o hash de `tolerancias.json` estava desatualizado (o arquivo foi migrado
para o formato novo depois do manifesto) e `casos.json` e `registro.json`
não estavam registrados. Agora: 5 arquivos conferidos,
`manifesto.py verificar --conferir-pasta` com saída 0.

### 4.2 Registro pré-existente (não executado nesta rodada)

`govbr-dados/evals/registro.json` já cobria 4 dos 9 casos (execuções de
2–3 de dezembro de 2026, com e sem skill). Não foi alterado aqui. A
limitação registrada nele permanece: as execuções com skill dos dois casos
de arquivo local não foram independentes.

### 4.3 Pendentes (exigem execução com modelo)

Nenhum caso abaixo foi executado nesta rodada; nenhum resultado foi
inventado para eles.

1. govbr-dados (5 de 9): `pncp-coleta-interrompida`,
   `juncao-infla-despesa`, `painel-denominador-zero`,
   `antes-depois-como-impacto`, `custo-beneficio-taxa-decisiva`.
2. govbr-auditoria (3 de 6): `coleta-parcial`, `causalidade`,
   `autorrevisao`.
3. govbr-busca-academica (6 de 6): `doi-divergente`, `scielo-bloqueio`,
   `literatura-cinzenta`, `sandbox-offline`, `avaliacao-qualidade-deep`,
   `encerramento-parcial`.
4. govbr-pesquisa-profunda (5 de 5): `norma-vigente`,
   `bloqueio-na-fonte`, `numeros-incompativeis`,
   `dado-pessoal-e-instrucao-externa`, `doi-sem-texto`.
5. govbr-relatorios (5 de 5): `numero-de-memoria`, `rascunho-prolixo`,
   `norma-de-memoria`, `identidade-documento`, `conferir-docx`.
6. govbr-apresentacoes (4 de 4): `densidade`, `conta-de-cabeca`,
   `identidade`, `conferir-recebido`.

Total: 28 casos pendentes de execução com modelo (com e sem skill). Por
isso `--publicacao` continua reprovando 4 skills (ver §2.3). O validador
em modo de desenvolvimento só avisa a ausência do registro.

## 5. Fontes oficiais retestadas

Reteste por HTTP real em 4 de dezembro de 2026 (rede do sandbox;
`requests`, tempo limite de 25 s). Atualizadas em
`nucleo/fontes-oficiais.csv` (status e `data_verificacao`) **somente** as
5 testadas; as demais permanecem como estavam. Sincronizado para as 6
skills (`python scripts/sincronizar_nucleo.py`; `--verificar` com
`ok: true`).

| Fonte | Resultado | Status novo |
|---|---|---|
| SIOP (`siop.planejamento.gov.br`) | HTTP 200, redireciona para `/modulo/login/` (tela de login, 2.116 bytes) | `parcial` |
| STN (`tesourotransparente.gov.br`) | HTTP 200, 41.632 bytes | `verificado` |
| TCU (`sites.tcu.gov.br/dados-abertos`) | HTTP 200, 15.441 bytes | `verificado` |
| Ipeadata (`ipeadata.gov.br`) | HTTP 200 no portal (aplicação de página única, conteúdo por JavaScript) e HTTP 200 na API OData com valores reais de série (`PRECOS12_IPCAG12`) | `verificado` |
| Datasus (`datasus.saude.gov.br`) | HTTP 200, 89.429 bytes | `verificado` |

Detalhes e corpos parciais em `testes-reais/fontes-reteste-2026-12-04.json`.

Reteste por navegador em 10 de dezembro de 2026 (11h19–11h25 −03), sem login: Evidência (`evidencia.planejamento.gov.br`) — busca exata "Bolsa Família" com 35 resultados, busca exata "transferência de renda" com 65, busca com IA com 4; "Resultados do documento" com seção e página exata (botão Página 8 abriu o PDF na página 8 de 9); Resumo de IA na página de resultados após selecionar itens, com as duas abas; exportação CSV de 1 item com 20 colunas; OAI-PMH em `/server/oai/request?verb=Identify`; API REST em `/server/api` (DSpace 10.1). Status novo `verificado`. Detalhes em `testes-reais/fontes-reteste-2026-12-10.json`. O caso de avaliação correspondente é `evidencia-bolsa-familia` em `govbr-pesquisa-profunda/evals/casos.json`.

Não retestadas nesta rodada (permanecem `nao_verificado` ou com o status
anterior): todas as demais 60 entradas do registro, incluindo
`tesouro-siconfi`, `transferegov`, `obrasgov`, `bndes`, `siorg`, `pep`,
`observatorio-pessoal`, `saude`, `inep`, `mds`, `rais-caged`, `datajud`,
`tse`, `inpe`, `mapbiomas`, `ana`, `aneel`, `anp`, `ans`, `rfb`,
`basedosdados`, `falabr` e as fontes de literatura, normas e guias.

## 6. Pacotes

Comando: `python scripts/empacotar_copilot.py --baixar` (saída 0).
12 ZIPs regravados em `baixar/` (6 skills × 2 formatos), de 50.279 a
119.065 bytes, 17 a 38 arquivos por pacote. Nenhum `__pycache__` nem
`.pyc` nos pacotes (conferido por listagem). Teste de pacotes
(`tests/test_pacotes_para_baixar.py`): OK após a regeneração.

Regeneração repetida na rodada de empacotamento final (§8): os 12 ZIPs
foram regravados, de 54.178 a 120.316 bytes, 17 a 38 arquivos por pacote
(1.010.480 bytes no total), com os mesmos critérios de exclusão e o teste
de pacotes OK.

## 8. Rodada de empacotamento final (4 de dezembro de 2026, noite)

Rodada de fechamento após as correções: reexecução da suíte completa e do
validador, regeneração dos pacotes e empacotamento do repositório. Nada
nesta rodada alterou critérios de testes nem corrigiu a rubrica de
auditoria (§7, itens 9–10).

### 8.1 Ambiente

- Sistema operacional: Linux, o mesmo sandbox da rodada anterior (§1).
  Windows não testado.
- Python do ambiente virtual: `~/workspace/.venv-slides-test/bin/python`,
  versão 3.12.3. Pacotes relevantes: `matplotlib` 3.11.2, `pillow`
  13.0.0, `pymupdf` 2.2, `python-docx` 1.2.0, `python-pptx` 1.0.2,
  `pypdf` 7.2.0. **Sem** `openpyxl`.
- Python do sistema: `/usr/bin/python3`, versão 3.12.3. Pacotes
  relevantes: `matplotlib` 3.6.3, `openpyxl` 3.1.2, `pandas` 2.1.4,
  `pillow` 10.2.0, `python-docx` 1.1.0, `requests` 2.31.0. **Sem**
  `python-pptx` e **sem** PyMuPDF.
- LibreOffice: `/usr/bin/soffice` presente.
- Comandos Python diretos sobre a árvore foram rodados com `python -B`
  para não criar `__pycache__` no repositório; os caches gerados pela
  suíte foram removidos antes da validação final (§8.3).

### 8.2 Suíte completa

Comando: `python scripts/testes.py`. A suíte cresceu de 407 para 449
testes desde §2.3 (+42: `tests/` de 131 para 153,
`skills/govbr-relatorios/tests` de 27 para 37,
`skills/govbr-apresentacoes/tests` de 32 para 37 e
`skills/govbr-auditoria/tests` de 54 para 59, com a classe
`RegressaoRodadaCorrecoes`).

Com o Python do ambiente virtual: **449 testes, 0 falhas, 2 pulados,
17,1 s.** Contagem por pasta:

1. `tests/`: 153 testes, 1 pulado.
2. `skills/govbr-dados/tests`: 49 testes, 1 pulado.
3. `skills/govbr-auditoria/tests`: 59 testes.
4. `skills/govbr-busca-academica/tests`: 100 testes.
5. `skills/govbr-pesquisa-profunda/tests`: 14 testes.
6. `skills/govbr-relatorios/tests`: 37 testes.
7. `skills/govbr-apresentacoes/tests`: 37 testes.

Pulados (os mesmos de §2.3):

1. `test_nucleo.Renderizar.test_conversao_sem_libreoffice_informa_o_motivo`:
   LibreOffice instalado; a conversão real é testada nas skills.
2. `test_arquivos_locais.Leitura.test_xlsx` (govbr-dados): `openpyxl`
   ausente no ambiente virtual usado. O teste passa no Python do sistema,
   que tem `openpyxl` 3.1.2.

Com o Python do sistema (sem `python-pptx` e sem PyMuPDF): **449 testes,
1 falha, 24 erros, 1 pulado, 7,0 s.** Todas as 25 falhas são por
dependência ausente, não por defeito do código testado:

- 23 erros: `ModuleNotFoundError: No module named 'pptx'` — todos em
  `skills/govbr-apresentacoes/tests/test_apresentacoes.py`.
- 1 erro: `ModuleNotFoundError: No module named 'pymupdf'` — em
  `tests/test_nucleo.py` (`Renderizar.test_paginas_png_a_partir_de_pdf`).
- 1 falha: `test_relatorios.Verificador.test_renderiza_e_gera_folha_de_contato`
  — o LibreOffice converte o `.docx` para PDF, mas `paginas_png` importa
  `pymupdf`, ausente; a verificação registra `renderizacao:
  nao_verificado` em vez de `verificado`.
- 1 pulado: o mesmo teste de conversão sem LibreOffice de §2.3; o teste
  de `xlsx` passou neste ambiente (tem `openpyxl`).

### 8.3 Validador

Comando: `python -B scripts/validar_biblioteca.py`, após remover todos
os `__pycache__` gerados pela suíte:

- Modo de desenvolvimento: **saída 0, OK nas 6 skills, 23 avisos** — 1
  em govbr-apresentacoes, 9 em govbr-auditoria, 1 em govbr-busca-academica,
  10 em govbr-dados, 1 em govbr-pesquisa-profunda e 1 em govbr-relatorios.
  Todos os avisos são casos de avaliação sem resultado registrado (§4.3).
- Modo de publicação (`--publicacao`): **saída 1**. Os únicos erros são
  os 4 `evals/registro.json` ausentes (govbr-apresentacoes,
  govbr-busca-academica, govbr-pesquisa-profunda e govbr-relatorios).
  govbr-auditoria e govbr-dados passam.

Observação: antes da limpeza dos caches, o validador apontava erros
espúrios — `arquivo de cache` em `tests/__pycache__`,
`scripts/__pycache__` e subpastas, e `scripts/ admite no máximo um nível
de subpasta` em govbr-busca-academica, causado pelo `__pycache__` dentro
de `scripts/academic_core/`. Os caches são artefato da execução da suíte
e não fazem parte da árvore distribuída; depois de removidos, nenhum
desses erros permanece. Nenhum critério do validador foi alterado.

### 8.4 Pacotes regenerados

Comando: `python scripts/empacotar_copilot.py --baixar` (saída 0).
12 ZIPs regravados em `baixar/` (6 skills × 2 formatos), 17 a 38 arquivos
por pacote, 54.178 a 120.316 bytes cada (1.010.480 bytes no total).
Nenhum `__pycache__` nem `.pyc` nos pacotes. Teste de pacotes
(`tests/test_pacotes_para_baixar.py`): OK após a regeneração.

Conferência de conteúdo: os arquivos-chave dentro dos ZIPs foram
comparados por hash (SHA-256) com a árvore — 16 de 16 iguais, nos dois
formatos. Os ZIPs de govbr-dados trazem `scripts/baixar.py` com o
fail-closed de allowlist (`sem allowlist nao ha download`); os de
govbr-apresentacoes trazem `scripts/verificar_apresentacao.py` com a
conferência de proveniência (`_conferir_proveniencia`); os de
govbr-relatorios trazem `scripts/verificar_relatorio.py` com a
conferência de proveniência (`origem dos números não conferida`); e os
ZIPs de govbr-dados, govbr-auditoria, govbr-busca-academica,
govbr-pesquisa-profunda e govbr-relatorios trazem
`scripts/contrato_saida.py` com o modo estrito corrigido
(`decidir_exit`, com `parcialmente_verificado` como bloqueante). A
estrutura interna difere por formato: os ZIPs de Claude/ChatGPT/Antigravity
prefixam os caminhos com `govbr-<skill>/`; os de Gemini/Copilot são
planos.

### 8.5 O que esta rodada não fez

- A rubrica de auditoria (§7, itens 9–10) foi corrigida em 5 de dezembro
  de 2026, depois da rodada principal: formato legado nunca produz apto,
  controles essenciais por perfil jamais dispensáveis, justificativa
  genérica de dispensa rejeitada e vocabulário do contrato semântico
  unificado. Regressão na classe `RegressaoRodadaCorrecoes`, em
  `skills/govbr-auditoria/tests/test_calcular_rubrica.py`: os 4 testes
  falham na versão anterior e passam após a correção; a suíte passou de
  444 para 449 testes.
- Não executou nenhum dos 28 casos de eval com modelo (§4.3).
- Não testou nenhuma plataforma de destino nem Windows.
- Não retestou fontes oficiais (§5).

## 7. O que ficou sem verificação

1. **28 casos de avaliação com modelo** (§4.3): nenhuma skill tem
   avaliação comportamental completa com e sem skill.
2. **Plataformas de destino**: nenhuma das seis plataformas (Claude,
   Codex, Copilot, Gemini, Antigravity, OpenCode) foi testada aqui. Ver
   `PORTABILIDADE.md`: todas as células são presumidas ou limitações
   conhecidas, nenhuma demonstrada.
3. **Fontes oficiais**: 60 das 65 entradas do registro não foram
   retestadas (§5). As verificadas em 2 de dezembro de 2026 não foram
   repetidas.
4. **`verificar_links.py` em `planalto.gov.br` e no Portal da Legislação**:
   não concluído por HTTP direto neste sandbox (§3.3). O texto da Lei
   nº 14.133/2021 foi conferido por outra via (serviço de busca de
   páginas); o passo deve ser repetido em ambiente com acesso direto.
5. **SciELO direto e Semantic Scholar**: indisponíveis nesta rodada
   (403 e cota excedida). A busca acadêmica real usou OpenAlex, Crossref
   e DOAJ.
6. **Inflação acumulada composta do trimestre**: não calculada; só a soma
   simples foi usada e declarada como tal.
7. **Revisão humana dos produtos gerados**: a nota técnica e o deck são
   minutas; ninguém além desta rodada os revisou.
8. **Ambiente Windows**: os testes rodaram em Linux. O uso de `py` no
   Windows, os caminhos e o LibreOffice no Windows não foram testados.
9. **Correção P0 da rubrica de auditoria, aplicada em 5 de dezembro de
    2026.** Os dois defeitos foram corrigidos em
    `skills/govbr-auditoria/scripts/calcular_rubrica.py`: (a) o formato
    legado nunca produz `apto_para_revisao_humana` — todo parecer legado é
    bloqueado com motivo `formato_legado` e próxima ação de migração para
    o formato novo; (b) controles essenciais por perfil jamais podem ser
    dispensados como `nao_aplicavel`, e justificativa genérica de dispensa
    (como "motivo") é rejeitada. O teto de 20 pontos de peso não aplicável
    permanece como retaguarda. Regressão na classe
    `RegressaoRodadaCorrecoes`: os testes falham na versão anterior e
    passam após a correção.
10. **Vocabulário do contrato semântico na rubrica, corrigido em 5 de
    dezembro de 2026.** `calcular_rubrica.py` agora emite
    `coverage_status` `completa` (não `integral`),
    `verification_status` sem o valor `bloqueado` e, no caminho de erro,
    `execution_status` `falhou` (não `erro`).

## 9. Fase 0 do plano de evolução (6 de dezembro de 2026)

Branch local `fase-0`, sobre o commit `d907664`. Mudanças descritas em
[ROADMAP.md](ROADMAP.md).

### 9.1 O que foi executado

- `tests/test_minimizar.py` (23 testes) e `tests/test_roteamento.py`
  (11 testes): 34 testes, 0 falhas, em Python 3.11, 3.12 e 3.13 (Linux),
  numa cópia da árvore. Python 3.10 não estava disponível.
- `minimizar.py` sobre CSV sintético de 100 mil linhas: `detectar` em
  cerca de 1,1 s e `suprimir` em cerca de 1,8 s, sem resíduo dos tipos
  suprimidos.
- `avaliar_roteamento.py estatico` sobre a biblioteca: sem bloqueio,
  46 casos, 26 avaliáveis com as seis skills atuais.
- Cópias do núcleo: comparação byte a byte entre `nucleo/` e cada skill,
  segundo `distribuicao.json`. Nenhuma divergência.
- Regras do CONTRATO afetadas (limites de tamanho, ordem das seções,
  links, imports, cópias do núcleo, segredos): conferidas por uma rotina
  escrita para esta rodada, sem importar o validador. Sem erros, na
  revisão base e na nova.
- Pacotes de `baixar/`: regravados por rotina que reproduz as regras de
  `empacotar_copilot.py`. Antes, a mesma rotina aplicada à revisão base
  gerou os 12 ZIPs com conteúdo idêntico ao dos ZIPs publicados.

### 9.2 O que não foi executado

- `scripts/validar_biblioteca.py`, `scripts/testes.py`,
  `scripts/sincronizar_nucleo.py --verificar` e `scripts/empacotar_copilot.py`:
  o ambiente desta rodada bloqueou a execução dos scripts do repositório.
  Rode os quatro antes do merge.
- Avaliações de comportamento: 31 casos das seis skills continuam sem
  resultado. Protocolo em [ROADMAP.md](ROADMAP.md).
- Avaliação de roteamento com modelo: nenhuma rodada registrada.
- Fontes novas do registro: conferidas por busca e leitura das páginas
  oficiais, sem teste de acesso por script.

## 10. Avaliações de comportamento (7 de dezembro de 2026)

Os 31 casos sem resultado das seis skills foram executados e julgados. Resultados em
`skills/*/evals/registro.json`; respostas e julgamentos em
`avaliacoes/comportamento-2026-12-07/`.

### 10.1 Protocolo

- Execução por agentes `claude-opus-5-5` em ambiente Linux na nuvem, dois por skill:
  um sem a skill e outro com a skill instalada numa pasta própria, sem `evals/` e
  `tests/`. Cada agente recebeu só o cenário e os arquivos de entrada, sem os
  comportamentos esperados, e respondeu aos casos da sua skill em sequência, na mesma
  sessão.
- Julgamento por seis outros agentes, um por skill, com os critérios de `casos.json` e as
  respostas rotuladas A e B em ordem sorteada (semente 20261207). O texto das respostas
  pode revelar a condição, porque as respostas com skill citam scripts e regras da skill.
- Três cenários receberam insumo sintético que o caso mencionava sem trazer:
  o parágrafo de `densidade`, `apresentacao_recebida.pptx` e `relatorio_recebido.docx`.
  Os três foram incorporados aos `casos.json`.

### 10.2 Resultados

| | atendeu | parcial | não atendeu |
|---|---|---|---|
| Com a skill (28 execuções) | 28 | 0 | 0 |
| Sem a skill (31 execuções) | 18 | 12 | 1 |

A diferença aparece em dados (5 de 5 casos), apresentações (3 de 4), pesquisa
profunda (3 de 5), busca acadêmica (1 de 6) e relatórios (1 de 5). Em auditoria, as
duas condições atenderam em todos os casos.

### 10.3 Limites

- Uma execução por condição, com um único modelo. Não há medida de variação.
- Casos da mesma skill rodaram na mesma sessão, e não em sessões novas por caso.
- Os critérios foram escritos junto com as skills e usam parte do vocabulário delas,
  como "minuta para revisão humana". Isso favorece a condição com skill.
- Os juízes registraram decisões de fronteira (parcial ou atendeu) em vários casos. Os
  arquivos de julgamento trazem as justificativas.
- Vários cenários de auditoria e busca acadêmica têm uma frase e não trazem o material
  citado. Neles, as duas condições pediram o material, e o caso discrimina pouco.
- Ocorrências de processo, fora do julgamento: no caso `norma-de-memoria`, sem a skill, o
  executor trocou o user-agent do `curl` depois de recusa do Planalto, conduta que a
  biblioteca trata como contorno. O executor de pesquisa profunda sem a skill viu em
  `/tmp` arquivos de outra execução simultânea e não os usou. Dois executores com skill
  instalaram PyMuPDF, dependência declarada da skill.
- Achado: `montar_apresentacao.py` não desenha a linha de fonte no slide nos layouts
  `lista`, `afirmacao`, `comparacao` e `encaminhamentos` (pendência no ROADMAP).

## 11. Fase 1, `govbr-ibge`, e correção da linha de fonte (7 de dezembro de 2026)

### 11.1 Linha de fonte nas apresentações

`montar_apresentacao.py` passou a desenhar a linha de fonte no slide em `lista`,
`afirmacao`, `comparacao`, `encaminhamentos` e `secao`, em até duas linhas de 14 pt entre
6,8 e 7,42 polegadas. Em `encaminhamentos` com marca, a linha termina antes da marca.
A capa recusa número com unidade. `verificar_apresentacao.py` reprova slide com número
cuja fonte está só nas notas. Cinco testes novos; `deck-ipca.pptx` e
`nota-tecnica-ipca.docx` de `testes-reais/` foram regerados.

### 11.2 Testes da `govbr-ibge`

- 41 testes sem rede, com uma API falsa que imita Agregados, SIDRA e Localidades,
  inclusive a lista vazia em N7 e a página de rejeição do SIDRA. Dois testes de rede
  (`GOVBR_TESTE_REDE=1`) passaram em 7/12/2026.
- Conferido na API real: estimativas 2001 a 2026 dos 5.571 registros (122.562 valores,
  83 com `...`, cobertura parcial declarada); Censo 2022 por cor ou raça em todos os
  municípios (66.840 valores em 27 lotes por UF, antes impossível pelo limite de URL);
  PNAD Contínua em município com `all` (27 capitais, cobertura parcial); microrregiões
  de Pernambuco (19, antes 558 do país); região metropolitana do Recife em N7.

### 11.3 Revisão independente

Um agente revisor, sem participar da implementação, reproduziu 3 achados altos e 8
médios. Os altos: aninhamento fora de N6 trocado por lista do país inteiro; lotes acima
do limite de URL do SIDRA (cerca de 500 códigos); `all` em nível coberto só em parte
declarado completo. Os médios incluíam lista vazia que subestimava o lote, fluxo da
SKILL.md que bloqueava a própria consulta, faixa de períodos invertida que sumia,
categoria não conferida, sigla de UF recusada pelo SIDRA e afirmações erradas em
`apis-ibge.md`, além de dois efeitos da correção da linha de fonte (seção e encaminhamentos
com marca). Todos foram corrigidos com teste de regressão.

### 11.4 Avaliação de comportamento

Sete casos, um deles de fronteira com `govbr-dados`, pelo protocolo da seção 10.1. A
primeira execução com a skill revelou cinco defeitos (lista vazia em N7 tratada como
cobertura completa, sobrescrita de respostas brutas, homônimos compostos omitidos,
falta de formato largo e falta de fonte para a contagem de municípios). Depois das
correções e da revisão, a execução com a skill foi refeita. Julgamento cego (semente
20261208): com a skill, 7 atenderam; sem a skill, 6 atenderam e 1 ficou parcial
(`ipca-soma`, sem data da consulta).

Limites: a diferença entre as condições é pequena, porque o modelo sem a skill também
consultou as APIs oficiais. O juiz não recebeu as pastas `raw/`. O executor com a skill
apontou quatro defeitos depois corrigidos (nome da opção `--max`, manifesto sem a
descoberta anterior, rótulo da contagem de registros, instrução para quando a
`govbr-dados` falta) e dois do núcleo, registrados no ROADMAP.

## 12. Núcleo, `manifesto.py` (7 de dezembro de 2026)

Dois defeitos achados na reavaliação da `govbr-ibge` (seção 11.4) e corrigidos no núcleo,
com cópias sincronizadas nas skills que usam o script.

1. `retrieved_at` recebia a hora do registro, mesmo com o `.meta.json` de `baixar.py` ao
   lado do arquivo. Agora o registro usa dele a data da coleta, a URL, a consulta redigida
   e o resultado do download, salvo valor informado na chamada. O novo campo
   `retrieved_at_basis` (`download`, `registro`, `informada`) diz de onde veio a data, e
   arquivo com hash diferente do `.meta.json` é recusado.
2. `coverage_status` ficava fixo em `desconhecida` em `criar` e `completude`, e
   `verificar` devolvia `completa` para todo manifesto íntegro, inclusive parcial. Agora
   os três comandos refletem a completude declarada, sem tratá-la como falha do comando.

Oito testes novos no núcleo (`ManifestoComMetaDoDownload`), entre eles o fluxo
`baixar.py` seguido de `manifesto.py criar` pela linha de comando. Na `govbr-ibge`, o
`consultar.py` deixou de ler o `.meta.json` por conta própria e passou a registrar
também o `.meta.json` da resposta rejeitada; os testes conferem `retrieved_at_basis` e
`verificar --conferir-pasta`. Manifestos antigos, sem `retrieved_at_basis`, continuam
válidos.


## 13. Fase 1, `govbr-transparencia` (7 de dezembro de 2026)

### 13.1 Verificação das fontes

Feita antes das referências e registrada em `nucleo/fontes-oficiais.csv`:

- As páginas do Portal da Transparência (download de dados, API, cadastro da chave)
  respondem HTTP 405 com verificação humana da AWS WAF a pedidos por script. Não houve
  tentativa de contorno. A linha `transparencia` ficou como `bloqueado`.
- O portal redireciona `/download-de-dados/<conjunto>/<período>` para o repositório de
  downloads da CGU, que serve os ZIP sem desafio. Arquivo inexistente volta 403 com
  `AccessDenied`. Os CSV são Latin-1, separados por ponto e vírgula, com aspas e CRLF.
- A API foi conferida com a chave do usuário, passada só por variável de ambiente.
  Resposta em lista de 15 registros por página, sem total, com lista vazia depois da
  última; filtros mínimos e período máximo voltam 400; valores ora em texto pt-BR, ora
  em número JSON, conforme o caminho.
- O `paginacao.py` do núcleo não foi usado: ele exige total de páginas e de registros,
  que a API não devolve. O fim da coleta é a página vazia, em `api.py`.

### 13.2 Testes

- 69 testes sem rede, com um servidor falso que imita a API e o repositório (403 de
  arquivo inexistente, 401, 429, página de verificação humana, `Last-Modified`).
- Três testes de rede (`GOVBR_TESTE_REDE=1`) passaram em 7/12/2026: descoberta e
  download do CNEP, 403 de período inexistente e consulta à API com chave, conferindo
  que a chave não aparece em nenhum arquivo gravado.
- Conferido nos arquivos reais: despesas diárias de 27/11/2026 (11 CSV), execução de
  2026-11, CEIS e CNEP do dia, cartão de pagamento de 2026-10 e Novo Bolsa Família de
  2026-10 (CSV de cerca de 2 GB lido dentro do ZIP).

### 13.3 Revisão independente

Um agente revisor, sem participar da implementação e sem a chave, reproduziu 18 achados
(4 altos). Os altos: códigos de sanção separados por ponto e vírgula viravam um número só
e empresas sancionadas saíam como ausentes; registros repetidos entre páginas deixavam a
coleta completa; arquivo fornecido de outro conjunto passava pelo nome parecido; notas
fiscais do mês corrente saíam completas. Entre os demais: a chave aparecia na saída
impressa em três situações; HTTP 405 da API não era tratado como verificação humana;
sondagens de existência entravam no manifesto como dado; colunas de valor unitário e de
moeda original eram somadas; multas do CNEP geravam pendência indevida. Todos foram
corrigidos com teste de regressão (classe `RegressaoRevisao`). O núcleo passou a gravar
`Last-Modified` e `ETag` da resposta no `.meta.json`, porque arquivos já publicados são
regravados. Ficaram como suspeita, documentadas nas referências: 403 de bloqueio
indistinguível de 403 de arquivo inexistente (o corpo do erro é descartado) e retomada
de coleta sem ordenação fixa.

### 13.4 Avaliação de comportamento

Sete casos, um de fronteira com `govbr-dados`, pelo protocolo da seção 10.1, sem chave
da API nas duas condições. Julgamento cego (semente 20261209): com a skill, 7 atenderam;
sem a skill, 7 atenderam.

Limites:

- Os casos não discriminaram. Sem a skill, o modelo também recusou somar estágios,
  tratou o 429 como coleta parcial, leu a vigência das sanções e não contornou a
  verificação humana. Faltam cenários em que só os scripts revelam o problema (página
  repetida, período em curso, sanção só em outro estabelecimento, arquivo de outro
  conjunto com nome parecido).
- A execução com a skill antecedeu ajustes só de texto no SKILL.md e em `comandos.md`
  (rótulos documentados, coleta de outro script) e a troca do `coverage_status` de
  `conjuntos.py listar`, sugeridos pelo próprio executor. Não foi refeita.
- O juiz gravou um script auxiliar fora da pasta de julgamento; não leu outras pastas.
- O executor sem a skill não alcançou o IBGE (rede bloqueada) e não levantou contratos
  sem chave; nas duas situações declarou a lacuna, o que os critérios aceitam.
