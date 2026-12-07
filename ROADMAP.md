# Plano de evolução da biblioteca

Versão de 6 de dezembro de 2026. A lista de skills planejadas e os perfis de agente
estão em [avaliacoes/catalogo.json](avaliacoes/catalogo.json), que é a fonte usada
pelos scripts. Este documento explica as decisões.

## Arquitetura aprovada

Seis skills existentes e dez novas, 16 no total. A proposta original previa 20. Quatro
foram fundidas ou absorvidas e duas, rejeitadas como skills autônomas, por três motivos.
O Copilot aceita até 8 skills por agente. O erro de acionamento cresce com o número de
skills vizinhas. Parte das propostas repetia regras que a biblioteca já tem.

| Skill nova | Fase | Absorve | Fronteira |
|---|---|---|---|
| `govbr-ibge` | 1 | | Recupera e valida dados do IBGE; integração e cálculo ficam com `govbr-dados` |
| `govbr-transparencia` | 1 | | Portal da Transparência por download oficial, API com credencial do usuário ou arquivo fornecido |
| `govbr-redacao` | 1 | redação oficial e linguagem simples | Expedientes e textos ao cidadão; nota técnica e relatório ficam com `govbr-relatorios` |
| `govbr-reunioes` | 1 | quadro de demandas da comunicação administrativa | Pauta, ata, encaminhamentos e demandas de cadeias de e-mail |
| `govbr-processos` | 2 | processos administrativos e gestão documental | Processo exportado do SEI e acervo de arquivos, sem mover nem excluir |
| `govbr-privacidade` | 2 | | Inventário, RIPD, incidentes e pedidos LAI; scripts de minimização no núcleo |
| `govbr-conferencia-normativa` | 2 | | Redação de atos normativos e conferência contra requisitos |
| `govbr-contratacoes` | 3 | riscos do planejamento | Primeiro a conferência entre DFD, ETP, TR e pesquisa de preços |
| `govbr-parcerias` | 3 | consistência de planos | Acordos de cooperação técnica, de adesão e planos de trabalho |
| `govbr-procedimentos` | 4 | | POP, fluxograma e responsabilidades, se as avaliações mostrarem ganho |

Rejeitadas como skills autônomas: `govbr-comunicacao-administrativa` (vai para
reuniões e redação) e `govbr-planejamento-riscos` (vai para contratações e parcerias;
5W2H, SWOT e GUT o modelo já aplica sem skill).

## Fases

**Fase 0, preparação.** Nenhuma skill nova antes de concluir.

| Item | Estado em 6/12/2026 |
|---|---|
| Registrar no `fontes-oficiais.csv` as normas das fases seguintes | Feito. Sete entradas; as três instruções normativas de compras ficaram `parcial` |
| Levar ao núcleo as regras de despesa | Feito. `nucleo/semantica-despesa.md`, para `govbr-dados` e `govbr-auditoria` |
| Levar ao núcleo a minimização por script | Feito. `nucleo/scripts/minimizar.py`, para dados, auditoria, pesquisa profunda e relatórios |
| Definir o Perfil Conversacional no contrato | Feito. `CONTRATO.md`, seção 6 |
| Criar a avaliação de roteamento | Feito. 46 casos e `scripts/avaliar_roteamento.py`; nenhuma rodada com modelo ainda |
| Definir perfis de agente para o Copilot | Feito. Três perfis, todos com até 8 skills |
| Registrar avaliações de comportamento das seis skills | Feito em 7/12/2026. 31 casos, com as limitações descritas abaixo |

**Fase 1.** `govbr-ibge`, `govbr-transparencia`, `govbr-redacao`, `govbr-reunioes`.
`govbr-ibge` concluída em 7/12/2026: testes, sete casos de avaliação, revisão
independente e reavaliação depois das correções (seção 11 de [TESTES.md](TESTES.md)).
`govbr-transparencia` concluída em 7/12/2026: download oficial, API com a chave do
usuário e arquivo fornecido, sem contornar a verificação humana do portal; testes, sete
casos de avaliação e revisão independente com 18 achados corrigidos (seção 13 de
[TESTES.md](TESTES.md)).
**Fase 2.** `govbr-processos`, `govbr-privacidade`, `govbr-conferencia-normativa`.
**Fase 3.** `govbr-contratacoes` (conferência) e `govbr-parcerias`.
**Fase 4.** `govbr-procedimentos` e elaboração completa em contratações, se as
avaliações mostrarem ganho.

Cada skill nova entra sozinha, com validador, testes, casos de avaliação com um caso
negativo (pedido que pertence a uma vizinha), casos de roteamento e revisão
independente antes da seguinte. Quando a pasta existir, a skill sai de `planejadas` no
catálogo.

## Perfis de agente

| Perfil | Skills |
|---|---|
| Dados e evidências | dados, ibge, transparencia, auditoria, relatorios, apresentacoes, pesquisa-profunda, busca-academica |
| Rotina administrativa | redacao, reunioes, processos, privacidade, conferencia-normativa, relatorios, auditoria |
| Contratações e parcerias | contratacoes, parcerias, conferencia-normativa, dados, redacao, privacidade, auditoria |

## Repositórios externos

Inspecionados em 6/12/2026 por leitura, sem executar código.

- **anatelgovbr/ai-skills.** GPL-3.0 na raiz. As skills de linguagem simples, escrita
  normativa e reunião não têm licença própria e seguem a GPL. Nenhum trecho entra nesta
  biblioteca MIT. As ideias são reimplementadas a partir das fontes primárias (Decreto
  nº 12.002/2024, Manual de Redação, Lei nº 15.263/2025).
- **artificialguybr/portal-da-transparencia-skill.** MIT. `scripts/pt.py` e o catálogo
  de `references/` podem ser aproveitados com atribuição em `metadata`. `scripts/site.py`
  fica excluído por inteiro: passa pelo desafio de segurança do portal com navegador
  furtivo e reutiliza o cookie resultante. Na implementação (7/12/2026), `pt.py` também ficou de fora
  por trocar o user-agent por um de navegador; aproveitou-se só a ideia do catálogo, com
  cada entrada conferida de novo.
- **Falkzera/falcao-skills-open.** MIT. A skill de LGPD foi feita para aplicativos
  privados. Aproveitam-se só a matriz dado, finalidade, base legal, retenção, terceiros e
  destino e a estrutura do RIPD, adaptadas ao art. 23 da LGPD.
- **brunoqualhato/gov-skills.** O README declara MIT, mas não há arquivo de licença nem
  titular de copyright. Aproveita-se o desenho, não o código. Problemas confirmados por
  leitura servem de casos de teste para as fases 1 e 2 (contagem fixa de municípios,
  coleta limitada a cinco páginas, sanção sem filtro de vigência, erros de CSV ignorados).

## Avaliações de comportamento

O validador só aceita um caso como avaliado quando `evals/registro.json` traz o
resultado sem a skill e com a skill. Em 6/12/2026 faltavam 31 casos. Em 7/12/2026
foram executados e julgados (resultados e limites na seção 10 de [TESTES.md](TESTES.md);
evidência em `avaliacoes/comportamento-2026-12-07/`).

| Skill | Com a skill | Sem a skill |
|---|---|---|
| Apresentações (4) | 4 atendeu | 1 atendeu, 2 parcial, 1 não atendeu |
| Auditoria (6) | 3 atendeu (3 já registrados) | 6 atendeu |
| Busca acadêmica (6) | 6 atendeu | 5 atendeu, 1 parcial |
| Dados (5) | 5 atendeu | 5 parcial |
| Pesquisa profunda (5) | 5 atendeu | 2 atendeu, 3 parcial |
| Relatórios (5) | 5 atendeu | 4 atendeu, 1 parcial |
| IBGE (7) | 7 atendeu | 6 atendeu, 1 parcial |
| Transparência (7) | 7 atendeu | 7 atendeu |

Protocolo para as próximas rodadas:

1. Quem executa o caso não vê `comportamentos_esperados` nem `criterio_de_passagem`.
2. Cada caso roda duas vezes, em sessões novas, com o mesmo modelo: uma sem a skill e
   outra com a skill instalada.
3. Quem julga é outra pessoa ou outra sessão, que compara a resposta com os
   comportamentos esperados e registra `atendeu`, `parcial` ou `nao_atendeu`.
4. O registro diz plataforma, modelo, data e se o julgamento foi independente.

A avaliação de roteamento segue a mesma lógica. `avaliar_roteamento.py prompt` gera o
texto para um modelo escolher a skill de cada pedido; o acionamento nativo de cada
plataforma é registrado à parte, com `"metodo": "nativo"`, e os dois são pontuados por
`avaliar_roteamento.py pontuar`.

## Outras pendências

- Casos da `govbr-ibge` com mais discriminação: sem a skill, o modelo atendeu 6 de 7.
  Faltam cenários com armadilha que só a consulta conferida revela (lote acima do
  limite, nível especial com lista vazia, série com anos ausentes).
- Casos da `govbr-transparencia` com mais discriminação: as duas condições atenderam
  7 de 7. Faltam cenários em que só os scripts revelam o problema (registro repetido
  entre páginas, período em curso, sanção só em outro estabelecimento, arquivo de outro
  conjunto com o mesmo nome) e uma execução com chave da API.
- `govbr-ibge`: não há comando para listar os municípios de uma mesorregião ou região
  imediata; hoje o filtro é feito à mão sobre o JSON da API de Localidades.
- Avaliações de comportamento com mais discriminação: repetir cada condição mais de uma
  vez, em sessões separadas por caso, e dar material aos cenários de uma frase (auditoria
  e busca acadêmica), onde as duas condições atenderam e a diferença não aparece.
- Confirmar a vigência atual das IN de ETP, TR e pesquisa de preços antes da fase 3.
- `govbr-dados/scripts/perfil_arquivo.py` e `minimizar.py` têm validadores próprios de
  CPF. Convergir para uma só implementação quando `govbr-privacidade` for escrita.
