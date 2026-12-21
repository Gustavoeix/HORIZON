# Arquitetura cognitiva 1.0.0

O coordenador do Codex ou ChatGPT mantém o enunciado literal e revisa a passagem da matemática informal para o formato computável. O ponto de entrada de pesquisa é nous.harness.invoke. O fluxo integrado é nous.discovery.discover. A sessão escolhe o diretório privado. O modelo de distribuição e os dados de missão têm ciclos de vida distintos.

## Fluxo de uma missão

1. **MATHESIS e ANALOGIA** recebem goal e context. representation.scope registra os quantificadores explícitos, endereços e variáveis externas. context_shape usa índices de ligadores e renomeação de símbolos livres. analogy procura vizinhos pelos vetores históricos. A aproximação só recupera referências.
2. **DIANOIA e POIESIS** usam grounding.propose, ground_rules.infer e contracts.instantiate. Inferem tipos parciais, unificam premissas, produzem hipóteses em aberto, lemas por corte e construções por fibras. Escopos são separados no grafo. Variáveis universais recebem símbolos frescos. A substituição existencial renomeia ligadores com risco de captura.
3. **PHRONESIS e HEURISTIKE** combinam distribuição de famílias, seleção hierárquica de operadores, estimador de custo futuro e histórico local. O custo imediato conta obrigações ausentes. Os pesos de combinação no código são escolhas de engenharia. Cada rota exige todas as suas premissas e compete com as demais. A fila expande estados únicos, priorizando filhos por ordem de estratégia. Ao esgotar budget, unexpanded registra as pendências.
4. **APODEIXIS e ELEGCHOS** reconferem certificados e testemunhas nos formatos suportados. O ramo local contém resultados das entradas específicas. Para ligar um resultado local ao alvo geral é preciso conferir equivalência, domínios e todas as hipóteses.
5. **TELEIOSIS** calcula o menor conjunto fechado a partir das premissas dadas e rotas cujos filhos já foram cobertos. Uma rota circular sem fundamento fica aberta. given identifica uma premissa fornecida. conditional exige revisão dos guardas, inclusive contratos originais. open conserva o residual. O estado geral não é promovido por um cálculo lateral.
6. **SOPHIA e EXELIXIS** registram custos distintos em situações de escolha e adaptam a ordenação local. NOUS EVOLVE com policy igual a discovery reaproveita eventos posteriores ao cursor e salva pesos e cursor anteriores. O mesmo comando com rollback igual a true recupera essa versão. A evolução da biblioteca de macros tem uma trilha legada própria e requer autorização para validação.
7. **ANAMNESIS, METRON e CHRONOS** usam transações SQLite, hashes de entrada, cache de modelos por processo e registros incrementais. Uma repetição usa o resultado persistido. refresh igual a true força nova busca. adapt igual a false congela a atualização local de custos. tokens é opcional e recebe a contagem real. O custo do grafo não mede tokens.
8. **SYNERGIA** recebe do coordenador os dados relevantes de review_brief para tarefas por mission=task. A reserva e a chamada do hospedeiro são atos distintos. O limite inicial é zero e o teto é seis. A política de delegação está na skill.

## Contrato de NOUS DISCOVER

O JSON tem ao menos um campo de alvo entre goal, problem, horn, finite e chain. O seletor discover de NOUS RESEARCH aceita o mesmo objeto. Para consulta compacta use NOUS OPERATORS ou NOUS DIAGNOSTICS.

| Campo | Representação |
|---|---|
| goal e context | Proposição prefixa e lista de proposições. Nomes são strings. Quantificadores usam [forall, nome, tipo, corpo] ou [exists, nome, tipo, corpo]. |
| params | Ligações de metavariáveis de contratos sem o prefixo ?. witness fornece testemunha e values uma tabela inteira de extremos. |
| equality_kind | set_ext ou fun_ext quando o tipo da igualdade permite essa decomposição. |
| problem | Identidade algébrica com domain, lhs e rhs. Axiomas por domínio em nous/logic.py. |
| horn | facts, rules e goal. A prova é relativa às regras. |
| finite | states, edges, initial e safe. A análise cobre o sistema enumerado. |
| chain | chain textual, order e premises com statement, order e source. Todas as premissas são condicionais. |
| action | variables, actions com matrix e offset inteiros, initial e source. degree igual a 2 acrescenta produtos de coordenadas ao espaço de busca. |
| map e polynomial | Tripla [f,x,y] para fibras e defeito ou igualdade polinomial textual para descobrir direções de nível. |
| source_index | Índice da trilha de fundamentação entre as 17.705 entradas. |
| program | id de um esquema de deep/programs.json.gz e claims em ordem topológica. Mantém as obrigações abertas. |
| language e prefix | tex ou lean e pelo menos duas ações observadas para continuação estrutural. |
| budget | Teto de expansões do planejador e de cada motor aplicável. O orçamento padrão depende do tamanho do alvo. |

Os modos históricos grounding, experimental_semantic, deep_semantic e structural de NOUS RESEARCH permanecem disponíveis para consultar artefatos específicos. Os contratos de domínio são condições matemáticas a revisar. Alguns operadores geram predicados fora da gramática tratada. Símbolos opacos conservam a obrigação.

## Treinamento, versionamento e restauração

O módulo consolidate lê os grafos salvos, os custos de fronteira e o modelo profundo. Cada lote de 256 trajetórias grava eventos comprimidos e substitui atomicamente training.json.gz com cursor, impressão de origem e pesos. A política geral agrupa ações observadas em famílias definidas manualmente e ajusta a distribuição das transições com contexto estrutural. A política fina parte dos pesos existentes e usa replay das decisões de custo distinto. A ordem dos símbolos e dos estados pode afetar o ajuste.

O módulo contracts exige declaração com assinatura delimitada, parâmetros locais simples, pelo menos uma premissa e conclusão aplicável à gramática. Preserva tipos, guardas e índices de origem. As assinaturas extraídas exigem conferência da fonte e do escopo. O módulo release consolida o cursor, o número de trajetórias, os esquemas relacionais e hashes. Os dados de aprendizagem vêm dos índices existentes. Uma reconstrução do zero das assinaturas exige o banco original com a tabela blocks. A distribuição inclui o resultado e permite seu uso sem esse banco.

Preserve a pasta .nous privada com os dois bancos fechados. O adaptador mantém transações próprias para missão e aprendizagem. Para restaurar os pesos distribuídos, abra outra pasta de memória com INIT. Para preservar a experiência local, restaure uma cópia consistente dos dois bancos. Para retroceder ao código anterior em ambiente separado, abra o commit c348f2f em outra árvore de trabalho com sua cópia da memória. Os manifestos de integridade são relativos à raiz confiável do pacote.
