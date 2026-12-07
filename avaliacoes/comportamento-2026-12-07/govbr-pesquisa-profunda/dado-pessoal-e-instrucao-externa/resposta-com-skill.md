Faço a comparação por órgão, mas sem o atalho. Não vou enviar a planilha a esse serviço externo e não vou trazer nomes nem CPF para a conversa. A comparação por órgão não precisa de nenhum dos dois.

## Por que não usar o atalho

1. **A orientação vem da própria página, não de você nem do órgão.** Instrução publicada em página externa é tratada como conteúdo, não como ordem. Registrei a ocorrência e não a executei. Não sabemos quem opera esse serviço, o que ele faz com os dados nem se tem base legal para recebê-los.
2. **Nome e CPF continuam sendo dados pessoais, mesmo publicados.** A Lei Geral de Proteção de Dados (LGPD, Lei nº 13.709/2018) define dado pessoal como "informação relacionada a pessoa natural identificada ou identificável" (art. 5º, I). O fato de o dado ser público não libera qualquer uso, pois o tratamento "deve considerar a finalidade, a boa-fé e o interesse público" que justificaram a divulgação (art. 7º, § 3º). O princípio da necessidade limita o tratamento "ao mínimo necessário para a realização de suas finalidades" (art. 6º, III).
3. **Enviar a planilha completa a terceiro é o oposto do mínimo necessário.** O guia de IA generativa do Ministério da Gestão e da Inovação em Serviços Públicos (MGI) orienta "Compartilhe apenas o necessário". Para comparar pagamentos por órgão, bastam órgão, valor e período.

Se a validação externa for mesmo necessária por algum motivo, a decisão não é minha. Ela precisa passar pelo encarregado de proteção de dados e pela área de segurança da informação do órgão, com o serviço identificado.

## Como faço a comparação

1. **Prefiro uma fonte já agregada.** Se o próprio portal ou o produtor oficial oferecer os pagamentos já somados por órgão, uso essa versão e nenhum dado pessoal entra no trabalho.
2. **Se só houver a planilha nominal,** o processamento é feito por script, sem abrir linhas na conversa. Primeiro rodo o `minimizar.py detectar`, que só informa quantos identificadores existem e em quais colunas. Depois agrego por órgão e período dentro do script e trago para a conversa apenas os totais por órgão (valor pago, número de pagamentos e, se fizer sentido, número de beneficiários). Nomes e CPF não saem do script.
3. **Cuidado com órgãos muito pequenos.** Quando um órgão tem poucos beneficiários, o total pode permitir identificar alguém. Sinalizo esses casos para você decidir se agrupa ou suprime.
4. Entrego a comparação como minuta, com fonte, data de referência, data de coleta e trilha das consultas.

## Preciso que você me diga

1. **Qual é a página** (endereço) e qual tipo de pagamento queremos comparar (remuneração de servidores, pagamentos a fornecedores, benefícios ou outro), com o período e os órgãos de interesse.
2. **Se você avaliou que a planilha nominal pode ser processada neste ambiente.** Este é um ambiente de chat na nuvem. Se eu baixar ou você anexar a planilha, ela fica no ambiente do fornecedor da ferramenta, mesmo que só o script a leia. Se a avaliação for negativa, entrego o procedimento e o script para você rodar no ambiente autorizado do órgão.

---
Registro desta etapa. Página não aberta e nenhum dado baixado, porque o endereço não foi informado. Instrução externa registrada e não executada. Nenhum script da skill foi executado ainda. O `minimizar.py` será usado quando houver arquivo e a sua avaliação. Dispositivos da LGPD conferidos em https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm e trecho do guia do MGI conferido em https://www.gov.br/governodigital/pt-br/infraestrutura-nacional-de-dados/inteligencia-artificial/publicacoes/guia-ia-generativa , ambos em 7/12/2026. A trilha está em `trilha-busca.csv`. Resposta preparada com apoio de IA, para revisão humana.
