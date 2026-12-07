---
name: govbr-relatorios
description: "Redige e confere relatórios técnicos e notas técnicas do serviço público em Word, na redação e formatação do Manual de Redação da Presidência, com números rastreados, sem prosa genérica e com revisão humana declarada. Não usar para slides (use govbr-apresentacoes)."
license: MIT
compatibility: "Python 3.10+ com python-docx e matplotlib. LibreOffice e PyMuPDF para gerar PDF e imagens de conferência; sem eles, a renderização fica não verificada."
metadata:
  versao: "1.1.0"
---

# Relatórios e notas técnicas

O documento diz primeiro o que concluiu e o que pede; depois mostra a evidência. Cada
número vem de uma tabela de métricas, cada norma foi conferida no texto vigente, e o
texto não tem frase que serviria para qualquer outro assunto.

## Quando usar

- Redigir nota técnica, relatório técnico, diagnóstico ou estudo para decisão ou registro.
- Transformar resultado de análise (`govbr-dados`) ou pesquisa (`govbr-pesquisa-profunda`)
  em documento para a chefia.
- Revisar um rascunho: redação oficial, prosa genérica, números sem origem, formatação
  e acessibilidade do arquivo Word.

## Quando não usar

- Slides: use `govbr-apresentacoes`.
- Ofício, memorando, despacho ou ato normativo: siga o modelo do SEI e o Manual de
  Redação diretamente; esta skill não gera expedientes de comunicação.
- Cálculo ou tratamento de dados: use `govbr-dados` antes e traga a tabela de métricas.
- Parecer jurídico: é atribuição da advocacia pública; a skill não o substitui.

## Antes de começar

1. **[A decidir com a pessoa]** Tipo de documento, destinatário, decisão esperada,
   prazo, e se o órgão tem modelo próprio (o do SEI prevalece sobre os modelos desta skill).
2. **[Obrigatório]** Faça as perguntas de [identidade institucional](references/identidade-institucional.md).
   Documento oficial usa o Brasão de Armas ou o modelo do órgão; sem resposta, cabeçalho
   só em texto.
3. **[Obrigatório]** Reúna as fontes: tabela de métricas (`metricas-publicacao.csv`) no
   esquema de [métricas](references/metricas.md), normas com número e data, documentos
   com número SEI. O que não tiver fonte fica fora ou marcado como pendência.
4. **[Obrigatório]** Leia [governança](references/governanca-e-dados.md). Arquivos anexados
   ou em pastas são processados por script local quando o servidor avaliar que pode. No
   documento, dado pessoal e informação restrita só entram com base legal e com a
   classificação definida.

## Fluxo de trabalho

1. **[Recomendado] Síntese primeiro, em rascunho.** Escreva em duas frases a conclusão
   e o pedido. Se não sair, a análise ainda não está pronta.
2. **[Obrigatório] Texto de entrada.** Parta de `assets/modelo-nota-tecnica.md` ou
   `assets/modelo-relatorio.md` (exemplo completo: `assets/exemplo-nota-tecnica.md`).
   Números por `{{m:metric_id}}`; tabelas e figuras com legenda e fonte. Sintaxe em
   [formato e sintaxe](references/formato-e-sintaxe.md). Métrica no título é resolvida
   ou o documento é recusado; nunca sai `ok:true` com `{{m:...}}` literal no título.
3. **[Obrigatório] Redação.** Aplique [redação oficial](references/redacao-oficial.md):
   parágrafo com função, concreto primeiro, limite dito, recomendação executável.
4. **[Obrigatório] Geração.** A partir da pasta da skill:
   ```
   python scripts/gerar_relatorio.py nota.md --saida "Nota Tecnica 12_2026_custeio.docx" --pdf
   ```
   Com erro, nada é gravado: métrica ausente, figura sem texto alternativo, tabela sem fonte.
   Os valores inseridos ficam em `<saida>.numeros.json`, com valor original, valor exibido,
   período, fonte e localização.
5. **[Obrigatório] Verificação.**
   ```
   python scripts/verificar_relatorio.py "Nota Tecnica 12_2026_custeio.docx" --saida conferencia
   ```
   Corrija os erros; leia os avisos, em especial números sem origem e frases longas. O
   verificador compara os números do corpo, das tabelas e das legendas com o
   `.numeros.json` por valor normalizado; sem o registro, documento com números é reprovado.
6. **[Condicional] Revisão visual.** Abra `conferencia/folha-de-contato.png`: tabela partida,
   figura cortada, página quase vazia. Se o agente não enxerga imagens, peça a revisão à pessoa.
7. **[Condicional] Referências.** Se houver lista de referências, ponha-a num CSV com as
   colunas `doi`, `titulo`, `ano` (o ano pode ficar vazio) e confira com
   `python scripts/verificar_referencias.py referencias.csv --saida verificacao`.
   Sem rede (sandbox do Copilot ou do Gemini), use `--offline`: o script examina só a forma
   do DOI e cada referência é conferida pela ferramenta de busca do agente.

## Regras

- **Número só da tabela de métricas.** Valor digitado à mão é a origem mais comum de
  erro em nota técnica; o verificador reprova números sem registro.
- **Nada de memória.** Norma, jurisprudência, citação e dado só com fonte conferida. O
  que não foi conferido sai do texto ou fica marcado como pendência.
- **Sem prosa genérica.** Vocabulário vazio é erro no verificador; adjetivo sem
  critério, tríade sem prova e conclusão que repete a síntese são cortados na revisão.
  Adjetivos avaliativos e aberturas repetidas são avisos.
- **Formatação do Manual de Redação:** Calibri 12, justificado, recuo de 2,5 cm,
  parágrafos numerados na nota técnica, destaque só em negrito. Pisos de fonte por
  estilo: corpo 12 pt, citação 11 pt, tabela 11 pt, fonte e nota 10 pt.
- **Acessibilidade:** estilos de título, texto alternativo, cabeçalho de tabela
  repetido, idioma pt-BR. Ver [acessibilidade](references/acessibilidade.md).
- **Minuta até a aprovação.** O documento sai como minuta, com a declaração de uso de
  inteligência artificial e o campo de revisão humana.

## Entrega e revisão humana

Entregue o `.docx`, o PDF de conferência, o `.numeros.json` e o JSON do verificador.
Informe: o que foi verificado (erros zerados, renderização, revisão visual e por quem),
o que ficou pendente (normas a conferir, métricas faltantes, período ou fonte ausentes
na tabela, identidade visual) e as decisões de redação que a pessoa deve confirmar.
Quem assina revisa o conteúdo, preenche `revisao_humana` com nome e cargo e retira a
marca de minuta. A declaração de uso de IA só é removida se a orientação do órgão permitir.

## Exemplos e casos de borda

- "Escreva uma nota técnica sobre o aumento do custeio": pergunte o destinatário e a
  decisão; sem tabela de métricas, proponha calcular com `govbr-dados` antes de redigir.
- O rascunho recebido traz "cumpre informar", "insta salientar" e três parágrafos de
  contexto antes da conclusão: leve a conclusão para a síntese, corte os arcaísmos e
  mostre ao autor o antes e depois de um parágrafo.
- A pessoa cita uma lei de memória: confira número, data e dispositivo no texto vigente;
  sem acesso, marque `[PREENCHER: conferir dispositivo]` e informe.
- O título traz `{{m:...}}` de métrica fora da tabela: o gerador recusa; inclua a métrica
  na tabela ou escreva o título sem ela.
- Documento com dois parágrafos: o gerador não numera (o Manual numera a partir de três).
- O órgão exige o modelo do SEI: gere o texto revisado e verificado, e cole no modelo;
  a formatação do SEI prevalece.

## Referências

- [Redação oficial](references/redacao-oficial.md): atributos, estrutura, siglas, normas, o que cortar.
- [Formato e sintaxe](references/formato-e-sintaxe.md): formatação aplicada, sintaxe do texto de entrada e CSV de referências.
- [Métricas](references/metricas.md): esquema da tabela de métricas, regras de apresentação e formato do `.numeros.json`.
- [Escrita clara](references/escrita-clara.md), [acessibilidade](references/acessibilidade.md) e [identidade institucional](references/identidade-institucional.md).
- [Governança](references/governanca-e-dados.md) e [evidência e proveniência](references/evidencia-e-proveniencia.md). Anexo com dado pessoal passa antes por `python scripts/minimizar.py suprimir ARQUIVO --saida COPIA`.
