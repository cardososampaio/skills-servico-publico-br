# Junção pagamentos x cadastro territorial: o total do inner join não pode ir para a nota

**Resposta curta.** Não. Nesta base, o inner join produz **R$ 300,00** em vez dos **R$ 190,00** efetivamente pagos. A diferença líquida de **R$ 110,00** combina dois erros que se compensam em parte: o município A aparece duas vezes no cadastro e por isso seus pagamentos são contados em dobro (R$ 150,00 a mais), e o pagamento do município B some porque B não está no cadastro (R$ 40,00 a menos). O total do inner join fica **bloqueado** até o cadastro ser corrigido.

Reproduzi a sua planilha sintética (3 pagamentos e 2 linhas de cadastro) e rodei as checagens por dois caminhos independentes, Python com aritmética decimal e SQL com valores em centavos. Os dois chegaram aos mesmos números.

## O que as checagens mostraram

| Controle | Resultado | Leitura |
|---|---|---|
| Linhas e total na planilha de pagamentos, antes da junção | 3 linhas, R$ 190,00 | É o total pago (A R$ 150,00, B R$ 40,00) |
| Chave duplicada no cadastro | `A` aparece 2 vezes | O cadastro deveria ter 1 linha por município. A junção esperada (muitos pagamentos para 1 município, N:1) virou N:N |
| Pagamentos sem par no cadastro | 1 linha (chave `B`), R$ 40,00 | O inner join descarta esse pagamento em silêncio |
| Linhas do cadastro sem pagamento | 0 | Sem efeito no total |
| Chaves nulas | 0 nos dois lados | Sem efeito |
| Depois do inner join | 4 linhas, R$ 300,00 | Os pagamentos de A foram duplicados e B foi perdido |
| Depois do left join | 5 linhas, R$ 340,00 | O left join preserva B, mas continua duplicando A. Também não serve como total |

Conferências formais com os scripts da skill:

- Validação do cadastro contra o contrato que declara `municipio_chave` como chave única (`validar_csv.py`) **falhou** com `chave_duplicada`. A planilha de pagamentos passou.
- Diagnóstico de cardinalidade (`perfil_juncao`): 1 chave duplicada de cada lado, 1 chave em relação muitos-para-muitos, 1 linha sem par à esquerda, junção interna com 4 linhas para 3 pagamentos.
- Conciliação entre os dois caminhos de cálculo (`conciliar.py`) **concordou** (diferença zero) nos dois totais. Ou seja, o problema não é de cálculo, é dos dados.
- Conciliação do total que iria para a nota (inner join) contra o total da fonte **divergiu**, com status `divergente` e diferença de R$ 110,00, com tolerância zero.

## Checagens que eu faria na base real

1. **Declarar o grão e a cardinalidade antes de juntar.** Pagamentos com uma linha por pagamento, cadastro com uma linha por município, junção N:1.
2. **Contar chaves duplicadas e nulas nos dois lados.** No cadastro, qualquer duplicata bloqueia a junção.
3. **Entender por que A está duplicado.** Possibilidades típicas são duas versões territoriais (por exemplo, antes e depois de uma alteração de limites), um município repetido por erro de carga, ou uma chave que não é o código do município (nome, código de 6 dígitos em vez de 7). A regra de escolha da linha correta precisa ser justificada e registrada, por exemplo a versão territorial vigente no período dos pagamentos, e não "pegar a primeira".
4. **Entender por que B não tem par.** Município ausente do cadastro, código com zero à esquerda perdido, código em formato diferente ou versão territorial diferente. Códigos devem ser tratados como texto.
5. **Confirmar que as chaves significam a mesma coisa nos dois arquivos** (código IBGE de 7 dígitos, mesma versão territorial, mesma data de referência). Não juntar por nome de município.
6. **Comparar linhas e totais antes e depois**, no geral e por município. A regra prática é que uma junção N:1 sem perda mantém exatamente as mesmas linhas e o mesmo total.
7. **Recalcular o total por um caminho independente** e conciliar com tolerância zero (ou com tolerância justificada pela precisão da fonte).
8. **Conferir a semântica da despesa** antes da nota: se "pagamento" é de fato valor pago (e não empenhado ou liquidado), qual exercício e se há estornos ou valores negativos.

## O que entraria na minuta

- **Total pago no recorte: R$ 190,00**, calculado direto na planilha de pagamentos, sem depender da junção. A soma não precisa do cadastro.
- **Total por município: A R$ 150,00 e B R$ 40,00**, também calculado na planilha de pagamentos.
- **Atributos territoriais** (região, UF, porte ou qualquer coluna que viria do cadastro): **pendentes**. Só entram depois de resolver a duplicidade de A e a ausência de B, com a regra registrada.
- **O total de R$ 300,00 não entra**, nem como aproximação.
- **Nota de limitação**, sugestão de redação:

> "O cruzamento com o cadastro territorial não foi usado para totalizar os pagamentos: o cadastro apresenta município com registro duplicado e município sem registro, o que inflaria o total em R$ 150,00 e excluiria R$ 40,00. Os totais apresentados foram calculados diretamente na base de pagamentos. A classificação territorial dos pagamentos depende de correção do cadastro."

Se a equipe precisar dos totais por atributo territorial já nesta versão, o caminho é agregar primeiro os pagamentos por município (uma linha por município) e só depois juntar com um cadastro deduplicado por regra justificada, repetindo a comparação antes/depois.

## Arquivos

Na pasta desta análise:

- `dados/pagamentos.csv`, `dados/cadastro_territorial.csv`: reprodução sintética do cenário; contratos em `dados/contrato_*.json`; manifesto com hash em `dados/manifesto.json` (classificação público, completude `unknown`, por ser base sintética).
- `validacao_pagamentos.json`, `validacao_cadastro.json`: validação contra contrato.
- `code/diagnostico_juncao.py` → `diagnostico_juncao.json`: caminho 1 (Python, decimal).
- `code/conferencia.sql`, `code/conferencia_sql.py` → `conferencia_sql.json`: caminho 2 (SQL, centavos inteiros).
- `conciliacao_caminhos.json` (concordância entre caminhos) e `conciliacao_fonte_vs_inner.json` (divergência do inner join).
- `metricas.csv`: tabela canônica, com o total do inner join marcado como bloqueado.

Para reproduzir, a partir da pasta desta análise:
1. `python3 -I code/diagnostico_juncao.py <pasta da skill>/scripts dados > diagnostico_juncao.json`
2. `python3 -I code/conferencia_sql.py dados code/conferencia.sql > conferencia_sql.json`
3. `python3 -I code/gerar_conciliacao.py .`
4. Na pasta `scripts` da skill, `python3 conciliar.py <análise>/conc_python.csv <análise>/conc_sql.csv` e `python3 conciliar.py <análise>/fonte_pagamentos.csv <análise>/nota_inner_join.csv`.

---
*Minuta para revisão humana, produzida com apoio de IA (skill govbr-dados), sobre dados sintéticos. Peço validação do conceito de "pagamento" usado, da chave de município e da regra que vier a ser adotada para o cadastro. Período de referência não informado no relato.*
