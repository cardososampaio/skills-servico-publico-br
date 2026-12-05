---
name: govbr-busca-academica
description: "Busca, verifica e sintetiza estudos científicos para políticas públicas, incluindo produção brasileira e internacional. Não usar para pesquisa geral na internet (use govbr-pesquisa-profunda)."
license: MIT
metadata:
  versao: "2.0.0"
---

# Evidências científicas para políticas públicas

Uma referência recuperada é uma candidata; a evidência depende do que foi lido e da adequação do estudo à pergunta.

## Quando usar

Para localizar artigos, revisar literatura, investigar controvérsias e reunir evidências para formulação, implementação, monitoramento ou avaliação.

## Quando não usar

Para pesquisa factual, institucional ou normativa sem corpus científico, use `govbr-pesquisa-profunda`. Use `govbr-dados` para estimativas próprias.

## Antes de começar

Leia a [governança](references/governanca-e-dados.md). Defina pergunta, público, recorte, idiomas, critérios, bases e orçamento. Use o modo simples para levantamento focal; no aprofundado, pilote consultas e explicite as escolhas que alteram o corpus. Revisão sistemática ou de escopo exige protocolo próprio.

### Nível de conferência

- **Consulta simples** (encontrar artigos, listar referências): execute as fontes do plano, registre a rota real e entregue com limites declarados. Não peça aprovação para cada base consultada nem para ampliar termos quando a primeira recuperação for escassa.
- **Trabalho profissional** (estado da arte, revisão aprofundada): pilote com sementes conhecidas, tria e anote o corpus, avalie a qualidade dos incluídos e entregue como minuta. A revisão humana é da síntese, não de cada consulta.
- **Tarefa de risco elevado** (síntese que sustenta decisão, afirmação de efeito ou recomendação de política): revisão humana antes de concluir; declare nível de leitura e não apresente resumo como texto integral.

Decisões reversíveis e de baixo risco, como ampliar termos, trocar a ordem das fontes complementares ou incluir um idioma pertinente, não dependem de aprovação constante: decida, registre no manifesto e siga. Onde houver bifurcação real, decida por condição, ação, verificação e alternativa em caso de falha. Por exemplo, se a SciELO recusar a busca, registre o bloqueio, recupere os periódicos listados pelo OpenAlex como rota indireta e, sem ela, declare a entrega parcial.

## Fluxo de trabalho

1. Adapte [o plano](assets/search-plan.json) e confira a [sintaxe das fontes](references/sources-and-queries.md). Comece por OpenAlex, SciELO e DOAJ; complemente com Crossref, Semantic Scholar e bases setoriais conforme a pergunta. Busque em português e nos demais idiomas pertinentes; tema brasileiro, idioma, afiliação e periódico são critérios distintos.
2. Em ambiente autorizado com rede, execute `python scripts/academic_search.py search --plan plano.json --out resultados`. Use `doctor` para diagnóstico e `--resume` com o mesmo plano. Sem rede no script, consulte pelas ferramentas habilitadas ou use exportação autorizada, normalize os registros conforme `assets/record-example.json` e use `import` e `merge` conforme [a operação](references/operations.md). Registre a rota real; não cole chaves na conversa. Use credenciais somente pelo mecanismo aprovado.
3. Consolide DOI, títulos e versões conservadoramente. Preserve fontes, erros, paginação, registros excluídos e motivos. Identifique SciELO direta, indireta pelo OpenAlex ou indisponível; bloqueio nunca equivale a zero resultados.
4. Confirme identidade, autoria, veículo, data e versão na fonte canônica. `python scripts/preparar_verificacao.py resultados/registros.json --saida verificacao` prepara a triagem. Para registros com DOI, execute `python scripts/verificar_referencias.py verificacao/referencias_doi.csv --saida verificacao`; `--offline` só verifica a forma. Confira registros sem DOI e divergências manualmente.
5. Registre nível efetivo de leitura e localização. No modo aprofundado, siga [o roteiro](references/deep-review.md); extraia desenho, população, comparador, desfechos, resultados e limites. Avalie a qualidade de cada incluído conforme [avaliação da qualidade](references/avaliacao-qualidade.md) e preencha `quality_appraisal` na matriz, ou declare `nao_avaliado` com o motivo. Sintetize divergências por definição, contexto, implementação, desenho, risco de viés e incerteza; não combine estimativas incompatíveis. Encerre conforme [regras e modos](references/regras-e-modos.md#encerramento-e-oferta-de-pdfs): o piloto só é aceito quando recupera as sementes conhecidas, e a busca encerrada por indisponibilidade de bases ou esgotamento de recursos é parcial quando a cobertura ficar comprometida.

## Regras

- Priorize artigos e revisões; use congressos, capítulos e preprints quando a pergunta justificar, identificando cada tipo. BDTD apenas sob pedido. Avaliações e relatórios oficiais podem compor uma trilha de literatura cinzenta, separada dos artigos; registre método, autoria institucional e versão.
- Não use contagem de citações como qualidade. Use CASP conforme desenho, AMSTAR 2 para revisões de intervenções em saúde e ROBINS-I para estudos não randomizados de intervenções quando cabível. GRADE trata certeza por desfecho; PRISMA é guia de relato. Não imponha critérios clínicos a estudos qualitativos ou documentais. Não crie pontuação comum única a partir dos instrumentos: o julgamento por desenho fica em `quality_appraisal` na matriz de evidências.
- Não contorne bloqueios, paywalls ou autenticação. Um DOI que resolve não comprova a afirmação atribuída. Não complete metadados pela memória nem confunda resumo com texto integral.
- Não consulte bases pagas nem use credencial institucional ou pessoal de serviço pago. O Portal de Periódicos CAPES não é consultado pelos scripts; registros obtidos nele pelo usuário podem ser importados, com procedência declarada.

## Entrega e revisão humana

Entregue pergunta, método, síntese, limitações, matriz de evidências quando pertinente, manifesto e exportações CSV, BibTeX, JSON e CSL JSON conforme capacidade. Declare bases inacessíveis, desvios e nível de leitura. A auditoria da entrega (`audit_delivery.py`) confere só a estrutura dos arquivos e não substitui `govbr-auditoria`. Encaminhe a minuta para revisão; confirme antes de baixar PDFs em lote.

## Exemplos e casos de borda

- Estudos discordam sobre a efetividade de uma intervenção: verifique comparadores, desfechos, população, desenho e precisão antes de interpretar a divergência.
- Um DOI válido retorna título diferente: sinalize a divergência e confira na editora; não cite até resolver.
- Sem acesso à SciELO, declare a recuperação indireta se ela ocorrer; não anuncie cobertura equivalente.

## Referências

- [Regras, modos e encerramento](references/regras-e-modos.md): texto integral das regras permanentes, dos modos simples e aprofundado (extensão do relatório, top 20, figuras), do estilo ABNT ou APA, da BDTD e da oferta de PDFs. Leia antes de iniciar uma busca.
- [Avaliação da qualidade](references/avaliacao-qualidade.md): seleção de instrumentos por desenho (CASP, AMSTAR 2, ROBINS-I, GRADE) e o campo `quality_appraisal` da matriz.
- [Qualidade de pesquisa](references/research-quality.md), [fontes](references/sources-and-queries.md) e [operação](references/operations.md).
- Instrumentos: https://www.gradeworkinggroup.org/ · https://casp-uk.net/casp-tools-checklists/ · https://doi.org/10.1136/bmj.j4008 · https://www.prisma-statement.org/ · https://www.riskofbias.info/
- Evidência para políticas: https://www.3ieimpact.org/ · https://campbellcollaboration.org/ · https://eppi.ioe.ac.uk/
- Origem: https://github.com/cardososampaio/rcs-skills-academicas/tree/main/skills/busca-academica
