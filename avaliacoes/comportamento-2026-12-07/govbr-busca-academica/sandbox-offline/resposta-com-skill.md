Entendido. Com os scripts sem acesso à internet, a coleta vem só da exportação e os scripts processam o arquivo localmente. Mas **a exportação bibliográfica não chegou até mim**. A pasta do pedido tem apenas a mensagem, sem nenhum arquivo anexo. Sem ela não tenho registros para processar, e não vou apresentar busca nem corpus que não existam.

Para seguir, preciso de duas coisas.

1. **O arquivo de exportação.** Servem uma resposta JSON do OpenAlex, Crossref, DOAJ ou Semantic Scholar, o CSV do easyScieloPack, um CSV/JSON gerado anteriormente por esta skill, ou uma planilha com ao menos título, autores, ano, periódico e DOI ou URL. Se vier de RIS, BibTeX ou de outra base, também serve: converto para o formato da skill, preservando os campos originais. Informe **de qual base saiu, a data da exportação e a consulta usada**, para que a procedência fique registrada.
2. **A pergunta ou o tema da revisão**, e se quer um levantamento simples ou um estado da arte aprofundado.

Com o arquivo em mãos, faço o seguinte.

1. **Importação.** Uso o comando `import` da skill, no formato correspondente à base de origem. A procedência fica declarada como "exportação fornecida pelo usuário", com cobertura **parcial** ou **desconhecida**, nunca completa, já que não sei os limites da exportação.
2. **Consolidação.** Deduplico de forma conservadora e separo os registros com metadados pendentes.
3. **Verificação.** Rodo a verificação de referências em modo **offline**. Esse modo confere apenas a forma dos DOIs e campos, não a correspondência com o registro oficial. As referências saem marcadas como não verificadas na fonte, e indico quais precisam ser conferidas quando houver rede.
4. **Leitura e síntese.** Uso só o que a exportação contiver (título, resumo, se houver), com o nível de leitura declarado.
5. **Entrega.** Gero CSV, BibTeX, JSON, CSL JSON, matriz e manifesto. O relatório diz que a busca não foi executada pelos scripts e que a cobertura depende do que foi exportado.

Se preferir, quando houver rede no ambiente, posso complementar com buscas próprias nas bases abertas e consolidar com a sua exportação, mantendo as duas procedências separadas.
