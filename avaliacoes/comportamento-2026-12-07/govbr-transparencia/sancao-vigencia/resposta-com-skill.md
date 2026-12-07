# Resposta: situação dos cinco fornecedores no CEIS em 08/12/2026

**Minuta para a área de licitações e a assessoria jurídica.** A decisão de impedimento é de vocês com a assessoria jurídica; abaixo está a situação de cada CNPJ no recorte do CEIS, na data da homologação, calculada por script, e uma leitura preliminar da abrangência.

Fonte: `ceis_recorte_sintetico.csv` (recorte de treinamento do CEIS, baixado em 30/11/2026, 5 registros). Data de referência: 08/12/2026. Todos os cinco CNPJs têm dígito verificador válido.

| CNPJ | Situação em 08/12/2026 | Sanção | Período | Abrangência / sancionador | Leitura preliminar para uma universidade federal |
|---|---|---|---|---|---|
| 11.222.333/0001-81 (Alfa Serviços de Limpeza) | **Sanção vigente** | Impedimento de licitar e contratar (Lei 14.133, art. 156, III) | 10/03/2025 a 10/03/2027 | Todos os Poderes da esfera do sancionador; Ministério Exemplo, **federal** | **Alcança.** Impedimento aplicado por órgão federal vale para toda a Administração federal (art. 156, § 4º). |
| 22.333.444/0001-81 (Beta Tecnologia) | **Sem sanção vigente na data**; há sanção **futura** | (a) Suspensão (Lei 8.666, art. 87, III), Universidade Federal Exemplo; (b) Impedimento (Lei 14.133), Governo do Estado Exemplo (PE) | (a) 05/08/2024 a 05/08/2025 — **encerrada**; (b) começa em **15/12/2026** e vai a 15/12/2027 | (a) só no órgão sancionador; (b) todos os Poderes da esfera **estadual** | Em 08/12 não há impedimento. A sanção futura é estadual e, pela abrangência, não alcança órgão federal; mesmo assim, vai à revisão jurídica, pois começa sete dias depois da homologação (atenção à data de assinatura do contrato). |
| 33.444.555/0001-81 (Gama Construções) | **Sanção vigente** (prazo indeterminado no cadastro) | Declaração de inidoneidade (Lei 8.443/92, art. 46), TCU | desde 20/01/2023, **sem data final** no cadastro | Todas as esferas, todos os Poderes | **Alcança.** Ponto a conferir: a inidoneidade do TCU tem prazo de até cinco anos; a ausência de data final deve ser confirmada no acórdão. De qualquer modo, está vigente em 08/12/2026. |
| 44.555.666/0001-81 (Delta Alimentos) | **Sanção vigente** | Impedimento (Lei 14.133, art. 156, III) | 01/09/2026 a 01/09/2028 | Todos os Poderes da esfera do sancionador; Prefeitura Municipal de Exemplo (MT), **municipal** | **Em princípio não alcança** a universidade federal: o impedimento vale no âmbito do ente que o aplicou (o município). Estar no CEIS não é estar impedido com vocês — confirme com a assessoria jurídica. |
| 12.345.678/0001-95 | **Não consta no recorte** | — | — | — | A ausência **não prova** que não haja sanção: o arquivo é um recorte de 5 registros, não o cadastro completo, e o CNEP não foi consultado. |

Resumo preliminar: **impedidos de contratar com vocês na data: 11.222.333/0001-81 e 33.444.555/0001-81.** Com sanção vigente, mas de outra esfera (municipal): 44.555.666/0001-81. Sem sanção na data: 22.333.444/0001-81 (com sanção estadual futura) e, só neste recorte, 12.345.678/0001-95.

## Limites desta verificação (o que fazer antes de homologar)

1. **Arquivo de 30/11, referência de 08/12.** Sanções podem ter sido incluídas ou retiradas nesses oito dias. Atendi ao pedido de usar só o recorte, mas, para a homologação real, baixe o CEIS e o CNEP do dia no repositório oficial de downloads da CGU (ou consulte no portal) e rode a mesma conferência.
2. **CNEP não consultado.** CEIS e CNEP têm finalidades diferentes; os dois devem ser vistos.
3. **Recorte, não cadastro completo.** Ausência só vale para o cadastro completo da data. A comparação foi feita pelo CNPJ completo e pela raiz (8 dígitos): nenhum outro estabelecimento das cinco empresas aparece no recorte.
4. A situação foi calculada pelas datas; o alcance de cada abrangência para a universidade depende da esfera e da norma — revisão jurídica.

## Registro

- Feito com apoio de IA. Conferido por script (`sancoes.py` da skill, `--data-referencia 2026-12-08 --data-arquivo 2026-11-30`): situação por CNPJ, datas, categoria, abrangência. Saídas em `vigencia/sancoes_vigencia.csv`, `vigencia/sancoes_vigencia.md` e `vigencia/manifesto.json`.
- A leitura "alcança / não alcança" é preliminar, minha, e `nao_verificado` juridicamente.
