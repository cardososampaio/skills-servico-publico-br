# Avaliação de impacto e inferência causal

Quando é possível falar em efeito, que desenho sustenta o contrafactual e como interpretar e
recomendar. Para escolher a abordagem de avaliação e montar o modelo lógico, veja
[avaliação de políticas](avaliacao-de-politicas.md).

## Conteúdo

1. O problema do contrafactual
2. Viabilidade antes do método
3. Métodos e premissas
4. Critérios mínimos de uma avaliação de impacto
5. Evidência e interpretação

## 1. O problema do contrafactual

O efeito de uma política é a diferença entre o resultado observado com a política e o que
teria ocorrido sem ela para as mesmas unidades. Esse segundo resultado nunca é observado: é
estimado a partir de um grupo de comparação. Toda afirmação de efeito depende de quão
convincente é esse contrafactual.

- **Antes e depois** dos beneficiários confunde o efeito com tudo o mais que mudou no período (economia, normas, sazonalidade, outras políticas).
- **Beneficiários contra não beneficiários** confunde o efeito com as diferenças que já existiam entre os grupos (viés de seleção), sobretudo quando quem participa é quem tem mais iniciativa, informação ou necessidade.
- **Estimando.** Declare o que se estima: efeito médio na população (ATE), nos tratados (ATT), local na vizinhança de um corte, ou nos que cumprem a designação (LATE). Os valores diferem quando os grupos respondem de forma diferente.
- **Heterogeneidade e transbordamento.** O efeito médio pode esconder diferenças por renda, idade, sexo ou território; defina os subgrupos antes de olhar os resultados. A política pode afetar não beneficiários (mercados, vizinhos, serviços); se o grupo de comparação também é afetado, o efeito fica viesado.

Quando não houver desenho que sustente o contrafactual, fale em associação, trajetória ou
diferença observada, nunca em efeito ou impacto.

## 2. Viabilidade antes do método

Antes de propor um método, confira se existem:

- microdados ou agregados no nível em que a política atua, disponíveis para processamento;
- identificação de quem foi atendido e de quando começou o atendimento (regra, data e mudanças de regra);
- linha de base comparável para tratados e comparação;
- uma fonte de variação plausível: sorteio, piloto, implantação escalonada, corte de elegibilidade, regra externa;
- maturidade suficiente para o resultado de interesse aparecer, e definição de quando medir (curto, médio ou longo prazo).

Se faltar algo essencial, registre a avaliação de impacto como inviável com os dados
disponíveis, diga o que precisaria existir e ofereça a avaliação descritiva cabível.
Com a avaliação do servidor, microdados são processados por script local, conforme
[arquivos locais](arquivos-locais.md); à conversa vão só agregados.

## 3. Métodos e premissas

Não existe método superior para todos os casos. A escolha decorre de como os beneficiários
foram selecionados, dos dados e das premissas defensáveis. Não use método sofisticado apenas
porque está disponível.

- **Experimento aleatorizado.** Preferido quando ética, lei e operação permitem; pilotos e expansões graduais são boas oportunidades. Exige randomização transparente, tamanho amostral suficiente, controle de perdas e de não cumprimento, e verificação de contaminação entre grupos. Resultado local não se generaliza automaticamente para outro contexto.
- **Diferenças em diferenças.** Efeito = (tratados depois − tratados antes) − (comparação depois − comparação antes). Calcule a aritmética com `scripts/retorno_economico.py`, seção `dd`, que não testa premissa nem dá incerteza. Depende de tendências paralelas na ausência da política: mostre a trajetória pré-tratamento, investigue antecipação, mudança de composição e choques simultâneos. Pré-tendência semelhante não comprova a premissa. Com adoção escalonada, use estimadores compatíveis com efeitos heterogêneos por coorte, não efeitos fixos duplos indiscriminados; faça event study, placebo e sensibilidade.
- **Pareamento e ponderação.** Constroem comparação semelhante em características observadas (inclusive por escore de propensão). Exigem suporte comum, balanceamento demonstrado e a premissa de que nenhuma variável não observada afeta ao mesmo tempo participação e resultado. Combinado com diferenças em diferenças, controla também diferenças não observadas constantes no tempo. Não equivale a randomização.
- **Regressão descontínua.** Usa um corte de elegibilidade (renda, idade, nota). No caso nítido (*sharp*) o corte define a participação; no difuso (*fuzzy*) só altera a probabilidade, e o efeito é para quem cumpre a regra. Verifique manipulação da variável de corte, continuidade de outras variáveis, largura de banda e forma funcional. O efeito vale perto do corte.
- **Variáveis instrumentais.** Exigem instrumento relevante, independente e que só afete o resultado pela participação (exclusão), além de monotonicidade quando aplicável. Estimam efeito local; instrumento fraco produz estimativa frágil.
- **Controle sintético e séries interrompidas.** Para poucas unidades tratadas: declare o conjunto de doadores, o ajuste pré-intervenção e os placebos; em séries interrompidas, trate tendência, sazonalidade, autocorrelação e intervenções simultâneas.

## 4. Critérios mínimos de uma avaliação de impacto

O guia ex post (cap. 9) adota oito pontos de um protocolo federal de 2014 para que um
resultado possa ser apresentado como impacto. Use-os para planejar, para redigir termo de
referência e para conferir estudos de terceiros:

1. Descrição da política, de todos os componentes, da implementação e das mudanças de regra no tempo, com objetivos e o caminho esperado até eles; diga quais objetivos podem ser avaliados.
2. Variáveis de resultado: tradução dos objetivos em indicadores definidos antes da estimação.
3. Isolamento do efeito: como o contrafactual é construído e por que é convincente. Antes e depois, ou atendidos contra não atendidos, não bastam.
4. Sobre quem: público-alvo, subgrupos para heterogeneidade e efeitos em não beneficiários.
5. Quando: em que momento medir; mais de um horizonte quando os efeitos mudam no tempo.
6. Magnitude e precisão: tamanho do efeito com erro-padrão ou intervalo de confiança, comparável ao de outras políticas.
7. Orçamento factível para a avaliação, coerente com o método e a coleta. Políticas de alto custo ou risco pedem evidência mais robusta.
8. Teste de mecanismos: por quais canais o efeito ocorre, para validar o modelo lógico ou indicar redesenho.

Acrescente, como parte da conferência: bases e preparação documentadas, comparabilidade dos
grupos examinada, testes de robustez (outra especificação, outro grupo de comparação,
placebo) e memória de cálculo que permita reproduzir o resultado.

## 5. Evidência e interpretação

- **Significância não é relevância.** Um efeito estatisticamente distinguível de zero pode ser pequeno demais para justificar o custo; um efeito não significativo com intervalo largo não prova ausência de efeito. Informe a magnitude na unidade do indicador e o intervalo.
- **Comparações múltiplas.** Muitos resultados ou subgrupos testados aumentam a chance de achado espúrio; pré-defina os principais e trate os demais como exploratórios (ver [métodos estatísticos](metodos-estatisticos.md)).
- **Explicações rivais.** Teste mudança normativa, composição, inflação, cobertura, sazonalidade e atraso administrativo. A conclusão central deve sobreviver a verificações razoáveis ou ser qualificada.
- **Revisão de estudos existentes.** Ao reunir avaliações anteriores, registre método, grupo de comparação, amostra, período e resultado de cada uma; só combine estimativas (meta-análise) quando medirem a mesma coisa e a heterogeneidade for examinada. Para localizar estudos, use `govbr-busca-academica`.
- **Do efeito à decisão.** Combine o impacto com custo, capacidade operacional, distribuição dos benefícios e possibilidade de expansão (ver [avaliação econômica e eficiência](avaliacao-economica-e-eficiencia.md)).

Para cada afirmação, registre ID da métrica, fonte, cálculo, tabela, grupo, período,
incerteza e limite. Separe fato verificado, estimativa, hipótese interpretativa e
recomendação. Toda recomendação indica a evidência que a sustenta, a unidade responsável
proposta, as condições, o custo ou a viabilidade quando documentados, os indicadores de
acompanhamento e os riscos. Avaliação de equidade usa grupos autorizados e agregados, sem
risco de reidentificação. A análise não substitui a avaliação humana.
