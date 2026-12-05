# Legibilidade: pisos de fonte, contraste e o que é medido

## Pisos de fonte

Valores na lâmina padrão de 13,33 x 7,5 polegadas (16:9). Os pisos não descem: o
montador começa no tamanho de partida, reduz até o piso para caber e, se ainda não
couber, recusa o slide.

| Papel | Piso | Partida | Observação |
|---|---|---|---|
| Título da capa | 40 pt | 56 pt | até 3 linhas |
| Título | 32 pt | 44 pt | até 2 linhas; evita palavra sozinha na última linha |
| Corpo | 22 pt | 40 pt | cresce quando sobra espaço |
| Número em destaque | 60 pt | 120 pt | uma linha |
| Célula de tabela | 18 pt | 28 pt | até 4 colunas e 5 linhas |
| Rótulo, fonte e rodapé | 14 pt | 16 pt | linha de fonte e identificação |
| Rótulos de gráfico | 18 pt | 18 pt | o gráfico é desenhado no tamanho de uso |

Os pisos vêm da skill `slides-impecaveis` (repositório cardososampaio/slides-impecaveis,
licença MIT), que mede em pixels num palco de 1920 x 1080: 64 px no título, 44 px no
corpo, 36 px em célula e 28 px em legenda. Na lâmina padrão do PowerPoint, 2 px desse
palco equivalem a 1 pt. Numa tela de 3 m de largura, o corpo de 22 pt mede cerca de
7 cm de altura de linha.

Trecho com 25 caracteres ou mais é tratado como corpo, salvo linha de fonte, rótulo ou
célula. Isso impede que um parágrafo passe como legenda para escapar do piso.

## Contraste

Texto com pelo menos 4,5:1 sobre o fundo; barras e linhas de gráfico com pelo menos
3:1. O montador calcula a razão de cada combinação de cores do tema e recusa as que
não passam. Cores e valores medidos estão em [acessibilidade](acessibilidade.md) e
[identidade institucional](identidade-institucional.md).

## O que o verificador mede

`verificar_apresentacao.py` lê o arquivo e, com `--saida`, o PDF renderizado pelo
LibreOffice.

| Medida | Erro quando |
|---|---|
| Tamanho declarado de cada trecho | título abaixo de 32 pt; capa abaixo de 40 pt; número em destaque abaixo de 60 pt; qualquer trecho abaixo de 14 pt; texto corrido abaixo de 22 pt |
| Tamanho renderizado | as mesmas regras, no PDF; pega fonte herdada do modelo |
| Itens e palavras | acima do limite do perfil |
| Imagens | texto alternativo vazio ou igual ao nome do arquivo |
| Contraste | cor declarada do texto abaixo de 4,5:1 sobre o fundo |
| Encaixe | texto fora da área do slide ou sobreposto a outro texto |

Avisos: slide sem notas, tamanho herdado do modelo (não declarado), renderização
indisponível.

## O que a medição não vê

Se o texto é verdadeiro, se o gráfico responde ao título, se a imagem é pertinente e
se a sequência convence. Por isso a folha de contato (`folha-de-contato.png`) precisa
ser olhada antes da entrega, por quem enxerga as imagens: o próprio agente, se tiver
visão, ou a pessoa. Diga sempre quem olhou.

Em apresentação vinda de outra fonte, a fonte herdada do modelo do PowerPoint não
aparece no arquivo: só a renderização mostra o tamanho real. Sem LibreOffice, registre
a renderização como `nao_verificado`.
