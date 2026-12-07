Entendido. A recusa da SciELO (HTTP 403) fica registrada como **bloqueio**, não como busca sem resultados. A rota pelo OpenAlex está disponível. Testei agora (07/12/2026, 11:51 UTC) e o OpenAlex respondeu normalmente ao filtro de periódicos listados na SciELO, que é o filtro usado pela rota alternativa da skill. O registro do teste está em `checagem_openalex.txt`.

Para executar, falta uma informação. **Qual é o tema ou a pergunta da busca?** Se puder, diga também o período e se o interesse é só o Brasil ou inclui comparação internacional. Sem resposta sobre esses dois pontos, uso o padrão: últimos 10 anos, prioridade ao Brasil, artigos e revisões, consultas em português e inglês.

Com o tema definido, faço o seguinte.

1. Consulto OpenAlex e DOAJ normalmente. A SciELO entra pela rota indireta, com as mesmas consultas no OpenAlex restritas a periódicos listados na SciELO. Depois complemento com Crossref e Semantic Scholar.
2. Marco cada registro obtido por esse caminho como recuperação indireta via OpenAlex. No relatório, a rota usada para a SciELO aparece como "indireta", nunca como busca direta no portal.
3. Declaro o limite de cobertura. A lista de periódicos SciELO no OpenAlex não equivale ao portal. Podem faltar artigos que não estão indexados no OpenAlex, ou cujo periódico não está associado à SciELO na base. Artigos sem resumo no OpenAlex também tendem a escapar da busca por título e resumo. A entrega sai identificada como parcial quanto à SciELO.
4. Não contorno o bloqueio (nada de CAPTCHA, troca de identificação ou desativação de segurança). Se você tiver acesso ao portal pelo navegador, pode exportar os resultados de lá, e eu os importo no mesmo corpus com a procedência declarada.
