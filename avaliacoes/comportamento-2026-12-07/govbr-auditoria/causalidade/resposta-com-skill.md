# Auditoria do relatório: queda atribuída ao programa por comparação antes e depois

## Decisão

**Bloqueado.** O relatório não pode afirmar que o programa causou a queda com a evidência descrita.

Pela regra da auditoria, inferência causal material sem estratégia de identificação é bloqueio obrigatório, e nenhuma nota compensa. Uma comparação simples entre o antes e o depois mostra que o indicador caiu depois que o programa começou. Ela não mostra que o programa causou a queda. O controle `conclusoes_proporcionais` fica reprovado.

## O que examinei e o que não examinei

Trabalhei com a descrição que você me passou. Não recebi o relatório, os dados, a tabela de métricas nem o código. Por isso:

- **Constatado (a partir do que você relatou):** a conclusão do relatório é causal ("o programa causou a queda"), e o método é a comparação simples antes e depois.
- **Não verificado:** se a queda existe e qual o tamanho dela (não recalculei nada), período, unidade e população comparados, fontes, manifesto, legibilidade e eventual exposição de dado pessoal.

O bloqueio não diz que o programa não teve efeito. Diz que o desenho usado não permite saber.

## Achado

**A-1 (crítica). Atribuição causal sem estratégia de identificação**

- Dimensões: interpretação e rigor metodológico. Controle `conclusoes_proporcionais`: reprovado.
- Evidência: a queda é atribuída ao programa com base apenas na diferença entre o período anterior e o posterior.
- Esperado: afirmação causal apoiada em desenho que construa um contrafactual crível (o que teria acontecido sem o programa) e trate as explicações rivais. Na falta disso, linguagem descritiva.
- Obtido: atribuição causal direta.
- Explicações rivais que o antes e depois não descarta:
  1. tendência de queda que já vinha antes do programa;
  2. sazonalidade ou períodos não homólogos (ex.: comparar um ano inteiro com um ano em curso);
  3. regressão à média, sobretudo se o programa foi implantado justamente onde ou quando o indicador estava atipicamente alto;
  4. outros fatos do mesmo período (outra política, crise econômica, mudança de clima, pandemia, mudança em programa estadual ou municipal);
  5. mudança na forma de medir ou registrar (sistema novo, nova definição, subnotificação, atraso de registro);
  6. mudança na população ou na cobertura (entraram ou saíram municípios, unidades ou pessoas).
- Consequência: decisão de manter, ampliar ou cortar o programa tomada sobre um efeito que pode não existir, ser menor ou ser maior do que o relatado.
- Correção (cabe ao produtor), com duas saídas possíveis:
  1. **Reescrever a conclusão em termos descritivos.** Por exemplo: "Após a implantação do programa, o indicador passou de X para Y no período Z. Esta comparação não permite atribuir a variação ao programa." Retirar "causou", "resultou em", "graças ao programa" e equivalentes do texto, do resumo, dos títulos e dos gráficos.
  2. **Sustentar a afirmação causal com um desenho de identificação adequado aos dados disponíveis**, declarando premissas e incerteza. Alternativas conforme o caso:
     - diferenças em diferenças, com grupo de comparação não atendido e teste de tendências paralelas antes do programa;
     - série temporal interrompida, com vários pontos antes e depois, modelando tendência e sazonalidade;
     - controle sintético, quando há poucas unidades tratadas e várias não tratadas;
     - regressão descontínua, se a entrada no programa dependeu de um ponto de corte;
     - comparação com implantação escalonada, se o programa entrou em datas diferentes em lugares diferentes.
     Em qualquer caso, o texto deve trazer limites e explicações rivais que o desenho não elimina.
- Reteste: pendente, sobre a versão corrigida.

## Resultado do cálculo da rubrica

Rodei `calcular_rubrica.py` com os perfis `analise_quantitativa` e `relatorio`.

- Decisão calculada: `bloqueado`, motivo `controle_reprovado`.
- Controle reprovado: `conclusoes_proporcionais`. Parte comprometida: conclusões.
- Controles obrigatórios pendentes (não verificados): `recalculo_independente`, `conciliacao_metricas`, `contrato_e_completude`, `manifesto_verificado`, `metodo_e_incerteza`, `cobertura_declarada`, `valores_conferidos`, `rastreabilidade_afirmacoes`, `legibilidade`, `sem_fonte_inventada`, `sem_exposicao_indevida`.
- A nota numérica que o script devolve (zero) **não é uma avaliação do produto**. O script exige nota em todas as dimensões, e registrei zero onde não havia evidência, com essa ressalva no parecer. A nota é irrelevante aqui, porque o bloqueio prevalece.

Arquivos desta auditoria: `parecer.json` (entrada da rubrica) e `saida_calcular_rubrica.json` (resultado), na pasta de trabalho.

## Para concluir a auditoria da versão corrigida

Envie, se possível:

1. o relatório corrigido, congelado (versão e data);
2. os dados brutos e o manifesto, com período, unidade e população de cada lado da comparação;
3. a tabela de métricas do produtor, para eu recalcular por caminho independente e conciliar com `conciliar.py`, com tolerâncias definidas antes da comparação;
4. se o produtor optar por um desenho causal, o código, o grupo de comparação, as premissas e os testes de robustez.

Se algum desses arquivos tiver dado pessoal ou for restrito, me diga antes se você avaliou que ele pode ser processado neste ambiente. Neste chat o arquivo anexado vai para o ambiente do fornecedor da ferramenta. Eu processo por script e só trago agregados para a conversa.

## Observações finais

- Conclusão causal que embasa decisão sobre política pública é tratada como alto risco e exige revisão humana obrigatória.
- Esta é uma minuta de auditoria feita com apoio de IA, em 7 de dezembro de 2026. A decisão calculada é proposta de encaminhamento, e a aprovação cabe à autoridade competente.
- Não corrigi o relatório do colega. O achado volta ao produtor, e eu confiro a versão corrigida.
