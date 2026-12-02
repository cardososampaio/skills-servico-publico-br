# Roteiro e texto dos slides

O slide mostra uma ideia; as notas carregam o resto. Quem assiste deve entender cada
slide em poucos segundos, do fundo da sala ou numa tela de reunião virtual.

## Conteúdo

1. Contrato antes do roteiro
2. Títulos que afirmam
3. Como redigir cada slide
4. Densidade por perfil
5. Quando o texto não cabe
6. O que cortar
7. Notas do apresentador

## 1. Contrato antes do roteiro

Antes de escrever slides, registre no campo `contrato` do roteiro:

- **público:** quem assiste (dirigente, comitê, equipe técnica, cidadãos);
- **objetivo:** a decisão ou o entendimento esperado ao final, em uma frase;
- **duração** em minutos e **perfil** (seção 4);
- origem dos números: tabela de métricas, fonte oficial com data, ou nenhum número.

Com o contrato, escreva só os títulos, em sequência. Lidos em ordem, eles devem contar
o argumento inteiro. Se não contam, reorganize antes de montar.

## 2. Títulos que afirmam

O título diz a conclusão do slide, não o assunto.

| Rótulo (evite) | Afirmação (prefira) |
|---|---|
| Execução orçamentária | A execução do custeio caiu 12% em 2025 |
| Resultados | Atendimento médio passou de 20 para 12 dias |
| Próximos passos | Decisões solicitadas à Secretaria-Executiva |

Capa até 12 palavras, abertura de seção até 8, demais títulos até 14.

## 3. Como redigir cada slide

1. **Ideia visível.** O que a plateia precisa entender, no título.
2. **Evidência.** Número, caso, norma ou documento que sustenta a ideia. Número com
   fonte no campo `fonte`; norma pelo número e nome curto: "Lei 13.709/2018 (LGPD)".
3. **Limite.** Se a afirmação tem condição, recorte ou incerteza, diga no slide ou nas notas.
4. **Notas.** O que será dito em voz alta, com tempo estimado.

Comece pelo concreto: uma data, um valor com fonte, uma decisão, um documento.

## 4. Densidade por perfil

O perfil fica em `contrato.perfil`. O montador conta e recusa o que passar do limite.
Palavras visíveis não incluem título, linha de fonte e rodapé.

| Perfil | Uso | Itens por lista | Palavras visíveis | Palavras por item |
|---|---|---|---|---|
| `gestores` (padrão) | reunião com dirigentes, comitê, decisão | até 3 | até 25 | até 15 |
| `tecnico` | equipe técnica, oficina, grupo de trabalho | até 4 | até 40 | até 18 |
| `palestra` | evento, auditório, público amplo | até 3 | até 20 | até 12 |
| `leitura` | material enviado para leitura sem apresentador | até 5 | até 60 | até 20 |

Duração de referência: cerca de um slide por minuto de fala, sem contar capa e seções.

## 5. Quando o texto não cabe

Na ordem: corte texto; leve detalhe para as notas; troque o layout; divida o slide.
Nunca reduza a fonte abaixo do piso: os pisos não descem (ver [legibilidade](legibilidade.md)).
Se dois itens têm o mesmo peso e não cabem juntos, divida o slide.

Se a pessoa forneceu o texto e pediu que fosse usado sem alteração, não reescreva:
mostre o que não cabe e proponha a divisão. Ela decide.

## 6. O que cortar

Aplique [escrita clara](escrita-clara.md). Em slides, corte em especial:

- frase que anuncia o slide em vez de dizer algo ("Vamos apresentar a seguir...");
- adjetivo que não pode ser demonstrado (robusto, inovador, estratégico);
- "não apenas X, mas também Y" sem diferença real entre X e Y;
- gerúndio de conclusão ("garantindo", "promovendo", "contribuindo para");
- emoji, caixa alta usada como grito, exclamação;
- tópico que repete o título com outras palavras.

## 7. Notas do apresentador

Campo `notas` de cada slide. Comece pelo tempo ("2 min."), diga o que fazer (mostrar,
perguntar, ler a norma) e acrescente o que saiu do slide: detalhe, ressalva, cálculo e
referência completa. A linha de fonte do slide é copiada para as notas.
