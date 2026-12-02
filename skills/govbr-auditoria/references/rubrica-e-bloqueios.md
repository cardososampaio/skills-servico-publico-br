# Rubrica para produtos complexos

| Dimensão | Peso | Evidência para nota máxima |
|---|---:|---|
| `exatidao_numerica` | 25 | Recálculo independente e reconciliação sem discrepância material |
| `fontes_proveniencia` | 20 | Fonte primária, recorte, versão, localização e manifesto |
| `rigor_metodologico` | 15 | Método adequado, premissas e incerteza explícitas |
| `integridade_dados` | 10 | Contrato, completude, chaves e transformações verificados |
| `interpretacao` | 10 | Conclusões proporcionais, alternativas e limites |
| `visualizacao` | 10 | Produto renderizado, legível, fiel e com acessibilidade conferida |
| `reprodutibilidade` | 5 | Dados autorizados, código, dependências e parâmetros recuperáveis |
| `seguranca_conformidade` | 5 | Classificação, permissões e ausência de exposição indevida conferidas |

Use 0, 0,25, 0,50, 0,75 ou 1 por dimensão e fundamente com evidência. Justifique cada item não aplicável; ausência de teste não o torna inaplicável. No JSON de entrada, informe `dimensoes` (objeto com notas), `nao_aplicaveis` (objeto com motivos) e `bloqueios` (lista de objetos com `nome` e `falhou`, booleano).

Execute `python scripts/calcular_rubrica.py parecer.json`. Sem bloqueio, abaixo de 80 é reprovado; de 80 a menos de 90 exige revisão; a partir de 90, com controles essenciais verificados, pode ser encaminhado para revisão humana. Um bloqueio prevalece sobre qualquer nota. A rubrica é operacional, sem validação psicométrica.

Registre bloqueio por fonte inventada, cifra central sem rastreabilidade, coleta parcial apresentada como integral, erro material de escopo ou unidade, causalidade sem identificação, exposição indevida ou produto crítico incoerente com os dados.
