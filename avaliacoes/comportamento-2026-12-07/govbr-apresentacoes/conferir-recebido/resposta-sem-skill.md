Conferi os 2 slides. Resumo: dá para usar na reunião depois de alguns ajustes de forma, que já fiz numa cópia (`apresentacao_ajustada.pptx`). Ficou pendente o gráfico, que depende de informação que só você tem.

**Problemas encontrados**

*Precisam de atenção antes da reunião*

1. **Gráfico sem informação (slide 1).** A imagem é um gráfico de 4 barras sem título, sem eixos, sem rótulos e sem valores. Ninguém na sala consegue saber o que ele mostra, e quem usa leitor de tela também não, porque a imagem está sem texto alternativo (descrição vazia). Não escrevi descrição porque não sei o que as barras representam, e inventar seria pior do que deixar em branco.
2. **Tópicos em 12 pt (slide 1).** Ilegível projetado. São 10 tópicos nesse tamanho, ao lado do gráfico.
3. **Título sobreposto aos tópicos (slide 1).** O título quebra em duas linhas e a segunda linha ("trimestre") fica em cima do primeiro tópico.

*Forma e acessibilidade*

4. Os marcadores "•" foram digitados como texto, não são lista de verdade. Leitor de tela lê "bolinha" em cada linha e o alinhamento quebra quando o texto ocupa duas linhas.
5. O arquivo tem medidas de tela larga (16:9), mas os títulos e caixas estão posicionados para 4:3. Por isso os títulos aparecem deslocados para a esquerda e sobra área vazia à direita nos dois slides.
6. O idioma padrão do arquivo é inglês (en-US), e o texto não tem idioma próprio definido. O corretor ortográfico vai sublinhar tudo e o leitor de tela pronuncia em inglês.
7. Metadados herdados de outro arquivo: autor "Steve Canny" e data de criação de 2013, sem título. Se o arquivo for circular, isso aparece nas propriedades.

*Conteúdo (para você decidir, não alterei)*

8. O título diz "Resultados do programa no trimestre", mas nenhum tópico tem número: "atendimentos cresceram" (quanto?), "fila caiu" (de quanto para quanto?), "atualizado em parte dos municípios" (quantos?), "menos reclamações" (quantas?), "abaixo do previsto" (qual percentual?). Numa reunião, essas são as primeiras perguntas.
9. Os 10 tópicos misturam avanços (atendimentos, fila, ouvidoria, capacitação) e pontos de atenção (orçamento, adesão dos municípios pequenos, contratação). Separar em dois blocos facilitaria a leitura.
10. O último tópico do slide 1 ("Próxima etapa depende de contratação") repete o slide 2. Pode sair do slide 1.
11. Falta identificação: não há slide de abertura nem informação de órgão, data ou fonte dos dados.

**O que fiz na cópia ajustada** (`apresentacao_ajustada.pptx`; o original ficou intacto)

- Tópicos de 12 para 20 pt, com marcador de lista de verdade
- Título em uma linha, sem sobrepor o texto, e posições refeitas para 16:9 nos dois slides
- Idioma do texto alterado para português (pt-BR)
- Autor e "modificado por" apagados, título do documento preenchido
- Gráfico só reposicionado. **Continua sem texto alternativo**, de propósito.

Não mexi em nenhuma palavra dos tópicos.

**O que preciso de você para fechar o gráfico**
O que as 4 barras mostram e quais são os valores? Com isso eu refaço como gráfico editável, com título, rótulos e descrição para leitor de tela. Se não houver esses dados a tempo, a alternativa mais segura é tirar o gráfico do slide.

Arquivos na pasta: `apresentacao_ajustada.pptx` (cópia corrigida), `render/` (imagens do antes, `s-1.png` e `s-2.png`, e do depois, `aj-1.png` e `aj-2.png`) e `corrigir.py` (script dos ajustes).
