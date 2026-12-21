# LOGOS: requisitos, evidências e pendências

Este relatório acompanha a evolução após a prévia 3.1. É uma matriz de aceitação, não uma declaração de que a meta de pesquisa foi atingida. O ramo principal do GitHub só deve ser substituído quando o critério de conclusão solicitado pelo proprietário estiver satisfeito; preservar o histórico.

| Requisito | Estado da implementação e evidência | Limites que não devem ser omitidos |
|---|---|---|
| **MORPHE**: representação hierárquica, álgebra, ordem, topologia e funções | Estruturas finitas por tabelas tipadas e diagramas simbólicos condicionais; consultas, produtos e composição verificáveis. Exemplo composto rechecado por Lean/Mathlib. | O diagrama trabalha com propriedades explicitamente declaradas e um conjunto de regras; não prova propriedades arbitrárias de grupos ou espaços. |
| **DIALEKTIKE**: dedução, indução, abdução, analogia e composição | Busca com sequentes tipados por ramo, indução em subobjetivos, composição bidirecional, lemas candidatos e premissas explícitas para transferência. MCTS adaptativo e prior aprendível. | A procura é limitada por orçamento e pelas regras implementadas. Condições ausentes não entram como axiomas. |
| **KUBERNESIS**: escolher ações por custo, potencial e incerteza | Política estrutural, prior de arestas, aprendizagem de trajetórias e escolha congelada. O modelo sugere uma ordem; a prova é rechecável sem o modelo. | Incerteza não foi calibrada para domínios externos; não demonstrou economia em problemas de pesquisa. |
| **HEURESIS / Mathematical Intuition / Lemma / Concept** | Descoberta de invariantes, potenciais, leis de conservação, lemas por corte e classes residuais em linguagens regulares. | Aprender um conceito residual exato do contrato não equivale a inventar conceitos úteis em qualquer matemática. |
| **Synthesis / Counterexample-guided Discovery** | Recorrências, normalizadores recursivos e reconhecedores mínimos. Equivalência para toda palavra finita e minimalidade por sufixos separadores. Contraexemplos refinam a proposta. | Entrada exige contrato exato. Dados finitos isolados justificam apenas ajuste ou candidatos. |
| **APHAIRESIS / Analogy** | Reescrita, ordem e alcance; nova ponte entre cadeia reversível e rede de resistores ou molas. Um operador verificado se aplica a todos os valores de fronteira do modelo submetido. | Não há transferência geral para disciplinas e representações arbitrárias. |
| **APORIA / Proof Planning / Meta reasoning / Conjectures** | Inspeção de obstruções, hipóteses ausentes, cortes, fechamento de obrigações e geração/teste de variantes tipadas. | Não confundir proposição candidata, contramodelo e prova. Uma proposta de metarraciocínio não muda o núcleo. |
| **APODEIXIS / Lean / Proof compression** | Rechecagem local, compilação formal de fragmento MIR, nova cobertura de funções e construções literais, provas reais em Lean/Mathlib e destilação de premissas com nova prova. | O kernel Lean não cobre automaticamente todo MIR. Não há prova independente universal da correção do código inteiro. |
| **PAIDEIA: representação, policy/value, reforço** | DAG treinável, política/valor/custo, aprendizado Monte Carlo em trajetórias booleanas, experiência auditada, currículo e revisão balanceada. | O reforço tem ações e horizonte delimitados. Controles não mostram ganho sobre A* nem sobre modelo hospedeiro em problemas difíceis. |
| **PAIDEIA: contraste, meta, contínuo, incerteza, novidade e destilação** | Treino CPU PyTorch real: gêmeos verificados, meta-inicialização e adaptação em suporte isolado, proteções de replay, destilação ponderada pela novidade e roteamento opcional. | Um triplo reservado não foi bem separado. Esquecimento catastrófico e calibração fora do domínio permanecem sem demonstração. |
| **HERMENEIA / SYNERGIA** | Troca bidirecional declarativa vinculada ao enunciado, protocolo nativo 0/4/6, perfil Astra 6.2 Ultra como preferência e delegação explícita. | O hospedeiro precisa expor um adaptador autenticado; uma sessão CLI não inventa agentes. Os seis agentes desta implementação são reais, mas não equivalem a validar toda implantação do protocolo em outros clientes. |
| **KOSMOS / ANAMNESIS / CHRONOS** | Referências com proveniência, relações de premissas e conclusões, memória episódica e de procedimentos, checkpoints e ramificações. Replay impede recuperar prova de outro escopo. | Busca bibliográfica não instala automaticamente premissas; índices não equivalem a um grafo científico universal. |
| **METRON / TELEIOSIS** | Cache checado, deduplicação, compactação, limites de unidades, sinais de estagnação e bypass condicionado. | Economia de tokens de um hospedeiro real é uma medição pendente. |
| **PRAXIS / PHYLAX** | Adaptadores com gramática fechada, limites de recurso e comparação independente do resultado. | Só se marca um backend verificado depois de executar seu programa real. Limites de processo não equivalem a confinamento para código arbitrário. |
| **EXELIXIS / KRITERION** | Propostas versionadas, testes pareados, rejeição de regressões, holdout congelado e aprovação antes de promoção; rechecagem de toda saída. | Nenhum componente altera silenciosamente o verificador. A comparação científica com hospedeiro e famílias abertas precisa ser conduzida separadamente. |

## Entradas integradas

`FRONTIER DISCOVER` seleciona um único contrato tipado: `structure_spec`, `rewrite_spec`, `difference_spec`, `automata_spec`, `reachability_spec`, `dirichlet_spec` ou objetivo MIR comum. `FRONTIER VERIFY` verifica o certificado no contrato original. Misturar metas é rejeitado.

`FRONTIER LEARN METHODS` executa treino local com `method:contrastive|meta|adapt|distill`. `FRONTIER LEARN ROUTE` consulta a política congelada; com `apply:true` executa o plano, sem deixar que pontuação seja usada como prova. `FRONTIER RL TRAIN` e `FRONTIER RL EVAL` treinam e comparam trajetórias verificadas discretas.

## Evidência

- Operadores de Markov transportados: fórmula independente de resistência em série em 96 permutações; o certificado matricial cobre todo vetor real de fronteira para o sistema submetido.
- Síntese: 160 linguagens de teste comparadas a um minimizador independente; 800 palavras acima do horizonte da procura; a garantia vem do replay da relação indutiva, não dessa amostra.
- Reforço: 64 episódios, 62 provas rechecadas. Em dois controles mecanísticos, o primeiro caminho fixo não fechou e a política treinada fechou os dois. A* também fechou os dois.
- Aprendizado profundo: o treino contrastivo e a destilação mudaram os parâmetros e diminuíram a perda de treino. As três políticas empataram no conjunto reservado: 6 de 6 provas verificadas, 31 unidades cada. Não há evidência de superioridade.

## Critério de conclusão e publicação

A evolução só pode ser chamada de integral se (1) cada recurso declarado tiver execução demonstrada no seu domínio, (2) os resultados de ganho forem medidos separadamente em problemas e famílias reservadas, (3) a descrição do escopo corresponder ao que se mede e (4) não houver substituição silenciosa de um adaptador, verificador ou modelo. O resultado verificado de um contrato não extrapola a outros. As limitações cientificamente não resolvidas continuam abertas na matriz; esta prévia não aciona a autorização condicional de substituir o ramo principal.

### Execução dos adaptadores

A operação declarada de cada adaptador foi exercitada com o programa real: SymPy, SageMath, PARI/GP, FLINT, GAP, Singular, Z3, cvc5, SciPy, NetworkX, Lean, Mathlib e PyTorch. Os verificadores de MDC, alcance, independência, ordem de permutação e testemunhas lineares conferem os resultados no domínio contratado. SageMath 9.5 foi executado com runtime Debian isolado, sem substituir o Python do ambiente. Isso valida os caminhos testados, não todas as funções das bibliotecas nem a instalação universal.
