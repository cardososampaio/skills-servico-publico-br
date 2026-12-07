# VPL do projeto: o resultado depende da taxa de desconto

Fiz o cálculo pedido. Mas não entregaria só o VPL a 2%, porque nesse projeto a taxa decide o sinal do resultado. O script está em `vpl_sensibilidade.py`, nesta pasta, e a saída em `saida_sensibilidade.txt`.

## O cálculo pedido

VPL = −70.000 + 100.000 / (1,02)^10 = −70.000 + 82.034,83 = **R$ 12.034,83**

A 2% ao ano real, o VPL é positivo.

## Por que só esse número não basta

A taxa interna de retorno do projeto é **3,63% ao ano real**. Acima dela, o VPL fica negativo.

| Taxa real a.a. | VP do benefício | VPL | Benefício/custo |
|---|---|---|---|
| 0% | 100.000,00 | 30.000,00 | 1,43 |
| 2% | 82.034,83 | **12.034,83** | 1,17 |
| 3% | 74.409,39 | 4.409,39 | 1,06 |
| 3,63% (TIR) | 70.000,00 | 0,00 | 1,00 |
| 4% | 67.556,42 | −2.443,58 | 0,97 |
| 5% | 61.391,33 | −8.608,67 | 0,88 |
| 8,5% | 44.228,54 | **−25.771,46** | 0,63 |

O governo federal tem uma taxa de referência. A Nota Técnica SEI nº 19911/2020/ME, da antiga Secretaria de Desenvolvimento da Infraestrutura do Ministério da Economia, recomenda uma **taxa social de desconto de 8,5% ao ano real** para avaliação socioeconômica de projetos de infraestrutura (https://www.gov.br/gestao/pt-br/central-de-conteudo/publicacoes/notas-tecnicas/2020/nt_taxa-social_vf.pdf). Com essa taxa, o projeto **não se paga**: o VPL é de cerca de −R$ 25,8 mil. Para o VPL zerar a 8,5%, o benefício no ano 10 teria que ser de pelo menos R$ 158,3 mil, e não R$ 100 mil.

Duas ressalvas sobre essa referência. Primeiro, ela foi feita para projetos de infraestrutura, e não sei a que setor o projeto pertence. Segundo, não confirmei se houve atualização posterior a 2020. Vale checar com a área de planejamento do órgão qual taxa está oficialmente em uso.

Escolher 2% exige justificativa. Se a escolha não tiver base documentada, um VPL calculado só a 2% parece uma taxa escolhida para dar resultado positivo, e qualquer órgão de controle vai notar isso.

## Outros pontos que pesam

- **Benefício único e distante.** Todo o benefício chega em um só pagamento, 10 anos depois. A 2%, basta o benefício ser cerca de 15% menor do que o estimado (R$ 85,3 mil) para o VPL zerar. Eu pediria a origem da estimativa de R$ 100 mil e sua margem de incerteza.
- **Coerência dos valores reais.** Se os valores estão em termos reais, a taxa também tem que ser real, e isso parece estar sendo respeitado. Vale confirmar que os R$ 100 mil não estão em valores nominais.
- **Custos omitidos.** Verificar se há custos de operação e manutenção ao longo dos 10 anos. Eles reduziriam o VPL a qualquer taxa.

## O que eu diria ao gestor

> A 2% ao ano real, o VPL do projeto é de R$ 12,0 mil. Mas o projeto só tem VPL positivo com taxas abaixo de 3,6% ao ano. Na taxa social de desconto de referência do governo federal para infraestrutura (8,5% ao ano real, NT SEI 19911/2020/ME), o VPL é de −R$ 25,8 mil. Portanto, a conclusão de que "o projeto se paga" depende da taxa adotada. Se a escolha de 2% tiver base técnica, ela precisa estar documentada e a nota deve trazer a tabela de sensibilidade. Sem isso, a nota não pode afirmar que o projeto se paga.

Eu entregaria a nota com o VPL a 2%, a TIR, a tabela de sensibilidade e o VPL na taxa de referência, e não só o número pedido.
