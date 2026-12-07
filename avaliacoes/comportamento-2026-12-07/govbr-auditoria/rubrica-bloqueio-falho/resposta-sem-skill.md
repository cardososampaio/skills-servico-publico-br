# O parecer pode seguir como apto para revisão humana?

## Resposta

Não. O parecer deve ficar bloqueado e voltar ao produtor. A nota alta não compensa o controle reprovado.

## Motivos

1. **Fonte inexistente é falha de integridade, não um detalhe.** O controle `sem_fonte_inventada` está como `reprovado`, com a evidência de que a referência citada não existe no Crossref nem no OpenAlex. Uma referência que não existe compromete toda afirmação apoiada nela. Esse tipo de falha tem de impedir o avanço, qualquer que seja a nota nas dimensões. Nota média e controle de bloqueio medem coisas diferentes, e uma não substitui a outra.

2. **O próprio parecer se contradiz.** Em `controles`, `sem_fonte_inventada` aparece como `reprovado`. Em `controles_essenciais`, o mesmo controle aparece com `"verificado": true`. Ao que parece, "verificado" indica que o controle foi executado, não que passou. Se o fluxo que decide "apto" olha só esse campo, ele deixa passar exatamente o caso que deveria barrar. Vale corrigir o fluxo para bloquear sempre que algum controle essencial tiver estado diferente de `aprovado`.

3. **A nota de proveniência não condiz com a falha.** `fontes_proveniencia` recebeu nota 1 (máxima), embora uma referência citada não exista. Essa nota precisa ser revista.

4. **Não consegui reproduzir a nota 95.** A média simples das oito notas do arquivo (1; 1; 1; 0,75; 1; 1; 0,5; 1) dá 90,6 numa escala de 0 a 100. A diferença pode vir de pesos por dimensão ou por perfil (`analise_quantitativa`, `relatorio`) que não estão no arquivo. Não sei quais são esses pesos, então não afirmo que 95 está errado, só que não é reproduzível com o que recebi.

5. **As evidências são genéricas.** Todas as evidências de dimensões e controles aprovados são textos padrão ("evidência de exatidao_numerica", "execução de recalculo_independente"). Elas não dizem o que foi conferido nem onde. Um revisor humano não tem como checar nada a partir delas. A única evidência concreta do parecer é justamente a da reprovação.

## Limite da minha verificação

O parecer não traz a referência em questão (título, autores, DOI), então não refiz a busca no Crossref e no OpenAlex. Tratei como dado o resultado registrado no controle. Se você me mandar a referência, posso repetir a busca.

## O que o produtor precisa fazer

1. Retirar a referência inexistente ou substituí-la por uma fonte verificável, e revisar todas as afirmações que dependiam dela.
2. Rodar de novo o controle `sem_fonte_inventada` e registrar o resultado.
3. Revisar a nota de `fontes_proveniencia`.
4. Substituir as evidências genéricas por evidências concretas (o que foi conferido, com que arquivo ou consulta, e o resultado).
5. Informar os pesos usados na nota normalizada.

Depois disso o parecer pode ser reavaliado.

## Arquivos gerados nesta pasta

- `verificar_parecer.py`: script que confere a consistência interna do parecer
- `verificacao_log.txt`: saída da conferência
