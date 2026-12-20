# Laboratório de descoberta de lemas, preview discovery.1

Implementação em fonte para revisão. Não houve execução desta revisão,
bateria de testes, benchmark ou nova missão matemática nesta etapa.
A instalação e o checkpoint 218 não foram alterados.

## O que muda

1. Declare obrigações com escopo, universo, limites, hipóteses e
   quantificadores. Uma rota é uma implicação explícita: necessita de todas
   as suas premissas. Um objetivo pode ter mais de uma rota. A projeção
   recalcula o que falta a cada consulta e exclui rotas refutadas, sem
   refutar por isso o objetivo. Ciclos explícitos não são permitidos; uma
   indução exigiria uma obrigação revisada de boa fundação.
2. Registre pares de contraste. O adaptador exato compõe dois
   emparelhamentos parciais de interfaces sobre os mesmos vértices de
   fronteira e no mesmo exterior. Identifica uma componente cíclica,
   inclusive por duas arestas paralelas. Não representa colisões no interior
   de um grafo original nem certifica o orçamento global. O adaptador de
   traços arbitrários exige revisão independente documentada e não a chama
   de replay exato. Nenhum adaptador presume minimalidade.
3. As saídas de planejamento sugerem a próxima premissa de uma rota ou uma
   mudança de representação fundamentada em contraste. Registre a hipótese
   inventada com o que muda, o que a refutaria e duas pontes: construção
   da condição sob as hipóteses e suficiência para a lacuna. Um texto que
   apenas repete o objetivo não é aceito como ponte. Novas versões apontam
   para a anterior e não herdam checagens.
4. Transferência guarda fonte e revisão fixada, local exato, enunciado,
   substituição de objetos, estruturas preservadas e perdidas. Gera
   obrigações distintas: validar o domínio, provar cada hipótese usada e
   demonstrar a volta ao enunciado original. Não baixa nem autentica a fonte,
   não importa sua conclusão como verdade. O operador inclui todas as
   hipóteses relevantes cuja presença deve ser auditada.
5. Revisões referem-se ao conteúdo exato; evidências e dependências
   retiradas perdem crédito quando a projeção é recalculada. A integração
   é consultiva no next. Não agenda, não chama modelos, não publica nem
   certifica a missão. O motor anterior de esboços pode conferir uma
   composição codificada; a correspondência ao teorema continua em revisão.

## CLI (dados JSON)

Use um banco separado. Cada comando de escrita exige `expected_head` igual
ao `head.id` de status; uma gravação muda a revisão. IDs de objetos são letras
minúsculas, dígitos e sinais aceitos, com no máximo 80 caracteres. Uma
`statement` tem `claim`, `quantifiers`, `hypotheses` (lista de textos)
e `scope` com `coverage` (point, finite ou general), `universe` e
`bounds` explícitos. Campos abaixo além de id e expected_head:

| Comando | Campos |
| --- | --- |
| disc-goal | statement; strategy_gap opcional |
| disc-route | goal, premises, family, bridge, falsifier; parent e delta opcionais para nova versão |
| disc-contrast | goal, role (development ou holdout), adapter, data |
| disc-transfer | goal, plan (source, map, input, hypotheses, output) |
| disc-candidate | goal, statement, family, change, falsifier, support, construct, sufficient; parent opcional |
| disc-review | object, effect, evidence |
| disc-frontier | goal (consulta) |
| disc-briefs | goal, limit opcional (consulta) |

Use `next {"discovery_goal":"<id>","strategy_gap":"<id>"}`; as duas opções
são independentes. Sem opções o seletor antigo continua igual.

### Formação de contrastes e transferências

Um `data` para boundary-matchings/1 contém ports, control, failure e
exterior. Exemplo ilustrativo (não executado): ports [a,b,c,d], control
[[a,c],[b,d]], failure [[a,b],[c,d]], exterior [[a,b]]. Cada literal é
uma string dentro do JSON. O controle mantém uma cadeia entre c e d; o
fracasso fecha uma componente em a,b. O contraste estabelece a limitação
da interface, não um resultado para Gallai.

reviewed-traces/1 recebe data.evidence, ID de memória auditada do tipo
discovery-contrast, com scope igual a
{"goal":"<digest da obrigação>","coverage":"point"} e claim contendo
exterior, invariant, control, failure, difference, loss (lista) e gluing.
O registro precisa descrever o exterior realmente usado em ambos e como os
traços foram conferidos. O programa verifica o vínculo e preserva a origem,
não executa texto de evidência. Entradas holdout ficam fora da geração e
da lista de apoios aceitos para novos candidatos.

Em disc-transfer, source tem url HTTPS, revision (commit, SHA-256 ou versão
fixada), locator, statement e status (unreviewed, audited ou disputed).
map tem from_domain, to_domain, construction, preserved e lost. input e
output são statements; hypotheses é lista de {id,original,mapped}, sendo
mapped um statement para a hipótese transferida. A lista produz obrigações
abertas. Uma referência disputada não produz proposta ativa.

### Revisão e estado

disc-review aceita somente um registro de memória discovery-review no
estado audited, com dependências válidas. Tanto claim quanto scope precisam
ser {"discovery":"<digest do objeto>","effect":"<efeito>"}. O relato de
prova e a revisão apontam para as premissas realmente usadas e, em caso de
refutação, para o contraexemplo à afirmação exata. Efeitos: lemma_proof e
lemma_refutation para obrigações; bridge_proof e bridge_refutation para
rotas. O ramo promove apenas suporte revisado na visualização. Quando uma
ponte falha não se marca o problema como falso; quando não há rota se emite
a lacuna. A autenticidade e a independência da revisão são do coordenador.

### Próximos ensaios, quando autorizados

Reprodução do contraste da interface; rejeição de exteriors diferentes;
abertura de lacuna circular; impossibilidade de fechar teorema universal
apenas com premissas finitas; restauração por prova alternativa após
revogação; dados reservados não entram na geração; rejeição de revisão
concorrente desatualizada. Nenhum foi executado nesta revisão.
