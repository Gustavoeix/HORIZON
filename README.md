# NOUS 2.0.0 — Adaptive Mathematical Intelligence
**Powered by LOGOS 1.0 — Adaptive Mathematical Discovery Engine**

*Learning to discover, not merely learning to imitate.*

Harness para sessões Codex ou ChatGPT com executor Linux, acesso aos arquivos, Python 3.11+ e SymPy 1.12 a 1.x. Não há serviço de inferência. A interface recebe expressões tipadas traduzidas pelo hospedeiro. Sem executor, apenas a documentação está disponível. Eficácia científica pendente.

## Ativação

Abra a raiz no Codex com a skill nous. No ChatGPT disponibilize a árvore em um executor compatível e indique AGENTS.md e .agents/skills/nous/SKILL.md. Solicite “Use NOUS em modo ADAPTIVE, confira a tradução do problema e mostre as obrigações”. A instalação de uma integração na conta ChatGPT não é automática.

Use o adaptador do Harness a partir da raiz. O último argumento pode ser um hífen para receber JSON pela entrada padrão.

```sh
python -B -m nous.harness 'NOUS CHECK'
python -B -m nous.harness 'NOUS INIT' '{"mission":"demo"}'
python -B -m nous.harness 'NOUS DISCOVER' '{"mission":"demo","objects":{"x":"Z"},"context":[["eq",["mul","x","x"],1]],"goal":["eq",["mul","x",["mul","x","x"]],"x"]}'
python -B -m nous.harness 'NOUS DISCOVERY' '{"mission":"fluxo","objects":{"x":"Z","y":"Z"},"maps":[{"x":["add","x",1],"y":["sub","y",1]}],"degree":2}'
```

A primeira consulta pede uma consequência polinomial. A segunda procura quantidades conservadas. Interprete vetores segundo variables e basis. Um vetor associado aos monômios x e y com coeficientes 1 e 1 indica x+y. Verifique a correspondência da dinâmica com o enunciado.

## Comandos

Use `from nous.harness import invoke` e `invoke("NOUS DISCOVER", dados, root=".nous")`. Cada missão tem um ponteiro para o último snapshot escrito. Leitura de cache pode devolver um checkpoint anterior. Passe o hash a SHOW para recuperar aquela execução.

| Comando NOUS | Operação |
|---|---|
| CHECK, BACKENDS | Verificação de hashes e inventário. BACKENDS recebe names para sondagens reais. |
| INIT, STATUS | Abrir o armazenamento ou consultar a cabeça da missão. A primeira escrita cria o snapshot. |
| DISCOVER | mode padrão ADAPTIVE. Aceita também o nome do modo como comando. |
| BYPASS, LIGHT, ADAPTIVE | Delegar diretamente ao hospedeiro, limitar operadores baratos ou ordenar dinamicamente. |
| DISCOVERY, DEEP RESEARCH | Elevar orçamento padrão de busca para 512 ou 4096 unidades. |
| LEARNING, REPLAY | Atualizar política local ou reconstruí-la em memória e comparar o hash. |
| CERTIFICATION, FORMAL | Reexaminar certificate de uma tentativa ou traduzir aritmética fechada para Lean. |
| SHOW, RESUME | Ver request/result por checkpoint ou continuar enumeração finita interrompida. |
| BRANCH, ROLLBACK, RESTORE | Bifurcar com name, voltar um snapshot ou restaurar por checkpoint. |
| INDEX, ANALOGY, QUERY | Registrar MIR com source e kind, buscar analogias ou consultar kind e pattern do índice. |
| PROMOTE | Aprovar apenas um programa de síntese com approve igual ao hash do programa e holdout separado. |
| BATCH | items de descoberta em até dois processos locais concorrentes. Bancos por hash da entrada. |

Use full=true para o histórico detalhado da execução, refresh=true para ignorar o cache e operators para limitar o portfólio. budget limita trabalho lógico e seconds limita CPU por processo. As unidades de busca não são tokens. O modo de aprendizagem não é ativado automaticamente.

[Arquitetura](ARCHITECTURE.md) · [MIR e exemplos](docs/MIR.md) · [Algoritmos e aprendizagem](docs/ALGORITHMS.md) · [Relatório e limites](docs/REPORT.md) · [Histórico](CHANGELOG.md)

A versão 1 corrigida permanece em legacy/ e no commit 2261473. A tag v1.0.0 e a branch validation/v1.0.0 permanecem referências históricas. Nenhum desempenho anterior constitui resultado do LOGOS.
