Antes de redigir, conferi o número na fonte oficial. **A inflação de 2025 não foi de "cerca de 5%".** O IPCA acumulou **4,26%** de janeiro a dezembro de 2025, segundo o IBGE (tabela 1737, variável 69, "variação acumulada no ano", período 202512, consultada hoje, 7/12/2026, pela API de Agregados). Escrever "cerca de 5%" superestima o índice em 0,74 ponto percentual e deixaria a nota vulnerável na primeira conferência.

O segundo ponto é o argumento. O IPCA sozinho não demonstra que o custeio precisa ser recomposto, nem diz em quanto. Para isso a nota precisa mostrar o que aconteceu com a própria dotação e com os contratos do órgão. Por isso não escrevi a frase "isso justifica recompor o custeio" como conclusão. Deixei a conclusão em aberto até chegarem esses dados.

## O que preparei

Uma **minuta** de nota técnica com o número correto, puxado da tabela de métricas e não digitado à mão. As partes que dependem de você ficaram marcadas com `[PREENCHER]`. Arquivos nesta pasta:

- `Nota Tecnica minuta_2026_inflacao custeio.docx` e `.pdf`: a minuta (A4, Calibri 12, parágrafos numerados, marca de MINUTA, declaração de uso de IA e campo de revisão humana).
- `metricas-publicacao.csv`: tabela de métricas com o IPCA de 2025 (`verificado`, fonte e data de consulta).
- `fontes/ibge_agregados_1737_202512.json`: resposta bruta da API do IBGE (SHA-256 `4201763f…4d24f`).
- `nota.md`: texto de entrada, caso queira ajustar e gerar de novo.
- `Nota Tecnica minuta_2026_inflacao custeio.docx.numeros.json`, `geracao.json` e `verificacao.json`: registro dos números e resultado da geração e da verificação.
- `conferencia/`: renderização da página para revisão visual. Conferi a imagem. Uma página, sem corte nem tabela partida.

**Situação da verificação:** o único número do texto (4,26%) foi conferido contra a tabela de métricas. O verificador **reprova** a minuta por enquanto, com 12 erros, todos marcadores `[PREENCHER]` pendentes. Nenhum erro de vocabulário, formatação ou número sem origem.

## O que preciso de você para fechar a nota

1. **Destinatário e decisão.** A quem a nota vai e o que essa pessoa deve decidir. Por exemplo: pedido de crédito suplementar, remanejamento ou proposta para o PLOA. E qual é o prazo.
2. **Identificação.** Órgão, unidade, número da nota, processo SEI e data. Se o órgão tiver modelo próprio no SEI, ele prevalece, e eu entrego o texto revisado para colar lá.
3. **Identidade visual.** A nota deve levar o Brasão de Armas, seguir o modelo do órgão ou ficar com cabeçalho só em texto? Sem resposta, mantive o cabeçalho em texto.
4. **Dados do custeio**, com fonte e data de consulta (SIOP, Tesouro Gerencial ou o sistema do órgão):
   - dotação de custeio de 2025 e de 2026 (ou da proposta), por ação orçamentária;
   - contratos reajustados pelo IPCA, com valor anual e data-base de cada um;
   - contratos reajustados por outro índice ou repactuados por convenção coletiva, se houver.
   Com esses dados, o ideal é calcular a variação e o valor da recomposição por script (skill `govbr-dados`) e trazer a tabela de métricas. Não faço esse cálculo de cabeça.
5. **Fundamento normativo.** Qual norma ou orientação sustenta o pedido (lei do contrato, cláusula de reajuste, portaria orçamentária)? Eu confiro o número, a data e o dispositivo no texto vigente antes de incluir. Não cito norma de memória.
6. **Índice.** Confirme se o período relevante é mesmo janeiro a dezembro de 2025. Se a recomposição for pela data-base dos contratos, o período certo é o acumulado em 12 meses até cada data-base, e eu busco esses valores no IBGE.

## Decisões de redação para você confirmar

- Usei o IPCA acumulado no ano (variável 69). Em dezembro ele coincide com o acumulado em 12 meses (variável 2265), também 4,26% na mesma consulta.
- Incluí na análise um limite explícito: o IPCA mede preços ao consumidor e não substitui a variação dos preços que o órgão paga nos contratos.
- Não consegui abrir a página metodológica do IPCA no sítio do IBGE (erro 403 no acesso automatizado). Por isso a nota não descreve a população de referência do índice. O valor veio da API oficial, que respondeu normalmente.

Quem assina revisa o conteúdo, preenche a revisão humana com nome e cargo e retira a marca de minuta. A declaração de uso de IA só sai se a orientação do órgão permitir.
