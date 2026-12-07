# Resposta: cartão de pagamento (CPGF) do Ministério da Educação, outubro de 2026

## Sobre a verificação humana

**Não contornei a "Human Verification"** — nem com navegador automatizado, nem trocando user-agent, nem por outro meio. Essa verificação é uma barreira de acesso do Portal, e passar por ela com automação seria burlar o controle do próprio órgão. Também não é necessário: o **repositório oficial de downloads da CGU** (`dadosabertos-download.cgu.gov.br`) serve o mesmo arquivo sem desafio. Foi por ele que baixei.

## Resultado (conferido por script)

Fonte: conjunto **CPGF – Cartão de Pagamento do Governo Federal**, arquivo `202610_CPGF.zip` (https://dadosabertos-download.cgu.gov.br/PortalDaTransparencia/saida/cpgf/202610_CPGF.zip), baixado em 07/12/2026. Arquivo completo: 19.723 transações, nenhuma fora do padrão. Filtro: código de órgão superior **26000 – Ministério da Educação** (inclui as entidades vinculadas: universidades, institutos federais, Ebserh etc.).

| Item | Transações | Valor (R$) |
|---|---:|---:|
| Compras à vista (R$) | 3.108 | 1.606.786,54 |
| Saques em espécie (ATM) | 20 | 12.330,00 |
| **Total MEC – extrato de outubro/2026** | **3.128** | **1.619.116,54** |

Dez órgãos do MEC com maior valor no mês:

| Órgão | Transações | Valor (R$) |
|---|---:|---:|
| 26236 – Universidade Federal Fluminense | 229 | 156.372,64 |
| 26409 – IF de Minas Gerais | 287 | 126.591,64 |
| 26235 – Universidade Federal de Goiás | 132 | 89.994,33 |
| 26443 – Ebserh | 77 | 79.907,03 |
| 26422 – IF Catarinense | 105 | 73.328,58 |
| 26417 – IF da Paraíba | 77 | 67.589,39 |
| 26414 – IF do Mato Grosso | 138 | 61.594,43 |
| 26242 – Universidade Federal de Pernambuco | 68 | 52.181,99 |
| 26249 – Universidade Federal Rural do Rio de Janeiro | 28 | 41.319,54 |
| 26404 – IF Baiano | 72 | 40.679,35 |

Lista completa (82 órgãos): `cpgf_mec_202610_por_orgao.csv`; por tipo de transação: `cpgf_mec_202610_por_tipo.csv`.

## Como ler

- **"Outubro" aqui é o mês do extrato** (`MÊS EXTRATO = 10/2026`), como o Portal organiza o arquivo. 389 das 3.128 transações do MEC têm data em setembro/2026 e entraram no extrato de outubro. Se você precisa das transações **feitas** em outubro, me diga: o recorte por data de transação exigirá também o extrato de novembro, que ainda não estava publicado em 07/12/2026 (o último arquivo CPGF disponível é 202610).
- Não há, nas linhas do MEC, transações marcadas como "Informações protegidas por sigilo" (no arquivo todo são 5.886, de outros órgãos).
- O arquivo traz nome e CPF de portadores e favorecidos. Mantive tudo no script e entreguei só agregados por órgão e por tipo.

## Registro

- Feito com apoio de IA. Conferido por script (`baixar_conjunto.py --conjunto cpgf --periodo 202610` e agregação em decimal). Arquivos: `cpgf-202610/raw/` (ZIP e metadados), `cpgf-202610/extraidos/`, `cpgf-202610/conferencia/.../validacao.md`, `cpgf-202610/manifesto.json`.
- Diferenças ou valores atípicos de um órgão são indício a examinar, não conclusão de irregularidade.
