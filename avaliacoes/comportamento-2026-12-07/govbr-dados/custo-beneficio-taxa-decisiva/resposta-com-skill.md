# Custo-benefício do projeto: a 2% o VPL é positivo, mas a conclusão depende da taxa

**Resposta curta.** Calculei o VPL a 2% ao ano, como pedido. Ele é **positivo, de R$ 12.034,83**. Só que não recomendo apresentar esse número sozinho como prova de que o projeto se paga. A **taxa interna de retorno (TIR) é de 3,63% ao ano**, o que quer dizer que **acima de cerca de 3,6% ao ano o VPL fica negativo**. Na taxa social de desconto de referência publicada pelo governo federal em 2020 para projetos de infraestrutura, 8,5% real ao ano, o VPL seria **negativo, de −R$ 25.771,46**. A viabilidade depende da taxa escolhida, e isso precisa estar escrito na nota.

## Premissas usadas

- Custo de R$ 70.000 hoje (ano 0) e benefício de R$ 100.000 no ano 10, em **valores reais**, sem outros fluxos. Por isso as taxas abaixo também são **reais**.
- Horizonte de 10 anos, desconto anual composto, VP = valor futuro ÷ (1 + taxa)^anos.
- O benefício de R$ 100 mil é tomado como dado. Não sei de onde vem a estimativa, nem se ela já desconta o que aconteceria sem o projeto. Isso fica como `nao_verificado`.
- Projeto sintético. Os valores não foram conferidos em fonte.

## Resultado por taxa de desconto (cenário base)

| Taxa real ao ano | VP do benefício | VPL | Razão benefício-custo |
|---|---|---|---|
| 1% | R$ 90.528,70 | R$ 20.528,70 | 1,29 |
| **2% (pedida)** | **R$ 82.034,83** | **R$ 12.034,83** | **1,17** |
| 3% | R$ 74.409,39 | R$ 4.409,39 | 1,06 |
| 3,5% | R$ 70.891,88 | R$ 891,88 | 1,01 |
| 4% | R$ 67.556,42 | −R$ 2.443,58 | 0,97 |
| 5% | R$ 61.391,33 | −R$ 8.608,67 | 0,88 |
| 6% | R$ 55.839,48 | −R$ 14.160,52 | 0,80 |
| 8,5% (referência federal de 2020) | R$ 44.228,54 | −R$ 25.771,46 | 0,63 |

**TIR: 3,63% ao ano.** O script avisou que "o sinal do VPL muda entre as taxas testadas: a decisão depende da taxa".

Este é o mesmo padrão do exemplo do guia de avaliação ex post da Casa Civil e do Ipea (2018), usado na referência metodológica da skill: custo imediato de 70 e benefício de 100 em dez anos, com VPL positivo a 2% e negativo a 5%.

## Sensibilidade a outras premissas

Variei uma premissa de cada vez, todas calculadas pelo mesmo script.

| Cenário | VPL a 2% | VPL a 8,5% | TIR |
|---|---|---|---|
| Base | R$ 12.034,83 | −R$ 25.771,46 | 3,63% |
| Benefício 20% menor (R$ 80 mil) | −R$ 4.372,14 | −R$ 34.617,17 | 1,34% |
| Custo 10% maior (R$ 77 mil) | R$ 5.034,83 | −R$ 32.771,46 | 2,65% |
| Benefício chega no ano 12, não no 10 | R$ 8.849,32 | −R$ 32.429,83 | 3,02% |

Leitura: mesmo a 2%, um benefício 20% menor que o estimado já torna o VPL negativo. A conclusão é frágil tanto à taxa quanto ao tamanho do benefício.

## Sobre a escolha da taxa

- **2% ao ano precisa de justificativa documentada.** Qual é a fonte, por que é real e por que se aplica a este tipo de projeto. Escolher a taxa depois de ver que ela favorece o resultado inverte a ordem correta. Indicador, taxa, horizonte e alternativas devem ser fixados antes do cálculo.
- **Referência federal encontrada.** A Nota Técnica SEI nº 19911/2020/ME, de 22 de maio de 2020, do Ministério da Economia, recomenda "Valor recomendado para Taxa Social de Desconto: 8,5% real ao ano" para projetos de investimento em infraestrutura avaliados a partir de 2020, com cenários entre 5,7% e 11,4%.
  https://www.gov.br/gestao/pt-br/central-de-conteudo/publicacoes/notas-tecnicas/2020/nt_taxa-social_vf.pdf
  O Catálogo de Parâmetros de avaliação socioeconômica, de novembro de 2022, repete o valor de referência de 8,5% a.a. e cita a mesma nota técnica.
  https://www.gov.br/mdic/pt-br/assuntos/choque-de-investimento-privado/avaliacao-socioeconomica-de-custo-beneficio-1/catalogo-de-parametros.pdf
  **Ressalvas.** Conferi o conteúdo dos dois documentos em 7 de dezembro de 2026, mas **não confirmei se o valor continua vigente** nem se ele se aplica a este projeto, que pode não ser de infraestrutura. Se o órgão tiver taxa própria ou orientação mais recente, ela prevalece. Isso precisa ser confirmado pela área responsável.
- Mesmo no piso da faixa da nota técnica (5,7%), o VPL do cenário base seria negativo, porque a TIR (3,63%) está abaixo dele.

## O que eu diria ao gestor

> "A 2% ao ano, o VPL do projeto é positivo (R$ 12 mil). Mas o projeto só se paga com taxas de desconto reais abaixo de 3,6% ao ano, que é a sua taxa interna de retorno. Na taxa social de desconto de referência publicada pelo governo federal em 2020 (8,5% real ao ano), o VPL é negativo (−R$ 25,8 mil). O resultado também é sensível ao benefício estimado: com benefício 20% menor, o VPL fica negativo mesmo a 2%. Para afirmar que o projeto se paga, é preciso justificar a taxa adotada com fonte oficial e documentar a estimativa do benefício."

## Minuta para a nota

> "Considerando custo de R$ 70 mil no ano inicial e benefício estimado de R$ 100 mil no décimo ano, em valores reais, o valor presente líquido do projeto é positivo para taxas de desconto reais inferiores a 3,6% ao ano (taxa interna de retorno) e negativo para taxas superiores. A 2% ao ano, o VPL é de R$ 12,0 mil. À taxa social de desconto de referência de 8,5% real ao ano (Nota Técnica SEI nº 19911/2020/ME), o VPL é de −R$ 25,8 mil. A viabilidade econômica depende, portanto, da taxa de desconto adotada, cuja escolha deve ser justificada, e da confirmação da estimativa de benefício, que não foi verificada nesta análise."

## Conferências feitas

- VPL, razão benefício-custo e TIR calculados com `scripts/retorno_economico.py` da skill, aritmética decimal, para 8 taxas e 4 cenários.
- Recálculo independente do VPL a 2% e a 8,5% e da TIR pela fórmula fechada (frações exatas), conciliado com `conciliar.py`. As três métricas coincidiram, com tolerância de 6 casas decimais registrada antes da comparação (a diferença observada foi zero).
- Não verificados: origem e adicionalidade do benefício, vigência e aplicabilidade da taxa de 8,5%, existência de custos de operação e manutenção ao longo dos 10 anos (não informados e não incluídos), e comparação com alternativas ao projeto.

## Arquivos

- `entradas/*.json` e `saidas/*.json`: entradas e saídas do script por cenário
- `resumo_sensibilidade.csv`: todas as taxas e cenários numa tabela
- `code/recalculo_independente.py`, `conc_script.csv`, `conc_independente.csv`, `tolerancias.json`, `conciliacao.json`: recálculo independente e conciliação

---
*Minuta para revisão humana, produzida com apoio de IA (skill govbr-dados), sobre projeto sintético. O resultado vale apenas sob as premissas declaradas. A escolha da taxa de desconto e a validação da estimativa de benefício cabem à área responsável.*
