# População dos municípios de Pernambuco para cálculo per capita de transferências de 2025

## Leitura adotada

Para dividir transferências **recebidas em 2025**, a população mais adequada é a **estimativa oficial de população do IBGE para 2025** (mesmo ano de referência dos valores, e é a série anual usada em repartições federais de recursos). Por isso ela é a coluna principal da planilha.

Como o pedido não diz qual população usar e a escolha muda o resultado, a planilha traz também a **população contada no Censo 2022**, em coluna separada e rotulada. Use **uma só** das duas colunas em todo o cálculo e diga qual na nota. Se o seu órgão tiver norma ou metodologia que fixe outra base (por exemplo, a população do Censo), siga a norma.

## Entrega

Arquivo principal: **`populacao_pe_municipios.xlsx`** (e a mesma tabela em `populacao_pe_municipios.csv`), com uma linha por localidade e as colunas:

- `codigo_ibge` (7 dígitos, guardado como texto; use-o para juntar com a planilha de transferências, nunca o nome)
- `municipio`
- `populacao_estimada_2025` e `situacao_estimativa`
- `populacao_censo_2022` e `situacao_censo`
- `observacao`

A aba "fontes" do xlsx registra a origem de cada coluna.

### Números de controle

| Item | Estimativa 2025 | Censo 2022 |
|---|---|---|
| Localidades com valor | 185 de 185 | 185 de 185 |
| Soma das localidades | 9.562.007 | 9.058.931 |
| Total de Pernambuco publicado pelo IBGE (conferência) | 9.562.007 (igual à soma) | não conferido |

Fontes:

- Estimativa: IBGE, Estimativas de População, SIDRA tabela 6579, variável 9324 (população residente estimada), ano 2025, consulta em 7/12/2026.
- Censo: IBGE, Censo Demográfico 2022, SIDRA tabela 4709, variável 93 (população residente), consulta em 7/12/2026.

## Cuidados para o cálculo per capita

1. **185 linhas, e não 184.** A lista inclui **Fernando de Noronha** (código 2605459), que é distrito estadual e não município. Se as transferências analisadas são para municípios, retire essa linha; se Noronha recebe recursos na sua base, mantenha-a e explique na nota.
2. **Não misture as duas colunas** nem compare uma com a outra como crescimento. A diferença entre elas é grande em alguns lugares (Recife, por exemplo: 1.488.920 no Censo 2022 e 1.588.376 na estimativa de 2025), porque as estimativas recentes incorporam ajustes metodológicos sobre a contagem do Censo. Isso não é crescimento observado da população.
3. **Junte por código.** A planilha de transferências pode grafar nomes de modo diferente (acentos, "de"/"do"). Se ela não tiver o código IBGE, converta os nomes antes de juntar e confira se todas as linhas encontraram par.
4. O cálculo per capita em si (transferências ÷ população) não foi feito aqui, porque a planilha de transferências não foi enviada. Quando for feito, registre a fórmula, a coluna de população escolhida e o tratamento de Noronha.

## Como foi feito

```
python consultar.py --tabela 6579 --variaveis 9324 --periodos 2025 --nivel N6 \
  --localidades "in N3 PE" --pasta <pasta>/estimativa_2025
python tabelas.py metadados 4709 --pasta <pasta>/censo_2022
python consultar.py --tabela 4709 --variaveis 93 --periodos 2022 --nivel N6 \
  --localidades "in N3 26" --pasta <pasta>/censo_2022
python consultar.py --tabela 6579 --variaveis 9324 --periodos 2025 --nivel N3 \
  --localidades 26 --pasta <pasta>/conferencia_total_pe
python -I code/juntar.py <pasta>
```

Cada subpasta (`estimativa_2025/`, `censo_2022/`, `conferencia_total_pe/`) traz `dados.csv`, `dicionario.md`, `validacao.md`, `manifesto.json` e as respostas brutas em `raw/`. As duas consultas municipais voltaram com cobertura completa (185 valores esperados, 185 recebidos, sem lacunas). O script `code/juntar.py` confere que as duas listas têm os mesmos 185 códigos antes de juntar.

Resposta preparada com apoio de IA (skill `govbr-ibge`). Os valores foram obtidos e conferidos por script na API oficial do SIDRA. **Minuta para revisão humana**, especialmente porque o resultado será usado em indicador de repasse de recursos.
