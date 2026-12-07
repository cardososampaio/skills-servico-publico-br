Não existe taxa de desocupação da PNAD Contínua por município do Agreste. A pesquisa é amostral, e o IBGE só divulga resultados para Brasil, Grandes Regiões, Unidades da Federação, regiões metropolitanas e municípios das capitais. Nenhum município do Agreste pernambucano tem estimativa própria, e qualquer número municipal atribuído à "PNAD Contínua" não seria um dado oficial do IBGE.

Para a nota de amanhã, há três caminhos com dado oficial.

**1. Usar a PNAD Contínua no nível em que ela existe (o dado mais recente)**

Último trimestre disponível, 3º trimestre de 2026 (julho a setembro), SIDRA tabela 4099:

1. Pernambuco: **8,6%** (coeficiente de variação de 4,7%). No 2º trimestre de 2026 era 8,3%.
2. Região Metropolitana do Recife: 8,8%
3. Recife (capital): 8,7%
4. Brasil: 5,2%

Isso permite dizer na nota que a desocupação em Pernambuco foi de 8,6%, sem atribuir o número ao Agreste.

**2. Usar o Censo 2022, que tem dado por município (preparei a planilha)**

Montei **desocupacao_agreste_censo2022.xlsx** (nesta pasta) com os 71 municípios da mesorregião Agreste Pernambucano (recorte oficial do IBGE, código 2603), com força de trabalho, desocupados e taxa de desocupação, calculados da SIDRA tabela 6580 (pessoas de 14 anos ou mais, mesma faixa etária da PNAD).

Alguns resultados:

- Agreste Pernambucano (soma dos 71 municípios): 7,5%. Pernambuco: 8,4%.
- Caruaru 6,0%, Garanhuns 8,7%, Belo Jardim 8,1%, Gravatá 7,6%, Pesqueira 7,0%, Santa Cruz do Capibaribe 4,5%, Toritama 4,3%.
- Menores taxas: Brejão 2,3%, Lagoa dos Gatos 2,4%, Calçado 2,8%.
- Maiores taxas: Casinhas 23,4%, Itaíba 19,1%, Sanharó 17,8%.

Cuidados obrigatórios se usar esse dado:

- A referência é 2022, não o trimestre mais recente. A nota precisa dizer "segundo o Censo 2022".
- **Censo e PNAD Contínua não são comparáveis.** No 3º trimestre de 2022, a PNAD Contínua dava 14,0% para Pernambuco, enquanto o Censo 2022 dá 8,4% para o mesmo estado. A diferença vem de questionários e métodos de captação distintos. Não coloque as duas fontes na mesma série nem compare um município do Censo com o estado na PNAD.
- Em municípios pequenos o número de desocupados é baixo (Brejão tem 63), então as taxas extremas devem ser lidas com cautela.

**3. Mudar o indicador**

Se a nota precisar de dado recente por município, o que existe é o saldo de empregos formais do Novo Caged (Ministério do Trabalho e Emprego). É um indicador diferente, que mede apenas emprego com carteira e não mede desocupação. Não consultei esses dados.

**Ponto a confirmar**

Usei "Agreste" como a mesorregião do IBGE (71 municípios). Se a nota segue outra regionalização, como as Regiões de Desenvolvimento do governo estadual (Agreste Central, Setentrional e Meridional), a lista de municípios muda e eu ajusto a planilha.

**Fontes**

- PNAD Contínua, SIDRA tabela 4099: https://sidra.ibge.gov.br/tabela/4099
- Censo Demográfico 2022, SIDRA tabela 6580: https://sidra.ibge.gov.br/tabela/6580
- Municípios da mesorregião 2603, API de Localidades do IBGE: https://servicodados.ibge.gov.br/api/v1/localidades/mesorregioes/2603/municipios

Consultas feitas em 07/12/2026.
