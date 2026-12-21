# NOUS 1.0.0 — Scientific Validation Pending

**Adaptive Mathematical Intelligence** · Harness nativo para Codex e ChatGPT

[Relatório consolidado](RELEASE.md) · [Arquitetura e formatos](ARCHITECTURE.md) · [Manifesto](release/manifest.json) · [Skill](.agents/skills/nous/SKILL.md)

## Ativação definitiva

Abra a revisão v1.0.0 do repositório privado no Codex. No ChatGPT, disponibilize a árvore extraída com arquivos ocultos em ambiente com Python. A leitura de um link privado depende do acesso concedido ao hospedeiro. A execução requer Python 3.10+ com sqlite3 e zlib. A síntese algébrica usa SymPy. A reprodução dos vetores históricos usa NumPy. Não é necessário servidor de inferência.

> Ative o NOUS 1.0.0 seguindo AGENTS.md e .agents/skills/nous/SKILL.md. Execute NOUS CHECK. Para uma missão nova use NOUS INIT. Para recuperar a missão use NOUS PERSISTENCE RESUME. Use NOUS DISCOVER para a investigação.

O adaptador interno é chamado a partir da raiz. O campo de comando deve ser escrito exatamente como indicado.

```sh
python -B -m nous.harness 'NOUS CHECK'
python -B -m nous.harness 'NOUS INIT'
python -B -m nous.harness 'NOUS DISCOVER' - < missao.json
python -B -m nous.harness 'NOUS PERSISTENCE RESUME'
```

O arquivo de missão admite expressões prefixas. Formato ilustrativo, sem execução nesta publicação:

```json
{"goal":["subset",["image","f","A"],["image","f","B"]],"context":[["subset","A","B"]],"budget":64}
```

NOUS RESEARCH também encaminha goal ou discover ao fluxo integrado. Para usar o adaptador em uma sessão Python com diretório privado próprio, chame nous.harness.invoke(command, data, root). O padrão é .nous/. Inicie uma vez por missão. INIT restaura o checkpoint estrutural de 756 artigos em memória vazia. Os modelos de descoberta ficam no pacote e são lidos sob demanda. Os checkpoints históricos 100 e 200 alteram a base estrutural, mantendo o planejador da publicação. Nenhum artigo é baixado na ativação.

Os comandos de validação e ingestão abaixo são interfaces disponíveis para missões autorizadas. Esta publicação não agenda execução.

## Comandos

| Comando | Dados e efeito |
|---|---|
| NOUS DISCOVER | Busca integrada, planos condicionais, análises simbólicas e persistência. |
| NOUS CHECK | Integridade da base e do SQLite de aprendizagem, versão e manifesto do pacote. |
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
| NOUS EVOLVE | policy=discovery para consolidar custos locais. A promoção de macros exige validação autorizada com suite de regressão. audit=true compara com a versão anterior e reverte se houver regressão. rollback=true desfaz a última promoção. |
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


## Documentos de origem

[Base ARITHMOS](base/README.md) · [Primeiro núcleo](RELATORIO.md) · [Aprendizagem estrutural](checkpoints/README.md) · [Semântica](semantic/README.md) · [Grafos](deep/README.md) · [Fundamentação](grounding/README.md) · [Protocolo de corpus](APRENDIZAGEM.md). Os números e instruções nos relatórios históricos referem-se às respectivas revisões.
