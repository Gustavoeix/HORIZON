# Portfólio de prova de um lema — attack.1

Componente de orquestração sobre a prévia Lemma Discovery. Nesta entrega o
código foi escrito e embalado, mas não foi executado nem testado; nenhuma
conjectura ou benchmark foi iniciado.

## De uma lacuna para seis tentativas

Registre o lema com disc-goal, fixando quantificadores, hipóteses e escopo.
A operação attack-open exige uma missão ativa com seis slots efetivamente
autorizados e livres, sem fila anterior e com orçamento para reservar as
seis frentes. Ela cria as tarefas no HIVE e devolve os briefs, **não lança
modelos por conta própria**. As seis frentes recebem a mesma afirmação:

| Papel | Ataque | Entrega esperada |
| --- | --- | --- |
| THEORIA | Direto | Passos numerados a partir das hipóteses |
| GENESIS | Construção | Testemunha, invariante, término e saída |
| ANALYSIS | Descida ou indução | Medida bem fundada e movimento estrito |
| COMPUTATIO | Refutação exata | Testemunha legal e conclusão falsa |
| EPISTEME | Transferência | Fonte fixada, hipóteses e volta ao lema |
| ELEGCHOS | Obstrução ou dualidade | Reparo, limite ou passo que não fecha |

O coordenador despacha seis execuções nativas distintas em Astra 6.2
Ultra e só grava RUNNING após confirmação. Não compartilha os resultados
entre os autores na primeira fase. Use fontes autorizadas; o motor não
executa comandos recebidos em relatos. Se forem confirmadas menos de seis
execuções, registre as não iniciadas como TERMINATED, com motivo real.
Não finja confirmação; o recibo é uma declaração do hospedeiro, não uma
autenticação automática do backend. Novo ataque do mesmo lema exige um
portfólio anterior concluído e uma mudança matemática declarada.

## Comandos CLI

`python3 -B -m harness --db <copia.sqlite> <comando> '<JSON>'`

* **attack-open**: id, expected_head, lemma (ID de disc-goal), cost_each,
  domain, approval igual a {"agents":6,"model":"gpt-6.2-astra",
  "effort":"ultra","host_can_pin":true}. notes e previous são opcionais
  na primeira rodada, obrigatórios para uma repetição de mesmo lema.
  As unidades reservadas são orçamento HIVE, não tokens. O hospedeiro
  define os tetos reais de tempo e tokens; se tokens não forem observados,
  envie null e não estime o consumo. Não há extensão automática.
* **move**: depois da confirmação nativa use id do job, to=RUNNING, native
  (ID da execução real) e receipt igual a {"model":"gpt-6.2-astra",
  "effort":"ultra","host_receipt":"referência observada da execução"}.
  O gerenciamento normal do HIVE se aplica. Use attack-submit para
  completar um job, não o caminho genérico COMPLETED.
* **attack-submit**: id, expected_head, portfolio, role, native, receipt
  (confirmação da resposta), lemma_digest, outcome, mechanism, steps,
  units e, opcionalmente, tokens. mechanism informa invariant,
  first_inference e support (IDs de memória revisada, se houver).
  Cada passo: id, claim, reason, deps (só IDs de passos anteriores),
  local_assumptions e opcionalmente discharges. O motor não presume que
  indicar discharges prove de fato a descarga de uma hipótese.
  - proof_draft: etapas não vazias.
  - counterexample_draft: counterexample com witness, premise_checks,
    failed_conclusion e replay. replay descreve como conferir, não executa.
  - blocked, inapplicable, budget_exhausted: blocker com first_missing,
    reason, established (IDs das etapas já descritas) e next_check.
  Vale sempre a afirmação fixada; alterações de domínio ou hipóteses só
  entram como resultados auxiliares, não como solução do lema original.
* **attack-view**: portfolio. Mostra estados reais, relatos, grupos por
  mecanismo e bloqueios reiterados. Essas assinaturas são heurísticas; o
  revisor deve anotar dependências comuns e não supor independência por
  uma diferença de texto. Estar sem contraexemplo sob limite não é prova.
* **attack-review**: id, expected_head, report, reviewer (nativo ou
  auditor humano identificado de forma distinta do autor),
  artifact_digest (SHA da entrada de relatório em attack-view) e
  review_receipt (ID de memória auditada). O SHA é o JSON compacto
  canônico do Store: chaves ordenadas e UTF-8 sem escapes ASCII extras.

Todo comando mutável exige expected_head atual em operações attack-*.
Resultados concorrentes precisam ser integrados um por vez e vinculados
à revisão corrente; não troque apenas o número sem checar as dependências.

## O que a revisão aceita

O registro auditado do tipo attack-audit tem scope igual a
{"artifact":"<digest>","lemma":"<digest do lema>","scope":"exact_locked_lemma"}.
claim contém reviewer, verdict, independent_check (como reproduziu o
passo crítico), checks (statement, assumptions, dependencies,
decisive_step, witness e, para refutação, conclusion_failure),
shared_support (IDs compartilhados) e open (lacunas). Em vereditos
parciais pode incluir mapped_scope. Checagens usam pass, fail,
not_applicable ou unknown. Trate ausência de revisão como pendência.
A alegação de independência continua responsabilidade do coordenador.

Vereditos: supports_proof, supports_refutation, partial, reject ou hold.
Suporte total precisa do enunciado exato, nenhuma premissa extra sem
descarga e dependências válidas. Para refutar, conferir legalidade da
testemunha **e** falha da conclusão. Caso parcial não pode ser somado a
outro sem uma prova separada de cobertura. Prova e refutação apoiadas
para o mesmo lema entram em quarentena mesmo entre rodadas diferentes.
O software não fecha HERMES, não autentica a identidade dos auditores,
não escreve no repositório e não resolve conflitos por votação.

Antes de uso real, quando autorizado: verificar reserva sem vazamento em
falha, confirmação de seis modelos exatos, bloqueio de autoauditoria,
divergência de digests, agrupamento de rota repetida, revogação de
dependências e quarentena de relatos contraditórios. Esta entrega não
executou esses ensaios.
