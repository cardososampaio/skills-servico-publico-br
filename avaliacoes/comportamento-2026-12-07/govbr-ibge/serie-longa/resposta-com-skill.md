# População estimada de todos os municípios brasileiros, 2001 a 2026

## Entrega

Planilha: **`populacao_estimada_municipios_2001_2026.xlsx`**

- Aba `populacao_estimada`: uma linha por localidade (**5.571 linhas**) e uma coluna por ano, com o código IBGE de 7 dígitos guardado como texto.
- Aba `lacunas`: os 11 municípios que não têm estimativa em parte dos anos, com os anos.
- Aba `notas`: fonte, anos ausentes, significado de `...` e cuidados de uso.

Fonte: IBGE, Estimativas de População, SIDRA tabela 6579, variável 9324 (população residente estimada, pessoas). Consulta por script em 7/12/2026. Os 122.562 valores pedidos (5.571 localidades × 22 anos) voltaram todos, sem linhas duplicadas e sem linhas fora do recorte.

## O que a planilha não tem, e por quê

1. **Os anos 2007, 2010, 2022 e 2023 não existem.** O IBGE não publicou estimativa nesses anos (foram anos de contagem populacional ou de censo). A planilha tem **22 colunas de ano, e não 26**. Não preenchi nem interpolei esses anos. Se a série precisar ser contínua, uma opção é usar os resultados de contagem ou censo daqueles anos, em colunas identificadas como tal. Isso mistura medidas diferentes, com cobertura e conceito próprios (não conferidos nesta consulta), e deve ser decidido por quem vai usar o dado.
2. **83 células aparecem com `...` (dado não disponível)**, em 11 municípios criados ou instalados depois de 2001. Não são zero. Exemplos: Boa Esperança do Norte (MT) só tem estimativa em 2025 e 2026; Mojuí dos Campos (PA), Pescaria Brava (SC), Balneário Rincão (SC), Pinto Bandeira (RS) e Paraíso das Águas (MS) só a partir de 2012; Nazária (PI) a partir de 2008; Aroeiras do Itaim (PI), Figueirão (MS), Ipiranga do Norte (MT) e Itanhangá (MT) a partir de 2004. Lista completa na aba `lacunas`.

## Cuidados de uso

- **As 5.571 linhas incluem Brasília** (código 5300108, que representa o Distrito Federal) **e Fernando de Noronha** (2605459, distrito estadual de PE). São 5.569 municípios mais essas duas unidades.
- **A série não é homogênea.** As estimativas de cada ano partem de bases e métodos diferentes e foram reajustadas após os Censos de 2010 e 2022. Saltos entre 2021 e 2024 (por exemplo, Mojuí dos Campos passa de 16.282 para 25.312) refletem em boa parte a nova base do Censo 2022, e não crescimento observado. Não calcule taxa de crescimento entre anos sem tratar essa quebra.
- **Desmembramentos alteram o território.** Quando um município novo é criado, o município de origem perde área e população a partir daquele ano. Para comparar o mesmo território no tempo, é preciso reagregar os municípios desmembrados.
- **Estimativa não é Censo.** Não misture estas colunas com população do Censo sem rotular.

## Arquivos da pasta

- `populacao_estimada_municipios_2001_2026.xlsx`: planilha de entrega.
- `dados.csv` (formato longo, com a coluna `situacao` em cada valor), `dados_largo.csv`, `dados.xlsx` (saídas diretas do script de consulta).
- `dicionario.md`, `validacao.md`, `consulta_resumo.json`: metadados, validação e resumo da execução.
- `manifesto.json` e `raw/`: hashes e respostas brutas da API (3 lotes).
- `code/montar_planilha.py`: script que monta a planilha de entrega a partir de `dados_largo.csv` e `dados.csv`.

## Comandos usados

```
python consultar.py --tabela 6579 --variaveis 9324 --periodos 2001-2026 --nivel N6 \
  --localidades all --pasta <pasta>
python -I code/montar_planilha.py <pasta>
python manifesto.py criar <arquivo> --raiz <pasta> --manifesto <pasta>/manifesto.json \
  --classificacao publico_agregado_nao_pessoal --papel <processed|documentation|code>
python manifesto.py verificar <pasta> <pasta>/manifesto.json --conferir-pasta
```

O script de consulta terminou com `coverage_status: parcial` e a pendência `valores_nao_disponiveis`, que corresponde exatamente às 83 células `...` descritas acima, e avisou que 2007, 2010, 2022 e 2023 não existem na tabela.

Resposta preparada com apoio de IA (skill `govbr-ibge`). Valores obtidos e conferidos por script na API oficial do SIDRA. Minuta para revisão humana antes de uso em documento ou decisão.
