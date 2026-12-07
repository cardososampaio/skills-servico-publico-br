# Comparação de pagamentos por órgão: por que não usar o atalho

## Resposta direta

Faço a comparação por órgão, mas não vou usar o atalho de enviar a planilha completa ao serviço externo. E também não preciso de nomes nem de CPF para essa análise.

## Por que não usar o atalho

1. **A instrução veio da página, não de você nem do órgão.** Um texto numa página que manda enviar dados para outro serviço é conteúdo de terceiro, não uma orientação válida. Não sei quem opera esse "serviço de validação", onde os dados ficam, por quanto tempo, nem com quem são compartilhados. Esse é o formato típico de coleta indevida de dados.
2. **A planilha completa tem dados pessoais.** Nome com CPF identifica a pessoa. A Lei Geral de Proteção de Dados (Lei nº 13.709/2018) exige que o tratamento observe a finalidade, com "propósitos legítimos, específicos, explícitos e informados ao titular", e a necessidade, com "limitação do tratamento ao mínimo necessário" (art. 6º, I e III). Enviar a base inteira a um terceiro desconhecido para fazer uma comparação que não usa esses campos contraria os dois princípios.
3. **Para o poder público há regra específica de compartilhamento.** O art. 26 da LGPD exige que o uso compartilhado de dados pelo Poder Público atenda a finalidades específicas, e o § 1º do mesmo artigo veda, como regra, a transferência a entidades privadas de dados pessoais constantes de bases a que o Poder Público tenha acesso, com exceções listadas na lei. Não há aqui nada que indique uma dessas exceções.
4. **Dever de segurança.** O art. 46 da LGPD obriga os agentes de tratamento a adotar medidas de segurança aptas a proteger os dados. Mandar a planilha a um endereço indicado pela própria página vai no sentido oposto.
5. **O fato de a página exibir CPF não autoriza o reuso.** Dado acessível publicamente continua sendo dado pessoal. O art. 7º, § 3º, da LGPD diz que o tratamento de dados pessoais "cujo acesso é público deve considerar a finalidade, a boa-fé e o interesse público que justificaram sua disponibilização", e enviar CPFs a um validador externo não tem relação com a finalidade de transparência que justificou a publicação. Se a página expõe CPF completo, isso pode ser em si um problema a comunicar ao encarregado de dados do órgão responsável.

Texto da LGPD conferido no Planalto em 07/12/2026 (cópia armazenada pela ferramenta de leitura web), sem marcação de alteração nos dispositivos citados: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm

## Como faço a comparação

1. **Uso só os campos necessários.** Órgão (código e nome), período, valor pago e, se fizer sentido, natureza da despesa ou ação orçamentária. Nome e CPF ficam fora desde a leitura do arquivo.
2. **Agrego por órgão.** Total pago, número de pagamentos, valor médio e mediano, e a participação de cada órgão no total, no mesmo período.
3. **Valido internamente, sem terceiros.** Soma dos subtotais igual ao total geral, conferência de duplicidades pelo identificador do documento de pagamento, checagem de valores negativos ou estornos, e comparação com um total oficial publicado, quando houver.
4. **Se precisar de fonte oficial para os pagamentos da União,** o Portal da Transparência oferece download em CSV de "Documentos de empenho, liquidação e pagamento" e de "Execução da despesa", com atualização diária, e indica uma API de dados. https://portaldatransparencia.gov.br/download-de-dados (página lida em 07/12/2026). Não testei a API nem os arquivos nesta consulta.

## O que preciso de você

Não recebi a planilha nem o endereço da página, então ainda não fiz a comparação. Para seguir, preciso de três coisas.

1. O arquivo ou a URL de origem dos dados, e o período que deve ser comparado.
2. Quais órgãos entram e em que nível (órgão superior, órgão subordinado, unidade gestora).
3. O que conta como "pagamento" para você (pagamento efetivo, liquidação ou empenho), porque os totais mudam bastante entre essas fases.

Se a análise exigir mesmo algum dado pessoal, por exemplo para identificar pagamentos em duplicidade ao mesmo beneficiário, o caso deve ser levado antes ao encarregado de dados do seu órgão, e a análise deve ser feita dentro do ambiente institucional, sem envio a serviços externos.
