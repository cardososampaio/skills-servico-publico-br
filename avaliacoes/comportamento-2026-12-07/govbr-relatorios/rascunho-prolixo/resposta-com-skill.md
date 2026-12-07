A frase tem 21 palavras e uma única informação, que não está demonstrada: "o programa melhora os serviços". Todo o resto é moldura. Por isso a revisão não é só enxugar. Depois do corte, a frase precisa de um fato que a sustente.

## O que sai e por quê

| Trecho | Problema |
|---|---|
| "Cumpre informar que" | Arcaísmo que anuncia a frase em vez de dizê-la. |
| "neste contexto" | Não diz qual contexto. Vocabulário vazio. |
| "é importante destacar que" | Segundo anúncio seguido. Se é importante, a frase mostra por quê. |
| "desempenha um papel crucial" | Adjetivo que não pode ser demonstrado. Não diz qual papel. |
| ", contribuindo para a melhoria dos serviços" | Gerúndio no fim que infla a consequência. Não diz quais serviços, quanto melhoraram nem segundo que dado. |

A triagem da skill (`auditar_texto.py`) reprovou a frase com três expressões da lista de corte ("neste contexto", "é importante destacar", "desempenha um papel crucial") e dois adjetivos avaliativos ("importante", "crucial").

## Antes e depois

**Antes:**
> Cumpre informar que, neste contexto, é importante destacar que o programa desempenha um papel crucial, contribuindo para a melhoria dos serviços.

**Depois, sem inventar nada** (o mínimo que o texto atual sustenta):
> O programa [nome] [verbo que descreve o que ele faz] [serviço afetado].

**Depois, na forma que a nota precisa ter:**
> O programa [nome] [reduziu / ampliou] [indicador] de [valor anterior] para [valor atual] entre [período inicial] e [período final], segundo [fonte e data de consulta].

Exemplo de forma, com dados fictícios só para mostrar a estrutura: "O programa X reduziu o prazo médio de análise de pedidos de N para M dias entre janeiro e junho de 2026, segundo o sistema Y." Não use esses valores. Eles não existem.

A versão com marcadores passou na triagem, sem vocabulário vazio e sem adjetivo avaliativo. A triagem não prova que a frase está boa. Isso só acontece quando os marcadores virarem dados com fonte.

## O que preciso para fechar a frase

1. Qual é o programa e qual serviço ele afeta?
2. Que melhoria foi observada, em qual indicador, de quanto para quanto, em que período?
3. De onde vem o dado (sistema, relatório, painel) e quando foi extraído?

Se não houver indicador, o mais seguro é descrever o que o programa faz ("o programa oferece X a Y unidades") e retirar a afirmação de melhoria. Outra opção é escrever "não há, até o momento, medição do efeito sobre os serviços".

Se a frase faz parte de uma nota técnica maior, mande o texto inteiro. Os mesmos vícios costumam se repetir no documento todo, e eu reviso tudo de uma vez, com a verificação completa do arquivo Word.

Arquivos nesta pasta: `rascunho_original.txt` e `auditoria_original.json` (triagem da frase original), `proposta.txt` e `auditoria_proposta.json` (triagem da forma proposta).
