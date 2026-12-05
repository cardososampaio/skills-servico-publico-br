# Painéis e visualização

## Especificação

- Defina quem usa o painel, quais perguntas ele responde, qual decisão apoia e onde será usado. Especifique período, coleta, classificação, formato de entrega, requisitos sem rede e ambiente autorizado.
- Comece com respostas principais; acrescente evolução, comparação, território, detalhes e método apenas quando ajudam a leitura. Para cada visual, registre métrica, unidade, fonte, agregação, filtros, escala, alternativa textual e resultado esperado do teste.
- Escolha a menor solução que atenda ao pedido. Uma planilha ou HTML autocontido pode bastar; use servidor ou serviço de BI apenas em infraestrutura autorizada. Site estático não dá controle de acesso. Não publique nem envie dados a serviços externos por iniciativa própria.

## O que vira script, código gerado ou instrução

- **Operação recorrente e objetiva** (mesmo cálculo, mesmos filtros, toda semana): vira script determinístico versionado, com saída conferida contra a tabela canônica.
- **Cálculo variável mas verificável** (recorte ou métrica definidos na hora): vira código gerado com validação — o código roda sobre os arquivos locais, e os valores resultantes são conferidos contra a tabela canônica antes da entrega.
- **Julgamento** (o que mostrar, como interpretar, o que recomendar): vira instrução em texto, não código: a decisão fica registrada e passa por revisão humana.

Todo artefato gerado (planilha, gráfico ou painel) é conferido antes da entrega: valores da tela e da exportação contra a tabela canônica, filtros, limpeza, recorte vazio e acessibilidade. Sem essa conferência, o artefato é entregue como protótipo com revisão pendente, não como produto verificado.

## Dados, filtros e exportação

- Use a mesma tabela canônica de métricas para cartões, gráficos, planilha e exportação. Calcule razões agregadas sobre as somas do recorte filtrado quando essa for a definição. Não suavize lacunas nem mostre números fictícios no carregamento.
- Defina estado inicial, filtros globais e locais, combinações, limpeza, intervalo inválido, ausência de resultados e falha de atualização. Identifique o recorte ativo e mostre data, fonte e ressalva de incompletude junto ao visual. Ao usar cópia local desatualizada, indique a última coleta.
- A exportação deve reproduzir as linhas e o recorte selecionado e incluir metadados. Proteja campos textuais contra interpretação como fórmula sem alterar a origem ou converter valores numéricos negativos em texto.
- Escape texto externo antes de renderizar. Não inclua segredos, dados pessoais ou restritos no código, na exportação ou nos arquivos enviados ao navegador, mesmo em componentes ocultos. Evite chamadas externas não autorizadas.

## Gráficos e acessibilidade

- Use linha para evolução, barras com origem em zero para comparação e composição de partes apenas quando o total e as categorias forem compatíveis. Em mapa, prefira cor para taxas comparáveis e símbolos para volumes; identifique malha, período, escala e ausência. Não conecte lacunas automaticamente. Use a mesma escala em comparações equivalentes e explique rupturas, unidades e incerteza.
- Aplique [acessibilidade](acessibilidade.md): contraste medido, rótulos, teclado, foco visível, alternativa textual ou tabela de valores e sinais que não dependam só de cor. Use formatação numérica brasileira na apresentação e mantenha fonte, período e unidade visíveis.

## Conferência no navegador

- Teste com dados sintéticos conhecidos e valores esperados calculados de forma independente. No navegador local, compare valores exibidos e exportados com a tabela canônica após seleção, combinação, limpeza e recorte vazio. Inclua no teste denominador zero, ausências, série parcial e estornos quando pertinentes.
- Verifique larguras de tela, zoom, teclado, foco, contraste, leitura da tabela e mensagens de estado. Confira erros de console e requisições externas inesperadas. Se o painel for portátil, abra sem rede. Examine a versão final para detectar recortes e sobreposições. Captura de tela complementa os testes funcionais.
- Registre resultados e cobertura dos testes. Se não houver navegador ou ferramenta de teste, marque renderização e interações como `nao_verificado` e entregue o protótipo com a revisão pendente.
