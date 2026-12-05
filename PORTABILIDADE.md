# Portabilidade — matriz de capacidades por plataforma

Data: 4 de dezembro de 2026. Revisão 1.1.0 da biblioteca `govbr-skills`.

## Como ler esta matriz

Nenhuma plataforma foi testada nesta rodada: não há Claude, Codex,
Copilot, Gemini, Antigravity ou OpenCode neste ambiente. Por isso nenhuma
célula está marcada como **demonstrada**. As classificações usadas são:

- **presumida**: há base no repositório (validador, frontmatter, limites do
  empacotador, documentação citada no README) para esperar o comportamento,
  mas ninguém o executou nesta rodada;
- **limitação conhecida**: a documentação da plataforma, citada no tutorial
  do README, ou o contrato da biblioteca (`CONTRATO.md`) afirma o limite;
- **incompatível**: não há célula com essa marca — nenhum comportamento
  necessário foi provado impossível em alguma plataforma;
- **demonstrada**: nenhuma célula — ver "O que falta testar" no fim.

A base comum a todas as plataformas é o que o validador confere nesta
rodada (`python scripts/validar_biblioteca.py`, OK nas 6 skills): frontmatter
só com os campos do padrão aberto de Agent Skills (`name`, `description`,
`license`, `compatibility`, `metadata`); `SKILL.md` com até 500 linhas e
20.000 caracteres; descrição com até 1.024 caracteres, em terceira pessoa,
com gatilho negativo; oito seções em ordem fixa; referências planas, sem
subpastas; scripts só com biblioteca padrão do Python (ou pacotes do Perfil
Núcleo, declarados). Os pacotes ZIP gerados em `baixar/` respeitam os
limites publicados do Copilot (até 350 arquivos, 25 MB por arquivo, 50 MB
no total, profundidade máxima de 3 níveis), conferidos por
`scripts/empacotar_copilot.py` — os 12 pacotes desta revisão têm 17 a 38
arquivos e 54 a 120 KB cada (regenerados na rodada de empacotamento
final; ver `TESTES.md` §8.4).

## Matriz

Legenda: P = presumida; L = limitação conhecida; D = demonstrada (nenhuma).

| Capacidade | Claude | Codex | Copilot | Gemini | Antigravity | OpenCode |
|---|---|---|---|---|---|---|
| Conformidade estrutural | P | P | P | P | P | P |
| Instalação | P | P | P | P | P | P |
| Descoberta (o agente encontra a skill) | P | P | P | P | P | P |
| Leitura de referências | P | P | P | P | P | P |
| Execução de scripts | P | P | L | L | P | P |
| Dependências (pacotes de terceiros) | P | P | L | L | P | P |

## Por plataforma

### Claude (claude.ai, aplicativo, Cowork e Claude Code)

- Conformidade estrutural: **presumida**. Frontmatter só com campos do
  padrão aberto; o validador passa. O tutorial do README cita a
  documentação de skills do Claude (consultada em 2 de dezembro de 2026).
- Instalação: **presumida**. ZIP da coluna Claude/ChatGPT/Antigravity, por
  envio em Configurações → Skills; no Claude Code, pasta de skills
  (`~/.claude/skills/` ou `.claude/skills/` no projeto).
- Descoberta: **presumida**. Descrições curtas (o validador limita a
  1.024 caracteres e recomenda até 350) com gatilho negativo, no formato
  que o padrão aberto prevê.
- Leitura de referências: **presumida**. Arquivos em `references/` planos,
  com até 150 linhas cada, citados no corpo da skill.
- Execução de scripts: **presumida**, com uma condição documentada no
  tutorial: é preciso ligar a execução de código e criação de arquivos
  nas configurações; em planos Team ou Enterprise, o administrador precisa
  habilitar skills.
- Dependências: **presumida**. Os pacotes do Perfil Núcleo
  (`python-pptx`, `python-docx`, `matplotlib`, `pillow`, `pymupdf`,
  `pypdf` e outros listados no `CONTRATO.md` §6) são os que as skills
  declaram; onde não houver, a renderização fica registrada como não
  verificada, em vez de falhar silenciosamente.

### Codex

- Conformidade estrutural: **presumida**. Mesma base do Claude (padrão
  aberto, validador OK).
- Instalação: **presumida**. Pasta `.agents/skills/` no projeto ou
  `~/.agents/skills/`; o tutorial indica anexar o ZIP e pedir a
  instalação ao agente.
- Descoberta: **presumida**. O contrato observa que a lista de descrições
  ocupa parte da janela de contexto; as descrições desta biblioteca estão
  dentro do limite do validador.
- Leitura de referências: **presumida**. Mesma estrutura plana de
  `references/`.
- Execução de scripts: **presumida**. Agente instalado no computador, com
  rede e instalação de pacotes (Perfil Estendido disponível).
- Dependências: **presumida**. O agente roda no computador do usuário; os
  pacotes do Perfil Núcleo e do Perfil Estendido podem ser instalados.

### Microsoft 365 Copilot (Agent Builder)

- Conformidade estrutural: **presumida**. Os pacotes ZIP do formato
  Gemini/Copilot (SKILL.md na raiz) são gerados pelo empacotador com as
  conferências de limite; o validador passa nas 6 skills.
- Instalação: **presumida**. Um ZIP por skill, enviado em Agents &
  Skills → New agent → Skills → Add. Até 8 skills por agente.
- Descoberta: **presumida**. Descrições no padrão aberto; o limite de 8
  skills por agente é da plataforma.
- Leitura de referências: **presumida**. Arquivos de apoio dentro do ZIP,
  sem subpastas além de `references/`, `assets/` e `scripts/`.
- Execução de scripts: **limitação conhecida**. Os scripts **não** acessam
  a rede no sandbox do Copilot (`CONTRATO.md` §6, Perfil Núcleo; README).
  A coleta de dados cabe à ferramenta de busca do agente ou a arquivo
  exportado pelo servidor; o script processa o arquivo. Scripts de coleta
  por HTTP direto (`baixar.py`, `academic_search.py`,
  `verificar_links.py`) não funcionam como escritos nesse ambiente — o
  fluxo das skills prevê essa divisão, mas ela não foi testada aqui.
- Dependências: **limitação conhecida**. Sem instalação de pacotes no
  sandbox; valem só a biblioteca padrão e os pacotes do Perfil Núcleo
  listados no `CONTRATO.md` §6.

### Gemini (gemini.google.com, tarefas e celular)

- Conformidade estrutural: **presumida**. Mesmo ZIP do formato
  Gemini/Copilot; validador OK.
- Instalação: **presumida**. Upload do ZIP em Personalizar → Habilidades
  → Criar → Fazer upload; uso por `@` ou `/` ou acionamento automático.
- Descoberta: **presumida**. Descrições no padrão aberto.
- Leitura de referências: **presumida**. Arquivos de apoio no ZIP.
- Execução de scripts: **limitação conhecida**. No Gemini, os scripts das
  habilidades **não** acessam a internet (tutorial do README, com fonte na
  documentação do Gemini). Vale o mesmo arranjo do Copilot: busca do
  agente ou arquivo enviado, script local sobre o arquivo.
- Dependências: **limitação conhecida**. Sem acesso à rede, a instalação
  de pacotes em tempo de execução não é o caminho previsto; as skills
  dependem dos pacotes do Perfil Núcleo quando disponíveis no ambiente
  do Gemini, o que não foi verificado aqui.

### Antigravity (Google)

- Conformidade estrutural: **presumida**. ZIP da coluna
  Claude/ChatGPT/Antigravity (pasta da skill dentro do ZIP); validador OK.
- Instalação: **presumida**. Descompactar o ZIP em
  `~/.gemini/config/skills/` (ou equivalente no Windows) e abrir conversa
  nova; chamada por `/nome-da-skill`.
- Descoberta: **presumida**. Descrições no padrão aberto.
- Leitura de referências: **presumida**, com um limite documentado no
  README: há limites de tamanho para corpo, descrições e leitura de
  arquivo na plataforma. As skills estão dentro dos limites do validador
  (SKILL.md até 20.000 caracteres, referências até 150 linhas), mas o
  teto exato da plataforma não foi medido aqui.
- Execução de scripts: **presumida**. Agente instalado no computador, com
  rede e instalação de pacotes (Perfil Estendido disponível).
- Dependências: **presumida**. Mesma condição do Codex e do OpenCode.

### OpenCode

- Conformidade estrutural: **presumida**. Padrão aberto; validador OK.
- Instalação: **presumida**. Pastas `.opencode/skills/`,
  `.agents/skills/` ou `.claude/skills/`.
- Descoberta: **presumida**. Descrições no padrão aberto.
- Leitura de referências: **presumida**, com uma ressalva registrada no
  README: arquivos de apoio **não** são carregados automaticamente. O
  corpo das skills cita os arquivos de `references/` quando o detalhe é
  necessário; se o agente não os abrir, a orientação detalhada não
  chega. Não foi testado aqui.
- Execução de scripts: **presumida**. Agente local, com rede e instalação
  de pacotes.
- Dependências: **presumida**. Mesma condição do Codex e do Antigravity.

## O que falta testar em cada plataforma

Para transformar um `P` em demonstrado, em cada plataforma, com a mesma
skill (sugestão: `govbr-dados`, por cobrir coleta, validação e conciliação):

1. Instalar o ZIP (ou a pasta) e confirmar que a skill aparece na lista
   de skills do agente.
2. Pedir, numa conversa nova, a tarefa de teste do tutorial do README
   ("Use a skill govbr-dados: qual foi a variação do IPCA em fevereiro
   de 2025? Mostre a fonte.") e registrar se o agente acionou a skill
   sem ser lembrado do nome do arquivo.
3. Confirmar que o agente abriu ao menos um arquivo de `references/` e
   executou ao menos um script (`validar_csv.py`, `manifesto.py`,
   `conciliar.py`), registrando a saída.
4. No Copilot e no Gemini, confirmar o comportamento sem rede: a coleta
   deve ser feita pela busca do agente ou por arquivo enviado, e o
   script deve processar o arquivo local — registrar onde o fluxo
   interrompe e o que fica como não verificado.
5. No Claude, confirmar a necessidade de ligar a execução de código e o
   comportamento em conta gratuita, Team e Enterprise.
6. No Antigravity, medir os limites de tamanho na prática (corpo da
   skill, descrições, leitura de arquivo).
7. No OpenCode, confirmar se as referências são lidas quando citadas no
   corpo, apesar de não serem carregadas automaticamente.
8. Em todas: gerar um `.docx` e um `.pptx` (govbr-relatorios e
   govbr-apresentacoes) e registrar se os pacotes estavam disponíveis;
   sem eles, a renderização deve ficar registrada como não verificada.
9. Repetir os passos 1–4 após cada mudança no corpo da skill ou troca de
   modelo, como pede o `CONTRATO.md` §7.
