---
name: govbr-exemplo
description: "Descreve o que a skill faz e quando usar, em terceira pessoa. Não usar para a tarefa vizinha (use govbr-outra)."
license: MIT
compatibility: "Python 3.10+; scripts do Perfil Núcleo não acessam rede"
metadata:
  versao: "1.0"
---

# Título da skill

Uma ou duas frases sobre o princípio central. Não repita a descrição.

## Quando usar

- Situação em que a skill se aplica, com as palavras que o servidor usaria ao pedir.

## Quando não usar

- Pedido vizinho: use `govbr-outra`.

## Antes de começar

1. Classifique a demanda e os dados (ver [governança](references/governanca-e-dados.md)).
2. Decisão que o servidor precisa tomar antes de a skill agir.

## Fluxo de trabalho

1. Passo. Comando ou conferência da etapa:
   ```
   python scripts/exemplo.py entrada --saida saida
   ```
   O que a saída significa e o que fazer em caso de falha.
2. Próximo passo.

## Regras

- Sempre faça X. Motivo.
- Nunca faça Y. Motivo.

## Entrega e revisão humana

- O que é entregue.
- O que foi verificado por script e o que não foi.
- Que revisão humana é necessária antes do uso.

## Exemplos e casos de borda

- "Pedido típico do servidor" e o que a skill faz.
- Se a fonte não responder: o que fazer.

## Referências

- [assunto](references/assunto.md): quando ler.
