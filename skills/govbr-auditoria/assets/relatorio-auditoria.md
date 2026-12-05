# Relatório de auditoria técnica

Modelo de relatório de auditoria. Copie e preencha com os dados da auditoria.
Os valores abaixo são o exemplo completo de `assets/parecer-exemplo.json`;
os campos entre colchetes variam a cada auditoria.

## 1. Identificação

- Produto: Relatório sintético de execução orçamentária — órgão fictício, jan–set 2025
- Versão auditada: 1.0 (congelada em `evidence/manifesto.json`)
- Perfis: `analise_quantitativa`, `pesquisa_documental`, `relatorio`
- Tipo de revisão: independente
- Auditor: [nome e unidade]
- Data da auditoria: [data]
- Produtor: [nome e unidade]
- Uso pretendido: [decisão, publicação ou prestação de contas]

## 2. Escopo e artefatos

- Dados brutos: `raw/despesas.csv` (27 linhas, 3 órgãos, meses 2025-01 a 2025-09)
- Tabela canônica de métricas: `evidence/metricas.csv`
- Recálculo independente: `code/recalculo.py`
- Conciliação: `conciliar.py` com `evidence/tolerancias.json` (tolerância absoluta 0.01 em BRL por métrica, com justificativa e pré-registro, conforme o formato exigido por `conciliar.py`)
- Registro de afirmações: `evidence/registro_afirmacoes.md`
- Verificação de referências: `evidence/verificacao.json` (4 verificadas, nenhuma divergente)
- Manifesto: `evidence/manifesto.json`, verificado sem problemas; completude declarada `partial`, coerente com o período jan–set 2025
- Produto final: `outputs/relatorio.pdf` (8 páginas)

## 3. Controles

Controles obrigatórios da união dos perfis: 14. Executados: 14. Falhos: 0.
Pendentes: 0. Dispensados: 0.

| Controle | Estado | Evidência |
|---|---|---|
| `recalculo_independente` | aprovado | `code/recalculo.py` soma pago e empenhado por órgão e mês a partir de `raw/despesas.csv` |
| `conciliacao_metricas` | aprovado | `conciliar.py` sem problemas: 2 métricas comparadas |
| `contrato_e_completude` | aprovado | Contrato em `fontes/contrato.md`: 27 linhas, sem perda |
| `manifesto_verificado` | aprovado | `manifesto.py verificar` sem problemas |
| `metodo_e_incerteza` | aprovado | Método e premissas no capítulo 2 |
| `cobertura_declarada` | aprovado | Relatório delimita o escopo a jan–set 2025 |
| `fonte_primaria_conferida` | aprovado | Portal de transparência do órgão fictício, acesso em 2026-12-01 |
| `vigencia_normas` | aprovado | Norma fictícia 123/2025 vigente, sem revogação |
| `rastreabilidade_afirmacoes` | aprovado | Afirmações do capítulo 3 rastreadas em `evidence/registro_afirmacoes.md` |
| `valores_conferidos` | aprovado | Valores do relatório conferidos contra `metricas.csv` |
| `legibilidade` | aprovado | Relatório de 8 páginas renderizado e inspecionado |
| `conclusoes_proporcionais` | aprovado | Conclusões do capítulo 4 decorrem das métricas, sem atribuição causal |
| `sem_fonte_inventada` | aprovado | 4 referências verificadas, nenhuma divergente |
| `sem_exposicao_indevida` | aprovado | Busca por identificadores e credenciais sem ocorrência |

Partes comprometidas: nenhuma. Partes pendentes: nenhuma.

## 4. Achados

### A-1 (média) — Projeção anual sem intervalo de confiança

- Dimensão: `rigor_metodologico`. Status: reprovado.
- Evidência: projeção anual sem intervalo de confiança no capítulo 2.
- Esperado: projeção acompanhada de incerteza. Obtido: projeção pontual, sem intervalo.
- Consequência: leitor pode tomar a projeção como valor certo.
- Correção: acrescentar intervalo ou retirar a projeção. Reteste: pendente.

### A-2 (baixa) — Rótulos pequenos no gráfico de barras

- Dimensão: `visualizacao`. Status: reprovado.
- Evidência: rótulos pequenos no eixo x do gráfico de barras da página 5.
- Esperado: rótulos legíveis em impressão. Obtido: rótulos com 7 pt.
- Consequência: leitura difícil em impressão.
- Correção: aumentar rótulos para ao menos 9 pt. Reteste: pendente.

## 5. Nota e decisão

Rubrica calculada por `python scripts/calcular_rubrica.py assets/parecer-exemplo.json`:

- Nota bruta: 93,75. Nota normalizada: 93,75. Peso aplicável: 100.
- Dimensões: `exatidao_numerica` 1; `fontes_proveniencia` 1;
  `rigor_metodologico` 0,75; `integridade_dados` 1; `interpretacao` 1;
  `visualizacao` 0,75; `reprodutibilidade` 1; `seguranca_conformidade` 1.
- Decisão: apto para revisão humana. Motivo: controles obrigatórios verificados.

## 6. Encaminhamento

Encaminhar para revisão humana com os achados A-1 e A-2 documentados. A
decisão calculada é proposta de encaminhamento: a aprovação cabe à autoridade
competente. O uso de IA nesta auditoria fica registrado conforme as regras do
órgão.
