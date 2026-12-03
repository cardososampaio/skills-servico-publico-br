# Métodos estatísticos

Protocolo de análise, descrição e incerteza, pesquisas amostrais oficiais e escolha do método.

## Conteúdo

1. Protocolo de análise
2. Indicadores e comparações
3. Descrição e incerteza
4. Pesquisas amostrais oficiais
5. Seleção de métodos

## Protocolo de análise

Declare pergunta, população-alvo, população observada, unidade de análise, período, desfecho, exposição/intervenção, comparador, estimando e condições de identificação. Distinga descrição, diagnóstico, inferência, previsão e efeito causal. Faça plano analítico antes de observar resultados quando houver teste confirmatório; rotule exploração, hipóteses post hoc e análises múltiplas. Não escolha recorte para favorecer narrativa. Documente métodos e software, versões, dados, parâmetros, regras de exclusão, limitações, fontes e alternativas. Se não houver evidência suficiente, entregue descrição e lacunas, não conclusão indevida.

## Indicadores e comparações

- Contagem de registros não é necessariamente contagem de entidades; conte unidade única quando o estimando pedir, e não deduplique eventos válidos. Estoque deve ser comparado em datas equivalentes; fluxo pode ser somado no período sem sobreposição; média de estoque requer regra temporal explícita.
- Proporção = numerador subconjunto do denominador; taxa = eventos por população/tempo em risco; razão pode exceder 1. Para agregações, use razão das somas se essa for a definição, não média simples de proporções. Percentual e pontos percentuais são distintos. Se denominador zero/ausente, resultado indefinido, não zero. Informe escala (100, mil, 100 mil).
- Variação relativa = (final/inicial - 1) × 100 se inicial não zero e interpretação válida; com valores negativos ou mudança de sinal prefira diferença absoluta e explique. Variação em p.p. = percentual final − inicial. CAGR apenas com valores positivos e intervalos definidos. Compare períodos homólogos e mesmos dias disponíveis; identifique sazonalidade, revisões e defasagem. Não extrapole ano incompleto como realizado.
- Deflação: valor real no período base = valor nominal no período t × índice(base)/índice(t), usando série oficial compatível, data-base, frequência e regra para fluxos mensais. Se usar taxas mensais, encadeie fatores multiplicativos, não some percentuais. Não aplique IPCA a tudo automaticamente; justifique índice apropriado, p.ex. construção. Preserve nominal e real, use mesma moeda e unidade.
- Per capita: numerador e população com mesmo recorte espacial, temporal e cobertura; documente ano/estimativa e mudanças territoriais. Para comparações de saúde/demografia, considere padronização etária direta/indireta com população padrão e denominadores específicos; não compare taxas brutas quando composição altera conclusão.
- Indicadores compostos exigem teoria, direção, normalização, pesos, tratamento de faltantes, análise de sensibilidade, documentação e possibilidade de decomposição. Não ranqueie órgãos heterogêneos sem comparabilidade e incerteza; não use ranking como punição.

## Descrição e incerteza

Examine distribuição, assimetria, quantis, IQR, extremos e amostras por grupo; reporte média/mediana conforme caso e tamanhos de grupo. Distinga dispersão de erro-padrão. Não use normalidade por conveniência. Outliers podem indicar erro, evento real ou unidade distinta; investigue e compare com/sem exclusão quando justificado. Missingness: quantifique por grupo/período, investigue mecanismo MCAR/MAR/MNAR, explicite suposição de imputação, use múltipla imputação/sensibilidade se apropriado. Não impute para mascarar falha de coleta. Apresente intervalos e incerteza de fonte, definição, seleção e modelo. Em bases administrativas completas para população definida não há erro amostral convencional, mas há erros de cobertura, mensuração, atualização e eventuais inferências a superpopulações.

## Pesquisas amostrais oficiais

Para PNAD, POF, PNS e outras, consulte plano amostral, pesos finais, calibração, estratos e UPA, domínios, graus de liberdade, replicação/linearização e revisões. Use R `survey` ou método equivalente validado, preserve desenho na análise de subpopulações; não trate linhas como amostra aleatória simples. Informe estimativa ponderada, n não ponderado quando permitido, IC/erro-padrão, coeficiente de variação e regras oficiais de divulgação. Em série longitudinal/painel, considere dependência e desenho rotativo. Não confunda pesos de expansão com frequência simples. Para séries concatenadas consulte compatibilidade de pesos e universo. Quando não houver variáveis ou documentação necessárias, use agregados oficiais e declare impossibilidade de inferência própria. Para pesos replicados e para respostas voluntárias, veja [amostras e pesquisas](amostras-e-pesquisas.md).

## Seleção de métodos

| Questão | Opções | Verificações mínimas |
|---|---|---|
| Comparar médias/grupos | diferença, IC; Welch, regressão, métodos robustos | independência/desenho, distribuição, variâncias, tamanho do efeito |
| Comparar proporções | diferença/razão, IC; teste adequado ao desenho | denominadores, células pequenas, pesos, pareamento |
| Associação entre categorias | tabela, qui-quadrado/Fisher; Rao–Scott para survey quando adequado | frequências esperadas, independência, efeito |
| Associação contínua | Pearson/Spearman; regressão | forma, extremos, dependência, confundimento |
| Contagens/taxas | Poisson, binomial negativa, offset | sobredispersão, exposição, excesso de zeros, especificação |
| Desfecho binário | logit ou modelo adequado | separação, calibração, discriminação, riscos absolutos, IC |
| Painel territorial/temporal | modelos com efeitos fixos/mistos, erros agrupados | dependência espacial/temporal, composição, cluster e número de grupos |
| Série temporal | decomposição, sazonalidade, ARIMA/ETS quando adequado | rupturas, estacionariedade, resíduos, validação temporal |
| Previsão | baseline ingênuo + modelos comparados | split temporal, sem leakage, MAE/RMSE adequadas, intervalos e drift |

Especifique hipótese, nível alfa quando usado, unilateral/bilateral justificado, IC, efeito em unidade interpretável, tamanhos de amostra e multiplicidade (Holm/FDR conforme objetivo). P-valor não mede magnitude, probabilidade de hipótese verdadeira ou relevância prática. Não conclua ausência de efeito por p>0,05. Não use teste se o desenho e os dados não permitem. Reporte análises robustas/sensibilidade e efeitos substantivos. Para dados hierárquicos ou dependentes, ajuste erros/modelo, não aumente artificialmente n. Preserve seed e estratégia de reamostragem, mas não use bootstrap i.i.d. em desenho dependente sem adaptação.
