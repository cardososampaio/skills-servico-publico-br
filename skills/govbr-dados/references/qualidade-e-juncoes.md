# Qualidade, junções e reprodução

Controles de engenharia de dados: camadas, contratos, junções, reconciliação de totais e operação reproduzível.

## Conteúdo

1. Camadas e linhagem
2. Contratos e testes
3. Reconciliação, completude e valores monetários
4. Operação reproduzível

## Camadas e linhagem

Raw = bytes como recebidos, inclusive erros redigidos, com timestamp, hashes e versão. Se MCP retorna apenas objeto transformado, registre isso e preserve o payload disponível; não o denomine original. Staging = parse, encoding real (UTF-8, Latin-1/Windows-1252 etc.), tipos e normalização documentada. Curated = dados semânticos com regras de negócio e validação. Metrics = agregações e saídas autorizadas. Nunca sobrescreva raw. Hash não comprova autenticidade nem imutabilidade por si; controle de acesso e retenção são externos. Particione por data/fonte, faça transações e gere logs sem dados pessoais. Registre dependências, versão do código, comando, parâmetros, seed e relógio (UTC + fuso de apresentação).

## Contratos e testes

Antes de tratar, declare granularidade (uma linha representa o quê), chaves candidatas, chave composta, relações, campos obrigatórios, domínios, unidades, referência temporal, codificação, faltantes e limite de completude justificável. Faça perfil de nulos, distintos, duplicados, quantis, mínimos/máximos e frequência de categorias por partição. Cheque dados parciais, códigos desconhecidos, schema drift, revisões, anomalias de volume, tipos, precisão e validade de datas. Distinga valores ausentes, suprimidos, não aplicáveis e zero. Não remova registros silenciosamente. Teste regras de negócio específicas: valores negativos podem ser estornos, despesas não devem ser consideradas fraudulentas por outlier isolado. Registre impacto de cada tratamento.

### Junções

- Códigos IBGE municipais: texto de sete posições quando esse for o padrão; não confunda código de seis dígitos, dígito verificador e versões de território. Consulte malhas e tabela de correspondência do ano; não case município por nome isolado. Preserve UF, código original e chave normalizada.
- CNPJ: texto de 14 posições, pode ser alfanumérico desde julho de 2026. Preserve letras, zeros e formato original. Oito posições-base e estabelecimento não são equivalentes. Diferencie validação sintática, dígitos e existência cadastral. Não use regex apenas numérica nem coerção para inteiro. Consulte https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/acoes-e-programas/programas-e-atividades/cnpj-alfanumerico .
- Órgãos/UO/UG/SIORG: hierarquias e códigos mudam; mantenha tabela de correspondência datada com fonte e tipo de relação. Não infira equivalência por sigla. Chaves PNCP e IDs de instrumentos devem permanecer texto; não confunda identificadores de item e pai.
- Antes de join declare 1:1, N:1, 1:N ou N:N justificada. Conte duplicatas e chaves nulas em ambos os lados, unmatched por lado, linhas antes/depois e totais de medidas. Um join N:N pode inflar valores sem alterar aparente plausibilidade. Agregue previamente ao grão comum quando necessário. Registre perdas e diferença de valores. Nunca descarte unmatched por inner join sem medir.

Exemplo SQL conceitual (ajuste nomes reais e tipos; não execute sem contrato):

```sql
SELECT chave, COUNT(*) n FROM dimensao GROUP BY chave HAVING COUNT(*) > 1;
SELECT COUNT(*) FROM fatos f LEFT JOIN dimensao d ON f.chave=d.chave WHERE d.chave IS NULL;
SELECT COUNT(*), SUM(valor) FROM fatos;
SELECT COUNT(*), SUM(f.valor) FROM fatos f LEFT JOIN dimensao d ON f.chave=d.chave;
```

## Modelo de conferência em SQL

Para bases grandes que não cabem na memória, execute os controles equivalentes em blocos ou SQL antes de usar o resultado. Copie o modelo, substitua os nomes entre `< >` pelos reais e guarde as saídas com a consulta. O modelo não decide nada sozinho: compare os números antes e depois e bloqueie o total afetado se houver divergência sem explicação.

```sql
-- 1. Chaves duplicadas e nulas nos dois lados
SELECT 'fatos_chave_duplicada' AS controle, chave, COUNT(*) AS n
FROM <fatos> GROUP BY chave HAVING COUNT(*) > 1;
SELECT 'fatos_chave_nula' AS controle, COUNT(*) AS n FROM <fatos> WHERE chave IS NULL;
SELECT 'dimensao_chave_duplicada' AS controle, chave, COUNT(*) AS n
FROM <dimensao> GROUP BY chave HAVING COUNT(*) > 1;
SELECT 'dimensao_chave_nula' AS controle, COUNT(*) AS n FROM <dimensao> WHERE chave IS NULL;

-- 2. Chaves sem par nos dois lados
SELECT 'fatos_sem_par' AS controle, COUNT(*) AS n
FROM <fatos> f LEFT JOIN <dimensao> d ON f.chave = d.chave WHERE d.chave IS NULL;
SELECT 'dimensao_sem_par' AS controle, COUNT(*) AS n
FROM <dimensao> d LEFT JOIN <fatos> f ON f.chave = d.chave WHERE f.chave IS NULL;

-- 3. Contagens e totais antes e depois da junção
SELECT 'antes' AS etapa, COUNT(*) AS linhas, SUM(valor) AS total FROM <fatos>;
SELECT 'depois' AS etapa, COUNT(*) AS linhas, SUM(f.valor) AS total
FROM <fatos> f LEFT JOIN <dimensao> d ON f.chave = d.chave;
```

Regra de leitura: `depois` tem as mesmas linhas e o mesmo total que `antes` quando a junção é N:1 e não há perda; qualquer diferença é investigada (duplicata, chave sem par, estorno) e registrada antes de publicar o total.

## Reconciliação, completude e valores monetários

Valide contagem da extração contra metadados/paginação e totais oficiais com o mesmo recorte; compare por período e entidade. Reconciliar não significa forçar igualdade quando conceitos divergem. Use Decimal/DECIMAL ou centavos inteiros, precisão suficiente, regra de arredondamento explícita, tolerância derivada da fonte (ex.: diferença por arredondamento de publicação). Não misture valores nominais/reais, unidade milhares/milhões, percentuais/frações. Se total não bate, investigue filtro, partição, duplicata, revisão, granularidade, estorno e dados ausentes. Bloqueie se discrepância material não resolvida.

## Operação reproduzível

Prefira DuckDB/Parquet para consulta local de grandes arquivos; R survey para desenhos complexos; Python/Polars/Pandas para ETL, Pandera para schemas. Fixe versões em lockfile conforme ambiente. Armazene SQL em arquivos, não só em log. Use operações determinísticas, ordem explícita e seeds para métodos aleatórios. Faça validação em amostra e universo; rotule amostragem. Para bases grandes não use o script CSV em memória sem avaliar capacidade; faça controles equivalentes em SQL. A fonte de verdade final é tabela canônica de métricas e dimensões. Não duplique lógica de negócio em JS, texto e SQL. CSV de exportação deve ter proteção contra injeção de fórmulas em campos textuais; preserve valores numéricos e original separado. Use parâmetros de consulta e não concatene texto externo em SQL.


---
