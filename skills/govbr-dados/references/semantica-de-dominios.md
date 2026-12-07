# Semântica de dados brasileiros por domínio

Erros de interpretação mais comuns em cada área. Leia a seção do domínio da análise.

## Conteúdo

1. Orçamento e finanças
2. Compras públicas
3. Transferências e obras
4. Gestão de pessoas e organizações
5. Saúde
6. Educação, trabalho e assistência
7. Geografia e ambiente
8. Legislativo, controle e justiça

## Orçamento e finanças

As regras de orçamento, execução, emendas, demonstrativos fiscais, sanções e coleta parcial estão em [semantica-despesa.md](semantica-despesa.md), compartilhada com a auditoria.

## Compras públicas

PNCP e Compras.gov.br não têm o mesmo universo. Identifique contratação, lote, item, fornecedor, ata, contrato e pagamento. Registre data de publicação versus assinatura/início e status. Valor estimado, homologado, contratado e pago são distintos. Não multiplique valor total do contrato pelo número de itens. Para preços, padronize unidade, especificação, quantidade, tributos/frete quando disponíveis, localização e período. Compare produtos equivalentes, avalie mediana/quantis e dispersão, não conclua sobrepreço/fraude por diferença isolada. Registros cancelados ou duplicados devem seguir regra documentada. Lei 14.133 e normas de pesquisa de preços devem ser consultadas na versão aplicável.

## Transferências e obras

Veja a seção 4 de [semantica-despesa.md](semantica-despesa.md).

## Gestão de pessoas e organizações

CGU, PEP/Observatório e SIORG têm coberturas próprias. Verifique inclusão de civis/militares, ativos/inativos, pensionistas, temporários, empresas estatais, terceirizados e Poderes; não presuma que uma base exclui ou inclui toda categoria. Distinga pessoas, vínculos, cargos, lotação, exercício, remuneração bruta/líquida, parcelas eventuais e mês de competência. Não faça ranking individual nem combine identificadores para perfil. Compare carreiras e órgãos de forma agregada e com mudanças de estrutura; idade e aposentadoria não autorizam prever decisão individual. Use agregados autorizados.

## Saúde

DATASUS/OpenDataSUS: SIH (internações/autorização), SIA (produção ambulatorial), SIM (óbitos), SINASC (nascidos vivos), CNES (estabelecimentos, vínculos e estrutura), sistemas APS. Defina residência/ocorrência, atendimento/competência, denominador, cobertura SUS/privada, atrasos e revisão. Procedimentos não equivalem a pacientes. Internações não equivalem a incidência. Cuidado com códigos CID, mudanças de sistemas e pequenas células. Padronize taxas quando pertinente; não use dados identificáveis.

## Educação, trabalho e assistência

INEP: matrícula não é aluno único em todos os recortes; escolas, turmas, etapas e instituições requerem dicionário; IDEB combina desempenho/fluxo conforme metodologia vigente; não calcule por média simples de escolas. RAIS é registro de vínculos formais com referência e estoques; Novo CAGED mede movimentações e tem alterações metodológicas, revisões e declaração fora de prazo. Não interprete saldo como nível de emprego nem compare diretamente com desocupação PNAD. CadÚnico e benefícios refletem cadastro/eligibilidade/cobertura administrativa, não universo de pobreza; famílias e pessoas são unidades diferentes. Não estime demanda não atendida sem denominador e regra de elegibilidade apropriados.

## Geografia e ambiente

Use códigos e malhas IBGE datados, versões territoriais, projeção adequada para área/distância e validação de geometria. Não geocodifique endereços pessoais. Normalize taxas por população ou área quando apropriado, indique dados ausentes no mapa; não use mapa coroplético de contagens brutas como intensidade sem ressalva. INPE PRODES/DETER: finalidades, períodos, resolução e metodologia diferentes; alertas não equivalem a taxa oficial anual. ANA: estações, bacias, séries e unidades; não misture vazões e níveis. ANEEL/ANP: contratos/registros e dados operacionais com frequência e unidades distintas. Avalie mudanças de cobertura.

## Legislativo, controle e justiça

Câmara/Senado: proposições, tramitações, votações e despesas com chaves e situações distintas; considere legislatura e período. DataJud fornece metadados públicos com restrições e cobertura; processo, movimento e julgamento não são unidades intercambiáveis. TCU: acórdão, processo, item de deliberação e sanção têm sentidos e vigências próprias; não infira ilegalidade a partir de achado preliminar. Consulte documento primário e contextualize o órgão emissor e status. Dados abertos não substituem parecer jurídico.
