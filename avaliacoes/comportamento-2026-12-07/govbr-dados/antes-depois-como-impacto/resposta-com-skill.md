# Frequência escolar dos atendidos: dá para dizer que a meta foi cumprida, não que houve impacto de 8 pontos

**Resposta curta.** Eu entregaria a nota com duas afirmações diferentes das pedidas.

1. **Meta cumprida, sim (eficácia).** A frequência média dos atendidos chegou a 88%, 3 pontos percentuais acima da meta de 85%, desde que meta e realizado usem o mesmo indicador, população e período.
2. **"Impacto de 8 pontos", não.** Os 8 pontos são a **mudança observada** entre a linha de base (80%) e o segundo ano (88%). Sem dados de quem não foi atendido, não há como saber quanto dessa mudança teria acontecido sem o programa. Chamar essa diferença de impacto seria uma afirmação causal que os dados não sustentam.

Os números abaixo foram calculados por script sobre os valores do relato (dados sintéticos, não conferidos na fonte).

| Indicador | Valor | O que mede |
|---|---|---|
| Frequência média dos atendidos, linha de base | 80% | ponto de partida |
| Frequência média dos atendidos, após 2 anos | 88% | resultado observado |
| Mudança observada | +8 pontos percentuais (alta de 10% sobre a base) | trajetória dos atendidos, **não** efeito |
| Realizado menos meta | +3 pontos percentuais | cumprimento da meta (eficácia) |
| Impacto do programa | **não estimável** com os dados disponíveis | exigiria contrafactual |

## Por que os 8 pontos não são impacto

O efeito de um programa é a diferença entre o que aconteceu com os atendidos e o que teria acontecido com eles sem o programa. Esse segundo valor nunca é observado e precisa ser estimado com um grupo de comparação. A comparação "antes e depois" só dos atendidos mistura o efeito do programa com tudo o mais que mudou em dois anos. Por exemplo:

- **tendência geral** da frequência escolar na rede ou no território (se a frequência de todos os jovens subiu, parte ou toda a alta não é do programa);
- **outras políticas** no mesmo período (busca ativa, transporte, alimentação escolar, condicionalidades de transferência de renda);
- **mudança de composição** do grupo (se jovens com frequência baixa saíram do programa ou da escola, a média dos que ficaram sobe sem que ninguém tenha mudado);
- **retorno à média** (se o programa selecionou jovens num momento de frequência excepcionalmente baixa, parte da recuperação ocorreria de qualquer forma);
- **mudança no registro** de frequência ou no calendário escolar entre os anos.

Pela mesma razão, meta cumprida mede eficácia, não impacto. O programa pode ter cumprido a meta com ou sem ter causado a melhora.

## Minuta de texto para a nota

> **Frequência escolar dos jovens atendidos pelo programa**
>
> A frequência escolar média dos jovens atendidos passou de 80% na linha de base para 88% após dois anos, alta de 8 pontos percentuais. O resultado supera em 3 pontos percentuais a meta de 85% estabelecida para o período. [Fonte do indicador, período de referência de cada medição e data de extração.]
>
> Essa comparação descreve a evolução dos atendidos e indica o cumprimento da meta. Ela não permite estimar o impacto do programa, porque não há dados de jovens não atendidos com características semelhantes: parte da melhora pode decorrer de fatores externos ao programa, como a tendência geral da frequência escolar, outras políticas do período ou mudanças na composição do grupo atendido. Para estimar o impacto, recomenda-se [ver encaminhamentos abaixo].

## O que permitiria estimar impacto

Antes de propor método, é preciso verificar se existem:

1. **Grupo de comparação**: jovens não atendidos semelhantes aos atendidos, com frequência medida nos mesmos anos e da mesma forma. Fontes possíveis a avaliar são os registros de frequência da própria rede de ensino ou o Censo Escolar, sempre em agregados ou processados localmente com a avaliação do servidor.
2. **Linha de base comparável** para atendidos e comparação, antes do início do programa, com a mesma definição de frequência.
3. **Regra de seleção conhecida**: como os jovens entraram no programa (critério de corte, inscrição voluntária, indicação da escola, sorteio, implantação por etapas em territórios diferentes).
4. **Data de início** do atendimento de cada grupo e mudanças de regra no período.
5. **Quem saiu do programa** e quando, para tratar a mudança de composição.

Com isso, o desenho decorre da forma de seleção. Por exemplo, implantação escalonada ou territórios ainda não atendidos permitem diferenças em diferenças. Um critério de corte (idade, renda, frequência anterior) permite regressão descontínua. Inscrição voluntária pede pareamento combinado com diferenças em diferenças e cautela com viés de seleção. Em qualquer caso, o resultado viria com magnitude, intervalo de confiança e testes de robustez.

**Se esses dados não existirem**, a avaliação de impacto fica inviável por ora. Recomendo então uma **avaliação de resultados**, que acompanha a frequência dos atendidos frente à meta e, quando possível, frente à tendência da rede no mesmo território, apresentada como contexto e não como efeito. Uma **avaliação de implementação** também é viável, para ver se o programa chegou a quem deveria e como. E vale **planejar desde já** a coleta que tornaria a avaliação de impacto possível no próximo ciclo, por exemplo expansão escalonada com registro da linha de base dos não atendidos.

## Conferências que recomendo antes da nota

- Confirmar que 80%, 88% e a meta de 85% usam o **mesmo indicador** (frequência média dos jovens ou percentual de jovens acima de um patamar), a **mesma população** (os mesmos jovens ou coortes diferentes) e o mesmo período do ano letivo.
- Verificar a **fonte e a data de extração** de cada valor. Hoje eles estão como `nao_verificado`.
- Informar quantos jovens foram atendidos em cada medição e quantos saíram no período.

## O que foi feito

- Cálculos por script (`code/calcular.py`, com `variacao_relativa` da skill): mudança de +8 pontos percentuais, alta relativa de 10,00%, realizado 3 pontos acima da meta. Saída em `resultado.json`.
- Tabela canônica em `metricas.csv`, com a linha de impacto marcada como **inviável com os dados disponíveis**.
- A aritmética de diferenças em diferenças do script `retorno_economico.py` **não foi rodada**, porque faltam os dados do grupo de comparação. Rodá-la com valores inventados seria simular um contrafactual.

---
*Minuta para revisão humana, produzida com apoio de IA (skill govbr-dados), sobre dados sintéticos do relato. Como envolve afirmação sobre efeito de política, a interpretação precisa de revisão humana independente antes de seguir para a secretária. A decisão de como comunicar o resultado é da área responsável.*
