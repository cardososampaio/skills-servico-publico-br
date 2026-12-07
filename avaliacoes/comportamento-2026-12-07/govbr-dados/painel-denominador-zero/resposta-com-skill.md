# Painel de percentual de atendimento: A não é 0%, e o geral não é a média dos municípios

**Resposta curta.** Não às duas propostas.

- **Município A (0 atendimentos e 0 elegíveis):** o percentual é **indefinido**, não 0%. Zero por cento diria "havia elegíveis e ninguém foi atendido", que não é o que aconteceu. No painel, A aparece com a mensagem "sem elegíveis no período, percentual não se aplica", visualmente distinta de 0%.
- **Percentual geral:** é a **razão das somas**, total de atendimentos dividido pelo total de elegíveis do recorte filtrado, e não a média dos percentuais municipais. Na base sintética, o geral é **50,00%** (5 atendimentos para 10 elegíveis).

Calculei por dois caminhos independentes (Python com a função `razao` da skill, que devolve indefinido quando o denominador é zero, e SQL com `NULLIF`). Os dois concordaram, e o A ficou indefinido nos dois.

## Por que as alternativas propostas erram

| Forma de calcular o geral | Resultado na base sintética | Problema |
|---|---|---|
| Razão das somas (recomendada) | 50,00% | Nenhum, se os municípios usam o mesmo conceito de elegível e não há dupla contagem |
| Média simples com A como 0% | 25,00% | Inventa um 0% e corta o geral pela metade |
| Média simples ignorando A | 50,00% | Coincide aqui só porque A não tem elegíveis. Em geral, a média de percentuais dá o mesmo peso a um município com 10 e com 10 mil elegíveis e diverge da razão das somas |

## Uma pergunta antes de publicar

Os zeros de A precisam ser confirmados com quem mantém a base. "Zero elegíveis" (o município de fato não tem público) é diferente de "dado não informado" (o município não enviou). Se for falta de informação, A deve aparecer como **sem dado**, com outra mensagem, e o geral deve declarar que A não está coberto. Até a confirmação, tratei como zero elegíveis informado.

## Como eu entregaria o painel

1. **Tabela canônica única** (`metricas.csv`) com duas métricas: percentual por município e percentual do recorte. Fórmula do recorte: 100 × soma dos atendimentos ÷ soma dos elegíveis dos municípios selecionados, indefinida quando a soma de elegíveis é zero. Cartões, gráfico, tabela e exportação leem essa mesma tabela. O cálculo do geral é refeito sobre as somas **do recorte filtrado** a cada mudança de filtro, nunca a partir de percentuais já arredondados.
2. **Painel local**, HTML autocontido que abre sem rede, com os dados agregados embutidos. Sem chamadas externas, sem dado pessoal.
3. **Exibição.**
   - Gráfico de barras horizontais com eixo começando em zero. A aparece na lista com rótulo textual "sem elegíveis" e sem barra (nunca uma barra de tamanho zero que se confunda com 0%).
   - Ao lado de cada percentual, os números absolutos (atendimentos e elegíveis), para que o leitor veja a base.
   - Recorte ativo, período, fonte e data da última atualização sempre visíveis.
   - Formato brasileiro (50,00%), tabela de valores equivalente ao gráfico, rótulos nos controles, navegação por teclado e contraste medido (mínimo 4,5:1 para texto e 3:1 para elementos gráficos).
4. **Exportação do recorte** em CSV com as colunas município, atendimentos, elegíveis, percentual e **status** (`calculado` ou `indefinido_sem_elegiveis`), mais uma linha de metadados com filtro aplicado, fórmula, período, fonte e data. Para A, a célula do percentual fica vazia e o status explica o motivo. Nunca 0.
5. **Entrega como minuta**, com a lista de testes feitos e os que ficaram `nao_verificado`.

## Como eu testaria

Os valores esperados de cada caso estão em `casos_de_teste_painel.csv`, gerados pelo mesmo cálculo conciliado.

| Caso | Tela esperada | Exportação esperada |
|---|---|---|
| Filtro só A | "Sem elegíveis no recorte: percentual não se aplica", distinto de 0% | Percentual vazio, status `indefinido_sem_elegiveis`, atendimentos 0, elegíveis 0 |
| Filtro só B | 50,00% (5 de 10) | 50.00, status `calculado` |
| A e B (estado inicial e após limpar filtros) | Geral 50,00% (5 de 10), A listado como indefinido | Duas linhas, mesmo geral |
| Filtro sem resultado | "Nenhum município corresponde ao filtro" | Cabeçalho e metadados, zero linhas |

Além desses:

- **Tela = exportação = tabela canônica** em cada caso, comparando os valores extraídos da página (DOM) e do CSV exportado com os valores esperados, em navegador real local (por exemplo, Playwright).
- **Distinção entre vazio e zero** testada de forma explícita. Um caso adicional com um município de elegíveis positivos e 0 atendimentos deve mostrar 0,00%, e A não.
- **Proteção da exportação** contra fórmula injetada em campos de texto, sem converter números.
- **Painel sem rede**, sem requisições externas e sem erros no console.
- **Acessibilidade.** Teclado, foco visível, zoom de 200%, larguras de 1440, 1024 e 390 px, e contraste calculado. Verificador automático não basta para declarar conformidade.

## O que foi feito nesta conversa e o que não foi

- **Feito.** Cálculo por município e geral por dois caminhos, conciliados com `conciliar.py` (diferença zero; ausência de A conciliada por status em separado). Tabela canônica `metricas.csv`. Fixture de testes com valores esperados. Manifesto com hash da base sintética.
- **Não feito (`nao_verificado`), como combinado.** O painel não foi construído, portanto renderização, filtros, exportação e acessibilidade não foram testados.

## Arquivos

- `dados/atendimento_sintetico.csv` e `dados/manifesto.json`
- `code/calcular.py` → `resultado_python.json`; `code/calcular_sql.py` → `resultado_sql.json`
- `conciliacao.json`, `conciliacao_ausencias.json`
- `metricas.csv`, `casos_de_teste_painel.csv`

---
*Minuta para revisão humana, produzida com apoio de IA (skill govbr-dados), sobre base sintética. Peço validação do conceito de elegível, do significado dos zeros de A e do recorte e da usabilidade do painel quando ele existir. Período de referência não informado no relato.*
