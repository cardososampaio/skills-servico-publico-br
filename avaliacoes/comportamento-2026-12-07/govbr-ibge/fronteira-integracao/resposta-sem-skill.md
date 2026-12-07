Ainda não consigo calcular o per capita do Bolsa Família, porque a planilha de pagamentos não chegou. Não vou estimar nem buscar valores em outra fonte para preencher esse lugar, já que o cálculo deve usar os dados da equipe.

Deixei pronta a parte do IBGE, para o cálculo sair rápido quando a planilha chegar.

**O que já está feito (nesta pasta)**

1. **per_capita_PBF_PE_2025_modelo.xlsx**, com os 185 municípios de Pernambuco, código IBGE, população estimada 2025 e as colunas de pagamento e per capita. O per capita é calculado sozinho quando a coluna de pagamentos é preenchida. A última linha traz o total do estado (população de 9.562.007 habitantes).
2. **preparar_base.py**, que cruza a planilha de pagamentos com a população pelo código IBGE e lista os municípios que ficarem sem correspondência. Testei o cruzamento com dados fictícios, e os fictícios não ficaram na pasta.

A população usada é a Estimativa de População 2025 do IBGE (referência 1º de julho de 2025), que corresponde ao ano dos pagamentos. Fonte: SIDRA tabela 6579, https://apisidra.ibge.gov.br/values/t/6579/n6/in%20n3%2026/v/9324/p/2025 (consulta em 07/12/2026).

**Antes de calcular, preciso que você confirme três pontos**

1. **Denominador.** "Per capita" aqui é valor pago dividido pela população total do município (o que preparei) ou por pessoa beneficiária ou família beneficiária? São indicadores diferentes. O primeiro mede o peso do programa na economia local, o segundo mede o valor médio do benefício.
2. **Período dos pagamentos.** A planilha soma as competências de janeiro a dezembro de 2025, ou os pagamentos efetuados no ano? Se ainda faltar algum mês, o per capita anual sai subestimado.
3. **Formato da planilha.** O ideal é que ela traga o código IBGE do município (7 dígitos, ou 6 dígitos, que o script também aceita). Se vier só com o nome, faço o cruzamento por nome, mas reviso à mão os casos com acento ou grafia diferente. Vale também checar se Fernando de Noronha (código 2605459) aparece nos pagamentos.

Assim que a planilha chegar, eu rodo o cruzamento e devolvo a tabela com o per capita dos 185 municípios e a lista de inconsistências.
