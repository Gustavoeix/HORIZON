# Aprendizagem estrutural com 200 manuscritos

O comando NOUS INIT em uma pasta de memória vazia recupera o checkpoint de 200 artigos. Para escolher a versão anterior use {"papers":100} e para começar do zero use {"checkpoint":false}. Cada versão inclui pesos, frequências, trajetórias, padrões, operadores e métricas. A instalação verifica SHA-256 e consistência das contagens. Uma memória existente tem prioridade. Os textos, índices completos e bancos de missão ficam locais.

A revisão de openai/math está em metrics.json. A ordem do manifesto corresponde aos lotes de 50, 50 e 100. Os IDs antigos identificam documentos de formalização e os novos seguem o catálogo de manuscritos. Há 200 títulos de diretório distintos. Unclassified indica ausência de classificação Lean aproveitável. A associação Lean pode ser parcial.

O terceiro ajuste usou softmax sobre a linguagem e as duas ações anteriores, com taxa 0,01. Foram excluídos hashes de blocos já vistos. A avaliação reservou cada quinto documento do lote, começando pelo primeiro. Após 80 artigos, os acertos de previsão da próxima ação caíram de 1868 para 1808 em 6585 exemplos TeX e de 79 para 77 em 198 exemplos Lean. Depois da medição, os 20 artigos reservados entraram no treino. O modelo final requer uma nova avaliação independente. A métrica mede previsão de ações extraídas por regras lexicais. O número de padrões conta trincas presentes em pelo menos três IDs.

Exemplo de consulta após INIT

    python -B -m nous.harness 'NOUS LEARNING STATUS'
    python -B -m nous.harness 'NOUS RESEARCH' '{"structural":{"language":"lean","context":["intro","have"]}}'

O campo structural mostra o treinamento concluído. O cursor da fila de anotação semântica é independente.
