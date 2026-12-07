# Junção pagamentos x cadastro territorial: não use o total do inner join

Não. Nesta base, o inner join dá **R$ 300**, mas o total real dos pagamentos é **R$ 190**. Reproduzi o caso no script `checagem_juncao.py`, que fica nesta pasta, e a saída está em `saida_checagem.txt`.

## O que acontece

| Etapa | Linhas | Total |
|---|---|---|
| Pagamentos na origem (A: 100 + 50, B: 40) | 3 | R$ 190 |
| Inner join com o cadastro | 4 | R$ 300 |

Há dois erros acontecendo ao mesmo tempo, e eles puxam o total em direções opostas:

1. **Duplicação.** A chave A aparece duas vezes no cadastro. Por isso cada pagamento de A é repetido: (100 + 50) × 2 = R$ 300. A junção que a equipe espera (muitos pagamentos para um município) não se confirma, porque o cadastro não tem chave única.
2. **Perda.** B não está no cadastro, e o inner join descarta o pagamento de R$ 40 sem avisar.

O resultado (R$ 300 em vez de R$ 190) é a soma de +R$ 150 de duplicação com −R$ 40 de perda. Em outra base, os dois erros poderiam se anular e o total pareceria correto por acaso. Por isso só olhar se o total "parece razoável" não basta.

## Checagens que eu faria antes de qualquer junção

1. **Unicidade da chave no cadastro.** Contar as linhas por chave. Aqui, A aparece 2 vezes.
2. **Junção com validação de cardinalidade.** Usar `validate="many_to_one"` no pandas, ou o equivalente em SQL/R. Nesta base ela falha, como deveria.
3. **Anti-join.** Listar os pagamentos sem correspondência no cadastro. Aqui aparece B, com R$ 40.
4. **Reconciliação.** Comparar número de linhas e soma de valores antes e depois da junção. A junção deve preservar as duas coisas. Usar left join a partir dos pagamentos, nunca inner join, para não perder registros sem avisar.
5. **Origem das duplicatas de A.** Verificar se são linhas idênticas (cópia acidental) ou se têm atributos diferentes, como região ou código IBGE divergente, ou vigências diferentes. Se forem diferentes, alguém precisa decidir qual delas vale. Remover duplicatas automaticamente esconderia esse problema.
6. **Padronização da chave.** Conferir espaços, maiúsculas e minúsculas, zeros à esquerda e código IBGE de 6 ou 7 dígitos. Às vezes B "não existe" no cadastro só por diferença de formato.

Com o cadastro deduplicado e um left join, o total volta a R$ 190 (A: R$ 150; B: R$ 40, sem classificação territorial). A reconciliação fecha.

## O que entraria na minuta

- Total pago: **R$ 190**, calculado direto da base de pagamentos, sem passar pela junção.
- Por município: A, R$ 150 (2 pagamentos). B, R$ 40 (1 pagamento).
- Nota de método: "O cadastro territorial tem registro duplicado para o município A e não tem registro para o município B. Os totais foram calculados na base de pagamentos e conciliados após a junção. O valor de B (R$ 40, 21% do total) aparece como 'sem classificação territorial' até o cadastro ser corrigido."
- Qualquer número agregado por atributo do cadastro (região, porte etc.) só entra depois que a duplicidade de A estiver resolvida e B estiver classificado. Até lá, ele aparece como pendente.

Eu não colocaria R$ 300 em lugar nenhum da minuta. Também não colocaria R$ 150 como se fosse o total.
