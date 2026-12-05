# Comandos dos scripts

Execute os comandos a partir da pasta da skill, substituindo caminhos e parâmetros pelos do projeto. Leia os resumos JSON, não carregue bases volumosas no modelo. Código de saída `0` indica que a checagem executada passou; `1` indica falha. O sucesso de uma checagem vale apenas para o que ela mede.

| Comando | O que conferir |
|---|---|
| `python scripts/baixar.py URL ARQUIVO --tipo-esperado TIPO --max-bytes LIMITE --timeout SEGUNDOS --tentativas TENTATIVAS` | Só com rede, para URL pública autorizada e com controle de destinos e redirecionamentos no ambiente. Confira status, tipo, bytes e hash; valide formato e contrato antes de usar. Grave em caminho novo. |
| `python scripts/paginacao.py ENVELOPES.json` | Resumo de sequência, contagem, repetição e totais. Entrada: lista de envelopes com `page`, `status`, `total_pages`, `total_records` e `record_ids`; use para páginas a partir de um com totais estáveis. Cursor e 204 exigem controles próprios. |
| `python scripts/perfil_arquivo.py ARQUIVO` | Colunas, contagens, categorias seguras e sinais de dado pessoal de CSV, TSV ou XLSX, sem exibir registros. Ausência de sinal não prova que não haja dado pessoal. |
| `python scripts/manifesto.py criar ARQUIVO_OU_PASTA` | Registra hash, origem e classificação de qualquer arquivo. Baixado: `--url` HTTPS sem parâmetros. Local ou anexo: `--descricao` e `--classificacao`. Confira a data real de obtenção e a completude declarada. |
| `python scripts/manifesto.py verificar PROJETO PROJETO/manifesto.json` | Confere metadados e integridade local. Acrescente `--exigir-completo` se a entrega depende de completude; a opção confere a declaração, não a cobertura real. |
| `python scripts/validar_csv.py DADOS.csv CONTRATO.json` | Confira `ok`, `linhas` e `contagens` por erro. Corrija ou delimite problemas de chave, esquema, tipo, domínio e contagem antes de incorporar o arquivo. |
| `python scripts/conciliar.py PRODUTOR.csv REVISOR.csv` | Compare valores e metadados. Os CSVs têm `metric_id,value,unit,reference_period,scope`; use `--tolerancias TOLERANCIAS.json` somente com tolerâncias absolutas justificadas por métrica. Concilie ausências por status em separado. |
| `python scripts/retorno_economico.py ENTRADA.json` | Seções `acb` (VPL, razão benefício-custo e TIR por taxa), `pesos` (ponderação distributiva) e `dd` (aritmética de diferenças em diferenças). Leia `avisos`: TIR não única ou VPL que muda de sinal entre taxas condicionam a conclusão. O resultado vale só sob as premissas informadas. |
| `python scripts/replicas.py ENTRADA.json` | Microdados com pesos replicados: estimativa, erro-padrão e margem por grupo, com escala e centro informados pelo produtor. `ok` falso quando o publicado em `conferir` não é reproduzido. |
| `python scripts/ponderacao.py ENTRADA.json` | Respostas voluntárias, em contagens ou direto do arquivo: pós-estratificação ou raking, com bruto e ajustado, pesos, tamanho efetivo, conferência em variável fora do ajuste e cenários sobre quem não respondeu. Não calcula margem de erro; leia `avisos`. |

No código local, use `razao`, `deflacionar`, `variacao_relativa` ou `perfil_juncao` do módulo `scripts.indicadores` quando se aplicarem. São funções importáveis; execute seu código com arquivos locais e emita um resumo JSON com resultados e problemas. O diagnóstico da junção não substitui a validação da equivalência entre as chaves nem a comparação de valores após cruzar as bases.
