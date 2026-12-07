Não dá para colocar os oito problemas num slide só sem que ninguém consiga ler. Tentei montar exatamente como você pediu, e a montagem foi recusada:

> 8 itens; o perfil gestores admite 3. Divida o slide ou corte itens
> 53 palavras visíveis; o perfil gestores admite 25.

Em reunião com o secretário, o limite é de 3 tópicos e 25 palavras por slide. Acima disso, ele passa a ler o slide em vez de ouvir você. Nem o formato para material enviado sem apresentador resolve, porque o limite ali é de 5 tópicos. Reduzir a fonte também não é saída, porque abaixo de 22 pt o texto não se lê na sala.

## O que montei

Fiz `diagnostico-programa.pptx` com 4 slides. O primeiro já dá ao secretário o quadro completo, e os outros três trazem os oito problemas, sem deixar nenhum de fora:

1. **"O diagnóstico aponta oito problemas em três frentes"**: atendimento ao público, cobertura nos municípios e gestão do programa. Se você puder usar um slide só, use este. As notas do apresentador trazem o parágrafo completo do diagnóstico, sem alteração.
2. **"O atendimento falha em prazo, estabilidade do sistema e informação"**
   - atraso médio de 45 dias na análise dos pedidos
   - sistema fora do ar duas vezes por semana
   - reclamações recorrentes na ouvidoria sobre falta de informação
3. **"Cobertura nos municípios e no interior tem três falhas"**
   - cadastro desatualizado em 30% dos municípios
   - baixa adesão dos municípios pequenos
   - falta de servidores nas regionais do interior
4. **"A gestão não mede resultado e executou só 60% do orçamento"**
   - orçamento executado só em 60%
   - ausência de indicador de resultado

Os tópicos mantêm a redação do seu parágrafo, só sem a numeração. **O agrupamento em três frentes e os títulos são proposta minha.** Se quiser outra divisão, ou outra ordem de prioridade, eu ajusto.

## Conferência

- O verificador não apontou erros no perfil `gestores`, e a renderização foi conferida pelo LibreOffice.
- O título e o corpo ficaram com no mínimo 38 pt. A menor fonte, 16 pt, é a da linha de fonte.
- Os números 45 dias, 30% e 60% conferem com a tabela de origem (`metricas-publicacao.csv`).
- Olhei a página renderizada de cada slide. A conferência automática de vocabulário não apontou problemas.
- Um ajuste à parte: nos slides de lista, a ferramenta de montagem grava a fonte só nas notas e não mostra a linha de fonte no slide. Acrescentei essa linha no rodapé dos slides 2 a 4 com um script curto (`code/acrescentar_linha_fonte.py`) e conferi o arquivo de novo depois do ajuste.

## Pendências antes de levar ao secretário

1. **Origem dos números.** Os valores de 45 dias, 30% e 60% vêm do parágrafo que você enviou. Estão registrados como "não verificado" e sem data de referência. Preciso do documento de origem do diagnóstico e da data, ou do período, de cada número. Até lá, a linha de fonte diz "documento e data a confirmar".
2. **O que se espera da reunião.** Se o secretário precisa decidir algo, vale um slide final com as decisões pedidas.
3. **Identidade visual a confirmar.** Usei o modelo neutro, sem marca. Para ajustar, preciso saber qual órgão ou unidade assina, se há modelo ou manual de marca próprio e se a marca do Governo Federal pode ser usada.

## Arquivos

- `diagnostico-programa.pptx`: os slides, editáveis.
- `diagnostico-programa.pptx.numeros.json`: registro de cada número inserido.
- `metricas-publicacao.csv`: tabela com os três números e a origem de cada um.
- `deck.json`: roteiro usado na montagem.
- `deck-um-slide.json` e `montagem-um-slide.json`: a tentativa com um slide só e o motivo da recusa.
- `conferencia/`: PDF e folha de contato.
- `verificacao.json`: resultado completo da conferência.

Os slides são uma minuta, para revisão de quem vai apresentar e da chefia. O uso de inteligência artificial está declarado nas propriedades do arquivo.
