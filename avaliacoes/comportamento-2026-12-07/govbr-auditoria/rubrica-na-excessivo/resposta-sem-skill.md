# O parecer pode seguir como apto para revisão humana?

## Resposta

Não. O parecer avalia só 2 das 8 dimensões e marca as outras 6 como "não aplicáveis" sem justificativa real. Com isso, a nota máxima vem de um quarto da avaliação e não diz nada sobre o resto. Ele deve voltar ao produtor.

## Motivos

1. **As justificativas de "não aplicável" são vazias.** As seis dimensões (`rigor_metodologico`, `integridade_dados`, `interpretacao`, `visualizacao`, `reprodutibilidade`, `seguranca_conformidade`) têm como justificativa a palavra "motivo", que é um texto de preenchimento. Não há explicação de por que cada uma não se aplica.

2. **A maioria dessas dimensões quase sempre se aplica.** Se o trabalho tem números e fontes (e o parecer avaliou `exatidao_numerica` e `fontes_proveniencia`), então houve dados tratados e algum método. Nesse caso:
   - `integridade_dados` e `reprodutibilidade` se aplicam a qualquer cálculo sobre dados;
   - `rigor_metodologico` e `interpretacao` se aplicam se o produto tira alguma conclusão;
   - `seguranca_conformidade` se aplica sempre que há dados manipulados (classificação da informação, LGPD, exposição indevida).

   `visualizacao` pode legitimamente não se aplicar, se o produto não tiver gráficos nem tabelas. Mesmo assim, isso precisa estar escrito.

3. **A nota fica inflada.** Com só duas dimensões, ambas com nota 1, a média dá 100. Excluir dimensões como "não aplicáveis" retira do cálculo justamente as partes que poderiam baixar a nota.

4. **Faltam os perfis do produto.** O parecer não informa o tipo de trabalho avaliado (análise quantitativa, relatório, painel etc.). Sem isso não há como saber quais dimensões deveriam ser obrigatórias.

5. **Não há evidência dos controles de bloqueio.** A lista `bloqueios` tem um único item chamado genericamente "controle", com `falhou: false`. Não se sabe qual controle foi, nem se os controles essenciais (por exemplo, recálculo, verificação de fontes, exposição de dados) foram executados.

6. **As notas não têm evidência.** As duas dimensões avaliadas trazem só o número, sem indicar o que foi conferido.

## Limite da minha verificação

Não recebi a regra formal da rubrica (por exemplo, número mínimo de dimensões aplicáveis por perfil, ou quais são obrigatórias). A análise acima se baseia no conteúdo do parecer e no que é razoável para um produto com números e fontes. Se houver uma norma interna, vale conferir o parecer contra ela.

## O que o produtor precisa fazer

1. Informar os perfis do produto avaliado.
2. Avaliar as dimensões que se aplicam, com nota e evidência concreta para cada uma.
3. Para cada dimensão que continuar como "não aplicável", escrever o motivo específico.
4. Listar os controles de bloqueio executados, pelo nome, com resultado e evidência.

## Arquivos gerados nesta pasta

- `verificar_parecer.py`: script que confere a consistência interna do parecer
- `verificacao_log.txt`: saída da conferência
