# Catálogo e política de aprendizagem

Todos os operadores de logos/core.py são manuais na versão 1.0, salvo a expressão fornecida pela biblioteca de reuse. Evidências geradas mantêm origem, versão, hash e custo. A seleção aceita uma lista operators. A ordem dessa lista restringe alternativas, sem substituir o controlador.

| Operadores | Procedimento | Evidência e limite |
|---|---|---|
| deduce, reverse | Busca retrospectiva memoizada sobre sequentes, duas ordens de implicações, composição por modus ponens, introdução e projeção de conjunções, reflexividade | DAG com checagem de contexto e ciclos. Cortes não provados preservam validade e utilidade separadas |
| congruence | Fecho de igualdades por união de classes e assinaturas de termos | Replay das junções por classes explícitas, sem entrar sob ligadores |
| finite | Produto cartesiano dos portadores declarados, interpretação de quantificadores, busca de modelo e minimização de contexto contraditório por deleção | Testemunha reavaliada ou auditoria exaustiva. Núcleo minimal por inclusão apenas na passagem integral |
| sat | DPLL2 do SymPy para proposições | Recalcula o modelo. UNSAT isolado não recebe prova |
| refute | Enumeração de caixas inteiras por raio crescente | Modelo exato. Falta de testemunha não prova validade |
| repairs | Enumeração por cardinalidade de até 12 guardas fornecidas, eliminação de supersets e de soluções vacuamente verdadeiras | Hipóteses candidatas. Use guards em domínio finito. Nenhuma inserção automática |
| induction | Substituição livre de captura em variável inteira indicada por induct | Base, passo com hipótese não negativa e ramo negativo permanecem obrigações |
| ideal | Divisão multivariada e bases de Gröbner sobre Q | Redução independente do alvo em ordem graduada. Pertença é suficiente, não necessária. Não resolve desigualdades gerais |
| invariant | Base de monômios sem constante, interseção dos núcleos de I∘F−I para todas as transformações | Revalida por substituição simultânea. Verifica congruências por divisibilidade de coeficientes, razões por produto cruzado, decréscimo constante e norma quadrática por sinal de monômios pares |
| graph | Busca descendente por conjuntos independentes, amostra limitada de permutações preservando arestas | Valida testemunha e exclui cardinalidade seguinte. Simetrias auxiliares podem ser incompletas |
| recurrence | Núcleo racional de matrizes de janelas da sequência | Recalcula todas as janelas com frações exatas. Nenhuma extrapolação justificada |
| synth | Síntese enumerativa guiada por contraexemplos com x, 0, ±1, soma, subtração e produto | Deduplicação por vetor de valores, reinício ao achar contraexemplo e classes de fibras nos pontos fornecidos |
| reuse | Aplicação de termos promovidos e composição por substituição | Ajuste em todos os pares da nova tarefa, ainda experimental |

## Controlador e custo

A busca usa portfólio best-first e deduplicação de sequentes dentro da prova. KUBERNESIS calcula a estimativa p=(sucessos+1+rede)/(tentativas+3), um bônus UCB e penalidades de tempo, trabalho, risco e tokens estimados. O controlador desconta enumerações que excedem o orçamento previsto. Configure weights com explore, time, compute, risk e tokens. estimated_tokens é uma tabela opcional por ação. Sob host_ready o ADAPTIVE pode delegar quando todas as alternativas do contexto acumularam pelo menos três tentativas sem recompensa. Não há medição direta da competência do hospedeiro.

## Aprendizagem local

LEARNING registra estado antes e depois, operação, custo lógico, tempo, classe epistêmica e hash da evidência. Usa estatística contextual e uma rede pequena por ação com seis unidades tanh, saída logística e gradiente online de entropia cruzada. O vetor inclui relações, tipos inteiros, volume de termos, objetos livres, hipóteses, barreiras, obrigações e profundidade de histórico. Um prior compartilhado por ação generaliza sinais estruturais entre contextos, sem garantia de transferência.

Recompensa binária para fechamento auditado, refutação, extremo verificado ou lei de evolução exata na tarefa própria. Ajustes de amostra ficam de fora da atualização. Uma busca sem fechamento recebe zero, sem inferência de impossibilidade. Tempo, custo, redundância e incerteza afetam escolha. REPLAY reconstrói os parâmetros da história de LEARNING sem chamar o modelo. Não há atualização dos pesos do GPT.

Em EXELIXIS o hash aprovado identifica uma expressão, jamais código. PROMOTE reavalia treino e novos pontos com abscissas distintas do treino, rejeita regressão ou custo original de uma unidade. O critério de economia é estritamente local à busca de um termo. A promoção torna a expressão disponível como heurística sob rollback. Não lhe atribui validade universal. Uma referência indexada por INDEX permanece uma analogia com obrigações e não modifica a política.

## Inspiração e fronteiras

Prova com checagem separada segue o princípio de ATP e AlphaProof. O portfólio e os auxiliares se inspiram na separação entre geração e dedução de AlphaGeometry. DreamCoder motiva compressão por biblioteca e composição restrita. FunSearch e AlphaEvolve motivam seleção com verificação externa ao gerador, aqui limitada à gramática de termos. CEGIS fornece contraexemplos discriminantes. Fecho de congruência implementa a parte equacional em termos fechados ou com constantes livres, sem saturação geral de e-graphs. Nenhum desses sistemas foi reproduzido. A política local é um bandit contextual, sem reivindicação de RL de longo horizonte, treinamento em larga escala ou meta-aprendizagem comprovada.
