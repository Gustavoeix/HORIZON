# Arquitetura e operação

## Fluxo científico

harness/runtime.py recebe operações e dados JSON. A função execute(path, branch,
op, data) é interna e pressupõe diagnóstico feito pelo coordenador. Use a
interface python3 -B -m harness para inicialização. O coordenador fixa o alvo,
consulta next e escolhe deep com protocol. Pode voltar a qualquer protocolo
ou apresentar prova direta. next considera alvo, literatura, provas em revisão,
falhas recorrentes, lacunas e fila. Um parecer bibliográfico deve conter fontes,
data, escopo e incerteza. Pesquise registros anteriores com search e query.
Não conclua originalidade por ausência de correspondência.

| Necessidade | Mecanismo |
|---|---|
| Seleção, literatura, intervenção | kairos em heuresis, episteme, strategos, aporia |
| Decomposição, invenção, composição | analysis, genesis, theoria, polymath, metamorphosis, noesis, agon |
| Experimentos, progresso e memória | computatio, hermes, mnemosyne, telos, oikonomia |
| Prova e revisão | logos, maieutica, elegchos, axioma |
| Controle | hive.py, memory.py, research.py, store.py, evolve.py |

Os nomes minúsculos são chaves de deep. CHECK lista todos os protocolos.
Protocolos orientam o hospedeiro. Os cálculos são executados pelos scripts.
engines.exact aceita kind box, sum, logic ou portfolio. Os dois primeiros
usam analysis49 e repetem o verificador do certificado. logic utiliza
proofsearch.run e portfolio recebe os argumentos de research49.advance
(raw, state opcional, actions). O módulo legado continua sendo a interface
especializada para outros motores. Consulte research-workflow.md e as
referências em legacy/skills/arithmos-research. AION 1, LOGOS, HERMES,
HEURESIS, HIVE local, aprendizagem e manutenção legadas continuam disponíveis
com seus próprios controles. Um processo local de HIVE 5 não é um subagente.

## Registro e comunicação

record recebe id único, kind, claim, status e deps opcionais com IDs anteriores.
Registre lemas, identidades, fontes, obstáculos e estratégias em kind. Hipóteses,
domínio, quantificadores e condições devem acompanhar claim. São aceitos open,
hypothesis, experimental, unverified, refuted e audited. audited exige proof,
review e dependências auditadas ou verificadas. É uma declaração de revisão
humana ou do hospedeiro. verified fica reservado aos verificadores exatos
e vale apenas para a entrada certificada, inclusive refutações. Verifique
o sentido da conclusão antes de usar o registro. invalidate com id e reason
reabre dependentes transitivos. Reavalie agentes afetados e registre novos IDs.
O formato de get é {"key":"m:ID"} ou {"blob":"HASH"}. Nas dependências
use ID sem o prefixo m:. delta com after retorna índices de mudanças, sem
reenviar todo o contexto. transfer com from e id importa experiências
independentes de outra ramificação como unverified, mantendo a origem.

## Coordenação e limites

task aceita os campos do exemplo, deps, relevance, closure, progress e overlap
não negativos. schedule reserva por prioridade ajustada por custo, sobreposição
e taxa histórica suavizada por domínio, papel e estratégia. Use THEORIA,
GENESIS, ANALYSIS, COMPUTATIO, EPISTEME ou ELEGCHOS. Especialize domain, goal
e strategy. Cada reserva devolve o contexto mínimo. Em caso de dúvida sobre
a suficiência, recupere as dependências completas antes de prosseguir.

O coordenador cria ou reutiliza agentes com as ferramentas reais do ambiente.
move recebe id da tarefa, to, receipt e, em RUNNING, native com ID observado.
A tarefa passa de CREATED para READY por schedule. Depois de RUNNING pode
passar por WAITING, SUSPENDED e RESUMED antes de voltar a RUNNING. Registre
o resultado com record incluindo source igual ao ID da tarefa. Encerre com
move para COMPLETED incluindo result igual ao ID do registro. TERMINATED
libera uma reserva interrompida. Informe units de trabalho e tokens apenas
quando conhecidos. Sem units é debitada a reserva inteira e tokens permanece
nulo. As vagas são conservadas mesmo em suspensão. authorize requer approval,
agents e renegociação das capacidades, com as vagas anteriores liberadas.
Um banco admite uma ramificação com reservas por vez. Não abra bancos
paralelos para a mesma autorização. Não há controle sobre chamadas externas.

O orçamento budget representa unidades de trabalho planejado dos agentes.
O consumo de tokens não é limitado pelo Python. O cache reconhece chaves JSON
canônicas e permutações de termos em polinômios de box e sum. A resposta
preserva a entrada original do certificado. Para torneios registre estratégias
distintas, inclua pilot com a entrada de exact e requires_pilot apenas se o
resultado positivo for necessário à rota. Execute pilot com id da tarefa e
evidence do cálculo. Uma refutação necessária elimina a rota e um sucesso
amplia a alocação disponível. tournament compara rendimento observado.
Resultados inconclusivos não justificam eliminação automática.

## Recuperação e rollback

O SQLite usa BEGIN IMMEDIATE, deltas comprimidos e encadeamento SHA-256.
Cada comando reproduz a cadeia. O custo cresce com o histórico. checkpoint
salva o estado completo com escopo mission, strategy, proof ou agent.
Copie o banco fechado para armazenamento autorizado. verify valida cadeia e
blobs. replay aceita revision. Após interrupção, use resume e reconcilie os
IDs pendentes no ambiente. Uma tarefa reservada não demonstra agente vivo.
Para recuperar um ponto sem vagas pendentes em outra ramificação use

```sh
python3 -B -m harness restore -b recovery '{"blob":"HASH_DO_CHECKPOINT"}'
python3 -B -m harness branch -b alternative '{"from":"main","revision":1}'
python3 -B -m harness resume -b recovery
```

As cópias começam pausadas com limite zero. Se o banco estiver danificado
restaure uma cópia verificada em outro arquivo. Não há reparo automático
de adulteração. Para importar um checkpoint use import com path e original
(objeto integral). aion.load confere integridade e vínculo. get recupera
o pacote pelo hash retornado. Continue a execução original em AION legado
com seus arquivos de journal preservados. O import não converte o journal.

failure recebe reason. Na segunda ocorrência e em finish o AUTOGENESIS gera
código restrito de prioridade e um prompt candidato, reproduz casos históricos
e compara pares de rendimento. Empates são recusados. approve exige id,
approval e audit documentados, nova avaliação e health. A política aplicada
é local ao banco. rollback com approval restaura a anterior. O código gerado
é limitado a um inteiro validado num molde fixo. Não são executados patches
fornecidos em dados de missão. Não há alteração de pesos do modelo ou publicação.
Para reverter a distribuição, conserve os bancos separadamente e volte ao
checkout anterior ou ao pacote legacy. O 5.2 não lê os bancos do 6.0.
