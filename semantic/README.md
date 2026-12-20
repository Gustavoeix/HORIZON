# Aprendizagem semântica experimental

O processamento local consumiu o checkpoint 756 e os blocos previamente indexados. O índice de cada trajetória em structural_traces é a chave de proveniência, iniciando em zero. A fila de interpretação externa tem orçamento zero. Nenhum agente, avaliação comparativa ou teste foi executado nesta etapa.

## Artefatos

- groups.json.gz preserva grupos por linguagem, escala do comprimento, ramificação, diversidade de ações e grau de dependência. Os representantes priorizam pares raros e informações de dependência. As referências são preliminares. subgraphs.json.gz registra 31.689 caminhos de dois saltos em 47 formas, incluindo triângulos de dependência. Uma referência textual exige auditoria antes de ser usada como implicação.
- grounding.json.gz guarda por trajetória as projeções, com deslocamentos nos blocos limpos. 483 fragmentos foram recuperados por hash de parágrafo em dois manuscritos. Expressões aritméticas simples usam AST restrita. Termos compostos fora da gramática ficam opacos, comparados literalmente. Uma desigualdade citada pode ser hipótese, meta ou parte de uma contradição. O compilador exige todas as relações como premissas.
- derivations.json.gz aponta as ocorrências que geraram cada esquema e as antiunificações de pares de árvores. Os padrões sugerem formas compartilhadas. A aplicabilidade depende das leis e premissas explícitas.
- experimental.json.gz contém dois conjuntos de pesos. O primeiro imita as ações observadas com contexto de linguagem, dependências e duas ações anteriores, currículo por comprimento, atualizações online e replay. O segundo escolhe composições numa cadeia por imitação de um planejador dinâmico. A função de custo é o número de aplicações de macros necessárias para eliminar termos intermediários. O custo se refere à representação interna. Em 677 dos 6.580 passos supervisionados havia mais de uma ação distinta. expert.json.gz preserva as decisões e custos. Não há recompensas de sucesso de conjecturas.
- pending.json.gz registra fontes sem projeção, representantes para triagem futura e lacunas por ação. proposals.json.gz contém seis propostas de fusão de cadeias longas desativadas. Todas as regras e políticas desta pasta aguardam validação científica.

## Catálogo de operações

Os 69 esquemas observados combinam igualdade, ordem estrita e ordem fraca em sequências de duas a quatro premissas. Usam substituição, transitividade, propagação de estriteza e eliminação de intermediários. Cada registro declara premissas, transformação, obrigações, conclusão e falhas. Uma ordem comum e uma interpretação comum dos termos são obrigações do chamador. A transferência para outras pré-ordens é condicional às mesmas leis.

Duas listas de leis do Lean originaram projeções de reescrita na raiz por unificação simbólica. O esquema inferido exige as leis listadas no domínio e o casamento do termo com o padrão. O aplicador da Fase I expande o traço e exige coincidência com a substituição prevista. A ordem de simplificação original do Lean permanece desconhecida. O catálogo registra projeções, sem atribuir novidade científica às leis conhecidas.

## Acesso opcional no Harness

NOUS RESEARCH aceita experimental_semantic com mode igual a status, catalog, imitation, chain ou rewrite. O modo imitation recebe language, dependencies como lista de tipos de dependência e prefix como ações anteriores. chain recebe chain, order e premises. Cada premissa contém statement, order e source. A saída conserva premissas e produz uma derivação condicional. A procedência das premissas e o tipo da ordem exigem revisão externa. rewrite recebe term e domain no formato da Fase I. O acesso é explícito. O fluxo padrão continua usando o checkpoint anterior.

## Persistência

Os JSON compactados são os checkpoints portáteis. A continuação local usa .nous/grounding.sqlite com cache por hash e .nous/semantic-progress.gz com cursor e pesos a cada 512 trajetórias. A reconstrução integral requer o índice SQLite local da Fase II e os dois conjuntos de parágrafos originais. Os módulos de geração são nous.grouping, nous.semantic_learning e nous.semantic_evolution, nessa ordem. A versão anterior está no commit 0c142d3. Para desativar a camada basta omitir experimental_semantic. Para remover os arquivos e a integração, reverta o commit desta etapa.
