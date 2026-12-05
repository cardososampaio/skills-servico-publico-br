# Exemplo: conferência do IPCA entre IBGE e Banco Central

Exemplo completo, com dados reais, do caminho que a skill `govbr-dados` segue:
baixar, validar, registrar, conciliar e montar a planilha.

## O que o exemplo faz

1. Baixa a variação mensal do IPCA de janeiro a março de 2025 de duas fontes
   oficiais: a API Agregados do IBGE (tabela 1737, variável 63) e a API do SGS do
   Banco Central (série 433). Os bytes recebidos ficam em `projeto/raw/`, com hash
   e data de coleta.
2. Monta `projeto/processed/ipca_mensal.csv`, uma linha por fonte e mês.
3. Valida esse arquivo contra um contrato de colunas com `validar_csv.py`.
4. Registra os arquivos no manifesto e os confere com `manifesto.py`.
5. Compara as duas fontes métrica a métrica com `conciliar.py`.
6. Gera `projeto/outputs/ipca_mensal_2025_jan_mar.xlsx`, com a aba de dados e a
   aba de fontes.

## Como executar

Na raiz da biblioteca, com rede:

```
py -3.14 -B exemplos/conferencia-ipca/exemplo.py --saida minha-conferencia
```

A pasta de saída deve ser nova ou vazia; sem `--saida`, o script cria uma pasta
temporária e imprime o caminho. O código de saída é 0 quando o manifesto confere
e as duas fontes coincidem.

## Resultado da execução em 2 de dezembro de 2026

| Mês | IBGE (%) | Banco Central (%) |
|---|---|---|
| 2025-01 | 0,16 | 0,16 |
| 2025-02 | 1,31 | 1,31 |
| 2025-03 | 0,56 | 0,56 |

- As duas fontes responderam e os três valores coincidem, com tolerância zero.
- A concordância entre as fontes não comprova independência: o Banco Central pode
  reproduzir o dado do IBGE. Ela mostra que a coleta e o tratamento não alteraram
  os valores.

## Reexecução em 4 de dezembro de 2026

O exemplo foi reexecutado após a revisão 1.1.0, com os mesmos valores
(0,16%, 1,31%, 0,56%) e saída 0. O script foi ajustado ao novo contrato do
manifesto: classificação explícita (`publico_agregado_nao_pessoal`) e
completude `complete` com justificativa de cobertura. A conciliação desta
reexecução usou tolerância absoluta de 0,01 ponto percentual pré-registrada
em 2026-12-04. Os artefatos estão em `testes-reais/dados/ipca-2026-12-04/`
na raiz da biblioteca.

## Duas lições do exemplo

- **Ler os descritores antes de consultar.** Uma consulta preliminar usou um
  código que não pertence à tabela. Os descritores da tabela
  (`apisidra.ibge.gov.br/DescritoresTabela/t/1737`) mostram que a variação mensal é
  a variável 63.
- **Separar períodos com `%7C`.** A consulta validada à API Agregados usa a barra
  vertical codificada entre os períodos.
