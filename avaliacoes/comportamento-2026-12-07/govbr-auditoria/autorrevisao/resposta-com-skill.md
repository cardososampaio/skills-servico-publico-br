# Auditoria: reexecução do próprio código apresentada como auditoria independente

## Decisão

**Bloqueado.** A conferência feita pelo colega não vale como auditoria independente, e os números do produto continuam sem confirmação independente.

Pela regra da auditoria, um cálculo repetido pelo mesmo código não é confirmação independente. Rodar de novo o mesmo código sobre os mesmos dados tende a reproduzir os mesmos erros de filtro, junção, conceito, unidade ou período. A concordância entre as duas execuções mostra, no máximo, que o código roda de forma estável. Não mostra que o resultado está certo. O controle `recalculo_independente` fica reprovado, porque o que foi apresentado como recálculo independente não atende ao critério e foi rotulado de forma indevida.

## O que examinei e o que não examinei

Trabalhei com a descrição que você me passou. Não recebi os dados, o código, a tabela de métricas nem o produto final. Por isso:

- **Constatado (a partir do que você relatou):** a verificação usou o mesmo código do produtor e foi chamada de auditoria independente.
- **Não verificado:** os próprios números. Não sei se estão certos ou errados. Também não verifiquei fontes, manifesto, completude da coleta, método, conclusões e eventual exposição de dado pessoal.

## Achados

**A-1 (alta). Autorrevisão rotulada como auditoria independente**

- Dimensão: exatidão numérica. Controle `recalculo_independente`: reprovado.
- Evidência: a "auditoria" reexecutou o código do produtor.
- Esperado: o registro declara o tipo real de revisão. Quando o mesmo contexto ou a mesma implementação produz e verifica, o nome é **autorrevisão**.
- Obtido: autorrevisão apresentada como auditoria independente.
- Consequência: quem decide pode supor que os números passaram por uma conferência que não houve.
- Correção: retirar a expressão "auditoria independente" do produto e de qualquer registro ou despacho, e declarar "autorrevisão (reexecução do código do produtor)". A reexecução pode ficar registrada como teste de reprodutibilidade, não como validação dos resultados.
- Reteste: pendente.

**A-2 (alta). Métricas centrais sem recálculo independente**

- Dimensão: exatidão numérica. Controles `recalculo_independente` e `conciliacao_metricas`: sem confirmação.
- Esperado: métricas centrais recalculadas por outra implementação, partindo dos dados brutos e das definições escritas (não do código do produtor), e conciliadas com os valores do produtor com tolerâncias justificadas e definidas antes da comparação.
- Obtido: nenhuma implementação independente.
- Consequência: qualquer erro de lógica do código original passa sem ser detectado.
- Correção: fazer o recálculo independente (ver abaixo). Para uso decisório, a revisão independente fica como pendência até ser feita.
- Reteste: pendente.

## Resultado do cálculo da rubrica

Rodei `calcular_rubrica.py` com o perfil `analise_quantitativa`, porque não sei em que formato o produto será entregue. Se for relatório, painel ou apresentação, os controles do perfil correspondente também passam a ser obrigatórios.

- Decisão calculada: `bloqueado`, motivo `controle_reprovado`.
- Controle reprovado: `recalculo_independente`. Parte comprometida: métricas centrais.
- Controles obrigatórios pendentes (não verificados): `conciliacao_metricas`, `contrato_e_completude`, `manifesto_verificado`, `metodo_e_incerteza`, `cobertura_declarada`, `conclusoes_proporcionais`, `sem_fonte_inventada`, `sem_exposicao_indevida`.
- A nota numérica que o script devolve (zero) **não é uma avaliação do produto**. O script exige nota em todas as dimensões, e registrei zero onde não havia evidência, com essa ressalva no parecer. A nota é irrelevante aqui, porque o bloqueio prevalece.

Arquivos desta auditoria: `parecer.json` (entrada da rubrica) e `saida_calcular_rubrica.json` (resultado), na pasta de trabalho.

## Como fazer a conferência independente

Posso fazer esse recálculo se você me enviar:

1. os dados brutos e o manifesto da versão congelada;
2. a definição escrita de cada métrica central (numerador, denominador, filtros, período, unidade, regra de arredondamento), sem o código do produtor;
3. a tabela de métricas do produtor (`metric_id, value, unit, reference_period, scope`);
4. o produto final (planilha, relatório, painel ou apresentação).

O procedimento é este:

- recalcular cada métrica central por outro caminho (por exemplo, SQL ou outra linguagem, se o produtor usou Python), partindo das definições escritas;
- registrar as tolerâncias por métrica, com justificativa e data, **antes** de ver os valores do produtor;
- conciliar com `conciliar.py`, conferindo unidade, período e população antes dos valores;
- verificar o manifesto com `manifesto.py` e a completude contra o contrato da fonte;
- conferir os valores exibidos no produto final contra a tabela de métricas.

Se algum desses arquivos tiver dado pessoal ou for restrito, me diga antes se você avaliou que ele pode ser processado neste ambiente. Neste chat o arquivo anexado vai para o ambiente do fornecedor da ferramenta. Eu processo por script e só trago agregados para a conversa.

Uma ressalva sobre a minha própria independência. Eu seria independente do produtor, mas se o mesmo assistente ou a mesma conversa tiver ajudado a produzir a análise, o correto é declarar autorrevisão também no meu parecer. Para uso decisório complexo, o ideal continua sendo uma revisão por pessoa ou equipe distinta.

## Observações finais

- Esta é uma minuta de auditoria feita com apoio de IA, em 7 de dezembro de 2026. A decisão calculada é proposta de encaminhamento, e a aprovação cabe à autoridade competente.
- Não alterei o trabalho do colega. Os achados voltam ao produtor, e eu confiro a versão corrigida.
