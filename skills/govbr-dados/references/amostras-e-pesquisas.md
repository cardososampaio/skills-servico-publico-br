# Amostras: o que cada uma permite afirmar

Antes de estimar, descubra como as respostas ou os registros chegaram à base. Para escolha de
teste e de comparação, veja [métodos estatísticos](metodos-estatisticos.md).

## Conteúdo

1. Que amostra é esta
2. Pesquisa probabilística com pesos replicados
3. Exemplo conferido: TIC Domicílios 2025
4. Respostas voluntárias e outras amostras não probabilísticas
5. Ajuste com o script
6. Fontes

## 1. Que amostra é esta

| Origem | O que permite | Incerteza |
|---|---|---|
| Sorteio com desenho documentado | Inferir para a população do desenho | Calculada pelo desenho do produtor |
| Registro administrativo completo | Descrever a população registrada | Sem erro amostral; há erros de cobertura e registro |
| Adesão voluntária: formulário aberto, enquete, pesquisa de satisfação, medidor instalado por quem quis | Descrever quem respondeu; estender só sob modelo declarado | Sem margem de erro amostral |
| Origem desconhecida | Tratar como voluntária até documentar | Não informar margem |

Microdados e arquivos de respostas são processados por script local, conforme
[arquivos locais](arquivos-locais.md); à conversa vão só agregados.

## 2. Pesquisa probabilística com pesos replicados

A estimativa pontual usa o peso final; o erro-padrão usa os pesos replicados. **Acertar a
estimativa não valida o erro nem o intervalo.** Obtenha da documentação ou do código do
produtor:

| Item | Pergunta |
|---|---|
| Método | Bootstrap, jackknife, repetição balanceada ou outro |
| Fator de escala | Qual o número exato; há fatores por réplica |
| Centro da variância | Média das réplicas ou estimativa da amostra completa (no pacote `survey` do R, `mse = FALSE` ou `TRUE`) |
| Tipo de peso | As réplicas são pesos completos ou fatores multiplicativos |
| Base do percentual | "Não sabe" e "não respondeu" entram no denominador |
| Precisão publicada | Erro-padrão, margem (com qual multiplicador), coeficiente de variação, regras de supressão |

1. Informe cada item explicitamente no código. O padrão da biblioteca pode não ser o do produtor.
2. Antes de publicar estimativa própria, reproduza o que o produtor publica: ao menos o total e um recorte pequeno, com estimativa e precisão. O recorte pequeno revela diferenças que o total esconde. Compare os agregados com `scripts/conciliar.py`, com tolerância igual à precisão publicada.
3. Se não reproduzir, não escolha opções só porque aproximam o número. Volte à metodologia, consulte o produtor ou use o valor oficial; sem ele, declare a lacuna.
4. Calcule subpopulações com o recurso de domínio do pacote, preservando o desenho.
5. Outra linguagem ou biblioteca só entra depois da mesma reprodução.
6. Não transfira a configuração de uma pesquisa para outra, nem de uma edição para outra sem conferir.

### Cálculo com o script

`python scripts/replicas.py ENTRADA.json`, com o arquivo em CSV, TSV ou XLSX. `escala` e
`centro` (`media` das réplicas ou `estimativa` completa) são obrigatórios.

```json
{"arquivo": "domicilios.csv", "peso": "PESO", "replicas": "REP", "quantidade": 200,
 "escala": "0.0065365334145709", "centro": "media",
 "variavel": "A4", "valores_caso": ["1"], "grupos": ["AREA"],
 "conferir": [{"grupo": {"AREA": "2"}, "margem": "0.016926", "tolerancia": "0.00001"}]}
```

- Sem `valores_caso`, calcula média. `excluir_da_base` tira códigos do denominador.
- Valores em `conferir` usam proporção de 0 a 1. `ok` falso: não publique o erro próprio.
- Há uma só escala para todas as réplicas. Fator por réplica ou linearização de Taylor pedem pacote especializado.

## 3. Exemplo conferido: TIC Domicílios 2025

Medição de 2 de dezembro de 2026, com os microdados de domicílios e as tabelas de margem de
erro publicados pelo Cetic.br. Foram comparadas 16 margens (indicadores A1 e A4; total, área e
região), com tolerância de 0,001 ponto percentual e margem igual a 1,96 vezes o erro-padrão.

| Configuração das 200 réplicas | Margens reproduzidas |
|---|---|
| Escala 0,0065365334145709, centro na média das réplicas | 16 de 16 |
| Mesma escala, centro na estimativa da amostra completa | 4 de 16 |
| Escala 1/(R − 1) ou 1/R, centro na média | 0 de 16; erro cerca de 12% menor |

No recorte Nordeste do indicador A1, a margem oficial é de 1,466 ponto percentual; com a mesma
escala e centro na estimativa, sai 1,556; com escala 1/(R − 1), 1,285. As estimativas pontuais
não mudam.

O número da escala não foi localizado no texto do relatório metodológico: foi indicado em
análise publicada (Meireles, 2026) e confirmado pela reprodução das tabelas. O pacote
PNADcIBGE, usado com a PNAD Contínua, configura outra combinação: bootstrap com `mse = TRUE`,
ou seja, centro na estimativa da amostra completa.

## 4. Respostas voluntárias e outras amostras não probabilísticas

Muita resposta não corrige autosseleção. Siga nesta ordem:

1. **Quem pode ser representado.** Liste as condições para responder (usar o serviço, ter acesso à internet, ter o equipamento). Quem não podia responder fica fora da população estimada, e isso é dito.
2. **Limpeza.** Trate duplicidades, respostas de fora do universo e casos atípicos, com a regra registrada.
3. **Referência externa.** Obtenha totais do cadastro completo ou de pesquisa por sorteio, com as variáveis definidas do mesmo modo.
4. **Compare antes de ajustar.** Mostre a composição de quem respondeu ao lado da população em todas as variáveis disponíveis.
5. **Escolha o ajuste.**

| Situação | Ajuste |
|---|---|
| Totais conjuntos conhecidos e toda célula com respondentes | Pós-estratificação |
| Só totais por variável, ou células conjuntas vazias | Raking |
| Muitas variáveis no cadastro | Pseudo-pesos pelo modelo da chance de responder, seguidos de calibração; exige análise especializada e Perfil Estendido |

6. **Diagnostique.** Razão entre pesos, tamanho efetivo, conferência em variável que não entrou no ajuste e sensibilidade a outro conjunto de variáveis. Entre modelos de viés parecido, prefira o mais simples.
7. **Relate.** Bruto e ajustado lado a lado, a suposição do ajuste, cenários sobre quem não respondeu e o que não foi corrigido. Não informe margem de erro amostral, nem a fórmula de amostra aleatória simples, e não chame o resultado de representativo.

Sem informação sobre a população, relate o resultado "entre quem respondeu". Se a decisão
precisa de um número sobre todos, proponha pesquisa por sorteio a partir do cadastro, com
acompanhamento da não resposta.

## 5. Ajuste com o script

`python scripts/ponderacao.py ENTRADA.json` recebe contagens por célula (`casos` é o número
de respondentes com a característica) ou, no lugar de `celulas`, o arquivo de respostas:
`"arquivo": {"caminho": "respostas.csv", "desfecho": "satisfeito", "valores_caso": ["Sim"]}`.

```json
{"metodo": "pos_estratificacao", "variaveis": ["canal"],
 "celulas": [{"canal": "online", "n": 300, "casos": 240},
             {"canal": "balcao", "n": 100, "casos": 40}],
 "populacao": [{"canal": "online", "total": 2000}, {"canal": "balcao", "total": 3000}],
 "cenarios_pp": [-20, -10, 10, 20]}
```

- No raking, `populacao` traz os totais de cada variável: `{"canal": {"online": 2000, "balcao": 3000}, "regiao": {"norte": 1500, "sul": 3500}}`, e as células trazem todas elas.
- `conferencia` recebe totais de variáveis fora do ajuste, no formato do raking; elas também precisam estar nas células.
- Leia `avisos`, `diagnostico`, `conferencia`, `cenarios` e `limites_sem_suposicao`. `ok` falso indica célula vazia, totais incompatíveis ou entrada inválida; não contorne agrupando categorias sem justificar.

## 6. Fontes

Consultadas em 2 de dezembro de 2026.

- ELLIOTT, M. R.; VALLIANT, R. Inference for nonprobability samples. *Statistical Science*, v. 32, n. 2, p. 249-264, 2017. https://doi.org/10.1214/16-STS598
- VALLIANT, R. Comparing alternatives for estimation from nonprobability samples. *Journal of Survey Statistics and Methodology*, v. 8, n. 2, p. 231-263, 2020. https://doi.org/10.1093/jssam/smz003
- VALLIANT, R.; DEVER, J. A. Estimating propensity adjustments for volunteer web surveys. *Sociological Methods & Research*, v. 40, n. 1, p. 105-137, 2011. https://doi.org/10.1177/0049124110392533
- PITTA, M.; MEIRELES, T.; SILVA, P. L. N. Ponderação da base de dados de medições Simet em escolas públicas. VI Escola de Amostragem e Métodos de Pesquisa, 2023. https://proceedings.science/p/174411
- MEIRELES, T. Amostras complexas em R e Python: survey e svy lado a lado. 2026. https://thiagomeireles.com.br/estatistica/2026/04/24/comparacao-survey-svy.html
- DIALLO, M. S. svy on Brazil's TIC Domicílios 2025. svyLab, 2026. https://svylab.com/learn/case-studies/tic-domicilios-brazil-2026 (publicação de quem mantém a biblioteca)
- PNADcIBGE, arquivo `R/pnadc_design.R`. https://github.com/Gabriel-Assuncao/PNADcIBGE
- Cetic.br|NIC.br, TIC Domicílios 2025: endereços na linha `cetic-tic-domicilios` do [registro de fontes](fontes-oficiais.csv).
