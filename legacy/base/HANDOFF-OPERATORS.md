# Operadores ligados a uma obrigação real

Este adaptador lê uma exportação, não o banco da missão. Exemplo reproduzível com **plano sintético**, sem acionar subagente ou alterar missão:

```sh
python -B -m harness.math_operators.plan_operator examples/held-plan.json examples/glue-binding.json
```

No ARITHMOS 6, exporte o JSON de `handoff-plan` para a carteira/ramo da missão. Escolha uma obrigação matemática atual e anote a sua `focus_key`. `python -B -m harness.math_operators.plan_operator plan.json --focus DIGEST` imprime o vínculo com o plano **inteiro**, a ação, o objetivo e a obrigação. Monte um pedido JSON com `binding`, `operator` (glue, reserve ou induction), `inputs` (estrutura específica do operador) e `mapping` (como a instância representa parte do alvo). Nunca trate a redação desse último campo como demonstração do vínculo. Aplique com `python -B -m harness.math_operators.plan_operator plan.json request.json`.

A resposta contém a proposição de origem, as pontes pendentes, os dados de vinculação e o resultado local. Uma mira em grafos orientados, por exemplo, não passa a ser equivalente a uma instância em grafos não orientados por declaração. O vínculo correto, a cobertura e o retorno à conjectura precisam de revisão matemática independente.

Apenas dois estados podem alimentar experimentos locais: `propose_focus` e `switch_or_hold`. No segundo, o resultado não libera a rodada. Estados em quarentena, em espera ou sem bloqueio preciso são recusados. Alterações no plano ou na proposição invalidam o pedido; esse controle detecta troca de versão, não autentica a procedência da exportação. Leia o plano atual da missão antes de tomar uma decisão. O adaptador não marca provas, não autoriza agentes nem muda orçamento.
