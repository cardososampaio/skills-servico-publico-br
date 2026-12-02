# Acessibilidade

Regras mínimas para que apresentações, documentos, planilhas e painéis sejam usados
por pessoas com deficiência e por leitores de tela. Servem para as skills que produzem
arquivo ou tela.

## Conteúdo

1. Onde a exigência se aplica
2. Contraste
3. Documentos e apresentações
4. Planilhas
5. Painéis e gráficos
6. O que não afirmar

## 1. Onde a exigência se aplica

- **Sítios e portais** do governo federal seguem o eMAG, versão 3.1, elaborado com base
  na WCAG 2.0. Sua observância é obrigatória desde a Portaria nº 3, de 7 de maio de 2007.
  https://www.gov.br/governodigital/pt-br/acessibilidade-e-usuario/acessibilidade-digital/modelo-de-acessibilidade
- **Documentos e apresentações** baixados de sítios do governo são alcançados pelas
  diretrizes de conteúdo acessível do gov.br. Consulte a cartilha vigente antes de
  publicar: https://www.gov.br/gestaodeconteudo
- **Contraste e estrutura** seguem a WCAG 2.2, recomendação do W3C usada como referência
  internacional. https://www.w3.org/TR/WCAG22/

A exigência exata depende do canal e do órgão. Na dúvida, aplique as regras desta página.

## 2. Contraste

| Uso | Razão mínima | Critério |
|---|---|---|
| Texto comum | 4,5:1 | WCAG 1.4.3 |
| Texto largo (18 pt ou 14 pt em negrito) | 3:1 | WCAG 1.4.3 |
| Elementos gráficos e de interface | 3:1 | WCAG 1.4.11 |
| Nível reforçado para texto | 7:1 | WCAG 1.4.6 |

A razão de contraste entre duas cores é (L1 + 0,05) / (L2 + 0,05), em que L é a
luminância relativa de cada cor, a mais clara em cima. A luminância relativa é
0,2126 R + 0,7152 G + 0,0722 B, com cada canal linearizado: se o canal em sRGB for
C (de 0 a 1), use C/12,92 quando C ≤ 0,03928 e ((C + 0,055)/1,055)^2,4 nos demais casos.

Manual de marca não isenta texto de contraste insuficiente. Se a cor institucional não
alcança a razão, use a cor para fundo, borda ou destaque, e o texto em cor que alcance.

Medir antes de entregar: calcule a razão de cada par de cores usado. "Parece legível"
não é verificação.

## 3. Documentos e apresentações

- **Títulos e estilos:** use os estilos de título do programa (Título 1, Título 2), sem
  pular nível. Leitor de tela e sumário dependem disso. Negrito e aumento manual de
  fonte não criam título.
- **Texto alternativo:** toda imagem, gráfico e forma traz texto alternativo que diga
  a informação, não a aparência ("Despesa paga cresceu 4% em 2025", não "gráfico de barras").
- **Cor nunca é o único portador de informação.** Acrescente rótulo, forma ou padrão.
- **Tabelas:** cabeçalho na primeira linha e na primeira coluna, sem célula mesclada,
  texto simples na célula.
- **Links:** texto do link diz o destino. Evite "clique aqui".
- **Idioma:** defina o idioma do documento como português do Brasil.
- **Fonte em apresentação:** corpo a partir de 18 pt, sem serifa, com espaço em branco.
  Confirme o piso na orientação de acessibilidade do programa antes de fixá-lo.
  https://support.microsoft.com/pt-br/accessibility/powerpoint
- **Ordem de leitura:** em apresentação, a ordem dos elementos segue a leitura natural.
- **Arquivos:** nome do arquivo descreve o conteúdo, sem acento nem espaço quando o
  canal de publicação exigir.

## 4. Planilhas

- Primeira linha é cabeçalho, sem linha ou coluna vazia no meio dos dados.
- Uma tabela por planilha, ou tabela nomeada quando a ferramenta oferecer.
- Célula com fórmula traz rótulo no cabeçalho da coluna e nota explicativa.
- Cor e formatação condicional nunca são o único indicativo de resultado.
- Dado numérico em formato numérico, data em formato de data, código com zero à
  esquerda em formato texto.

## 5. Painéis e gráficos

- Cada gráfico tem título que diz a informação, fonte, unidade e período.
- Não dependa só de cor: use posição, comprimento ou textura.
- Não use eixo truncado, eixo duplo ou gráfico de pizza com muitas fatias.
- Números no formato brasileiro: vírgula decimal, ponto de milhar.
- Texto alternativo ou tabela equivalente para cada gráfico em página.
- Em página web, navegação completa por teclado, foco visível e rótulo em cada controle.

## 6. O que não afirmar

- Checagem automática encontra parte dos problemas. Não declare documento "acessível"
  ou "conforme" só porque o verificador do programa não apontou nada.
- Diga o que foi verificado e como: contraste medido, texto alternativo inserido,
  navegação por teclado testada. O que não foi testado entra como `nao_verificado`.
- Quando o órgão exigir PDF com marcação de acessibilidade (PDF/UA), a validação
  depende de ferramenta específica e de revisão manual da ordem de leitura.
