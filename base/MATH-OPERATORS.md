# ARITHMOS · Operadores de raciocínio a partir do atlas

Não é treinamento de pesos e não exige consultar os artigos durante a execução. São três formas de raciocinar extraídas da estrutura das provas publicadas e transformadas em código. Cada operador expõe o que realmente deduziu e o que permanece por provar.

| Mecanismo | O que o motor faz |
| --- | --- |
| Fortalecer a hipótese de indução | Mostra exatamente onde uma transformação sai do enunciado restrito. Produz uma conjectura auxiliar em todos os ranks admissíveis e indica as obrigações de base, descida estrita, fechamento e ponte. A lista de ranks vistos não prova fechamento universal. |
| Pagar pelo custo da sobreposição | Recebe partições de arestas com filhos menores, conta vértices repetidos e resolve as desigualdades exatas para saber se um termo de reserva proposto pode pagar o custo do encaixe. Isso não demonstra que todos os grafos admitam a partição, nem verifica as cotas indutivas dos filhos. |
| Controlar a fronteira antes de juntar caminhos | Busca como juntar fragmentos por suas pontas sem repetir vértices ou formar ciclos. Se encontra uma conexão, devolve os caminhos verificáveis; se esgota o espaço, a impossibilidade vale só para esses fragmentos fixos. Um limite de busca não é uma impossibilidade. |

## Executar em Python (sem rede)
```sh
python -B -m harness.math_operators.operator_cli induction examples/math-operators/induction.json
python -B -m harness.math_operators.operator_cli reserve examples/math-operators/reserve.json
python -B -m harness.math_operators.operator_cli glue examples/math-operators/glue-path.json
python -B -m harness.math_operators.operator_cli glue examples/math-operators/glue-cycle.json
python -B -m unittest discover -s tests -v
```

O ponto importante é a mudança de pergunta: de “por que a indução falha?” para “qual enunciado mais forte é fechado pela redução?” Por exemplo, quando o rank passa de 2 para 1 e depois 0, uma hipótese somente no rank 2 é insuficiente para invocar a indução nesse ramo. A proposta de ampliar o enunciado precisa ainda de uma demonstração geral.

## Fontes
- [A power saving for planar halving lines, recorrência](https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/preprints/A-power-saving-for-planar-halving-lines-September-25-2026/build/sections/recurrence.tex#L12-L77): induzir simultaneamente em ranks para que a redução não saia do escopo.
- [A linear cycle-and-edge decomposition of every graph, indução](https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/preprints/A-linear-cycle-and-edge-decomposition-of-every-graph-September-24-2026/build/sections/induction.tex#L49-L69): fortalecer a cota para pagar a sobreposição. A prova-fonte é sobre ciclos ou arestas, não um teorema sobre caminhos.
- [Paired states and Hamiltonian cycles, condições de fronteira](https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/preprints/Paired-states-and-Hamiltonian-cycles-in-cubic-bipartite-planar-graphs-September-24-2026/build/paper.tex#L84-L107): inspiração para expor conexões de fronteira. O operador não reproduz a prova de hamiltonicidade.

As fontes sustentam a estrutura pública da estratégia. Não presumimos saber a ordem de pensamento privada dos modelos. A regra de transferir essas ideias é nossa implementação. Os controles verificam comportamentos e deduções limitadas, não demonstram maior taxa de solução em conjecturas difíceis.

## Comando no ARITHMOS

```sh
python -BE bootstrap.py
python -B -m harness operator '{"kind":"glue","input":{"pieces":[[0,1],[0,2],[0,3],[1,2]],"max_paths":2}}'
```

As entradas de exemplo estão em `examples/math-operators/`. Para vinculá-las a uma obrigação existente, use o comando `operator-plan` com os objetos JSON `plan` e `request`, conforme [o guia](HANDOFF-OPERATORS.md).
