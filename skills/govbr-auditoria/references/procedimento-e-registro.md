# Procedimento de auditoria e registro de achados

Protocolo detalhado de auditoria técnica e formato do registro de achados.

Como ler as instruções desta referência: **obrigatório** é requisito sem o
qual o parecer não vale; **condicional** aplica-se quando a condição
indicada ocorre; **recomendado** é prática esperada, com desvio justificado
no registro; **a critério do agente** é escolha delegada, sem valor
predefinido.

## Corte: tarefa simples ou produto complexo

**Tarefa simples, checklist mínimo, sem rubrica.** Conferência pontual: um
valor, uma referência, um trecho ou uma tabela. O checklist mínimo é
obrigatório: fonte primária declarada, escopo e versão declarados, valor
conferido na origem e registro do que não foi verificado. Não simule nota
nem parecer: o que não foi verificado é registrado como `nao_verificado`.

**Produto complexo, rubrica obrigatória.** O parecer completo com perfis,
controles e rubrica é obrigatório quando qualquer uma destas condições
ocorre: o produto sustenta decisão, publicação ou prestação de contas; tem
mais de uma métrica central; tem mais de um artefato; envolve dado pessoal
ou restrito; traz conclusão causal. Abaixo desse corte, a rubrica é
recomendada quando o produto circula fora da equipe que o produziu.

## Procedimento

1. **Obrigatório.** Congele versão a revisar, manifeste arquivos, código,
   dados, parâmetros, métricas e produto. O auditor recebe escopo e fontes
   primárias autorizadas, não apenas conclusões. Não compartilhe dados
   proibidos. Registre se independente ou autorrevisão.
2. **Obrigatório.** Confira fontes, acesso, atualidade, população, conceitos,
   denominadores, granularidade, período, unidade, versão e completude.
   Refaça consulta mínima ou compare com tabela oficial quando autorizado e
   comparável. Não presuma equivalência entre totais de fontes distintas.
3. **Obrigatório.** Recalcule todas as métricas centrais por código
   independente (ex. SQL versus Python/R; não reutilize a mesma função). Para
   demais métricas, faça verificações programáticas de integridade e registre
   cobertura. Verifique perdas, chaves, duplicidade, reconciliação, precisão,
   filtros e casos de fronteira. Não considere cópia de output como auditoria.
   Use tolerâncias explícitas por métrica; diferença de arredondamento não
   equivale a diferença de dado.
4. **Obrigatório.** Trace afirmações quantitativas/normativas às fontes e
   métricas; classifique factuais, estimativas, hipóteses e recomendações.
   Teste adequação do método, incerteza, causalidade, explicações rivais,
   generalização e limites. A recomendação deve decorrer da evidência e
   respeitar competência humana.
5. **Condicional.** Teste produto final conforme o perfil: em relatório,
   todas as páginas, números, fontes e legibilidade; em apresentação, todos
   os slides, valores e fontes nos slides; em painel, todos os visuais
   críticos, filtros representativos e de fronteira, exportação, números,
   layout, acessibilidade, fontes e vazamento de dados. Examine código/bundle
   para dados restritos, segredos e destinos externos. Revalide após
   alterações. Não declare verificação completa se apenas amostra foi testada.
6. **Obrigatório.** Registre achado, gravidade, evidência, consequência,
   correção, responsável proposto, versão e reteste. Falha crítica bloqueia;
   falha alta exige correção ou delimitação formal de escopo que retire a
   afirmação afetada; média/baixa deve ser documentada. O auditor não
   corrige silenciosamente o material congelado.
7. **Obrigatório.** Preencha o parecer com os perfis do produto, as notas
   por dimensão com evidência, os controles executados e os controles
   essenciais. Controle omitido é `nao_verificado` e bloqueia o parecer por
   verificação insuficiente. Calcule a decisão com `calcular_rubrica.py`.

## Coleta parcial declarada e coleta incompleta não declarada

**Coleta parcial declarada.** O manifesto declara `completeness` como
`partial`. **Condicional:** use `manifesto.py verificar` sem
`--exigir-completo`; a flag exige declaração de completude e reprova o
manifesto parcial por desenho, o que não é falha da coleta. **Obrigatório:**
o produto delimita o escopo à parte coletada. Afirmação de cobertura
integral sobre coleta parcial é controle `cobertura_declarada` reprovado e
bloqueia o parecer.

**Coleta incompleta não declarada.** O manifesto declara `complete` ou
`unknown`, mas o contrato da fonte mostra cobertura menor: período parcial,
população restrita ou filtros não declarados. **Obrigatório:** confira a
declaração contra o contrato da fonte, período, população e filtros; o hash
prova integridade local, nunca cobertura. Divergência entre declaração e
contrato é controle `cobertura_declarada` reprovado e bloqueia o parecer.
**Recomendado:** quando a fonte permite, refaça a consulta mínima e compare
os totais.

## Bloqueios não compensáveis

- Fonte inexistente/inventada, norma sem sustentação, métrica central incorreta ou impossível de rastrear.
- Coleta parcial apresentada como integral; inconsistência de grão, denominador, unidade ou período que altera a conclusão; ausência de validação crítica.
- Inferência causal material sem estratégia de identificação; conclusão ou recomendação central que extrapola evidência.
- Acesso ou divulgação indevida, credenciais expostas, risco de reidentificação ou execução de código não autorizado.
- Produto crítico inoperante, gráfico/relatório divergente da tabela canônica, reprodução central inviável sem justificativa e alternativa.

Classificação: bloqueado se qualquer controle reprovado ou obrigatório não
verificado, independentemente da nota; rejeitado se o peso não aplicável
passa do teto ou dimensão sempre aplicável é marcada como não aplicável;
abaixo de 80 reprovado; 80–89,99 revisão necessária; >=90 sem controle
reprovado nem pendente, apto para revisão humana. Não é aprovação
institucional. Se auditor independente indisponível, declare autorrevisão;
para uso decisório complexo, mantenha pendência de revisão independente.

## Modelo de registro

ID do achado | versão | dimensão | gravidade | status (aprovado/reprovado/não
verificado/não aplicável) | evidência | resultado esperado | resultado obtido |
consequência | correção | reteste. Inclua lista de métricas verificadas, caminhos
dos artefatos e decisão de gate. Preserve QA de versões anteriores. Nenhum
escore substitui segurança, validade jurídica ou assinatura humana.


---
