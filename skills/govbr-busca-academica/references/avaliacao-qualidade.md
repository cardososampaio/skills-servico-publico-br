# Seleção de instrumentos de avaliação da qualidade

Os instrumentos abaixo são referenciados pelo nome e resumidos em checklist mínimo com palavras próprias. Não reproduza os instrumentos integralmente: consulte a fonte oficial para os itens completos e respeite suas licenças. Não crie pontuação comum única nem converta checklists diferentes em uma mesma escala.

## Escolha pelo desenho

| Desenho do estudo | Instrumento | Checklist mínimo a registrar |
|---|---|---|
| Ensaio randomizado | CASP ensaio clínico | Randomização e sigilo da alocação; cegamento quando aplicável; seguimento e perdas; análise por intenção de tratar; precisão do efeito e aplicabilidade |
| Coorte | CASP coorte | Seleção e comparabilidade dos grupos; medida da exposição; seguimento completo; controle de confundimento; precisão e aplicabilidade |
| Caso-controle | CASP caso-controle | Definição e seleção de casos e controles; comparabilidade; medida da exposição; controle de confundimento |
| Estudo qualitativo | CASP qualitativo | Adequação entre pergunta e abordagem; seleção de participantes ou documentos; coleta e análise; reflexividade; sustentação por evidências; limites contextuais |
| Revisão sistemática de intervenções em saúde | AMSTAR 2 | Protocolo prévio; busca abrangente; seleção e extração duplicadas; avaliação de risco de viés dos incluídos; síntese adequada; viés de publicação |
| Estudo não randomizado de intervenção | ROBINS-I | Confundimento; seleção de participantes; classificação da intervenção; desvios da intervenção; dados faltantes; mensuração do desfecho; seleção dos resultados |
| Revisão sistemática de outros temas | Critérios de `research-quality.md` | Escopo, fontes, seleção, acesso aos textos, síntese e rastreabilidade das conclusões |
| Estudo teórico ou documental | Critérios de `research-quality.md` | Definições, diálogo com a literatura, coerência argumentativa, constituição do corpus, crítica das fontes e limites |

Quando o desenho não tiver instrumento correspondente na tabela, avalie pelos critérios adequados ao desenho em `research-quality.md` e registre qual critério foi usado. Não imponha critérios clínicos a estudos qualitativos, teóricos ou documentais.

## GRADE: certeza por desfecho, não por estudo

GRADE avalia a certeza da evidência **por desfecho**, considerando risco de viés, inconsistência, imprecisão, evidência indireta e viés de publicação. Não é um instrumento de avaliação de estudo individual e não gera nota do estudo. Registre a certeza por desfecho quando a pergunta e o corpus permitirem; sem desfechos comparáveis, não aplique GRADE.

## Campo quality_appraisal

Na matriz de evidências (`matriz_evidencias.csv`), o campo `quality_appraisal` guarda o julgamento por desenho, em texto livre. Exemplos:

- `CASP-coorte: seleção adequada; seguimento incompleto (20% de perdas); confundimento parcialmente controlado`
- `AMSTAR 2: sem protocolo prévio; busca e seleção adequadas; síntese sem avaliação de viés de publicação`
- `nao_avaliado: só resumo disponível`

No modo aprofundado, todo registro `included` tem `quality_appraisal` preenchido ou `nao_avaliado` declarado com o motivo. A auditoria da entrega (`audit_delivery.py`) reprova incluído sem avaliação ou com `nao_avaliado` sem motivo. Avaliação por resumo é preliminar: aponte quais documentos precisam de leitura integral.

## O que não fazer

- Não some itens de checklist em nota única nem compare notas entre instrumentos diferentes.
- Não use contagem de citações, fator de impacto ou prestígio do periódico como qualidade.
- Não classifique como baixa qualidade um estudo só porque o desenho não é experimental: a adequação ao desenho e à pergunta decide.
- Não copie os itens integrais dos instrumentos para o relatório: resuma o julgamento e cite a fonte oficial do instrumento.

Fontes oficiais: https://www.gradeworkinggroup.org/ · https://casp-uk.net/casp-tools-checklists/ · https://doi.org/10.1136/bmj.j4008 · https://www.riskofbias.info/
