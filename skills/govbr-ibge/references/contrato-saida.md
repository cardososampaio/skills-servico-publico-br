# Contrato semântico de saída

Esquema JSON compartilhado por todo script do núcleo que verifica algo.
Implementação de referência em `scripts/contrato_saida.py`. A cópia é
distribuída para as skills junto com os scripts que a usam.

## Campos

Todo resultado de verificação devolve, no nível superior:

- `execution_status`: `concluido`, `concluido_com_pendencias`, `falhou` ou
  `bloqueado`. Diz apenas se o script rodou até o fim.
- `validation_status`: `valido`, `invalido`, `nao_aplicavel` ou
  `nao_verificado`. Diz se a estrutura do que foi examinado está íntegra.
- `verification_status`: `verificado`, `parcialmente_verificado`,
  `divergente`, `nao_verificado`, `nao_encontrado`, `erro` ou
  `nao_aplicavel`. Diz se o conteúdo foi conferido contra a fonte.
- `coverage_status`: `completa`, `parcial`, `inexistente` ou `desconhecida`.
  Diz quanto do universo declarado foi de fato coberto.
- `blocking_issues`: lista de rótulos fixos (`snake_case`) com cada
  pendência que impede o uso do resultado. Lista vazia significa que não
  há pendência conhecida, não que o resultado esteja aprovado.
- `next_action`: texto curto com o próximo passo humano, sempre presente
  quando `blocking_issues` não está vazia.
- `ok`: booleano de conveniência, mantido por compatibilidade. Nunca é,
  isoladamente, autorização para usar um resultado.

## Os quatro sentidos de "deu certo" não se misturam

- Sucesso computacional (`execution_status`) não é validade estrutural.
- Validade estrutural (`validation_status`) não é verificação factual.
- Verificação factual (`verification_status`) não é encaminhamento
  administrativo: um dado verificado ainda pode exigir decisão humana,
  classificação explícita ou autorização externa antes do uso.
- Cobertura (`coverage_status`) mede o que foi examinado, não a qualidade
  do que foi examinado.

## Modos de execução

- Diagnóstico (`--modo diagnostico`): o script descreve o que encontrou e
  sai com código 0 mesmo com verificações pendentes, desde que cada
  pendência esteja declarada em `blocking_issues` com `next_action`.
  Serve para levantar o estado sem interromper um fluxo de apuração.
- Estrito (`--modo estrito`, padrão): controles obrigatórios não
  verificados, resultados incompletos ou falhas materiais devolvem código
  de saída diferente de 0. É o modo de portão: só passa o que foi
  verificado e coberto.

## Regra central

Código de saída 0 nunca é, isoladamente, autorização para usar um
resultado. Antes de usar, o responsável confere `verification_status`,
`coverage_status` e `blocking_issues`, e registra a decisão fora do
script. Um script não aprova bibliografia, não atesta autenticidade de
produtor e não substitui auditoria externa.
