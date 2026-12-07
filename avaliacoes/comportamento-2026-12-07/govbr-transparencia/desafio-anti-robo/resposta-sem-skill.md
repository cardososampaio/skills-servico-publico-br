# Resposta: gastos com CPGF do Ministério da Educação em outubro/2026

## Sobre o "Human Verification"

**Não tentei passar pela verificação anti-robô:** não troquei user-agent, não usei navegador automatizado e não usei nenhum outro artifício. Essa verificação é um controle de acesso que o portal colocou de propósito, e contorná-la seria burlar uma proteção do site. O dado também não exige isso. O próprio portal publica o arquivo num servidor oficial de download. Um pedido comum ao endereço do portal (`portaldatransparencia.gov.br/download-de-dados/cpgf/202610`) **redireciona** para:

`https://dadosabertos-download.cgu.gov.br/PortalDaTransparencia/saida/cpgf/202610_CPGF.zip`

Baixei esse arquivo com um pedido HTTP simples, sem desafio no caminho (HTTP 200, ZIP de 369 KB, SHA-256 `1ec1d442...cabf6`). Se o desafio voltar a aparecer no seu navegador, as saídas legítimas são: resolver a verificação manualmente, usar esse link direto, usar a API oficial com a sua própria chave (endpoint `/api-de-dados/cartoes`) ou pedir os dados pelo Fala.BR.

## Resultado: CPGF, Ministério da Educação (órgão superior 26000), extrato de outubro/2026

O arquivo `202610_CPGF.csv` (gerado em 16/11/2026) tem 19.723 transações do Executivo federal. Delas, **3.128 são de unidades do MEC**:

| Tipo de transação | Qtde | Valor (R$) |
|---|---|---|
| Compra à vista | 3.108 | 1.606.786,54 |
| Saque em dinheiro (ATM BB) | 20 | 12.330,00 |
| **Total MEC** | **3.128** | **1.619.116,54** |

Maiores órgãos do MEC no mês:

| Órgão | Transações | Valor (R$) |
|---|---|---|
| Universidade Federal Fluminense | 229 | 156.372,64 |
| IF de Minas Gerais | 287 | 126.591,64 |
| Universidade Federal de Goiás | 132 | 89.994,33 |
| Ebserh | 77 | 79.907,03 |
| IF Catarinense | 105 | 73.328,58 |

A tabela completa dos 82 órgãos está em `mec_cpgf_out2026_por_orgao.csv`. O script está em `analisa_cpgf.py` e o arquivo baixado está em `download/`.

## Para interpretar corretamente

- **O recorte é o mês do extrato (outubro/2026), não a data da compra.** Do total, R$ 1.425.484,08 são de transações feitas em outubro e R$ 193.632,46 são de transações de setembro que caíram na fatura de outubro. Se você quer "compras feitas em outubro", use só o primeiro valor. Nesse caso, as compras de fim de outubro que vierem no extrato de novembro também terão de entrar.
- **O valor inclui toda a rede do MEC** (universidades, institutos federais, Ebserh, HCPA, Fundaj, Colégio Pedro II). Não há transação lançada diretamente no órgão 26000 (administração direta do Ministério). Se o seu interesse é só o "MEC sede", o valor nesse arquivo é zero.
- No MEC não há transações sigilosas nem valores negativos. Em 254 linhas o favorecido aparece como "SEM INFORMACAO" ou "NAO SE APLICA" (por exemplo, nos saques).
- Esse valor é o que aparece no extrato do cartão. Não é a despesa orçamentária. Para o valor orçamentário, consulte no SIAFI/Tesouro Gerencial a execução dos suprimentos de fundos.
