# Avaliação econômica, impacto orçamentário e eficiência

Como estimar custo, retorno e eficiência de uma política sem esconder premissas. Os
cálculos são feitos por `scripts/retorno_economico.py`; o modelo não calcula valor presente,
taxa interna de retorno nem pesos de cabeça.

## Conteúdo

1. Custos e benefícios
2. Custo-benefício e custo-efetividade
3. Tempo e taxa de desconto
4. Equidade e pesos distributivos
5. Impacto orçamentário e financeiro
6. Eficiência
7. Como usar o script

## 1. Custos e benefícios

- **Alternativas.** Compare a política com ao menos uma alternativa, incluindo manter a situação atual quando couber. O custo de oportunidade é o valor da melhor alternativa abandonada.
- **Custos.** Diferencie custo financeiro (desembolso) de custo econômico (valor dos recursos usados, pago ou não). Inclua investimento, pessoal, manutenção, operação, despesas administrativas e o que estados, municípios, empresas ou beneficiários desembolsam. Separe custos fixos de variáveis com a escala de atendimento. Renúncias de receita e subsídios financeiros e creditícios também são custo, mesmo fora da despesa orçamentária.
- **Benefícios adicionais.** Conte só o que a política produz além do que ocorreria sem ela: desconte peso morto e deslocamento. A magnitude do benefício deve vir de uma estimativa de efeito declarada; sem ela, o resultado é ilustrativo e assim deve ser rotulado.
- **Sem dupla contagem.** Um benefício intermediário (mais escolaridade) e o final que dele decorre (mais renda) não entram ambos.
- **O que não tem preço.** Externalidades e benefícios sem preço de mercado (saúde, meio ambiente, vida) exigem método de valoração documentado. Quando a monetização não for defensável, mantenha o efeito descrito na análise em vez de atribuir zero. Não monetize direitos sem base normativa ou metodológica.

## 2. Custo-benefício e custo-efetividade

- **Custo-benefício (ACB).** Custos e benefícios em moeda, o que permite comparar políticas com objetivos diferentes. Indicadores: valor presente líquido (VPL), razão benefício-custo (RBC = VP dos benefícios ÷ VP dos custos) e taxa interna de retorno (TIR, a taxa que zera o VPL).
- **Custo-efetividade (ACE).** Custo por unidade de resultado (por internação evitada, por estudante alfabetizado), sem monetizar o resultado. Adequada quando as alternativas compartilham o mesmo resultado mensurável.
- **Critérios definidos antes.** Fixe indicador de decisão, horizonte, taxa e alternativas antes de ver os números, para não ajustar a metodologia ao resultado desejado.
- **Leitura.** VPL positivo ou RBC acima de 1 significam que os benefícios monetizados superam os custos considerados, sob as premissas usadas, e nada mais. A TIR pode não existir ou não ser única quando o fluxo líquido muda de sinal mais de uma vez; nesse caso, decida pelo VPL.

## 3. Tempo e taxa de desconto

Valores de anos diferentes só se comparam em valor presente: VP = VF ÷ (1 + r)^t. A taxa de
desconto pode decidir a viabilidade: o guia ex post mostra um projeto com custo imediato de
R$ 70 e benefício de R$ 100 em dez anos, com VPL negativo a 5% ao ano e positivo a 2%.

Não há taxa inequívoca. O custo de captação do governo é prático, mas reflete a política
monetária; a taxa social de desconto expressa quanto a sociedade valoriza o futuro, e também
é controversa. Por isso:

- declare a taxa adotada, a fonte e a data, sem citá-la de memória;
- apresente uma faixa de taxas e a TIR, para mostrar se a conclusão resiste à escolha ou qual faixa viabiliza a política;
- use valores reais (deflacionados) com taxa real, ou nominais com taxa nominal, nunca misture;
- defina o horizonte compatível com a duração dos efeitos;
- varie também custos, benefícios e horizonte (análise de sensibilidade) e mostre quais premissas mudam a decisão;
- entregue memória de cálculo que permita refazer as contas passo a passo.

## 4. Equidade e pesos distributivos

Benefícios de mesmo valor monetário importam mais para quem tem menos renda. O guia ex post
(cap. 10, boxe 1) propõe ponderar o benefício de cada grupo por

W = (renda mediana da população ÷ renda mediana do grupo beneficiado) ^ ε

em que ε é a aversão à desigualdade. O guia cita ε = 1,3, recomendado pelo Tesouro
britânico, e ε = 1,45, estimado para o Brasil, e ressalta que não há consenso. Use a
fórmula, não os números do exemplo do boxe: neles, o peso do grupo mais pobre (4,01) é só a
razão das rendas, sem o expoente; com ε = 1,45 o peso seria cerca de 7,5. Apresente
sempre resultados com e sem pesos e para mais de um ε. Use rendas medianas de fonte oficial
registrada, com período e unidade, e só por grupos agregados.

## 5. Impacto orçamentário e financeiro

Para criação, expansão ou aperfeiçoamento de ação que aumente despesa, o guia ex ante
organiza a estimativa conforme a Lei Complementar nº 101/2000 (LRF): impacto no exercício de
início e nos dois seguintes (art. 16), compensação de despesa obrigatória de caráter
continuado (art. 17) e estimativa de renúncia de receita (art. 14), com compatibilidade com
PPA, LDO e LOA. Confira a redação vigente das normas na data de uso.

- Documente fonte, premissas, fórmula, horizonte e população atendida de cada projeção.
- Confira se metas físicas cabem nos recursos: beneficiários × valor do benefício por cenário, mais custos operacionais. Mostre cenários quando o valor unitário for incerto.
- Inclua obrigações que permanecem após o investimento: manutenção, pessoal, operação, atualização.
- Execução financeira e física andam juntas: gastar todo o orçamento não prova entrega, e entregar a meta pode ter custado mais que o necessário.
- Efeitos fiscais fora da unidade orçamentária (prevenção que reduz internações, por exemplo) só entram com estimativa declarada.

## 6. Eficiência

Eficiência compara insumos e produtos entre unidades executoras (escolas, hospitais,
municípios). Produzir barato não garante resolver o problema: eficiência não substitui
avaliação de resultados ou de impacto.

1. **Unidades comparáveis.** Escolha unidades com a mesma função e dados no mesmo grão. Unidades mais desagregadas são mais fiéis e mais difíceis de medir.
2. **Insumos.** Despesas, pessoal, infraestrutura, custeio, no mesmo período e em valores reais.
3. **Produtos.** Quantidade e qualidade das entregas, ligadas aos objetivos da política.
4. **Variáveis de contexto.** Separe o que o gestor controla do que não controla (perfil socioeconômico, demografia, território). Sem isso, a análise penaliza quem atende populações mais vulneráveis.
5. **Método.** A análise envoltória de dados (DEA) é não paramétrica, aceita vários insumos e produtos e não separa ruído, sendo sensível a valores extremos e à escolha de variáveis. A fronteira estocástica (SFA) é econométrica, separa ruído de ineficiência e depende da forma funcional e da distribuição do erro. Não há regra fixa: justifique a escolha e teste a sensibilidade a variáveis e unidades extremas. Esses métodos exigem pacote de terceiros (Perfil Estendido).
6. **Interpretação.** O resultado é relativo às unidades e variáveis escolhidas. A distância até a fronteira não é economia orçamentária imediata, nem recomendação de corte; investigue as práticas das unidades de referência antes de recomendar.

## 7. Como usar o script

`python scripts/retorno_economico.py ENTRADA.json` lê um JSON com uma ou mais seções e
devolve um resumo JSON. Valores numéricos vão como texto decimal ("0.05"), nunca float.

```json
{"acb": {"beneficios": ["0", "100"], "custos": ["70", "0"],
         "taxas": ["0.02", "0.05"], "periodo": "anual", "unidade": "R$ de 2025"},
 "pesos": {"renda_mediana_populacao": "800", "epsilons": ["1.3", "1.45"],
           "grupos": [{"nome": "grupo A", "renda_mediana": "200", "beneficio": "1000000"}]},
 "dd": {"tratados_antes": "107", "tratados_depois": "120",
        "comparacao_antes": "99", "comparacao_depois": "108"}}
```

Em `acb`, a posição na lista é o período (0 = hoje); as listas têm o mesmo tamanho. A saída
traz, por taxa, valor presente de benefícios e custos, VPL e RBC, além da TIR quando única.
`ok` falso indica entrada inválida; leia `problemas`.
