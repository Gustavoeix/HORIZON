# Aprendizagem estrutural com 756 manuscritos

Em memória vazia NOUS INIT restaura 756 artigos. Para escolher um checkpoint anterior, use {"papers":200} ou {"papers":100}. Uma instalação com memória existente preserva seu estado. Para consultar outra versão em paralelo, use uma pasta nova com nous.harness.invoke.

[Manifesto completo](manifest-756.json) · [Medições](metrics-756.json) · [Modelo e trajetórias](756.json.gz)

A revisão 25d68c071b4859f800ddbe07a3d51f37830104d2 de openai/math contém 756 manuscritos em 381 famílias. O campo family corresponde ao catálogo e id preserva os identificadores internos. Os primeiros 200 títulos cobrem 197 famílias. Os outros 556 contribuíram com 14.825 trajetórias adicionais após deduplicação por hash de bloco. Em M376 e M499 a extração usou parágrafos TeX por falta de sequências novas pelo segmentador de provas. As formalizações associadas podem cobrir apenas parte da família.

A política softmax usa a linguagem e até duas ações recentes. O ajuste incremental usou taxa 0,01. Reservamos uma em cada cinco famílias inéditas em ordem de catálogo, totalizando 37 famílias e 57 artigos. Nos 13.991 alvos TeX a precisão passou de 4.052 para 4.084 acertos, contra 3.380 da ação mais frequente. A amostra reservada não forneceu trajetórias Lean inéditas. A avaliação mede previsão de ações lexicais. Depois da medição os 57 artigos também entraram no treino. A capacidade de resolver novos problemas exige avaliação própria.

## Histórico do terceiro ciclo

O terceiro ciclo gerou o checkpoint de 200 artigos. Para escolher a versão anterior use {"papers":100} e para começar do zero use {"checkpoint":false}. Cada versão inclui pesos, frequências, trajetórias, padrões, operadores e métricas. A instalação verifica SHA-256 e consistência das contagens. Uma memória existente tem prioridade. Os textos, índices completos e bancos de missão ficam locais.

A revisão de openai/math está em metrics.json. A ordem do manifesto corresponde aos lotes de 50, 50 e 100. Os IDs antigos identificam documentos de formalização e os novos seguem o catálogo de manuscritos. Há 200 títulos de diretório distintos. Unclassified indica ausência de classificação Lean aproveitável. A associação Lean pode ser parcial.

O terceiro ajuste usou softmax sobre a linguagem e as duas ações anteriores, com taxa 0,01. Foram excluídos hashes de blocos já vistos. A avaliação reservou cada quinto documento do lote, começando pelo primeiro. Após 80 artigos, os acertos de previsão da próxima ação caíram de 1868 para 1808 em 6585 exemplos TeX e de 79 para 77 em 198 exemplos Lean. Depois da medição, os 20 artigos reservados entraram no treino. O modelo final requer uma nova avaliação independente. A métrica mede previsão de ações extraídas por regras lexicais. O número de padrões conta trincas presentes em pelo menos três IDs.

Exemplo de consulta após INIT

    python -B -m nous.harness 'NOUS LEARNING STATUS'
    python -B -m nous.harness 'NOUS RESEARCH' '{"structural":{"language":"lean","context":["intro","have"]}}'

O campo structural mostra o treinamento concluído. O cursor da fila de anotação semântica é independente.
