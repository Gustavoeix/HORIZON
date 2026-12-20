# NOUS 1.0 — Deep Semantic Learning

Versão experimental sobre 6aefdbf. A geração local usou as 24.749 trajetórias do checkpoint 756, os blocos indexados e os fragmentos anteriores de M376 e M499. Orçamento de inferência externa para aprendizagem zero. A validação científica permanece pendente.

## Cobertura operacional

Partimos de 4.051 projeções parciais. Em 2.993 das 20.698 pendências, o extrator vinculou uma definição ou proposição a um uso posterior, uma indução com generalização explícita, uma decomposição com filhos ou uma árvore lógica/conjuntista a uma transformação. A união chega a 7.044 trajetórias (28,46%). A métrica depende da gramática e admite falsos positivos. Em particular, o uso de um identificador no mesmo bloco pode refletir mudança de escopo. As referências isoladas ao nome de uma constante Lean só geram candidatos.

A fila contém 17.705 trajetórias sem essa projeção, com 2.017 representantes ordenados pela diversidade de construtores, dependências, raridade do grupo e amplitude entre manuscritos. Grupos e vizinhanças são índices de recuperação. A equivalência matemática exige conferir os tipos, as hipóteses e os vínculos nas fontes.

## Catálogo e origem

Cada graph-NNNNN.json.gz contém até 256 grafos. O índice j referencia structural_traces[j] em checkpoints/756.json.gz, com ID do manuscrito e hash do bloco. O deslocamento refere-se ao bloco limpo. O campo inputs identifica uma hiperaresta de premissas candidatas, scope aponta para o bloco pai e dependencies para as referências externas. A árvore preserva construtor, quantificadores simples e nomes ligados. Tipos são parciais (Prop, Set ou desconhecido). Fragmentos opacos ficam representados por hash. As referências externas permanecem separadas dos vínculos locais usados no treinamento.

| Família | Transformação e obrigação remanescente |
|---|---|
| Lemas e construção | lemma e reduce introduzem um corte. Demonstrar o intermediário e a conclusão sob essa hipótese. define abrevia uma subexpressão e exige ausência de captura. |
| Fortalecimento e descida | strengthen generaliza um argumento antes da base e do passo. descent exige o passo usando todos os naturais menores. finite_induction exige vazio e inserção fresca. Os predicados e seus domínios ficam a cargo do chamador. |
| Obstrução e decomposição | split exige decidibilidade e dois ramos. contradict exige estabilidade e contradição sob a negação. branch gera as duas partes da conjunção. |
| Representação e extensionalidade | fun_ext, set_ext, congruence, injective e antisymmetry reduzem igualdade a condições pontuais, inclusões, igualdade de argumentos, injetividade ou ordem parcial. |
| Conjuntos e passagem local | union_subset e subset_intersection distribuem a inclusão. member_union e member_intersection geram disjunção e conjunção. indicator exige pertinência. |
| Escolha e extremos | minimum e maximum selecionam numa tabela finita inteira e exigem correspondência com a função. least exige existência sobre naturais. |
| Lógica e reconstrução reversa | forall, exists, implies, iff e hypothesis geram contextos, substituição sem captura, testemunhas ou direções da equivalência. |

O arquivo model.json.gz habilita somente regras com ocorrência registrada. Os esquemas de cálculo foram escritos para esta etapa. Os dados determinaram os vínculos, combinações e parâmetros. programs.json.gz contém 236 programas recorrentes induzidos por generalização de subgrafos, mantendo compartilhamento de premissas e exigindo uma proposição para cada posição. Cada aplicação gera obrigações abertas em um contexto comum. singletons.json.gz guarda 1.044 propostas isoladas. clusters.json.gz contém grupos, formas e antiunificações. Os 42 pares dirigidos de mecanismos encontram-se em motifs.json.gz. A lista completa de origens usa o par [trajetória, nó].

## Aprendizagem

A representação de 24 dimensões foi obtida pela decomposição espectral da informação mútua pontual positiva de 380 atributos estruturais. representation.json.gz armazena vetores, duplicatas exatas e vizinhanças. A gramática e a política compartilham categorias de estrutura, construção, indução e lógica. O seletor hierárquico aprende família, mecanismo e ação por destilação de um escalonador local com replay. A fronteira parte dos usos terminais e reabre as dependências de cada nó. O custo imediato é o número de pré-requisitos inéditos menos uma obrigação retirada. Em 933 decisões havia diferenças de custo. Empates entre nós da mesma ação favorecem o primeiro índice.

states.json.gz preserva as experiências. returns.json.gz contém 8.478 retornos de custo com desconto 0,9. O estimador linear cost.json.gz compartilha parâmetros em três níveis e foi atualizado em duas passagens sobre as decisões do escalonador. O custo mede o trabalho local no grafo extraído. Não estima a probabilidade de provar uma conjectura. As ações sem observação ficam sem estimativa. Resolução de conjecturas, transferência real, invariantes profundos, compacidade, dualidade e criatividade original continuam sem demonstração nesta fase.

## Uso e recuperação

NOUS RESEARCH aceita deep_semantic como opção explícita. mode pode ser status, catalog, neighbors, rank, program ou plan. neighbors recebe features. rank recebe state e applicable com o formato de states.json.gz. program recebe id de programs.json.gz e claims em ordem topológica. plan recebe goal em notação prefixa, context e steps com operator, index e params. O código em nous/deep.py define os formatos das fórmulas e as condições de falha. Não há certificação automática das premissas. A camada experimental depende da árvore do repositório e lê seus próprios checkpoints.

Os arquivos compactados são recuperáveis diretamente pelo Git. Para reconstrução, a partir da raiz, os módulos de geração são nous.deep_graph com caminho do banco original, nous.deep_fit, nous.deep_induction e nous.deep_returns nessa ordem. O primeiro requer o banco com blocks e os arquivos já adquiridos dos dois manuscritos segmentados por parágrafo. A decomposição espectral requer NumPy. O cache incremental privado fica em .nous/deep.sqlite. cursor.json.gz preserva pesos e posição a cada 512 decisões. O arquivo SHA256SUMS registra a integridade dos artefatos.

O caminho de pesquisa padrão continua disponível. Para retirar a camada experimental, desative a opção deep_semantic ou reverta o commit desta etapa. A revisão de origem preserva todos os pesos e esquemas anteriores.
