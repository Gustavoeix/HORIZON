# Triagem de tratabilidade

O filtro se aplica ao sublema que nasce de um handoff. Antes de reservar
os seis agentes, exige uma das seguintes razões explicitamente revisadas:

- **strict_descent:** medida bem fundada natural ou lexicográfica, argumento
  de descida e preservação do escopo. Um exemplo numérico deve diminuir,
  mas o exemplo não prova a descida universal.
- **closed_family:** subfamília não vazia, testemunha, prova de cobertura e
  descrição explícita do residual ainda aberto.
- **bounded_reduction:** limite anterior e novo no mesmo universo e unidade
  (casos, estados ou obrigações), com redução estrita, explicação de
  cobertura e prova do limite. Uma equivalência só pode passar por esta
  categoria se seu ganho operacional concreto estiver explicitado e auditado.

Reformulação equivalente sem ganho, piloto, verificação finita e
obstrução de estratégia podem ser registrados, mas não liberam seis
agentes. Ausência de uma inversa encontrada não prova não equivalência.
Se o auditor não conseguir justificar por que a melhora se aplica, a
decisão deve ficar pendente ou rejeitada, não virar confiança numérica.

## Comandos

Com handoff já commitado, use tractability-draft via CLI:
id, expected_head, handoff, kind, reverse (classification em
no_known_inverse, checked_equivalent ou unresolved, e reason), measure,
evidence (IDs de memória auditada/verificada), residual, hazard e units.
units é o teto total em unidades HIVE, múltiplo de seis; não é token,
tempo ou promessa de solução. Categorias não admitidas usam zero.
O shape de measure depende de kind:
- strict_descent: measure, well_founded_order, decrease_argument,
  preserved_scope, example {before,after}.
- closed_family: family, nonempty_witness, coverage_proof, residual.
- bounded_reduction: fixed_universe, unit, before, after,
  covers_obligation, bound_argument.
- demais: explanation.

Registre no diário uma revisão do tipo tractability-review, audited,
com scope {tractability: digest do cartão, handoff: digest do handoff,
child: digest do sublema}. A claim é {decision, reviewer, independent_of,
basis_checked, reverse_checked, scope_checked, limitations}. Para
approve_trial os três campos checked devem ser true, e os textos de
autoria e limites devem estar preenchidos; reject não admite despacho.
O coordenador confirma a identidade e a independência. O código não
verifica o raciocínio humano nem prova complexidade ou decidibilidade.

Consulte tractability-status com card e review. O resultado esperado para
uma avaliação aprovada e atual é eligible_for_bounded_trial. Passe
tractability: {card,review} e handoff em attack-open para o filho.
Dependência retirada, mudança de escopo, revisão desatualizada, tentativa
de ignorar o handoff ou orçamento excedido bloqueiam a reserva. O fluxo
não lança agentes por si, não encerra a conjectura e não confere
originalidade científica. A pesquisa independente inicial (sem filho de
handoff) permanece uma ação separada, com as autorizações normais.
