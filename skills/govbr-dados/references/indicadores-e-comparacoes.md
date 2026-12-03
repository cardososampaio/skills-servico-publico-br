# Indicadores, comparações e junções

Resumo das regras. O detalhe está em [qualidade e junções](qualidade-e-juncoes.md),
[métodos estatísticos](metodos-estatisticos.md), [amostras e pesquisas](amostras-e-pesquisas.md),
[inferência causal](metodos-causais.md),
[avaliação de políticas](avaliacao-de-politicas.md),
[avaliação econômica e eficiência](avaliacao-economica-e-eficiencia.md)
e [semântica por domínio](semantica-de-dominios.md).

## Indicadores

- Declare pergunta, população-alvo e observada, unidade de análise, período, cobertura e o que a métrica pretende estimar. Contagem de registros não equivale a contagem de entidades; não elimine eventos válidos em nome da deduplicação.
- Estoques são comparados em datas equivalentes. Fluxos podem ser somados em períodos sem sobreposição. Use períodos homólogos com os mesmos dias disponíveis e sinalize atrasos, revisões e mudanças metodológicas.
- Proporção exige numerador que seja subconjunto do denominador. Taxa usa a população ou o tempo em risco; razão pode exceder um. Informe a escala. Para uma proporção agregada, some numeradores e denominadores de grupos comparáveis e sem dupla contagem antes de dividir. Denominador ausente ou zero produz valor indefinido. Distinga zero, ausente, suprimido e não aplicável.
- Variação relativa exige base inicial positiva e interpretação válida. Com mudança de sinal, prefira diferença absoluta e explique. Diferença entre percentuais é expressa em pontos percentuais.
- Deflação requer série oficial compatível e documentação do período-base, unidade e frequência. Preserve valores nominais e reais. Calcule valores monetários com decimal exato ou centavos inteiros e arredonde só na apresentação.
- Para estimar com pesquisa amostral, consulte pesos, estratos e unidades primárias de amostragem; informe a incerteza segundo o desenho. Se faltarem variáveis ou documentação, prefira agregados oficiais e declare a limitação. Um antes/depois descreve a mudança; atribuir efeito exige um desenho que sustente o contrafactual.

## Junções e domínio

- Declare o significado de uma linha e a cardinalidade esperada antes de juntar. Conte chaves faltantes e duplicadas, linhas sem par dos dois lados e linhas e totais antes e depois. Valide a compatibilidade das chaves no dicionário. Meça a perda antes de usar junção interna. Se a relação multiplicar valores ou eliminar parte material da cobertura, corrija os dados ou bloqueie a métrica afetada.
- Preserve códigos como texto, inclusive zeros à esquerda e letras. Use versão territorial e correspondência oficial datada; não junte pelo nome isolado do município. Diferencie estabelecimento e raiz de CNPJ. Códigos e siglas de órgãos não asseguram equivalência histórica.
- Em orçamento, diferencie dotação, empenho, liquidação e pagamento; não some estágios. Trate restos a pagar e estornos segundo o exercício e a metodologia. Concilie apenas recortes equivalentes, com tolerância justificada pela precisão da fonte.
- Em compras, diferencie contratação, item, ata, contrato e pagamento. Não replique o valor total do contrato em cada item. Diferença de preço isolada não sustenta conclusão de sobrepreço.
- Em transferências e obras, diferencie proposta, instrumento, contrapartida, repasse e desembolso. Não some parcelas ao total do instrumento; verifique chave e versão. Para localizar obras, use o local da execução. Progresso físico não se infere da execução financeira.
- Procedimentos de saúde não equivalem a pacientes; matrículas não equivalem necessariamente a alunos únicos; vínculos formais não são o mesmo que pessoas ocupadas; cobertura de cadastro ou benefício não mede, por si, pobreza ou demanda não atendida.

Registre fórmula, unidade, período, fonte, situação de validação e limitações na tabela canônica. Se o total divergir, investigue filtros, versões, cobertura, unidade, grão e precisão. Não force a igualdade entre conceitos distintos.
