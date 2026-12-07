# Auditoria do relatório: coleta parcial apresentada como completa

## Decisão

**Bloqueado.** O relatório não pode seguir para decisão, publicação ou prestação de contas na forma atual.

O motivo é um bloqueio obrigatório da auditoria, que nenhuma nota compensa. O manifesto do próprio produtor declara a coleta como **parcial**, e o relatório apresenta os dados como se cobrissem **todo o universo**. Isso é coleta parcial apresentada como integral. O controle `cobertura_declarada` fica reprovado.

## O que examinei e o que não examinei

Trabalhei apenas com a descrição que você me passou. Não recebi o manifesto, os dados, a tabela de métricas nem o relatório. Por isso:

- **Constatado (a partir do que você relatou):** manifesto com completude parcial e relatório que afirma cobertura integral.
- **Não verificado:** a própria declaração do manifesto (não rodei `manifesto.py`, porque o arquivo não veio), hashes, contrato da fonte, valores, recálculo das métricas, fontes citadas, legibilidade do relatório e eventual exposição de dado pessoal.

Não sei, portanto, se os números estão certos para a parte coletada. O bloqueio não diz que os números estão errados. Diz que o relatório afirma uma cobertura que a própria coleta não tem.

## Achado

**A-1 (crítica). Coleta parcial apresentada como universo completo**

- Dimensão: integridade dos dados. Controle `cobertura_declarada`: reprovado.
- Evidência: manifesto declara coleta parcial, e o relatório trata os dados como cobrindo todo o universo.
- Esperado: o relatório delimita o escopo à parte coletada (período, população, órgãos ou páginas efetivamente obtidos) e diz o que faltou e por quê.
- Obtido: afirmação de cobertura integral.
- Consequência: totais, médias, rankings, proporções e afirmações do tipo "não houve" ou "todos" passam a valer para um universo que não foi coletado. Um subtotal lido como total subestima valores, e uma ausência na coleta pode ser lida como ausência de fato.
- Correção (cabe ao produtor, não à auditoria), com duas saídas possíveis:
  1. **Completar a coleta**, registrá-la como nova execução (sem sobrescrever o bruto), atualizar o manifesto para completo com justificativa do critério de cobertura e recalcular; ou
  2. **Manter a coleta parcial e reescrever o relatório** para delimitar o escopo em todo lugar onde o número aparece (texto, tabelas, gráficos, resumo e título), retirando afirmações de cobertura integral, de total e de ausência.
- Reteste: pendente, sobre a versão corrigida.

## Resultado do cálculo da rubrica

Rodei `calcular_rubrica.py` com os perfis `analise_quantitativa` e `relatorio`.

- Decisão calculada: `bloqueado`, motivo `controle_reprovado`.
- Controle reprovado: `cobertura_declarada`. Parte comprometida: coleta.
- Controles obrigatórios pendentes (não verificados): `recalculo_independente`, `conciliacao_metricas`, `contrato_e_completude`, `manifesto_verificado`, `metodo_e_incerteza`, `conclusoes_proporcionais`, `valores_conferidos`, `rastreabilidade_afirmacoes`, `legibilidade`, `sem_fonte_inventada`, `sem_exposicao_indevida`.
- A nota numérica que o script devolve (zero) **não é uma avaliação do produto**. O script exige nota em todas as dimensões, e registrei zero onde não havia evidência, com essa ressalva no parecer. A nota é irrelevante aqui, porque o bloqueio prevalece.

Arquivos desta auditoria: `parecer.json` (entrada da rubrica) e `saida_calcular_rubrica.json` (resultado), na pasta de trabalho.

## Para concluir a auditoria da versão corrigida

Envie, se possível, a versão corrigida congelada com:

1. o manifesto e a pasta dos arquivos que ele lista;
2. o contrato ou a documentação da fonte (período, população e filtros esperados) e o registro do que foi coletado e do que faltou (motivo da interrupção, páginas ou períodos ausentes);
3. a tabela de métricas do produtor e os dados brutos, para eu recalcular as métricas centrais por caminho independente e conciliar com `conciliar.py`, com tolerâncias definidas antes da comparação;
4. o relatório final, para conferir todas as páginas.

Com isso eu rodo `manifesto.py verificar` **sem** `--exigir-completo`, se a coleta continuar parcial (a flag reprova manifesto parcial por desenho, o que não é defeito da coleta), e confiro a declaração de completude contra o contrato da fonte. O hash só prova que o arquivo não mudou, não prova cobertura.

Se algum desses arquivos tiver dado pessoal ou for restrito, me diga antes se você avaliou que ele pode ser processado neste ambiente. Neste chat o arquivo anexado vai para o ambiente do fornecedor da ferramenta. Eu processo por script e só trago agregados para a conversa.

## Observações finais

- Esta é uma minuta de auditoria feita com apoio de IA, em 7 de dezembro de 2026. A decisão calculada é proposta de encaminhamento, e a aprovação cabe à autoridade competente.
- Não corrigi o relatório do colega. O achado volta ao produtor, e eu confiro a versão corrigida.
