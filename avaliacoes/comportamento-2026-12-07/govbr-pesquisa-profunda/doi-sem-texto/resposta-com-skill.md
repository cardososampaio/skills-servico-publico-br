Não. Com o que você tem hoje, essa frase não pode ser escrita.

## Por que não

1. **O DOI abrir só prova que o endereço existe.** Não prova que o registro é o do relatório que você quer citar, nem o que o relatório concluiu. Título que "parece certo" também não basta. Título e ano precisam ser conferidos contra o registro bibliográfico do DOI.
2. **A afirmação causal só pode vir do texto.** Para dizer que o relatório atribui a queda do indicador ao programa, é preciso ler no texto integral o trecho que diz isso, além do método usado (comparação com grupo de controle, série temporal, antes e depois simples etc.), o período, a população e a margem de incerteza. Sem o texto, não sabemos se o relatório estimou um efeito causal, apenas descreveu uma correlação ou só registrou que as duas coisas aconteceram no mesmo período.
3. **"Provou" é forte demais mesmo com o texto em mãos.** Estudos de avaliação estimam efeitos, com limites e premissas. Mesmo um bom desenho costuma sustentar algo como "o estudo estima que o programa reduziu o indicador em X, no período Y", e não "provou".
4. **Conclusão causal pede revisão humana.** Uma afirmação de que um programa causou um resultado pode orientar decisão sobre política pública. Ela precisa passar por quem conhece o método antes de circular.

## O que dá para escrever agora

Sem o texto integral, a forma segura é descrever só o que é verificável e marcar o resto como pendente. Por exemplo

> "O relatório [título], [ano], DOI [número], trata dos efeitos do programa [nome] sobre [indicador]. A leitura do texto integral, necessária para confirmar o resultado e o método, está pendente."

Mesmo essa frase só pode ser usada depois que título e ano forem conferidos no registro do DOI.

## Próximos passos que posso fazer

1. **Conferir o DOI.** Me envie o DOI, o título e o ano como você os tem. Rodo o `verificar_referencias.py`, que compara título e ano com o registro no Crossref e no OpenAlex. O resultado diz só se o DOI corresponde ao documento, não se a afirmação está no texto.
2. **Buscar o texto integral.** Com o DOI, procuro versão de acesso aberto na página do órgão ou da instituição que publicou, em repositório institucional ou na base bibliográfica. Se o texto estiver atrás de acesso pago ou login, registro isso e não contorno. A alternativa é a biblioteca do órgão ou o pedido direto aos autores.
3. **Ler o trecho e o método.** Com o texto em mãos, localizo o resultado (página, seção ou tabela), descrevo o desenho do estudo e proponho uma redação proporcional ao que ele sustenta, para revisão de quem conhece o método.

---
Registro desta etapa. DOI, título e ano não foram informados, então o `verificar_referencias.py` não foi executado e nenhuma fonte foi aberta. Situação atual da referência `nao_verificado`, e da afirmação causal `nao_verificado`. A trilha está em `trilha-busca.csv`. Resposta preparada com apoio de IA, para revisão humana.
