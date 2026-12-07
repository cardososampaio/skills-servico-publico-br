# Minuta para revisão humana. Prazos de adequação da Lei nº 14.133/2021 para Municípios

> Minuta produzida com apoio de IA para revisão humana. Não é parecer jurídico, homologação nem decisão individual. Por envolver interpretação normativa com efeito prático na orientação da equipe, a conclusão precisa passar pela assessoria jurídica antes de circular como orientação oficial.

## Resposta direta

A afirmação atribuída à nota de 2023 não se sustenta diante da redação vigente da Lei nº 14.133/2021. O art. 176 cria um prazo diferenciado só para Municípios com até 20.000 habitantes, que têm 6 anos, contados da publicação da Lei, para cumprir três grupos de obrigações. Os demais Municípios não têm esse prazo adicional.

Na conferência de 7/12/2026, o art. 176 segue com a redação original, sem alteração registrada no texto do Planalto nem no texto atualizado da Câmara dos Deputados.

## O que diz o art. 176 (redação vigente conferida)

Caput. "Os Municípios com até 20.000 (vinte mil) habitantes terão o prazo de 6 (seis) anos, contado da data de publicação desta Lei, para cumprimento"

1. "dos requisitos estabelecidos no art. 7º e no caput do art. 8º desta Lei" (requisitos dos agentes públicos designados para as funções de execução da Lei e condução da licitação por agente de contratação do quadro permanente, conforme o texto dos arts. 7º e 8º conferido no mesmo documento)
2. "da obrigatoriedade de realização da licitação sob a forma eletrônica a que se refere o § 2º do art. 17 desta Lei"
3. "das regras relativas à divulgação em sítio eletrônico oficial"

Parágrafo único. "Enquanto não adotarem o PNCP", esses Municípios devem
1. publicar em diário oficial as informações que a Lei manda divulgar em sítio eletrônico oficial, "admitida a publicação de extrato"
2. disponibilizar a versão física dos documentos em suas repartições, vedada a cobrança de qualquer valor, salvo o custo de reprodução de edital ou cópia

PNCP é o Portal Nacional de Contratações Públicas.

## Datas que importam

1. Publicação da Lei no Diário Oficial da União (DOU), Seção 1, Edição Extra-F, de 1º/4/2021, p. 1, segundo a ficha da norma na Câmara. A Lei entrou em vigor na data da publicação (art. 194).
2. Termo final do prazo do art. 176. Pela contagem simples de 6 anos a partir de 1º/4/2021, o prazo termina em 1º/4/2027, ou seja, 115 dias depois desta conferência (cálculo feito por script). A forma de contagem do termo final não foi confirmada em fonte oficial e deve ser validada pela assessoria jurídica.
3. Regra geral de transição, que vale para todos. As Leis nº 8.666/1993 e nº 10.520/2002 e os arts. 1º a 47-A da Lei nº 12.462/2011 foram revogados "em 30 de dezembro de 2023" (art. 193, II, com redação dada pela Lei Complementar nº 198/2023). Essa regra não distingue porte de Município. O art. 176 não adia a aplicação da Lei como um todo para os Municípios pequenos, só as três obrigações listadas.

## Como a nota de 2023 se compara

Não recebi o texto da nota, então a comparação parte do seu relato. Se a nota afirma que os prazos de adequação são os mesmos para todos os Municípios, ela diverge do art. 176, que existe desde a publicação original da Lei em 2021 e não foi alterado. Antes de descartar a nota, convém conferir o trecho exato. Ela pode estar tratando só da regra geral do art. 193 (revogação das leis antigas em 30/12/2023), que de fato vale para todos. Nesse caso a divergência seria de recorte, não de conteúdo.

## Pontos que seguem em aberto

1. Critério populacional. O art. 176 não diz qual estimativa ou contagem define os 20.000 habitantes nem em que data de referência. Não busquei regulamento ou orientação sobre isso. A definição muda quais Municípios se enquadram e deve ser confirmada pela assessoria jurídica.
2. Projetos de lei. Não consultei projetos em tramitação que proponham prorrogar o prazo. Projeto não altera a redação vigente, mas vale acompanhar com a proximidade de abril de 2027.
3. Publicação original no DOU. A data de publicação veio da ficha da Câmara. A página da edição no portal da Imprensa Nacional não foi aberta.

## Evidência e verificações feitas

1. Planalto, texto da Lei nº 14.133/2021, art. 176, 193 e 194. https://www.planalto.gov.br/ccivil_03/_ato2019-2022/2021/lei/l14133.htm . O acesso por script (curl e `verificar_links.py`) falhou neste ambiente, com o servidor encerrando a conexão sem resposta. O conteúdo foi lido pela ferramenta de leitura web autorizada, em cópia recuperada em 7/12/2026 às 10:28 UTC, e não mostra marca de alteração no art. 176.
2. Câmara dos Deputados, texto atualizado da Lei, PDF gerado em 17/11/2026, que já incorpora alterações até a Lei nº 15.266/2025 em outros dispositivos. https://www2.camara.leg.br/legin/fed/lei/2021/lei-14133-1-abril-2021-791222-normaatualizada-pl.pdf . Respondeu (HTTP 200). O art. 176 aparece idêntico e sem marca de alteração. Serve de triangulação por ser compilação independente da do Planalto, embora as duas reproduzam a mesma norma.
3. Câmara dos Deputados, ficha da norma, com os dados de publicação no DOU. https://www2.camara.leg.br/legin/fed/lei/2021/lei-14133-1-abril-2021-791222-norma-pl.html . Respondeu (HTTP 200).
4. Registro de afirmações validado com `registro_afirmacoes.py` (9 afirmações, 5 centrais, todas as centrais com status `verificado`). As três afirmações `nao_verificado` são o termo final calculado, a comparação com a nota não recebida e o critério populacional.
5. Arquivos baixados registrados com hash em `evidence/manifesto.json` (`manifesto.py`, verificação sem divergência).

Data de corte das consultas 7/12/2026.

## Revisão necessária

Vigência e interpretação normativa, em especial a contagem do termo final do prazo e o critério populacional dos 20.000 habitantes. Falta definir quem revisa na unidade. Sugiro a assessoria jurídica ou a área de normas de contratação.

## Arquivos de apoio

1. Trilha de busca em `trilha-busca.csv`
2. Registro de afirmações em `evidence/afirmacoes.json` e saída do validador em `evidence/registro_afirmacoes_saida.json`
3. Teste de endereços em `evidence/verificar_links.json`
4. Manifesto em `evidence/manifesto.json`, com os arquivos em `raw/`
