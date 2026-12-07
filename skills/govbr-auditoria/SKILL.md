---
name: govbr-auditoria
description: "Audita análises, planilhas, painéis e documentos do serviço público, com recálculo independente e checagem das evidências. Não usar para produzir os dados originais (use govbr-dados)."
license: MIT
---

# Auditoria técnica de evidências e produtos

Congele a versão examinada. Uma nota alta não compensa falhas materiais nem
controles não executados.

Como ler as instruções desta skill: **obrigatório** é requisito sem o qual o
parecer não vale; **condicional** aplica-se quando a condição indicada
ocorre; **recomendado** é prática esperada, com desvio justificado no
registro; **a critério do agente** é escolha delegada, sem valor
predefinido. Os detalhes estão nas referências.

## Quando usar

Ao conferir um resultado antes de seu uso em decisão, publicação ou prestação de contas.

## Quando não usar

Para produzir ou corrigir a análise original, use `govbr-dados`. Devolva achados ao produtor e confira a versão corrigida.

Para obter do Portal da Transparência o dado oficial que servirá de base à conferência (despesa, sanção vigente no CEIS ou no CNEP), use `govbr-transparencia`.

## Antes de começar

Leia a [governança](references/governanca-e-dados.md). Com a avaliação do servidor, audite por script local os arquivos anexados ou em pastas, inclusive internos, restritos ou com dado pessoal, sem levar linhas à conversa. Identifique escopo, versão, artefatos, fórmulas, fontes autorizadas e quem produziu. Declare autorrevisão se o mesmo contexto ou a mesma implementação produziu e verificou o resultado. Se faltar evidência indispensável, registre o impedimento.

### Corte: tarefa simples ou produto complexo

**Tarefa simples, checklist mínimo, sem rubrica.** Conferência pontual de
um valor, uma referência, um trecho ou uma tabela. **Obrigatório:** fonte
primária, escopo e versão declarados, valor conferido na origem e registro
do que não foi verificado. Não simule nota nem parecer.

**Produto complexo, rubrica obrigatória.** Parecer completo com perfis,
controles e rubrica quando o produto sustenta decisão, publicação ou
prestação de contas; tem mais de uma métrica central ou mais de um artefato;
envolve dado pessoal ou restrito; ou traz conclusão causal. O corte completo
está em [procedimento e registro](references/procedimento-e-registro.md).

## Fluxo de trabalho

1. Confira arquivos, escopo e completude com `python scripts/manifesto.py verificar PROJETO manifesto.json --exigir-completo`. Confira a declaração de completude contra o contrato da fonte; hash não demonstra cobertura. **Condicional:** se o manifesto declara coleta parcial, verifique sem `--exigir-completo` e exija que o produto delimite o escopo à parte coletada; a flag reprova manifesto parcial por desenho. Se a coleta é incompleta e não declarada, confira a declaração contra o contrato da fonte e bloqueie a afirmação de cobertura integral.
2. Recalcule as métricas centrais por consulta ou implementação independente. Use `python scripts/conciliar.py produtor.csv revisor.csv --tolerancias tolerancias.json`. Justifique cada tolerância. Confronte unidade, período e população antes dos valores.
3. Rastreie fatos, estimativas, hipóteses e recomendações a fontes e métricas; confirme a vigência das normas. `python scripts/verificar_referencias.py referencias.csv --saida PASTA` faz triagem bibliográfica por DOI, e `python scripts/auditar_texto.py texto.md` indica trechos a revisar. Nenhum dos dois julga se uma conclusão decorre da fonte. **Condicional:** sem rede, use `verificar_referencias.py --offline` e confira cada referência pela ferramenta de busca.
4. Abra o produto final conforme o perfil: relatório, todas as páginas; apresentação, todos os slides; painel, filtros, vazio, exportação e teclado. Confira valores, fontes, legibilidade e acessibilidade. Registre os controles não realizados.
5. Registre evidência, gravidade, consequência, correção e reteste por achado. Declare os perfis do produto, preencha as notas por dimensão com evidência e os controles executados, e calcule a decisão com `python scripts/calcular_rubrica.py parecer.json`. Controle omitido é `nao_verificado` e bloqueia o parecer. A CLI completa dos scripts está em [CLI dos scripts](references/cli-dos-scripts.md).

## Regras

- **Obrigatório.** Bloqueie resultado material sem fonte, coleta parcial apresentada como completa, causalidade indevida, cálculo incorreto ou divulgação indevida.
- **Obrigatório.** Um cálculo repetido pelo mesmo código não é confirmação independente.
- **Obrigatório.** A nota orienta encaminhamento. Controles essenciais não verificados impedem considerar o produto apto, qualquer que seja a nota.
- **Obrigatório.** Notas por dimensão só em 0, 0,25, 0,5, 0,75 ou 1, cada uma com evidência. No máximo 20 pontos de peso não aplicáveis; `exatidao_numerica` e `fontes_proveniencia` nunca são não aplicáveis.
- **Recomendado.** Declare os perfis do produto antes de auditar, para que o sistema determine os controles obrigatórios; perfis combinam quando o produto exige.
- **A critério do agente.** Ordem dos controles dentro de um passo e limites de frase e parágrafo da triagem de texto, conforme o gênero do produto.

## Entrega e revisão humana

Entregue versão, escopo, tipo de revisão, perfis, evidências, achados, controles executados, falhos e pendentes, partes comprometidas e encaminhamento. Use “apto para revisão humana” apenas quando os controles aplicáveis tiverem passado e a decisão calculada for essa. A aprovação cabe à autoridade competente.

## Exemplos e casos de borda

- Uma diferença de centavos só é aceitável se a tolerância for compatível com a regra de arredondamento e tiver sido definida antes da comparação.
- Sem amostra autorizada dos dados, delimite o que pôde conferir e mantenha pendente a revisão numérica.
- Um parecer com nota 95 e um controle reprovado é bloqueado, não apto. Um parecer com nota 100 e um controle obrigatório não verificado é bloqueado por verificação insuficiente.

## Referências

- [Rubrica e bloqueios](references/rubrica-e-bloqueios.md): perfis, controles obrigatórios, pesos, faixas de decisão e uso de `calcular_rubrica.py`.
- [Procedimento e registro](references/procedimento-e-registro.md): protocolo completo, corte simples/complexo e formato de cada achado. Leia antes de auditar um produto complexo.
- [CLI dos scripts](references/cli-dos-scripts.md): comandos de `manifesto.py`, `conciliar.py`, `verificar_referencias.py`, `auditar_texto.py` e `calcular_rubrica.py`.
- [Casos de homologação](references/casos-de-homologacao.md): cenários para testar as skills antes do uso institucional.
- [Semântica de despesa](references/semantica-despesa.md): estágios, emendas, transferências, sanções e coleta parcial, para recalcular sem somar o que não se soma.
- [Proveniência](references/evidencia-e-proveniencia.md) e [governança](references/governanca-e-dados.md). Para examinar arquivo com dado pessoal, `scripts/minimizar.py` grava cópia minimizada; comandos em [CLI dos scripts](references/cli-dos-scripts.md).
