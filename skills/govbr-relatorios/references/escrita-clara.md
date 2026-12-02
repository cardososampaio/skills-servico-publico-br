# Escrita clara

Regras de redação para textos em português produzidos com apoio de inteligência
artificial no serviço público federal. Servem para relatórios, notas técnicas,
apresentações, documentos administrativos e respostas ao cidadão.

## Conteúdo

1. Obrigação legal e boa prática
2. Forma da frase e do parágrafo
3. Números e unidades
4. Prosa genérica: o que cortar
5. Triagem mecânica
6. Fontes

## 1. Obrigação legal e boa prática

A Lei nº 15.263, de 14 de novembro de 2025, institui a Política Nacional de Linguagem
Simples. Ela vale para os "textos dirigidos ao cidadão". Para documento interno,
relatório técnico e nota para dirigente, as mesmas técnicas são boa prática, não
obrigação. Em ambos os casos, escreva para ser entendido na primeira leitura.

As dezoito técnicas do artigo 5º da lei, aplicadas à redação:

| Técnica | Como aplicar |
|---|---|
| Frases em ordem direta | Sujeito, verbo e complemento. Evite inversões |
| Frases curtas | Uma ideia por frase |
| Uma ideia por parágrafo | Parágrafo longo indica duas ideias |
| Palavras comuns | Troque termo raro por termo usual, sem perder precisão |
| Termo técnico explicado | Use sinônimo ou explique na primeira ocorrência |
| Sem estrangeirismo desnecessário | Só quando for de uso corrente |
| Sem termo pejorativo | Descreva a situação, não julgue a pessoa |
| Nome completo antes da sigla | Na primeira ocorrência de cada texto |
| Texto esquemático quando couber | Listas e tabelas para etapas, comparações e requisitos |
| Informação mais importante primeiro | Comece pela conclusão ou pelo pedido |
| Flexões conforme a gramática | Não criar flexão de gênero ou número fora da norma |
| Voz ativa | Diga quem faz, especialmente quando é um órgão |
| Sem frase intercalada | Retire o parêntese e o inciso no meio da frase |
| Verbos no lugar de substantivos | "analisar" em vez de "realizar a análise de" |
| Sem redundância | Corte palavra que não acrescenta informação |
| Sem palavra imprecisa | Substitua "aproximadamente relevante" por número ou critério |
| Linguagem acessível | Texto alternativo, contraste e estrutura que leitores de tela entendam |
| Testar com o público-alvo | Quando houver condição, antes de publicar |

Fonte: https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/l15263.htm

## 2. Forma da frase e do parágrafo

Limites de referência. Passar deles é motivo de releitura, não de reprovação automática.

- Frase com até 25 palavras. Acima disso, divida.
- Parágrafo com até cinco frases. Acima disso, há mais de uma ideia.
- Varie o ritmo: período mais longo, frase curta que fecha, ressalva. Texto com todas
  as frases do mesmo tamanho cansa.
- Sem reticências em texto novo. Sem exclamação em texto técnico.
- Conectivo ("assim", "porém", "portanto") só quando marcar a relação entre ideias.

## 3. Números e unidades

- Escreva número por extenso até dez e em algarismos a partir de 11, exceto em
  tabelas, gráficos e quando houver mistura na mesma frase.
- Use vírgula para decimal e ponto para milhar (padrão brasileiro): 1.234,5.
- Toda grandeza traz unidade e período: "R$ 1,2 milhão, em valores de dezembro de 2025".
- Percentual e ponto percentual são diferentes: subir de 10% para 12% é aumento de
  2 pontos percentuais.
- Não arredonde de forma que mude a leitura. Se o valor é 0,4%, não escreva "cerca de zero".
- Diga a fonte junto do número, ou remeta à tabela que a traz.

## 4. Prosa genérica: o que cortar

Antes de entregar, releia como um editor impaciente. O teste: se a frase poderia
encerrar um texto sobre qualquer assunto sem mudar uma palavra, reescreva ou apague.

1. Corte a frase que apenas anuncia a própria frase ("é importante destacar que...").
2. Troque avaliação vazia por fato, mecanismo, consequência ou limite.
   "A política foi eficaz" vira "o tempo médio de atendimento caiu de 20 para 12 dias".
3. Recupere verbos escondidos em substantivos: "realização de capacitação de servidores"
   vira "capacitar servidores".
4. Remova adjetivo que não pode ser demonstrado: robusto, inovador, estratégico,
   transformador, valioso.
5. Rebaixe afirmação causal que excede a evidência. Sem desenho que sustente causa,
   escreva "associado a" ou "após", não "causou".
6. Elimine paralelismo automático ("não apenas X, mas também Y") quando não houver
   diferença real entre X e Y. Elimine tríade decorativa.
7. Remova metáfora intercambiável e conectivo que só empurra o texto.
8. Substitua conclusão que servia para qualquer assunto pela consequência específica
   deste argumento.
9. Varie a abertura dos parágrafos quando a repetição não tiver função.
10. Verifique se cada parágrafo acrescenta ideia, evidência, distinção ou consequência.

Vocabulário que não deve aparecer em texto novo, exceto em citação literal, nome
próprio ou discussão sobre o próprio termo: "é importante destacar", "cabe mencionar",
"vale ressaltar", "neste contexto", "em um mundo cada vez mais", "mais do que nunca",
"ao longo dos últimos anos", "em constante evolução", "em última análise", "de modo
geral", "sob essa perspectiva", "sem dúvida", "desempenha um papel crucial",
"tem o potencial de", "representa um marco", "é um divisor de águas", "lançar luz",
"sinergia", "disruptivo", "o futuro dirá", "o caminho é longo", "diante desse cenário".

O excesso inverso também é defeito. Conectivo com função, dois-pontos que anunciam uma
conclusão e frase curta de efeito não são defeito. Não higienize o texto até ele perder
a marca de quem assina. Quando o servidor trouxer texto próprio, preserve tese, fatos,
números, citações e grau de certeza.

## 5. Triagem mecânica

`auditar_texto.py` conta o que pode ser contado:

```
python auditar_texto.py rascunho.md
```

- **Erro (código de saída 1):** vocabulário da lista de corte.
- **Aviso:** frase com mais de 35 palavras, parágrafo com mais de seis frases, três
  parágrafos seguidos com a mesma abertura, paralelismo "não apenas ... mas também",
  adjetivo de avaliação.

O script é triagem, não juiz. Texto pode passar no script e continuar genérico, ou
receber aviso por uso legítimo. A decisão é da revisão humana.

## 6. Fontes

- Lei nº 15.263/2025: https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/l15263.htm
- Página de linguagem simples do Portal do Servidor:
  https://www.gov.br/servidor/pt-br/assuntos/laboragov/ferramentasdegestao/linguagem-simples
- Padrões de redação do GOV.UK (inglês simples obrigatório, parágrafo de até cinco
  frases, frase de até 25 palavras):
  https://guidance.publishing.service.gov.uk/writing-to-gov-uk-standards/writing-guidelines/clear-language
- Sinais de texto gerado por IA (lista descritiva da Wikipédia):
  https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing

A lista de corte e os dez pontos da seção 4 foram adaptados da camada genérica do
filtro da skill `estilo-rafael-sampaio` e da página da Wikipédia. O estilo pessoal
desse filtro não se aplica a documentos do serviço público.
