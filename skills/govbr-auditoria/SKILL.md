---
name: govbr-auditoria
description: "Audita análises, planilhas, painéis e documentos do serviço público, com recálculo independente e checagem das evidências. Não usar para produzir os dados originais (use govbr-dados)."
license: MIT
---

# Auditoria técnica de evidências e produtos

Congele a versão examinada. Uma nota alta não compensa falhas materiais.

## Quando usar

Ao conferir um resultado antes de seu uso em decisão, publicação ou prestação de contas.

## Quando não usar

Para produzir ou corrigir a análise original, use `govbr-dados`. Devolva achados ao produtor e confira a versão corrigida.

## Antes de começar

Leia a [governança](references/governanca-e-dados.md). Com a avaliação do servidor, audite por script local os arquivos anexados ou em pastas, inclusive internos, restritos ou com dado pessoal, sem levar linhas à conversa. Identifique escopo, versão, artefatos, fórmulas, fontes autorizadas e quem produziu. Declare autorrevisão se o mesmo contexto ou a mesma implementação produziu e verificou o resultado. Se faltar evidência indispensável, registre o impedimento.

## Fluxo de trabalho

1. Confira arquivos, escopo e completude com `python scripts/manifesto.py verificar PROJETO manifesto.json --exigir-completo`. Confira a declaração de completude contra o contrato da fonte; hash não demonstra cobertura.
2. Recalcule as métricas centrais por consulta ou implementação independente. Use `python scripts/conciliar.py produtor.csv revisor.csv --tolerancias tolerancias.json`. Justifique cada tolerância. Confronte unidade, período e população antes dos valores.
3. Rastreie fatos, estimativas, hipóteses e recomendações a fontes e métricas; confirme a vigência das normas. `verificar_referencias.py` faz triagem bibliográfica, e `auditar_texto.py` indica trechos a revisar. Nenhum dos dois julga se uma conclusão decorre da fonte.
4. Abra o produto final. Confira valores, fontes, legibilidade e acessibilidade; em painéis teste filtros, vazio, exportação e teclado. Registre os controles não realizados.
5. Registre evidência, gravidade, consequência, correção e reteste por achado. Use [a rubrica](references/rubrica-e-bloqueios.md) para encaminhar produtos complexos.

## Regras

- Bloqueie resultado material sem fonte, coleta parcial apresentada como completa, causalidade indevida, cálculo incorreto ou divulgação indevida.
- Um cálculo repetido pelo mesmo código não é confirmação independente.
- A nota orienta encaminhamento. Controles essenciais não verificados impedem considerar o produto apto.

## Entrega e revisão humana

Entregue versão, escopo, tipo de revisão, evidências, achados e encaminhamento. Use “apto para revisão humana” apenas quando os controles aplicáveis tiverem passado. A aprovação cabe à autoridade competente.

## Exemplos e casos de borda

- Uma diferença de centavos só é aceitável se a tolerância for compatível com a regra de arredondamento e tiver sido definida antes da comparação.
- Sem amostra autorizada dos dados, delimite o que pôde conferir e mantenha pendente a revisão numérica.

## Referências

- [Rubrica e bloqueios](references/rubrica-e-bloqueios.md): pesos, faixas de decisão e uso de `calcular_rubrica.py`.
- [Procedimento e registro](references/procedimento-e-registro.md): protocolo completo e formato de cada achado. Leia antes de auditar um produto complexo.
- [Casos de homologação](references/casos-de-homologacao.md): cenários para testar as skills antes do uso institucional.
- [Proveniência](references/evidencia-e-proveniencia.md) e [governança](references/governanca-e-dados.md).
