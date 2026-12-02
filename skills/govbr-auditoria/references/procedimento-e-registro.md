# Procedimento de auditoria e registro de achados

Protocolo detalhado de auditoria técnica e formato do registro de achados.

## Procedimento

1. Congele versão a revisar, manifeste arquivos, código, dados, parâmetros, métricas e produto. O auditor recebe escopo e fontes primárias autorizadas, não apenas conclusões. Não compartilhe dados proibidos. Registre se independente ou autorrevisão.
2. Confira fontes, acesso, atualidade, população, conceitos, denominadores, granularidade, período, unidade, versão e completude. Refaça consulta mínima ou compare com tabela oficial quando autorizado e comparável. Não presuma equivalência entre totais de fontes distintas.
3. Recalcule todas as métricas centrais por código independente (ex. SQL versus Python/R; não reutilize a mesma função). Para demais métricas, faça verificações programáticas de integridade e registre cobertura. Verifique perdas, chaves, duplicidade, reconciliação, precisão, filtros e casos de fronteira. Não considere cópia de output como auditoria. Use tolerâncias explícitas por métrica; diferença de arredondamento não equivale a diferença de dado.
4. Trace afirmações quantitativas/normativas às fontes e métricas; classifique factuais, estimativas, hipóteses e recomendações. Teste adequação do método, incerteza, causalidade, explicações rivais, generalização e limites. A recomendação deve decorrer da evidência e respeitar competência humana.
5. Teste produto final conforme módulos de visualização e relatórios: todos os visuais críticos, filtros representativos e de fronteira, exportação, números, layout, acessibilidade, fontes, vazamento de dados. Examine código/bundle para dados restritos, segredos e destinos externos. Revalide após alterações. Não declare verificação completa se apenas amostra foi testada.
6. Registre achado, gravidade, evidência, consequência, correção, responsável proposto, versão e reteste. Falha crítica bloqueia; falha alta exige correção ou delimitação formal de escopo que retire a afirmação afetada; média/baixa deve ser documentada. O auditor não corrige silenciosamente o material congelado.

## Bloqueios não compensáveis

- Fonte inexistente/inventada, norma sem sustentação, métrica central incorreta ou impossível de rastrear.
- Coleta parcial apresentada como integral; inconsistência de grão, denominador, unidade ou período que altera a conclusão; ausência de validação crítica.
- Inferência causal material sem estratégia de identificação; conclusão ou recomendação central que extrapola evidência.
- Acesso ou divulgação indevida, credenciais expostas, risco de reidentificação ou execução de código não autorizado.
- Produto crítico inoperante, gráfico/relatório divergente da tabela canônica, reprodução central inviável sem justificativa e alternativa.

Classificação: bloqueado se qualquer gate falhar, independentemente da nota; abaixo de 80 reprovado; 80–89,99 revisão necessária; >=90 sem gate falho e todos controles essenciais verificados, apto para revisão humana. Não é aprovação institucional. Se auditor independente indisponível, declare autorrevisão; para uso decisório complexo, mantenha pendência de revisão independente. Em tarefas simples, aplique controles proporcionais sem simular pontuação completa.

## Modelo de registro

ID do achado | versão | dimensão | gravidade | status (passou/falhou/não verificado/não aplicável) | evidência | resultado esperado | resultado obtido | consequência | correção | reteste. Inclua lista de métricas verificadas, caminhos dos artefatos e decisão de gate. Preserve QA de versões anteriores. Nenhum escore substitui segurança, validade jurídica ou assinatura humana.


---
