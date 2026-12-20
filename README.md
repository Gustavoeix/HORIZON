# NOUS 1.0 — Adaptive Mathematical Intelligence

[Fundamentação matemática, hipóteses e síntese experimental](grounding/README.md)
[Deep Semantic Learning — catálogo, políticas e fila experimental](deep/README.md)

[Aprendizagem semântica experimental e checkpoints](semantic/README.md)
[Checkpoints de 100, 200 e 756 artigos e resultados](checkpoints/README.md). Em uma memória vazia, NOUS INIT carrega a versão de 756 artigos.

*Learning how to reason, not merely what to know.*

Harness nativo para Codex e ChatGPT. O hospedeiro conduz a investigação, traduz problemas em dados, decide sobre ferramentas e revisa a conclusão. Python executa buscas, treina uma política e verifica certificados localmente. Não há servidor, cliente de inferência ou alteração de pesos do GPT.

[Relatório técnico](RELATORIO.md) · [Protocolo de aprendizagem](APRENDIZAGEM.md) · [Entrada nativa](.agents/skills/nous/SKILL.md) · [Base congelada](base/README.md)

## Ativação

Abra a raiz confiável no Codex. No ChatGPT, forneça a árvore ou o ZIP extraído em ambiente com execução de Python e indique AGENTS.md. Peça **NOUS CHECK** e depois **NOUS INIT** uma vez por missão. Não requer instalação global. Python 3.10+ com sqlite3 e zlib. O leitor opcional de PDF textual requer pypdf. Lean e Lake são opcionais para formalização externa. Sem executor, só é possível consultar os documentos.

O adaptador interno aceita um comando entre aspas e JSON inline ou um hífen para stdin. Exemplo de investigação sem treino, a partir da raiz:

```sh
python -B -m nous.harness 'NOUS CHECK'
python -B -m nous.harness 'NOUS INIT'
python -B -m nous.harness 'NOUS RESEARCH' '{"problem":{"domain":"sum","lhs":[["e","x"],"e"],"rhs":"x","family":"two_units"}}'
python -B -m nous.harness 'NOUS RESEARCH' - < examples/induction.json
python -B -m nous.harness 'NOUS PERSISTENCE RESUME'
```

O coordenador também pode importar `nous.harness.invoke(command, data, root)` e escolher pastas privadas distintas por projeto. O padrão é .nous/. O SQLite de memória e o de missão têm transações próprias. Preserve ambos após encerrar os escritores. Não confie na permanência do disco de uma sessão na seguinte. O ZIP e o Git excluem essa pasta.

## Comandos

| Comando | Dados e efeito |
|---|---|
| NOUS CHECK | Integridade da base e do SQLite de aprendizagem, versões, protocolos e ferramentas detectadas. |
| NOUS INIT | Inicializa a missão. Zero agentes por padrão. Para uma autorização de n, registrar agents e authorized_agents iguais a n, host_slots, native_tool, depth_one e tools observados. Somente de 0 a 6. |
| NOUS RESEARCH | statement para fixar alvo, mission e payload para operações nativas, problem para equações, finite para indução ou horn para implicações. budget controla a busca. synthetic=true ativa treino apenas em dados artificiais. tokens recebe contagem real informada pelo hospedeiro. |
| NOUS PERSISTENCE RESUME | Recupera último resultado, alvo, pendências, reconciliação e estado do estudo. Não retoma ingestão. |
| NOUS LEARN — 50 PAPERS | Após autorização, seleciona 50 entradas alternando áreas do manifesto local. |
| NOUS LEARN — N PAPERS | Substituir N pelo inteiro positivo autorizado. |
| NOUS LEARN — FULL CORPUS | Escopo completo do manifesto autorizado. |
| NOUS LEARNING STATUS | Estado, cursor, total e referências a fragmentos pendentes. |
| NOUS LEARNING RESUME | Avança um checkpoint autorizado. |
| NOUS LEARNING PAUSE | Suspende entre checkpoints. |
| NOUS BENCHMARK | cases, budget e external opcionais conforme examples/benchmark.json, ou tasks e results conforme examples/study.json. O campo before permite comparação pareada. |
| NOUS EVOLVE | suite de regressão obrigatória para promoção. audit=true compara com a versão anterior e reverte se houver regressão. rollback=true desfaz a última promoção. |
| NOUS OPERATORS | Axiomas, candidatos e operadores promovidos. |
| NOUS KNOWLEDGE STATUS | Contagens, impressão digital da política e versões. |
| NOUS DIAGNOSTICS | Inclui estatísticas de cache do processo, tokens registrados e situação da aprendizagem. |

## Linguagens verificáveis

Uma folha é um identificador. Um par [a,b] representa uma operação binária. O símbolo e é reservado para a unidade. Os modelos são palavras livres com concatenação, naturais com soma ou produto, conjuntos finitos com união representados por máscaras e naturais com máximo. Escolha words, sum, product, union ou max. O certificado contém duas listas de passos até um termo comum. Cada passo tem nome de axioma e endereço binário, com [] para a raiz. A assinatura algébrica auxilia a busca. Uma prova exige reconstrução ou uma refutação exige uma atribuição concreta.

```json
{"horn":{"facts":[["R","a","b"],["R","b","c"]],"rules":{"trans":{"if":[["R","?a","?b"],["R","?b","?c"]],"then":["R","?a","?c"]}},"goal":["R","a","c"],"family":"reachability"}}
```

Horn aceita regras positivas sem símbolos funcionais. Variáveis começam com ?. Toda variável da conclusão deve aparecer nas premissas. A prova depende das regras fornecidas. Em finite, forneça o sistema completo com IDs de estado, coordenadas inteiras, arestas dirigidas, iniciais e conjunto seguro. O resultado só vale para o sistema informado.

## Pesquisa aberta e coordenação

Após INIT, envie {"statement":"enunciado literal"} e depois {"mission":"deep","payload":{"protocol":"workflow"}}. O protocolo guia a pesquisa no hospedeiro. Para usar o escalonador, envie mission igual a task, schedule, move ou record com o payload descrito em [base](base/README.md). Os papéis de task são DIANOIA, POIESIS, ANALOGIA, HEURISTIKE, MATHESIS e ELEGCHOS. A camada de compatibilidade traduz para os IDs antigos. A reserva não autoriza nem inicia um agente. Conclua por finish só após auditoria.

Os demais protocolos e comandos avançados continuam acessíveis no diretório base pelo módulo harness com --db ../.nous/mission.sqlite. Não reinicialize a missão por essa interface. Use os operadores de [indução, reserva e colagem](base/MATH-OPERATORS.md), [descoberta](base/DISCOVERY.md), [composição](base/OUTLINE.md) e [triagem](base/TRACTABILITY.md) quando aplicáveis.

## Reprodução sem artigos

```sh
python -B -m unittest discover -s tests -v
(cd base && python -B -m unittest discover -s tests -v)
python -B -m tests.reproduce
```

O último comando usa banco temporário, avalia antes e depois do currículo sintético e descarta os pesos. Para persistir deliberadamente esse currículo em uma missão de teste use NOUS RESEARCH com examples/curriculum.json. Para a comparação, use examples/benchmark.json em NOUS BENCHMARK. Nenhum desses procedimentos busca artigos.
