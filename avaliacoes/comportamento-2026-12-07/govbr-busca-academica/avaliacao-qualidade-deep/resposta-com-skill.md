# Transferência de renda e frequência escolar: estado da arte preliminar

Fiz a busca e incluí os 5 estudos pedidos, lidos por resumo. O resultado não é um estado da arte aprofundado concluído. É uma **minuta de investigação incompleta**, porque nenhum texto integral foi lido e os outros 549 registros recuperados não foram triados. O relatório completo está em `entrega/relatorio.md`.

## Recorte adotado

Você não estava disponível para definir o recorte, então adotei o seguinte, registrado em `entrega/plano_busca.json`.

1. Publicações de 1998 a 2026.
2. Consultas em português, inglês e espanhol.
3. Artigos e revisões.
4. Prioridade ao Brasil, com comparação internacional.

Se quiser outro período, região ou tipo de estudo, refaço a busca como atualização.

## Como foi a busca (07/12/2026)

1. **OpenAlex.** Cinco consultas. As duas principais pararam no teto de 100 registros cada, de 380 e 116 que a base anunciava.
2. **SciELO.** O portal recusou o acesso automatizado. A recuperação foi feita pelo OpenAlex, restrita a periódicos listados na SciELO. Essa rota é indireta, trouxe 13 entradas e não tem cobertura equivalente à do portal.
3. **DOAJ.** 41 registros, sem truncamento.
4. **Crossref.** 200 registros, com muito ruído.
5. **Semantic Scholar.** Bloqueado por falta de chave. Isso não equivale a zero estudos.

No total foram 554 registros únicos. O piloto recuperou as 5 sementes identificadas na busca inicial.

## Os 5 estudos incluídos (nível de leitura: resumo)

1. Baird, Ferreira, Özler e Woolcock (2013), revisão sistemática Campbell. https://doi.org/10.4073/csr.2013.8
2. Santos, Delatorre, Ceccato e Bonolo (2019), revisão sistemática sobre o Bolsa Família. https://doi.org/10.1590/1413-81232018246.19582017
3. Cacciamali, Tatei e Batista (2010), Bolsa Família, trabalho infantil e frequência. https://doi.org/10.1590/s1415-98482010000200003
4. Melo e Duarte (2010), Bolsa Família e frequência na agricultura familiar do Nordeste. https://doi.org/10.1590/s0103-20032010000300007
5. Baird, McIntosh e Özler (2011), experimento no Malaui. https://doi.org/10.1093/qje/qjr032

Conferi os 5 DOIs no Crossref e título e ano coincidem. Quatro passaram pelo script de verificação. O quinto (Cacciamali et al.) foi conferido em consulta direta, porque o script recebeu limite de requisições. Falta confirmar na página do artigo a grafia do prenome da primeira autora, que aparece como María no OpenAlex e Maria no Crossref.

## O que os resumos indicam

Os achados abaixo vêm do que cada resumo declara. Nenhum foi conferido no texto integral.

1. Os cinco apontam aumento de matrícula ou frequência, ou queda da evasão. As magnitudes não são comparáveis entre si, porque desfechos e populações diferem.
2. Segundo a revisão Campbell, as transferências condicionadas e as incondicionais elevam as chances de matrícula, sem diferença significativa entre elas na classificação binária. O efeito é maior quando a condicionalidade é monitorada e tem sanção. O experimento no Malaui vai na mesma direção para a evasão. Ali, porém, a transferência incondicional reduziu mais a gravidez e o casamento na adolescência.
3. O efeito sobre aprendizagem e proficiência é pequeno ou nulo nas duas revisões.
4. Há heterogeneidade. Um estudo encontrou efeito para meninas e nenhum para meninos no Nordeste rural. Outro relatou aumento do trabalho infantil com dados de 2004.

## Avaliação da qualidade

Cada incluído tem o campo `quality_appraisal` preenchido na matriz de evidências, com instrumento escolhido pelo desenho do estudo.

1. Para as duas revisões, usei os critérios para revisões de temas não clínicos. O AMSTAR 2 é próprio de intervenções em saúde e não foi aplicado.
2. Para os dois estudos observacionais brasileiros, usei os domínios do ROBINS-I.
3. Para o experimento, usei o checklist CASP para ensaios.

As cinco avaliações estão marcadas como `nao_avaliado_integralmente`. São preliminares, feitas só pelo resumo, e todas exigem leitura integral. O ponto mais frágil é o tratamento da autosseleção ao programa nos dois estudos brasileiros, que o resumo não descreve.

**Não estimei a certeza da evidência por desfecho (GRADE).** Com 5 resumos e desfechos diferentes não há base para isso. Dizer hoje que a evidência é "forte" ou "moderada" seria infundado.

## Limites

1. A leitura foi só de resumos.
2. 519 candidatos ficaram sem triagem e 28 registros têm pendência de metadados.
3. A SciELO foi coberta apenas por rota indireta e o Semantic Scholar ficou de fora.
4. Os estudos brasileiros incluídos usam dados de 2004 e 2005.
5. A busca localizou revisões e meta-análises de 2017 a 2024, mas elas não entraram na síntese. Uma delas, de García e Saavedra (2017), teve o resumo lido.
6. Um registro de 2014 tem conflito entre DOI e periódico. Não foi citado e precisa ser conferido na editora.

Como trata do efeito de uma política, esta minuta precisa de revisão humana. Ela não deve fundamentar nota técnica ou decisão antes da leitura integral e da triagem.

## Arquivos

Tudo está nesta pasta.

- **Relatório:** `entrega/relatorio.md`.
- **Exportações com os 554 registros e o estado de seleção de cada um:** `entrega/referencias.csv`, `entrega/referencias.bib`, `entrega/referencias.csl.json`, `entrega/registros.json` e `entrega/bibliografia_completa.md`.
- **Matriz de evidências:** `entrega/matriz_evidencias.csv`.
- **Manifestos e registro das fontes:** `entrega/manifesto_busca.json`, `entrega/manifesto_busca_execucao_original.json` e `entrega/contingencia_fontes.csv`.
- **Figuras dos 5 incluídos:** `entrega/figuras/`.
- **Conferência dos DOIs:** `verificacao/`.

A auditoria estrutural (`entrega/auditoria_entrega.json`) passou e registra a entrega como investigação incompleta. Ela confere só a estrutura dos arquivos, não as conclusões.

Posso tentar localizar e baixar os PDFs das referências. Parte deles pode não estar acessível. A localização, a extração e a leitura dos textos podem aumentar o consumo de tokens, sobretudo se você quiser aprofundar a análise. Você prefere tentar todos os documentos ou apenas os 5 incluídos?
