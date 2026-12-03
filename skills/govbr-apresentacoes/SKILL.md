---
name: govbr-apresentacoes
description: "Produz e confere apresentações em PowerPoint para o serviço público, com pouco texto por slide, fonte grande medida, números com fonte e identidade institucional confirmada. Não usar para relatório ou nota técnica (use govbr-relatorios)."
license: MIT
compatibility: "Python 3.10+ com python-pptx, matplotlib e Pillow. LibreOffice e PyMuPDF para renderizar e medir; sem eles, a renderização fica não verificada."
metadata:
  versao: "1.0.0"
  origem: "regras de legibilidade e densidade adaptadas de cardososampaio/slides-impecaveis (MIT)"
---

# Apresentações institucionais

Cada slide mostra uma ideia, em fonte que se lê do fundo da sala. O detalhe vai para as
notas. Quando o texto não cabe, corta-se texto ou divide-se o slide; a fonte não desce
abaixo do piso.

## Quando usar

- Montar apresentação para reunião com dirigentes, comitê, audiência, oficina ou evento.
- Transformar relatório, nota técnica ou análise em slides.
- Conferir apresentação recebida ou feita por outra pessoa: fonte pequena, excesso de
  texto, imagem sem descrição, contraste.

## Quando não usar

- Documento para leitura, nota técnica ou relatório: use `govbr-relatorios`.
- Cálculo, planilha ou painel de dados: use `govbr-dados` e traga para cá só os números prontos.
- Revisão independente de um produto antes da entrega: use `govbr-auditoria`.

## Antes de começar

1. Faça as perguntas de [identidade institucional](references/identidade-institucional.md)
   e aguarde as respostas. Sem resposta, use o modo `neutro`, sem marca, e registre a pendência.
2. Defina com a pessoa o contrato: público, decisão esperada, duração e perfil
   (`gestores`, `tecnico`, `palestra` ou `leitura`). Ver [roteiro e texto](references/roteiro-e-texto.md).
3. Confirme a origem de cada número: tabela de métricas de uma análise, ou fonte oficial
   com data. Número sem origem não entra; calcule por script antes de montar.
4. Leia [governança](references/governanca-e-dados.md). Arquivos anexados ou em pastas são
   processados por script local quando o servidor avaliar que pode; dado pessoal não entra em slide.

## Fluxo de trabalho

1. **Títulos primeiro.** Escreva só os títulos, em ordem. Lidos em sequência, eles
   contam o argumento. Ajuste antes de seguir.
2. **Roteiro.** Escreva o `deck.json` conforme [layouts](references/layouts.md), um
   layout por ideia, com `notas` e `fonte`.
3. **Montagem.** A partir da pasta da skill:
   ```
   python scripts/montar_apresentacao.py deck.json --saida apresentacao.pptx
   ```
   A saída JSON lista erros por slide. Com erro, nada é gravado: corte texto, leve
   detalhe às notas ou divida o slide, e rode de novo. Não altere os pisos.
4. **Verificação.**
   ```
   python scripts/verificar_apresentacao.py apresentacao.pptx --perfil gestores --saida conferencia
   ```
   Confere o arquivo e o PDF renderizado e gera `conferencia/folha-de-contato.png`.
   Código 1 indica erro a corrigir.
5. **Revisão visual.** Abra a folha de contato. Procure gráfico que não responde ao
   título, slide confuso, imagem impertinente, sequência que não convence. Se o agente
   não enxerga imagens, diga isso e peça a revisão à pessoa.
6. **Texto.** Rode `python scripts/auditar_texto.py` num arquivo com os títulos e itens
   e corte o vocabulário vazio apontado ([escrita clara](references/escrita-clara.md)).

Para conferir uma apresentação existente, pule para o passo 4 com o arquivo recebido.

## Regras

- **Pisos não descem:** título 32 pt, corpo 22 pt, célula 18 pt, rótulo e fonte 14 pt.
  Fonte pequena faz o público desistir de ler; os pisos estão em [legibilidade](references/legibilidade.md).
- **Densidade pelo perfil:** no perfil `gestores`, até 3 itens e 25 palavras visíveis por
  slide. Slide cheio vira leitura e compete com quem fala.
- **Número tem fonte e origem.** Valor vem de script ou de fonte oficial com data; a
  linha de fonte aparece no slide e nas notas. O montador recusa número, gráfico,
  tabela e imagem sem fonte.
- **Marca só do arquivo oficial.** Não desenhe, recorte, recolora ou gere marca, brasão
  ou selo. Sem confirmação de identidade, modo neutro.
- **Acessibilidade:** texto alternativo em toda imagem (o dos gráficos sai dos dados),
  contraste de 4,5:1 no texto, cor nunca como único sinal.
- **Nada inventado:** nenhuma imagem gerada por IA para representar fato, pessoa, obra
  ou documento; nenhuma citação, norma ou número de memória.

## Entrega e revisão humana

Entregue o `.pptx` editável, o PDF da conferência e o JSON do verificador. Informe:
perfil, menor fonte medida, se a renderização foi verificada, quem olhou a folha de
contato e o que ficou pendente (identidade, fonte de algum número, revisão de
conteúdo). A apresentação é minuta para revisão de quem vai apresentar e da chefia; o
uso de inteligência artificial é declarado nas propriedades do arquivo e, conforme a
orientação do órgão, nas notas da capa.

## Exemplos e casos de borda

- "Transforme este relatório de 30 páginas em 10 slides": um slide por conclusão, não
  por seção; tabelas viram o número que importa; o resto vai para as notas e o anexo.
- O servidor insiste em 8 tópicos num slide: mostre o erro do montador e proponha dois
  slides ou o perfil `leitura`, se o material for enviado sem apresentador.
- Apresentação recebida com fonte herdada do modelo: só a renderização mostra o tamanho
  real; sem LibreOffice, registre `nao_verificado`.
- O órgão quer a marca do Governo Federal, mas a Rawline não está instalada: o montador
  avisa e usa Calibri; registre a pendência de tipografia.
- Um valor precisa de conta (soma, percentual, variação): calcule por script, não de
  cabeça. Uma soma digitada à mão é o erro mais comum de slide.

## Referências

- [Roteiro e texto](references/roteiro-e-texto.md): contrato, títulos, densidade, notas.
- [Layouts](references/layouts.md): campos do `deck.json` e gráficos.
- [Legibilidade](references/legibilidade.md): pisos, contraste e o que o verificador mede.
- [Identidade institucional](references/identidade-institucional.md), [acessibilidade](references/acessibilidade.md) e [escrita clara](references/escrita-clara.md).
- [Governança](references/governanca-e-dados.md) e [evidência e proveniência](references/evidencia-e-proveniencia.md).
