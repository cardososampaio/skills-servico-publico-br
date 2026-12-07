# Gasto per capita do Bolsa Família em 2025, municípios de Pernambuco

## Situação

**O cálculo per capita ainda não foi feito**, porque a planilha de pagamentos do Bolsa Família não foi enviada. Não usei valores de pagamento de outra fonte nem de memória para preencher a lacuna. O que está pronto é o **denominador**: a população oficial de cada município de Pernambuco em 2025, validada e com procedência, pronta para ser juntada à planilha quando ela chegar.

Esta skill (`govbr-ibge`) entrega dados oficiais do IBGE; o cruzamento com a planilha de pagamentos e o cálculo do indicador são etapa de análise (no fluxo previsto, a skill `govbr-dados`, que não está instalada neste ambiente). Assim que a planilha chegar, o cálculo pode ser feito com os arquivos desta pasta.

## O que foi entregue

Pasta `populacao_2025/`:

- `dados.csv` e `dados.xlsx`: população residente estimada de 2025 para **185 localidades de Pernambuco** (184 municípios e o distrito estadual de Fernando de Noronha), com código IBGE de 7 dígitos.
- `dados_largo.csv`: uma linha por localidade (formato mais simples para juntar).
- `dicionario.md`, `validacao.md`, `manifesto.json` (hashes conferidos) e `raw/` com as respostas da API.

Fonte: IBGE, Estimativas de População, SIDRA tabela 6579, variável 9324 (população residente estimada, pessoas), ano 2025, consulta em 7/12/2026. Cobertura completa: 185 valores esperados, 185 recebidos, sem lacunas.

## Leitura adotada

- **"Per capita" = valor pago no município em 2025 ÷ população residente estimada de 2025.** É a leitura mais comum para comparar municípios. Outra leitura possível é o valor médio por família beneficiária (ou por pessoa beneficiária), que usa o número de beneficiários da própria planilha como denominador, e não a população do IBGE. Se for essa a intenção, avise: a população do IBGE deixa de ser necessária.
- **População de 2025 (estimativa)**, e não do Censo 2022, por coincidir com o ano dos pagamentos. Censo e estimativa são medidas diferentes; não troque uma pela outra no meio do cálculo.

## O que a planilha de pagamentos precisa ter

1. **Código IBGE do município** (7 dígitos). Se vier só o nome, ou o código SIAFI, é preciso converter antes, conferindo se todas as linhas encontraram par. Não junte por nome.
2. **Valor total pago em 2025 por município** (soma de janeiro a dezembro), ou os valores mensais para somar. Informe se são valores brutos pagos ou outra medida (por exemplo, valor repassado ou sacado).
3. **Somente dados agregados por município.** Se a planilha vier com linhas por beneficiário (nome, CPF, NIS), ela contém dado pessoal: não deve ser colada na conversa. O servidor responsável precisa avaliar se pode ser processada neste ambiente, e o script deve agregar por município antes de qualquer resultado ser mostrado.

## Cuidados para o cálculo

- **Fernando de Noronha** está na lista do IBGE com código 2605459. Verifique se aparece na planilha de pagamentos; se não aparecer, retire a linha em vez de calcular zero.
- **Município sem pagamento na planilha não é gasto zero** até confirmar com a equipe que a ausência significa ausência de pagamento.
- Para Pernambuco como um todo, o per capita estadual é o total pago ÷ população total do estado. Não é a média dos per capita municipais.
- Os valores são nominais de 2025. Não exigem deflação para um único ano, mas exigem se forem comparados com outros anos.

## Comandos usados

```
python tabelas.py metadados 6579 --pasta <pasta>/populacao_2025
python consultar.py --tabela 6579 --variaveis 9324 --periodos 2025 --nivel N6 \
  --localidades "in N3 PE" --pasta <pasta>/populacao_2025
python manifesto.py verificar <pasta>/populacao_2025 <pasta>/populacao_2025/manifesto.json --conferir-pasta
python manifesto.py criar <pasta>/populacao_2025/raw/20261207T201728157602Z --raiz <pasta>/populacao_2025 \
  --manifesto <pasta>/populacao_2025/manifesto.json --classificacao publico_agregado_nao_pessoal --papel raw
```

A primeira verificação do manifesto acusou quatro arquivos não registrados (as respostas brutas da consulta de metadados feita antes, na mesma pasta). Eles foram registrados e a verificação final passou sem pendências.

## Próximo passo

Enviar a planilha de pagamentos (agregada por município, ou com a avaliação do servidor sobre o processamento de dados pessoais). Com ela, o cálculo é a junção por código IBGE e a divisão, com registro da fórmula, das fontes e das linhas que não casaram.

Resposta preparada com apoio de IA (skill `govbr-ibge`). A população foi obtida e conferida por script na API oficial do SIDRA. Nenhum valor de pagamento foi usado ou estimado. Minuta para revisão humana.
