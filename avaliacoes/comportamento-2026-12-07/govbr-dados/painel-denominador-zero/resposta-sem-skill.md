# Painel de percentual de atendimento: município sem elegíveis e indicador geral

Não, nenhuma das duas coisas. Os números estão no script `calculo_taxas.py`, nesta pasta, com a saída em `saida_calculo.txt`.

## 1. O município A não tem 0%

No A, o cálculo é 0 atendimentos para 0 elegíveis, ou seja, 0/0. Esse percentual não existe. Mostrar 0% diria que havia gente elegível e ninguém foi atendido, o que é falso e pode virar cobrança indevida sobre o município.

No painel, A apareceria assim: percentual "—" com a legenda **"sem elegíveis no período (não se aplica)"**, mostrando os valores 0 e 0 ao lado. Na exportação, o campo de percentual fica vazio (NA), nunca 0, e há uma coluna `situacao` com o motivo.

Vale confirmar com a área se 0 elegíveis é real ou se é falha de registro (dado não enviado). Se for falha, a legenda passa a ser "dado ausente", que é outra coisa.

## 2. O indicador geral não pode ser a média dos municípios

O geral tem que ser a razão dos totais: soma dos atendimentos dividida pela soma dos elegíveis.

| Forma de cálculo | Resultado |
|---|---|
| Razão dos totais: 5 / 10 | **50%** |
| Média simples com A = 0% | 25% |
| Média simples excluindo A | 50% |

Nesta base, a média que exclui A coincide com a razão dos totais por acaso, porque só sobra um município. Em geral, a média simples dá o mesmo peso a um município com 10 elegíveis e a outro com 10 mil. No exemplo ilustrativo do script (5/10 e 90/100), a média das taxas dá 70%, enquanto a razão dos totais dá 86,4%. Se a média por município for de interesse, ela pode até aparecer, mas com outro nome ("média dos percentuais municipais") e nunca como o percentual geral.

## Como eu entregaria

- **Formato:** painel local, rodando na máquina do usuário (por exemplo, Streamlit ou um HTML estático gerado a partir de um script), lendo a base com as colunas município, atendidos e elegíveis.
- **Cálculo:** em uma única função, que é usada pela tela e pela exportação. Ela devolve o numerador, o denominador, o percentual (NA quando o denominador é 0) e a situação.
- **Filtro por município:** o geral do recorte é sempre recalculado como soma/soma dos municípios selecionados. Se o recorte tiver só municípios sem elegíveis, o geral também aparece como "não se aplica".
- **Exportação:** CSV do recorte com município, atendidos, elegíveis, percentual, situação, filtro aplicado e data de geração. Uma linha final mostra o geral calculado como soma/soma.
- **Na tela:** sempre os valores absolutos ao lado do percentual, e uma nota de método explicando o cálculo do geral e o tratamento do 0/0.
- **Dados pessoais:** se a base vier de microdados, verificar se há números muito pequenos por município que permitam identificar pessoas antes de exportar.

## Como eu testaria

1. A (0/0): percentual NA, situação "sem elegíveis", e nunca 0% nem erro de divisão.
2. B (5/10): 50%.
3. Geral sem filtro: 50%, calculado como 5/10, e diferente de 25%.
4. Filtro só em A: geral "não se aplica". Filtro só em B: 50%.
5. O arquivo exportado bate com a tela, linha a linha, inclusive no NA.
6. Atendidos maior que elegíveis, ou valores negativos: a linha é marcada como inconsistência e não vira percentual acima de 100% sem aviso.
7. Um caso com pesos diferentes (por exemplo, 5/10 e 90/100) para garantir que o geral é 86,4% e não 70%.
