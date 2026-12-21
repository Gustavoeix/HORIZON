# Encadeamento de rodadas — handoff.1

Esta prévia liga o portfólio de prova ao laboratório de descoberta com
passagem versionada. Não foi executada ou testada nesta entrega. Não
altera a instalação original nem checkpoints já salvos.

## De um bloqueio a uma obrigação

1. Cada autor que trava registra o primeiro passo não demonstrado no
   bloco blocker em attack-submit. O novo campo opcional obligation tem
   exatamente o formato statement do laboratório: claim, quantifiers,
   hypotheses e scope. claim deve corresponder ao primeiro passo faltante.
   Texto sem domínio ou quantificadores não pode virar sublema automaticamente.
2. Quando a rodada terminar, handoff-plan separa travas matemáticas de
   orçamento, falta de ferramenta e abordagens inaplicáveis. Agrupa
   o mesmo bloqueio por afirmação e escopo, e mostra quantos mecanismos
   distintos o reportaram. Isso só prioriza o foco; não fortalece uma
   conclusão matemática. Rascunhos de prova ou refutação sem revisão
   bloqueiam a passagem, e revisões contraditórias vão à quarentena.
3. handoff-stage preserva o sublema, as hipóteses e a revisão original
   de cada relato. Uma especialização ou hipótese adicional não passa
   por este fluxo de mesmo escopo: registre-a no laboratório como rota
   separada com prova de aplicabilidade ou divisão exaustiva em casos.
   Um foco já usado não reabre por mera repetição de texto.
4. handoff-commit cria atomicamente uma obrigação no laboratório e uma
   rota proposta para o alvo anterior. Exige uma revisão do escopo, dos
   irmãos que ainda precisam ser provados e da direção da ponte. Essa
   revisão não equivale a uma prova da ponte. O laboratório mantém a
   rota aberta até haver revisão matemática separada de todas as premissas
   e da suficiência. Nada fecha o alvo original automaticamente.
5. handoff-status dá os briefs do sublema para a próxima rodada. Quando
   for autorizada uma nova execução, attack-open pode receber handoff,
   junto do ID do sublema e da autorização de modelo e orçamento já
   exigida pelo portfólio. Faz uma checagem de validade antes de reservar
   vagas e impede que o mesmo handoff reserve duas rodadas. Uma consulta,
   gravação ou revisão de handoff nunca aciona agentes.

## Comandos

Use `python3 -B -m harness --db banco.sqlite <comando> '<JSON>'`.
Para emitir a recomendação junto ao planejamento comum, use
`next {"attack_portfolio":"<id>"}`.

- handoff-plan: portfolio.
- handoff-stage: id, expected_head, portfolio, focus_key (do plano).
- handoff-commit: id, expected_head, handoff (ID de stage), review (ID de
  memória), child, route, siblings (IDs de obrigações existentes),
  applicability, lift, falsifier.
- handoff-status: handoff (ID de stage ou commit).
- attack-open: se ligado ao handoff, passe handoff (ID de commit) e o
  lemma do filho; mantenha todas as aprovações e recursos normais.

Usar um novo expected_head exige uma revisão do estado; um identificador
desatualizado não é substituído automaticamente. O registro em memória
handoff-review deve estar auditado. Sua claim é o binding composto por
handoff (digest do stage), child, route, siblings, applicability, lift,
falsifier. Seu scope é {"handoff":"<digest do stage>","binding":"<SHA da claim>"}.
O SHA usa JSON UTF-8 compacto com chaves em ordem, conforme Store. A prova
da ponte, quando existir, é outro recibo: discovery-review.

## Garantias e limites

A saída é recomendação, não prova. O motor não interpreta a verdade de
um texto matemático ou a independência real de dois agentes. Não transfere
o crédito por resultados locais para o enunciado geral. Não altera modelo,
não aumenta o orçamento, não roda em segundo plano e não envia nada ao
GitHub. Se o relato de origem for invalidado, a recomendação fica
desatualizada. Um argumento independente realmente revisado pode continuar
útil; o handoff por si só nunca serviu de prova de uma dependência.

Exemplo conceitual, não executado: num argumento de decomposição de grafos,
o relato «a troca não fecha» precisa virar uma obrigação como «nas hipóteses
fixadas H, a troca S preserva as pontas e elimina ciclos». O passo de volta
diz exatamente como essa propriedade reduz a obstrução sem estourar o
orçamento de caminhos, e registra qualquer outra condição necessária.
