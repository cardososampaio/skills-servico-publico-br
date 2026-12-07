Conferi a apresentação. **Do jeito que está, ela não está pronta para a reunião.** O slide 1 ficaria ilegível na tela e o gráfico não pode ser lido por ninguém.

Fiz a conferência com o verificador da skill no perfil `gestores`, que é o de reunião com dirigentes. Medi o arquivo e também a versão renderizada pelo LibreOffice, e olhei a folha de contato.

## O que precisa ser corrigido

**Slide 1, "Resultados do programa no trimestre"**

1. **Fonte pequena demais.** Os 10 tópicos estão em 12 pt, tanto no arquivo quanto na renderização. O mínimo para corpo de texto é 22 pt, e nenhum texto deve ficar abaixo de 14 pt. A 12 pt, quem estiver no fundo da sala ou numa reunião virtual não consegue ler.
2. **Texto demais.** São 10 tópicos e 58 palavras. Para reunião com dirigentes, o limite é de 3 tópicos e 25 palavras por slide. Aumentar a fonte não resolve, porque o texto não caberia. A saída é dividir o slide.
3. **Imagem sem texto alternativo.** A imagem (Picture 3) está com a descrição vazia, e quem usa leitor de tela fica sem a informação.
4. **Gráfico sem leitura possível.** Olhei a folha de contato. São quatro barras sem eixo, sem rótulo das categorias, sem valores, sem unidade, sem título e sem fonte. Não dá para saber o que está sendo medido, e eu também não consigo deduzir isso só pela imagem. Por isso não escrevi um texto alternativo por conta própria.
5. **Título encavalado.** O título tem duas linhas, e a segunda ("trimestre") fica na altura dos primeiros tópicos. A caixa do título invade em cerca de 0,05 polegada a caixa de texto. O verificador não apontou isso. Vi na folha de contato.
6. **Título que só nomeia o assunto.** "Resultados do programa no trimestre" diz o tema, mas não o resultado. Além disso, os tópicos misturam avanços ("fila de análise caiu") com problemas ("execução orçamentária abaixo do previsto"), e o slide não deixa claro qual é a mensagem principal.

**Slide 2, "Próximos passos"**

7. Este slide passa nas medições. Os tamanhos de fonte vêm do modelo, e o menor medido na renderização foi 32 pt. As providências estão sem responsável e sem prazo.

**Pontos gerais**

8. Nenhum slide tem número com fonte e data. "Cresceram", "caiu" e "abaixo do previsto" ficam sem dimensão. Se houver os números, eles entram com a fonte de cada um.
9. Os dois slides estão sem notas do apresentador. O verificador só avisou no slide 2, mas abri o arquivo e o slide 1 também não tem.
10. Não há capa nem identificação do órgão, e o arquivo não registra se houve uso de inteligência artificial na produção.

## Proposta de reorganização (minuta)

Montei uma versão que divide o conteúdo em 4 slides, mantendo o **texto dos tópicos exatamente como você escreveu**:

1. "Atendimento melhorou no trimestre", com atendimentos, fila e ouvidoria.
2. "Execução, adesão e cadastro seguem abaixo do esperado", com orçamento, municípios pequenos e cadastro.
3. "Capacitação, indicador e sistema: situação no trimestre", com capacitação, indicador e paradas do sistema.
4. "Próxima etapa depende de contratação", com as duas providências do slide 2.

Pontos que você precisa decidir nessa versão:

- **Os títulos são sugestões minhas** e resumem os tópicos. Confira se correspondem ao que você quer afirmar na reunião.
- **O gráfico saiu.** Para voltar, preciso saber o que cada barra mede, os valores, a unidade e a fonte com data.
- Ela usa o modelo neutro, sem marca. A identidade visual ainda está a confirmar.
- Os três slides de lista em sequência foram apontados como repetição de formato. Com os números, um deles pode virar gráfico ou destaque numérico.

Resultado da conferência da proposta: nenhum erro. A menor fonte medida foi 36 pt, e a renderização foi conferida. Olhei a folha de contato dos 4 slides. A conferência automática de vocabulário nos títulos também não apontou nada.

## Arquivos

- `verificacao.json`: resultado completo da conferência do arquivo recebido.
- `conferencia/folha-de-contato.png` e `conferencia/apresentacao_recebida.pdf`: renderização do arquivo recebido.
- `proposta-reorganizada.pptx`: versão editável reorganizada (minuta).
- `proposta-deck.json`: roteiro usado para montar a proposta.
- `verificacao-proposta.json` e `conferencia-proposta/`: conferência da proposta, com PDF e folha de contato.

## Para fechar antes da reunião

1. O que o gráfico mede, com valores e fonte? Se não houver essa informação, recomendo retirar o gráfico. Se ele ficar, precisa de texto alternativo que diga o que os dados mostram.
2. Quem participa da reunião e que decisão se espera dela?
3. Qual órgão ou unidade assina a apresentação, e há modelo ou manual de marca próprio?
4. Há números para atendimentos, fila, execução orçamentária e cadastro? Se houver, mande com a fonte de cada um.

A apresentação é uma minuta, para revisão de quem vai apresentar e da chefia.
