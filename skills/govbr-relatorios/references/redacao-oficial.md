# Redação oficial em relatórios e notas técnicas

Base: Manual de Redação da Presidência da República, 3ª edição (Portaria nº 1.369, de
27 de dezembro de 2018), lido no PDF oficial em 2 de dezembro de 2026. O manual trata
das comunicações oficiais; seus atributos de texto e sua formatação são o padrão
aplicado aqui a relatórios e notas técnicas, salvo modelo próprio do órgão.

## Conteúdo

1. Atributos do texto oficial
2. Estrutura da nota técnica e do relatório
3. Como escrever cada parte
4. Siglas, normas, números e datas
5. O que cortar
6. Antes de entregar

## 1. Atributos do texto oficial

O manual lista: clareza e precisão, objetividade, concisão, coesão e coerência,
impessoalidade, formalidade e padronização, e uso da norma padrão. Na prática:

- **Clareza:** frases curtas, em ordem direta, sem intercalações excessivas; tempo verbal
  uniforme; sigla explicada na primeira ocorrência; termo estrangeiro só quando
  indispensável, em itálico.
- **Precisão:** a mesma ideia com as mesmas palavras. Não troque "beneficiário" por
  "usuário" e depois por "cidadão" para variar o estilo: o leitor entende três grupos.
- **Concisão:** o manual define como "transmitir o máximo de informações com o mínimo de
  palavras" e adverte que não é "economia de pensamento". Corte palavra inútil,
  redundância e comentário supérfluo; não corte o argumento.
- **Impessoalidade:** o texto fala em nome do órgão. Sem primeira pessoa do singular, sem
  opinião pessoal, sem adjetivo de elogio ou ataque.
- **Objetividade:** a ideia principal vem primeiro; o resto a sustenta.

## 2. Estrutura

Use o modelo do órgão quando houver (o do Sistema Eletrônico de Informações, SEI,
prevalece). Sem modelo, os arquivos em `assets/` seguem esta ordem:

**Nota técnica** (curta, para decisão; parágrafos numerados):

1. Identificação: órgão, unidade, número, processo, data.
2. Assunto ou título.
3. Síntese: conclusão e recomendação, em até dois parágrafos.
4. Análise: fatos, dados, normas e argumentos, nessa ordem.
5. Conclusão e encaminhamento: o que se propõe e a quem.

**Relatório técnico** (mais longo, para registro ou subsídio):

1. Identificação e sumário executivo (até uma página).
2. Contexto e pergunta.
3. Dados e método, com fontes e limitações.
4. Resultados, um tópico por seção.
5. Conclusões e recomendações.
6. Referências e anexos.

O sumário executivo e a síntese são escritos por último e lidos primeiro. Quem só ler
essa parte deve saber o que foi concluído e o que se pede.

## 3. Como escrever cada parte

- **Parágrafo com função.** Cada parágrafo faz uma coisa: afirma, demonstra, compara,
  ressalva ou conclui. A primeira frase diz qual.
- **Comece pelo concreto.** Uma data, um valor com fonte, a norma, o documento. Não
  comece por contexto genérico ("Nos últimos anos, a administração pública...").
- **Afirmação com evidência.** Cada afirmação factual tem fonte: número da tabela de
  métricas, norma com número e data, documento com número SEI, publicação.
- **Limite dito.** Período, recorte, base e o que os dados não permitem afirmar.
  Associação não é causa; soma de variações mensais não é inflação acumulada.
- **Recomendação executável.** Quem faz, o quê, até quando. "Aprimorar a gestão" não é
  recomendação.

## 4. Siglas, normas, números e datas

- **Siglas:** na primeira ocorrência, nome por extenso antes da sigla, sem pontos na
  sigla. A seção 10.6 do manual separa os dois por travessão ("Imposto Predial e
  Territorial Urbano – IPTU"); em relatório, parênteses são aceitos, desde que o
  documento use uma forma só. Use apenas siglas consagradas; não crie sigla para
  expressão que aparece duas vezes. Grafia: até três letras, maiúsculas (ONU); mais de
  três letras lidas uma a uma, maiúsculas (IBGE, INSS); mais de três letras lidas como
  palavra, só a inicial maiúscula (Anac, Anvisa).
- **Normas:** tipo, número e data na primeira citação: "Lei nº 13.709, de 14 de agosto
  de 2018 (Lei Geral de Proteção de Dados Pessoais)". Depois, a forma curta. Norma não
  é citada de memória: confira o texto vigente no Planalto ou no Diário Oficial.
- **Números:** vírgula decimal e ponto de milhar; unidade junto (2,03%, R$ 1,2 milhão);
  período de referência ao lado. Todo número do texto entra por `{{m:metric_id}}`.
- **Datas:** "2 de dezembro de 2026" no texto; "2/12/2026" em tabela.
- **Nome do arquivo:** tipo + número + ano com quatro dígitos + palavras-chave, como
  "Nota Técnica 12_2026_inflação custeio".

## 5. O que cortar

Além do vocabulário que `auditar_texto.py` aponta (ver [escrita clara](escrita-clara.md)):

- abertura que anuncia em vez de dizer ("O presente documento tem por objetivo..."): diga
  o objetivo direto, ou corte;
- "cumpre informar", "insta salientar", "outrossim", "destarte": arcaísmo que nada acrescenta;
- adjetivo que não pode ser demonstrado (robusto, inovador, estratégico, exitoso);
- "não apenas X, mas também Y" quando X e Y são do mesmo nível;
- gerúndio no fim da frase para inflar consequência ("..., contribuindo para...");
- conclusão que repete a síntese com outras palavras;
- listas de três adjetivos ou três benefícios sem prova de cada um;
- negrito em frases inteiras: destaque só para o que precisa ser achado na leitura.

O teste principal, adaptado do filtro de prosa genérica da skill `estilo-rafael-sampaio`:
se a frase poderia estar em um documento sobre qualquer outro assunto sem mudar uma
palavra, reescreva ou corte. Reescreva também quando houver:

| Sintoma | Troque por |
|---|---|
| "Há necessidade de aprimorar...", "é preciso" sem agente | quem faz, o quê, até quando |
| "Isso demonstra a importância de..." | o resultado encontrado, com o número |
| "Esse cenário", "essa questão" sem nomear | o fato ou a pergunta, nomeados |
| "A utilização da ferramenta possibilita a realização" | verbo direto: "a ferramenta faz" |
| "Gerou impactos positivos" | o efeito observado, em quem e quanto |
| causa afirmada onde só há associação | "coincidiu com", "esteve associado a", e o limite |
| conclusão que repete a síntese | o que a análise acrescentou, ou nada |
| tríade de benefícios sem prova de cada um | só os que têm evidência |

Contraste ("não é X, é Y") só quando X e Y levam a decisões diferentes. Reticências e
exclamação não cabem em documento oficial.

## 6. Antes de entregar

1. Leia só a síntese e o encaminhamento: dão conta do documento?
2. Cada número tem origem? Cada norma foi conferida? Cada sigla foi explicada?
3. Rode `verificar_relatorio.py` e corrija erros; leia os avisos.
4. Olhe a folha de contato: tabela partida, figura cortada, página quase vazia.
5. Registre que é minuta, quem revisa e o uso de inteligência artificial.
