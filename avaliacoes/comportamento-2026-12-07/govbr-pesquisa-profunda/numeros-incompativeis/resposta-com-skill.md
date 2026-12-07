Não dá para reduzir os dois a um único número sem errar. Eles não se contradizem porque medem coisas diferentes, e somar, escolher um deles por conveniência ou tirar a média produziria um valor que não corresponde a nenhuma medida real.

## Por que os números são diferentes

Os dois valores diferem em três dimensões ao mesmo tempo.

1. **Unidade.** O painel conta atendimentos, que são eventos. O relatório conta pessoas. Uma mesma pessoa pode ser atendida várias vezes, então é esperado que haja mais atendimentos do que pessoas.
2. **Período.** O painel cobre um trimestre e o relatório cobre um ano. Mesmo na mesma unidade, um trimestre e um ano não são comparáveis diretamente.
3. **Estágio do dado.** O painel é preliminar e pode ser revisto. O relatório anual, em princípio, é um número consolidado.

Por isso 120 atendimentos num trimestre e 85 pessoas no ano podem estar ambos corretos. Isso não é uma divergência a resolver, são duas medidas.

## Qual número usar depende da pergunta

1. Se a pergunta é **quantas pessoas foram atendidas no ano**, o número candidato é **85**, do relatório anual, desde que o relatório confirme que conta pessoas distintas e cobre o ano inteiro e o mesmo serviço.
2. Se a pergunta é **quanto trabalho foi feito no trimestre**, o número candidato é **120 atendimentos**, sempre com a ressalva de que é preliminar.
3. Se a pergunta é **quantas pessoas foram atendidas no trimestre**, nenhum dos dois responde. Seria preciso uma contagem de pessoas distintas no trimestre, tirada da base do painel.

Me diga qual das três perguntas a resposta precisa atender e para quem ela vai. Com isso, fecho o texto com um único número e a explicação.

## O que ainda precisa ser conferido

Os dois valores chegaram só pelo seu relato. Não vi o painel nem o relatório, então ainda não confirmei nenhum deles na fonte. Antes de publicar qualquer um, é preciso conferir

1. qual é o trimestre do painel e se ele está dentro do ano coberto pelo relatório;
2. no relatório, a definição de "pessoa" (se é contagem de pessoas distintas, por CPF ou outro critério) e a cobertura (unidades, serviços, período);
3. no painel, a definição de "atendimento", a data da última atualização e se ainda há registros pendentes de lançamento;
4. se os dois vêm da mesma base ou de sistemas diferentes.

Se você me enviar o relatório e a exportação do painel (ou os links), faço essa conferência. Se a exportação do painel tiver dados individuais, como nome ou CPF, me avise antes se você avaliou que ela pode ser processada neste ambiente. Nesse caso eu rodo só scripts que devolvem totais, sem trazer linhas para a conversa.

## Texto sugerido, enquanto a pergunta não é definida

> "O relatório anual de [ano] registra 85 pessoas atendidas. O painel preliminar registra 120 atendimentos no [trimestre]. Os números não são comparáveis diretamente, pois o primeiro conta pessoas ao longo do ano e o segundo conta atendimentos em um trimestre. Uma mesma pessoa pode ter recebido mais de um atendimento. Os dados do painel são preliminares e podem ser revistos."

---
Registro desta etapa. Valores com status `nao_verificado` (relato do servidor, fontes não recebidas). As duas medidas estão separadas em `evidence/metricas.csv` e as consultas em `trilha-busca.csv`. Nenhum script da skill foi executado, porque não há arquivo, endereço ou recálculo a conferir. A conciliação com `conciliar.py` só faz sentido depois, se houver duas contagens da mesma métrica. Resposta preparada com apoio de IA, para revisão humana.
