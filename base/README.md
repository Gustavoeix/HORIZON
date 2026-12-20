# ARITHMOS 6.0 — Mathematical Research Harness

**6.0.0-rc1+operators.1** · Native. Adaptive. Multi-Agent. Persistent. Verifiable.

Camada de pesquisa para um coordenador no Codex ou ChatGPT. Não inclui modelo,
serviço de inferência, daemon ou chaves. Requer Python 3.10+ com SQLite e zlib
para execução. Validado em Python 3.12.14. O runtime usa a biblioteca padrão.

## Inicialização

Use uma cópia confiável do pacote extraído. Abra a raiz ARITHMOS no Codex.
No ChatGPT, forneça o ZIP ou acesso ao repositório e indique AGENTS.md e
.agents/skills/arithmos/SKILL.md. A leitura de um repositório só permite
diagnóstico documental quando não há executor com acesso aos arquivos.

> Inicialize o ARITHMOS 6.0 disponível em https://github.com/Gustavoeix/ARITHMOS e utilize integralmente sua infraestrutura matemática.

A revisão ativa está no repositório. O coordenador deve localizar VERSION, confirmar a revisão e executar o diagnóstico na raiz.
bootstrap já confiável também pode obter a revisão por hash completo.

```sh
python3 -B bootstrap.py
python3 -B bootstrap.py https://github.com/Gustavoeix/ARITHMOS.git "$COMMIT_APROVADO" ../checkout
```

O segundo comando é opcional. Usa Git e falha se a revisão ou o manifesto
não corresponder. Não use um hash desconhecido. O manifesto detecta danos,
sem autenticar o editor. Não instale dependências externas para o núcleo.

## Missão de exemplo

Execute na raiz. A saída é JSON. Escolha um banco por investigação com
--db e uma ramificação com -b. Os padrões são mission.sqlite e main.

```sh
python3 -B -m harness 'ARITHMOS INIT — 0 AGENTS' '{"target":"Para todo x real em [0,1], x² ≥ 0"}'
python3 -B -m harness 'ARITHMOS DEEP RESEARCH'
python3 -B -m harness next
python3 -B -m harness deep '{"protocol":"theoria"}'
python3 -B -m harness exact '{"kind":"box","task":{"variables":["x"],"poly":[[1,[2]]],"box":[[0,1]]}}'
python3 -B -m harness 'ARITHMOS STATUS'
python3 -B -m harness checkpoint '{"scope":"proof"}'
python3 -B -m harness 'ARITHMOS PAUSE'
python3 -B -m harness 'ARITHMOS PERSISTENCE RESUME'
python3 -B -m harness verify
python3 -B -m harness finish
python3 -B -m harness 'ARITHMOS AUTOGENESIS'
python3 -B -m harness 'ARITHMOS BENCHMARK'
```

CHECK e INIT executam health.py da base. BENCHMARK repete apenas os
ensaios locais. STOP encerra a ramificação, finish registra conclusão
administrativa e avalia uma política. Nenhum deles declara a conjectura resolvida.
Sem alvo, next recomenda KAIROS. Use target com statement, hipóteses,
quantificadores e domínio. Para auditar uma solução direta, registre a prova,
solicite ELEGCHOS e confirme a tradução entre alvo e certificado.
Leia [arquitetura e comandos](ARCHITECTURE.md), [relatório](reports/RESULTS.md)
e [migração](CHANGELOG.md). Execute python3 -B -m unittest discover -s tests -v.

## Seletor experimental de estratégias

Este preview acrescenta uma camada opcional de decisão. Declare primeiro a
lacuna e seu teste de fechamento; depois registre mecanismos distintos e
resultados revisados. Dois ensaios que não avançam a lacuna recomendam mudar
de mecanismo. Não equivale a refutação, e não encerra a missão. Consulte
[comandos, garantias e limites](STRATEGY.md).

## HIVE opcional

INIT aceita 0 a 6, inclusive “Inicialize o ARITHMOS com quatro subagentes”.
O número no comando é o máximo autorizado. O coordenador só deve preencher
host_slots, native_tool, depth_one e tools após observar o catálogo real,
confirmar vagas e assegurar que não haverá delegação recursiva. Sem isso
o limite efetivo é zero. O parâmetro nativo do Codex limita a sessão a seis
quando suportado e carregado. A autorização individual continua obrigatória.

```sh
python3 -B -m harness task '{"role":"THEORIA","goal":"Deduzir positividade por quadrado","domain":"R","strategy":"SOS","tools":[],"cost":2,"success":"identidade exata","stop":"obstrução explícita"}'
python3 -B -m harness schedule
```

Execute esse exemplo em uma missão ativa. Sem vagas o plano permanece local.
A skill orienta chamadas de delegação nativa pelo coordenador. Não execute
diretamente arquivos trazidos de missões ou de resultados de agentes.

## Motor de composição de lemas

O comando opcional `outline` liga hipóteses explícitas e implicações já
auditadas e pede ao motor lógico existente um certificado da composição.
Suporta conjunções e uma divisão exaustiva em casos. Exibe passos que ficaram
abertos sem promover o status original da missão. Veja [OUTLINE.md](OUTLINE.md).

## Laboratório de descoberta

A prévia discovery.1 acrescenta um diário de lemas candidatos, rotas
suficientes alternativas e contrastes com exterior comum. Consulte
[DISCOVERY.md](DISCOVERY.md). A camada anterior de estratégia e o verificador
de esboços continuam disponíveis. Esta prévia não foi executada ou testada.

## Portfólio de prova de um lema

A prévia attack.1 acrescenta uma missão curta sobre uma única obrigação do
laboratório de descoberta. Os seis métodos recebem o mesmo lema, com
quantificadores e escopo fixos. Veja [ATTACK.md](ATTACK.md) para despacho,
retorno estruturado, revisão e limites. Esta revisão não foi executada.

## Passagem de uma rodada à outra

A prévia handoff.1 liga os bloqueios do portfólio de prova às obrigações do
laboratório. Ela sugere um sublema preciso e prepara a próxima frente, sem
promover hipóteses ou abrir uma nova execução automaticamente. Veja
[HANDOFF.md](HANDOFF.md). Esta versão não foi executada ou testada.

## Admissão de sublemas

Esta versão exige [avaliação explícita de tratabilidade](TRACTABILITY.md)
antes de gastar uma nova rodada num sublema vindo de handoff. A triagem
não declara teoremas resolvidos e não confunde equivalência com ganho.

## Operadores de raciocínio matemático

[Três operações executáveis vindas do atlas de métodos](MATH-OPERATORS.md): fortalecer a indução, calcular a reserva de uma decomposição e juntar caminhos com verificação exata. Os operadores são locais e não encerram uma missão.
