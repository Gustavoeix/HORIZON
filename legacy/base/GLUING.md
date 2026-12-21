# União exata de fragmentos de caminhos

**Entrada.** `{"pieces":[[0,1],[0,2],[0,3],[1,2]],"max_paths":2,"search_limit":10000}`. Cada fragmento é um caminho simples não vazio de arestas; nenhuma aresta não orientada ocorre em dois fragmentos. Partes podem compartilhar vértices. Cada peça deve permanecer inteira. Só aceitam-se rótulos inteiros ou strings.

**Operação.** Dois caminhos simples de arestas disjuntas podem ser concatenados para formar um caminho simples se e somente se sua interseção de vértices é exatamente uma ponta comum a ambos. A busca tenta pares compatíveis e retrocede quando uma escolha prejudica a meta. O estado memoizado é a partição dos índices dos fragmentos: em cada grupo admitido a união é um único caminho e sua ordenação é determinada a menos de reversão.

**Por que esgotar basta neste escopo?** Uma solução ordena os fragmentos de cada caminho final como intervalos contíguos. Duas peças consecutivas nesse caminho compartilham exatamente a ponta de junção, de modo que podem ser substituídas por uma peça só. Repetir esse passo reconstrói a solução. Portanto enumerar todas essas uniões é completo *para as peças fixas fornecidas*. A monotonicidade não permite dispensar retrocesso: outro primeiro par pode conduzir a uma partição pior.

**Saída.** `witness` vem com os caminhos explícitos e a checagem independente de simplicidade, orçamento, igualdade das arestas com multiplicidade e contiguidade das peças. `exhausted` nega apenas a existência de uma união dessas peças com o orçamento especificado. `budget_exhausted` é inconclusivo. O operador aceita até 24 peças e 4.096 ocorrências de vértices; nada aqui substitui uma prova universal.

**Exemplo.** No triângulo 0,1,2 com a aresta extra 0–3, unir primeiro 1–0 e 0–2 deixa três caminhos sem outra união legal. A busca testa outra escolha e devolve 1–0–3 e 0–2–1. Essa comparação é com um critério guloso simples sobre a mesma entrada, não com o ARITHMOS anterior em pesquisa aberta.

**Origem da ideia.** Ficha do atlas `oai-boundary-dual`: levar informação de fronteira suficiente ao colar partes. Aqui a realização é nova e estreita: conferir todas as interseções necessárias entre os dois caminhos finitos. Ela não afirma transferir o teorema de hamiltonicidade planar da fonte.
