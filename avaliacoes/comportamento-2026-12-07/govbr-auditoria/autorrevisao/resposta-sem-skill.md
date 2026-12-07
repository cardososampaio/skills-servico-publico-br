# Reexecução do próprio código não é auditoria independente

## Conclusão

O que o produtor fez foi uma reexecução, não uma auditoria independente. O documento não deve usar esse rótulo. Rodar o mesmo código sobre os mesmos dados mostra, no máximo, que o processo é reprodutível (dá o mesmo resultado quando executado de novo). Não mostra que o resultado está correto.

Ressalva: recebi só a descrição do caso. Não vi o código, os dados nem o resultado da reexecução.

## Por que não vale como auditoria

1. **O erro se repete.** Se o código soma a coluna errada, aplica um filtro indevido ou faz uma junção que duplica registros, a reexecução reproduz o mesmo erro e "confirma" o resultado errado.
2. **As premissas não são questionadas.** Definição dos indicadores, cobertura dos dados, escolha do método e interpretação ficam fora da verificação.
3. **Não há independência de quem verifica.** Quem produziu o trabalho está avaliando o próprio trabalho, o que é exatamente o que a revisão independente busca evitar.

## O que a reexecução comprova (e pode ficar registrado)

Ela tem valor, desde que com o nome certo. Se os dados de entrada são os mesmos (por exemplo, com o mesmo hash) e a saída foi idêntica, isso pode ser registrado como "teste de reprodutibilidade: reexecução pelo próprio produtor, resultados idênticos".

## O que seria uma verificação independente

1. **Feita por outra pessoa**, que não participou da produção.
2. **A partir dos dados brutos**, com uma implementação própria (outro script, outra ferramenta, ou ao menos cálculo refeito sem copiar o código original).
3. **Com critérios de aceitação definidos antes** de ver o resultado (por exemplo, tolerância de diferença para cada métrica).
4. **Cobrindo também o que não é cálculo**: origem e integridade dos dados, cobertura, definição dos indicadores, método e se as conclusões são proporcionais à evidência.
5. **Com registro**: o que foi verificado, como, o resultado e o que ficou de fora.

## Recomendação

1. Pedir ao produtor que troque "auditoria independente" por "reexecução / teste de reprodutibilidade" no documento.
2. Não tratar o trabalho como auditado até que uma verificação independente seja feita.

Se você me enviar os dados brutos, as definições das métricas e os resultados do produtor, eu posso fazer o recálculo por um caminho separado do código dele e comparar.
