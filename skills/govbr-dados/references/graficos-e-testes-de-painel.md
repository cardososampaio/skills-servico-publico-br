# Gráficos e testes de painel

Escolha honesta do gráfico, contrato funcional do painel e testes de renderização.

## Conteúdo

1. Escolha e honestidade gráfica
2. Contrato funcional
3. Testes de renderização

## Escolha e honestidade gráfica

| Finalidade | Gráfico | Regra |
|---|---|---|
| Evolução | linha, área quando apropriada | eixo temporal real, lacunas não conectadas automaticamente; assinale rupturas e projeções |
| Comparação | barras horizontais, dot plot | barras com zero; ordenação significativa; denominador e n |
| Composição | empilhado, treemap | categorias mutuamente exclusivas; explique total e outros; 100% somente se soma compatível |
| Distribuição | histograma, ECDF, boxplot/violino | bins e n; explique quantis; não oculte extremos |
| Relação | dispersão, hexbin | unidade, n, outliers, incerteza; associação não causal |
| Fluxo | Sankey/alluvial | fluxo realmente conservado ou perdas explicadas, sem dupla contagem |
| Variação de orçamento | waterfall | reconciliar início, parcelas e fim |
| Metas | bullet chart | meta e direção de melhoria, não semáforo arbitrário |
| Matriz | heatmap | escala comum, paleta sequencial/divergente, legenda |
| Território | coroplético para taxas, símbolos para volumes | malha/data e denominadores, ausência em cor/padrão distinto |
| Incerteza | dot/forest com IC, bandas | indicar tipo de intervalo, não confundir IC com predição |
| Comparação multigrupo | small multiples | mesma escala quando comparável, títulos e filtros |

Evite eixos duplos, pizza com muitas categorias, área/volume que distorce magnitude, truncamento enganoso, arco-íris sem ordenação. Eixos log exigem justificativa e tratamento explícito de zeros. Use formatos pt-BR (R$, vírgula decimal, milhar), unidade no título/eixo, arredondamento coerente, fonte, atualização, nota metodológica e base numérica. Use contrastes textuais de acordo com WCAG e não dependa exclusivamente de cor; paleta adequada a daltonismo, formas/padrões, legendas e alternativas em tabela. Para mapas indique classificação (quantis, intervalos fixos etc.), valores extremos, ausentes e escala estável entre períodos quando necessário.

## Contrato funcional

- Dados e especificações versionados. Cada cartão/gráfico recebe ID de métrica, fonte, versão, dimensão, consulta, agregação e filtros. Use uma função/consulta canônica para métricas compartilhadas e recompute razões a partir de somas. Não use arredondamentos intermediários.
- Filtros: estado inicial explícito, combinar/limpar, dados sem resultados, intervalo inválido, filtros dependentes, título dinâmico e atualização de todos os componentes pertinentes. Exportação reproduz recorte selecionado e inclui metadados; proteção contra fórmula CSV para campos textuais. Sem números fictícios durante carregamento. Estado de erro com data da última coleta se houver cache.
- Acessibilidade: rótulos de controles, navegação por teclado, foco visível, ARIA quando necessário, ordem semântica, tabelas acessíveis, alt text com mensagem do gráfico, contraste, zoom 200%, responsividade e redução de movimento. Avalie eMAG/WCAG; axe-core detecta apenas parte dos problemas. Faça revisão manual com teclado e, se disponível, leitor de tela. Não declare conformidade só por ausência de erros automatizados.
- Segurança: escape texto/HTML, sem eval de dados, sem chaves no front-end, sem chamadas a terceiros não aprovadas, sem links externos desnecessários. Teste offline se solicitado; fontes, mapas e bibliotecas locais quando pertinente. Limite payload e renderize grandes volumes com agregação/virtualização; não amostre silenciosamente.

## Testes de renderização

Use Playwright em navegador real, local, com fixtures conhecidas e dados permitidos. Para cada visual crítico, valide valores extraídos/DOM/API contra métricas; selecione filtros de referência, extremos, combinações, vazio e reset; valide exportação; teste 1440, 1024 e 390 px como referência, zoom, teclado, console e requisições inesperadas. Capture telas da versão final e examine sobreposições, truncamentos, mapas, legends, contraste e tabelas. Teste quando todos os dados faltam, denominador zero, negativos/estornos e séries parciais. Salve testes, capturas e resultado; não trate captura como teste funcional. Sem navegador disponível, rotule não verificado e não declare prontidão do produto complexo.


---
