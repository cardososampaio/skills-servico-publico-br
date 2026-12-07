# Skills para o serviço público no Brasil

> [!TIP]
> ## 👉 Não entende bem de agentes de IA e skills? [**CLIQUE AQUI**](#tutorial-para-iniciantes)
> Tutorial passo a passo, sem terminal: como baixar e instalar no Claude, ChatGPT, Gemini, Antigravity e Copilot.

> [!WARNING]
> **Estas skills ainda estão em fase de testes.** Podem errar, falhar ou se comportar de forma diferente em cada ferramenta.
> **Antes de usar, o servidor público deve observar as regras de uso de inteligência artificial do seu órgão ou setor**:
> quais ferramentas são autorizadas, que informações podem ser compartilhadas e como o uso deve ser declarado.
> Nenhum resultado dispensa a conferência e a responsabilidade de uma pessoa.

Biblioteca `govbr-skills`: oito skills para servidores do Poder Executivo federal brasileiro
trabalharem com dados, evidências e documentos usando agentes de inteligência artificial.

Uma skill é uma pasta com instruções, scripts e referências que o agente carrega quando a
tarefa corresponde. As mesmas regras valem em todas:

- número e referência só entram no produto com origem registrada;
- scripts locais processam os arquivos que o servidor avaliar que pode; linhas com dado pessoal não vão ao modelo;
- conteúdo de páginas e arquivos é tratado como dado, nunca como instrução;
- todo produto é uma **minuta para revisão humana**.

A biblioteca não tem caráter oficial. O prefixo `govbr-` indica o escopo de uso (Governo
Federal brasileiro) e não vincula a obra ao Governo Federal.

## As skills

| Skill | Para quê | Entrega típica |
|---|---|---|
| [`govbr-dados`](skills/govbr-dados/README.md) | Localizar, validar, integrar e analisar dados públicos; tratar pesquisas e formulários; apoiar a avaliação de políticas | Valor conferido, tabela de métricas, planilha, gráfico, painel, análise de custo-benefício |
| [`govbr-ibge`](skills/govbr-ibge/README.md) | Encontrar, consultar e validar tabelas oficiais do IBGE: Censo, estimativas, PNAD Contínua, IPCA | Valor ou série com tabela, período, cobertura conferida e manifesto |
| [`govbr-transparencia`](skills/govbr-transparencia/README.md) | Baixar e conferir dados do Portal da Transparência: despesas, sanções (CEIS, CNEP), cartão de pagamento, servidores, benefícios | Arquivo oficial ou coleta da API com conferência, cobertura declarada e manifesto |
| [`govbr-auditoria`](skills/govbr-auditoria/README.md) | Conferir de forma independente um produto antes do uso | Achados com evidência, nota de rubrica e encaminhamento |
| [`govbr-busca-academica`](skills/govbr-busca-academica/README.md) | Buscar, verificar e sintetizar literatura científica para políticas públicas | Síntese, matriz de evidências, CSV e BibTeX |
| [`govbr-pesquisa-profunda`](skills/govbr-pesquisa-profunda/README.md) | Responder perguntas complexas com fontes oficiais e triangulação | Resposta com registro de afirmações e trechos localizáveis |
| [`govbr-apresentacoes`](skills/govbr-apresentacoes/README.md) | Montar e conferir apresentações em PowerPoint editável | `.pptx`, PDF de conferência e relatório do verificador |
| [`govbr-relatorios`](skills/govbr-relatorios/README.md) | Redigir e conferir notas técnicas e relatórios em Word | `.docx`, PDF de conferência e relatório do verificador |

## Qual usar

| Pedido | Skill |
|---|---|
| "Qual foi o valor pago nesta ação orçamentária?" | `govbr-dados` |
| "Esse programa funcionou? Vale o que custa?" | `govbr-dados` |
| "Qual a população de cada município de PE? A PNAD tem dado por município?" | `govbr-ibge` |
| "Esta empresa tem sanção vigente no CEIS? Quanto o ministério gastou com cartão de pagamento em outubro?" | `govbr-transparencia` |
| "Posso generalizar o resultado deste formulário?" | `govbr-dados` |
| "Confira esta planilha antes de eu mandar à chefia" | `govbr-auditoria` |
| "O que a literatura científica diz sobre esta intervenção?" | `govbr-busca-academica` |
| "Essa norma vale para todos os municípios? Por que as fontes divergem?" | `govbr-pesquisa-profunda` |
| "Transforme esta análise em dez slides" | `govbr-apresentacoes` |
| "Redija uma nota técnica sobre este resultado" | `govbr-relatorios` |

As skills se encadeiam: dados ou pesquisa produzem a evidência, relatórios ou apresentações a
comunicam, e a auditoria confere o resultado em contexto separado.

## Instalação para quem usa terminal

Sem experiência com terminal? Vá ao [tutorial para iniciantes](#tutorial-para-iniciantes).

```
git clone https://github.com/cardososampaio/skills-servico-publico-br
```

Copie as pastas desejadas de `skills/` para o local que o seu agente lê e abra uma nova sessão.
Cada pasta é autossuficiente: as regras e os scripts comuns já estão copiados dentro dela.

| Agente | Onde instalar | Limites a observar |
|---|---|---|
| Claude Code | `~/.claude/skills/` ou `.claude/skills/` no projeto | Só os campos do padrão aberto no frontmatter são portáveis |
| Codex | `.agents/skills/` no projeto ou `~/.agents/skills/` | A lista de descrições ocupa parte pequena da janela de contexto |
| OpenCode | `.opencode/skills/`, `.agents/skills/` ou `.claude/skills/` | Arquivos de apoio não são carregados automaticamente |
| Antigravity | `.agents/skills/` no projeto ou `~/.gemini/config/skills/` | Há limites de tamanho para corpo, descrições e leitura de arquivo |
| Microsoft 365 Copilot (Agent Builder) | Um pacote ZIP por skill (ver abaixo) | Até 8 skills por agente; scripts sem rede e sem instalação de pacotes |

Os limites de cada plataforma mudam; confira a documentação vigente.

### Pacotes ZIP

Os ZIPs prontos estão em [`baixar/`](baixar). Depois de alterar uma skill, regrave-os:

```
python scripts/empacotar_copilot.py --baixar
```

## Requisitos

- Python 3.10 ou superior. No Windows, use `py` no lugar de `python`.
- A maior parte dos scripts usa só a biblioteca padrão.
- Gráficos, apresentações e relatórios: `pip install matplotlib python-pptx python-docx pillow pymupdf`.
- LibreOffice (opcional) para renderizar e conferir apresentações e relatórios. Sem ele, o arquivo é gerado e a conferência visual fica registrada como não verificada.
- `pypdf` é usado pela busca acadêmica no tratamento de PDFs.

### Perfis de execução

- **Perfil Conversacional:** só a leitura da skill, sem scripts. Número calculado sem script sai marcado como não verificado e precisa de recálculo antes do uso.
- **Perfil Núcleo:** biblioteca padrão e pacotes disponíveis no sandbox do Copilot, sem rede nos scripts.
- **Perfil Estendido:** agentes com rede e instalação de pacotes (DuckDB, Polars, Pandera, statsmodels, requests). O script que depende deles declara isso na primeira linha.

## Segurança e dados

- Não cole chaves, senhas ou tokens na conversa. Credenciais, quando necessárias, vão em variáveis de ambiente do próprio computador.
- **Arquivos anexados ou em pastas:** quem avalia se podem ser processados na ferramenta em uso é o servidor. Avaliando que pode, as skills rodam scripts locais sobre eles, inclusive microdados e bases internas, restritas ou com dado pessoal, e levam à conversa só agregados. Havendo sinal de dado pessoal ou restrito sem essa avaliação, a skill pergunta uma vez.
- **"Local" depende da ferramenta:** em chat na nuvem, anexar um arquivo já o envia ao fornecedor.
- As skills não contornam bloqueio, autenticação, CAPTCHA, paywall ou certificado inválido.
- Antes de uso institucional, submeta as skills à avaliação do seu órgão quanto à ferramenta de IA, à classificação dos dados e às normas internas.

## Estrutura do repositório

```
skills/       as oito skills, uma pasta por skill
baixar/       pacotes ZIP prontos para instalar
nucleo/       origem única das regras e scripts compartilhados
scripts/      validador, sincronizador, empacotador e executor de testes
tests/        testes do núcleo e dos scripts de manutenção
modelo/       modelo de SKILL.md
exemplos/     exemplo completo de coleta e conciliação do IPCA
avaliacoes/   catálogo de skills planejadas, perfis de agente e casos de roteamento
CONTRATO.md   regras que toda skill segue
ROADMAP.md    plano de evolução, fases e decisões de arquitetura
```

## Manutenção

Na raiz do repositório:

| Comando | O que faz |
|---|---|
| `python scripts/sincronizar_nucleo.py` | Copia o núcleo para as skills que o usam |
| `python scripts/sincronizar_nucleo.py --verificar` | Confere se as cópias são idênticas à origem |
| `python scripts/validar_biblioteca.py` | Valida as skills contra o contrato |
| `python scripts/testes.py` | Executa todos os testes (requer os pacotes listados em Requisitos) |
| `python scripts/empacotar_copilot.py --baixar` | Regrava os pacotes ZIP prontos em `baixar/` |
| `python scripts/avaliar_roteamento.py estatico` | Confere gatilhos negativos, casos de roteamento e perfis de agente |
| `python scripts/avaliar_roteamento.py pontuar RESPOSTAS.json` | Pontua as escolhas de skill registradas de um modelo ou plataforma |

O código de saída é 0 quando não há erro e 1 quando há. Para mudar uma regra comum, edite o
arquivo em `nucleo/` e sincronize; não edite a cópia dentro da skill.

## Estado de verificação

Versão 1.1.0, 4 de dezembro de 2026. O que mudou nesta revisão, em resumo:
contrato semântico de saída dos scripts (`nucleo/contrato-saida.md`);
classificação explícita e completude com justificativa no manifesto;
tolerâncias pré-registradas na conciliação; rubrica de auditoria por perfis
com controles obrigatórios; tabela única de métricas de publicação
(`nucleo/metricas.md`) para relatórios e apresentações; avaliação de
qualidade na busca acadêmica; verificação de links e afirmações na pesquisa
profunda; e os pacotes ZIP em `baixar/` regravados.

- Na rodada de empacotamento final de 4 de dezembro de 2026, a suíte
  completa tem 449 testes: **0 falhas, 2 pulados** (ambiente virtual
  Python 3.12.3 em Linux, com `python-pptx` 1.0.2, `python-docx` 1.2.0,
  `pymupdf` 2.2 e LibreOffice). No Python do sistema (3.12.3, sem
  `python-pptx` e sem PyMuPDF), a mesma suíte registra 1 falha e 24 erros,
  todos por dependência ausente. O validador em modo de desenvolvimento
  passava nas 6 skills, com 23 avisos sobre avaliações de comportamento
  sem resultado. Em 7/12/2026 os 31 casos pendentes foram executados e
  julgados por agentes separados (seção 10 de `TESTES.md`). Detalhes, ambiente completo e o
  que ficou sem verificação em [`TESTES.md`](TESTES.md). A portabilidade
  por plataforma não foi testada aqui; ver
  [`PORTABILIDADE.md`](PORTABILIDADE.md).
- Cada skill tem casos de avaliação de comportamento em `evals/casos.json`.
  Em `govbr-auditoria`, 3 dos 6 casos foram executados por script/CLI e
  registrados em [`evals/registro.json`](skills/govbr-auditoria/evals/registro.json)
  (recálculo com divergência detectada e 2 casos de rubrica, todos com o
  resultado esperado). Em `govbr-dados`, 4 dos 9 casos têm execução
  registrada, todos em [`evals/registro.json`](skills/govbr-dados/evals/registro.json):
  sem a skill o resultado foi parcial em três e não atendeu em um; com ela,
  os quatro atenderam. As execuções com skill dos dois casos de arquivo
  local foram feitas na sessão que implementou a mudança e não são
  independentes; as demais não são. **Os demais 28 casos ainda não foram
  executados com modelo.** Por isso o portão de publicação
  (`python scripts/validar_biblioteca.py --publicacao`) ainda reprova 4
  skills pela ausência de `evals/registro.json`.

### Caráter experimental: o que continua sem verificação

Esta biblioteca é experimental. Nada abaixo foi verificado nesta rodada,
e nenhum uso dispensa a conferência e a responsabilidade de uma pessoa.

1. **Avaliações de comportamento com modelo: 28 dos 35 casos pendentes.**
   Só `govbr-auditoria` (3 casos, por script/CLI) e `govbr-dados` (4 casos,
   de 2–3 de dezembro de 2026) têm resultados registrados. Os demais 28
   casos exigem execução com modelo, com e sem skill, e nenhum foi
   executado. Por isso o portão de publicação
   (`python scripts/validar_biblioteca.py --publicacao`) reprova 4 skills.
2. **Plataformas de destino: nenhuma das 6 testada.** Claude, Codex,
   Copilot, Gemini, Antigravity e OpenCode não foram executados aqui; ver
   [`PORTABILIDADE.md`](PORTABILIDADE.md), onde nenhuma célula é
   demonstrada.
3. **Fontes oficiais: 60 das 65 entradas não retestadas.** Só SIOP,
   Tesouro Transparente, TCU, Ipeadata e Datasus foram retestadas por HTTP
   em 4 de dezembro de 2026; as demais permanecem com o status anterior.
4. **Windows não testado.** Todos os testes rodaram em Linux. O uso de
   `py` no Windows, os caminhos e o LibreOffice no Windows não foram
   testados.
5. **Rubrica de auditoria: defeitos P0 corrigidos em 5 de dezembro de 2026.**
   O formato legado nunca produz `apto_para_revisao_humana` (todo parecer
   legado é bloqueado com motivo `formato_legado`); controles essenciais por
   perfil jamais podem ser dispensados como `nao_aplicavel`; justificativa
   genérica de dispensa é rejeitada; e o vocabulário da saída segue o
   contrato semântico (`coverage_status` `completa`, sem `integral`).
   Regressão em `skills/govbr-auditoria/tests/test_calcular_rubrica.py`
   (classe `RegressaoRodadaCorrecoes`): os testes falham na versão anterior
   e passam após a correção.
- O acesso a fontes externas foi testado em 2 e 4 de dezembro de 2026. O
  [registro de fontes](nucleo/fontes-oficiais.csv) tem 65 entradas, cada
  uma com status; 26 ainda estão marcadas como não verificadas. Em 4 de
  dezembro foram retestadas SIOP (parcial: redireciona para a tela de
  login), Tesouro Transparente, TCU, Ipeadata e Datasus (verificadas).
  Detalhes em [como usar o registro](nucleo/fontes-oficiais.md) e em
  [`TESTES.md`](TESTES.md).

## Licença e procedência

MIT. Consulte [LICENSE](LICENSE). A procedência dos materiais adaptados está na seção 10 do
[contrato](CONTRATO.md). Manuais e arquivos de marca do portal gov.br seguem licença própria:
cite a fonte e não redistribua versões alteradas.

---

## Tutorial para iniciantes

### Primeiro, o que é isso?

- **Agente de IA** é o programa ou site de inteligência artificial com que você conversa e que também executa tarefas: Claude, ChatGPT, Gemini, Antigravity, Copilot.
- **Skill** (ou "habilidade") é um pacote com instruções que ensina o agente a fazer um tipo de trabalho do jeito certo. Você instala uma vez e ele passa a usar quando o pedido combina.
- **ZIP** é uma pasta compactada em um único arquivo. Nas instalações abaixo, normalmente **você não precisa abri-lo**.

Você não precisa saber programar nem instalar as oito. Comece por uma.

### Passo 1: baixar

#### Jeito mais fácil: baixe só a skill que você quer

Escolha a coluna do seu agente e clique em **Baixar**. O arquivo vai para a pasta **Downloads**.

| Skill | Para Claude, ChatGPT e Antigravity | Para Gemini e Copilot |
|---|---|---|
| **govbr-dados**: Dados públicos e avaliação de políticas | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/claude-chatgpt-antigravity/govbr-dados.zip) | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/gemini-copilot/govbr-dados-gemini-copilot.zip) |
| **govbr-ibge**: Dados oficiais do IBGE | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/claude-chatgpt-antigravity/govbr-ibge.zip) | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/gemini-copilot/govbr-ibge-gemini-copilot.zip) |
| **govbr-transparencia**: Dados do Portal da Transparência | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/claude-chatgpt-antigravity/govbr-transparencia.zip) | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/gemini-copilot/govbr-transparencia-gemini-copilot.zip) |
| **govbr-auditoria**: Conferir um trabalho antes de usar | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/claude-chatgpt-antigravity/govbr-auditoria.zip) | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/gemini-copilot/govbr-auditoria-gemini-copilot.zip) |
| **govbr-busca-academica**: Buscar artigos científicos | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/claude-chatgpt-antigravity/govbr-busca-academica.zip) | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/gemini-copilot/govbr-busca-academica-gemini-copilot.zip) |
| **govbr-pesquisa-profunda**: Pesquisar normas e fontes oficiais | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/claude-chatgpt-antigravity/govbr-pesquisa-profunda.zip) | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/gemini-copilot/govbr-pesquisa-profunda-gemini-copilot.zip) |
| **govbr-apresentacoes**: Fazer e conferir slides | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/claude-chatgpt-antigravity/govbr-apresentacoes.zip) | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/gemini-copilot/govbr-apresentacoes-gemini-copilot.zip) |
| **govbr-relatorios**: Fazer notas técnicas e relatórios | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/claude-chatgpt-antigravity/govbr-relatorios.zip) | [⬇️ Baixar](https://github.com/cardososampaio/skills-servico-publico-br/raw/main/baixar/gemini-copilot/govbr-relatorios-gemini-copilot.zip) |

As duas colunas têm o mesmo conteúdo. Muda só a forma como o ZIP é organizado, porque cada plataforma exige um formato.

<details>
<summary><b>Outro jeito: baixar o repositório inteiro pelo botão Code</b></summary>

1. Suba até o topo desta página.
2. Clique no botão verde **Code**.
3. No menu que abre, clique em **Download ZIP**.
4. Vá à pasta **Downloads**, clique no arquivo com o botão direito e escolha **Extrair tudo** (no Mac, dê dois cliques).
5. Abra a pasta extraída e entre em **baixar**. Ali estão os ZIPs prontos de cada skill.

**Atenção:** o ZIP grande, do repositório inteiro, não é o que se envia ao agente. Envie o ZIP de uma skill, que está dentro de `baixar`.

</details>

### Passo 2: o atalho que costuma funcionar

Em muitos agentes basta **anexar o ZIP na conversa** (botão de clipe ou **+**) e escrever:

> Instale a skill que está neste arquivo ZIP. Depois me confirme se ela aparece na minha lista de skills.

Depois confira na tela de skills do seu agente se ela realmente apareceu. Se o agente só leu o arquivo, sem instalar, use o passo a passo abaixo.

### Passo 3: passo a passo por ferramenta

Clique no nome da sua ferramenta. Os passos seguem a documentação oficial consultada em 2 de dezembro de 2026; nomes de botões, planos e telas mudam com frequência e podem aparecer em inglês ou português.

<details>
<summary><b>Claude: site (claude.ai), aplicativo e Cowork</b></summary>

Use o ZIP da coluna **Claude, ChatGPT e Antigravity**. A instalação de skills está disponível inclusive no plano gratuito.

1. Entre em [claude.ai](https://claude.ai) ou abra o aplicativo do Claude.
2. Em **Settings / Configurações → Capabilities / Capacidades**, ligue a execução de código e criação de arquivos (*Code execution and file creation*).
3. Abra **Customize / Personalizar → Skills** ([atalho](https://claude.ai/customize/skills)).
4. Clique em **+**, depois em **Create skill**, depois em **Upload a skill**.
5. Escolha o ZIP baixado e confira se a skill ficou ligada.

**Cowork (modo de tarefas):** disponível em planos pagos. Na caixa de mensagem, escolha **Cowork** e descreva a tarefa; as skills ligadas na sua conta podem ser usadas. Em algumas contas chat e Cowork já aparecem juntos, sem esse seletor.

**Em órgãos com plano Team ou Enterprise,** o administrador precisa habilitar skills. Se o botão não aparecer, fale com a área de TI.

Fontes: [Usar skills no Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) e [Começar no Cowork](https://support.claude.com/en/articles/13345190-get-started-with-claude-cowork).

</details>

<details>
<summary><b>ChatGPT: site, Work e aplicativo de computador</b></summary>

Use o ZIP da coluna **Claude, ChatGPT e Antigravity**. O que você consegue fazer depende do plano.

**Planos Business, Enterprise, Edu ou Healthcare (pelo site):**

1. Entre em [chatgpt.com](https://chatgpt.com).
2. Na barra lateral, clique em **Plugins**.
3. Abra a aba **Skills**.
4. Clique em **Add** (em algumas telas, **Create** ou **New skill**) e depois em **Upload from your computer**.
5. Escolha o ZIP. O ChatGPT verifica o arquivo antes de liberar a skill.
6. Para usar no chat ou no Work, descreva a tarefa ou digite **@** e escolha a skill.

**Planos pessoais (gratuito, Go, Plus, Pro):** pela documentação da OpenAI, skills avulsas funcionam no **aplicativo do ChatGPT para computador** (e no Codex), e o envio pelo site pode não aparecer.

1. Instale e abra o aplicativo do ChatGPT.
2. Em uma tarefa (Work ou Codex), anexe o ZIP e peça: *"Instale esta skill na minha pasta de skills."*
3. Confira em **Skills**, na barra lateral.

Também é possível pedir, sem baixar nada: *"$skill-installer instale a skill de https://github.com/cardososampaio/skills-servico-publico-br/tree/main/skills/govbr-dados"* (troque o nome no fim pela skill desejada).

Fontes: [Skills no ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) e [Build skills](https://learn.chatgpt.com/docs/build-skills).

</details>

<details>
<summary><b>Gemini: site (gemini.google.com), tarefas e celular</b></summary>

Use o ZIP da coluna **Gemini e Copilot**. É preciso ter 18 anos ou mais e estar conectado.

1. No computador, entre em [gemini.google.com](https://gemini.google.com).
2. Na barra lateral, clique em **Personalizar** (se não aparecer, clique antes em **Mais**).
3. No alto, clique em **Habilidades**.
4. Clique em **Criar → Fazer upload**.
5. Escolha o ZIP, clique em **Abrir**, revise e clique em **Criar**.
6. Em uma conversa ou **tarefa**, digite **@** ou **/** e escolha a habilidade. O Gemini também pode usá-la sozinho quando for relevante.

**Limite importante:** no Gemini, os scripts das habilidades não acessam a internet. Nas pesquisas e coletas de dados, o agente precisa usar a busca dele ou um arquivo que você enviar.

Fonte: [Criar e gerenciar habilidades no Gemini](https://support.google.com/gemini/answer/17094296?hl=pt-BR).

</details>

<details>
<summary><b>Antigravity (Google): aplicativo de computador</b></summary>

Use o ZIP da coluna **Claude, ChatGPT e Antigravity**.

1. Baixe o aplicativo em [antigravity.google/download](https://antigravity.google/download), instale e entre com sua conta.
2. Crie um projeto apontando para uma pasta do seu computador, ou comece a conversar pela tela inicial.
3. Anexe o ZIP, ou coloque-o na pasta do projeto, e peça:

> Descompacte este ZIP em ~/.gemini/config/skills/ para que a skill fique disponível em todos os meus projetos. Confirme o caminho final do arquivo SKILL.md.

4. O agente pode pedir permissão para mexer em arquivos. Leia antes de aprovar.
5. Abra uma conversa nova. Para chamar a skill, digite **/** seguido do nome, como `/govbr-dados`.

**Fazendo à mão no Windows:** extraia o ZIP e mova a pasta da skill para `C:\Users\SEU_USUARIO\.gemini\config\skills\`. No fim deve existir `...\skills\govbr-dados\SKILL.md`.

Fonte: [Agent skills no Antigravity](https://antigravity.google/docs/skills/).

</details>

<details>
<summary><b>Microsoft 365 Copilot: criando um agente</b></summary>

Use o ZIP da coluna **Gemini e Copilot**. Requer uma assinatura do Microsoft 365 com Copilot Chat, e o órgão pode restringir a função.

1. Abra o [Copilot](https://m365.cloud.microsoft).
2. Clique em **Agents & Skills** (Agentes) e depois em **New agent** (Novo agente).
3. Na aba **Configure**, abra **Skills** e clique em **Add**.
4. Envie o ZIP completo, sem extrair.
5. Revise e teste na aba **Try it**.

Cada agente aceita até 8 skills. Os scripts não acessam a internet. Por isso, no Copilot a
`govbr-ibge` não consulta o IBGE por script: ela indica tabela, variável e recorte e trabalha
com a exportação CSV que você baixar do portal SIDRA. Do mesmo modo, a `govbr-transparencia` não
baixa arquivos nem consulta a API do Portal da Transparência: ela indica o conjunto e o período e
confere o arquivo oficial que você baixar e anexar. Combinações sugeridas de até 8 skills
por agente estão em [`avaliacoes/catalogo.json`](avaliacoes/catalogo.json).

Fonte: [Adicionar skills no Agent Builder](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/agent-builder-add-skills).

</details>

<details>
<summary><b>Claude Code, Codex e OpenCode</b></summary>

Anexe ou indique o ZIP e peça ao agente para instalar na pasta de skills dele. Os caminhos estão em [Instalação para quem usa terminal](#instalação-para-quem-usa-terminal).

</details>

### Passo 4: testar

Abra uma conversa nova e peça, citando a skill. Por exemplo:

| Skill | Pedido de teste |
|---|---|
| govbr-dados | "Use a skill govbr-dados: qual foi a variação do IPCA em fevereiro de 2025? Mostre a fonte." |
| govbr-ibge | "Use a skill govbr-ibge: qual a população estimada mais recente de Caruaru (PE)? Mostre a tabela e a data." |
| govbr-transparencia | "Use a skill govbr-transparencia: baixe o CEIS mais recente e diga se o CNPJ que eu informar tem sanção vigente hoje." |
| govbr-auditoria | "Use a skill govbr-auditoria e confira este relatório." (anexe um arquivo sem dados pessoais) |
| govbr-busca-academica | "Use a skill govbr-busca-academica e encontre estudos sobre governo digital em municípios." |
| govbr-pesquisa-profunda | "Use a skill govbr-pesquisa-profunda e verifique o que a norma vigente diz sobre este tema." |
| govbr-apresentacoes | "Use a skill govbr-apresentacoes e transforme este texto em cinco slides." |
| govbr-relatorios | "Use a skill govbr-relatorios e escreva o rascunho de uma nota técnica com base neste material." |

Nem toda ferramenta executa todos os scripts. Se o agente disser que não conseguiu rodar uma conferência, trate aquele ponto como **não verificado**.

### Antes de usar no trabalho

O Ministério da Gestão propõe cinco perguntas antes de usar IA ([notícia de 25 de novembro de 2026](https://www.gov.br/gestao/pt-br/assuntos/noticias/2026/novembro/inteligencia-artificial-no-servico-publico-mgi-divulga-guia-com-10-cenarios-praticos-para-uso-no-dia-a-dia-dos-servidores)):

1. A tarefa é adequada para a ferramenta?
2. Que informações serão compartilhadas?
3. O órgão autoriza esse uso?
4. Como o resultado será conferido?
5. O que pode acontecer se a IA errar?

- **Antes de anexar um arquivo** com dado pessoal, sigiloso ou restrito, avalie se as regras do seu órgão permitem. Em chat na nuvem, anexar já envia o arquivo ao fornecedor; evite contas pessoais ou gratuitas para isso. Em agente instalado no computador, deixe o arquivo numa pasta: os scripts o processam ali e só os totais vão para a conversa.
- Instale skills só de fontes em que confia. Se tiver dúvida, peça à TI do seu órgão para revisar o conteúdo.
- Consulte os [guias de IA para servidores públicos](https://www.gov.br/governodigital/pt-br/infraestrutura-nacional-de-dados/inteligencia-artificial/guias-de-ia) do Governo Digital e as normas do seu órgão ou ente.

### Deu errado?

| Problema | O que tentar |
|---|---|
| A opção de skills não aparece | Verifique o plano, ligue a execução de código (Claude) ou fale com o administrador |
| O envio do ZIP falha | Confira se baixou o ZIP da coluna certa e não o do repositório inteiro |
| O agente não usa a skill | Confira se está ligada e cite o nome dela no pedido |
| Nada funciona | Anexe o ZIP na conversa e peça para o agente ler o arquivo `SKILL.md` e seguir as instruções. Não é uma instalação, mas permite experimentar |

[⬆️ Voltar ao início](#skills-para-o-serviço-público-no-brasil)
