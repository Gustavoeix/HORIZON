# FRONTIER 3.1 • LOGOS 1.2 • Prévia experimental

Base de publicação para o patch: commit `47cd41b9872d4a56a90f8c59c0d87edeea51bac3`. O patch inclui a RC3 e esta evolução. Trabalhado numa cópia privada, com seis agentes Astra 6.2 Ultra. Os motores abaixo são componentes do LOGOS, não agentes permanentes nem serviços em segundo plano.

## Fluxo matemático e limites

| Área pedida | Caminho executável na prévia | Limite |
|---|---|---|
| **MORPHE** | Tipos hierárquicos finitos, grupos, anéis, ordens, reticulados, topologias e funções totais tipadas; `STRUCTURE` verifica axiomas, aplicações e fórmulas quantificadas. | Não decide estruturas infinitas nem toda topologia simbólica. |
| **DIALEKTIKE / Neural Proof Search** | Busca dedutiva, ranking de ações, composição de provas; busca bidirecional, indução em fragmento restrito, propostas de corte e política experimental acoplada à busca. | Nenhuma previsão de aprendizagem é regra de inferência. A abdução e a analogia produzem obrigações, não premissas novas. |
| **KUBERNESIS** | Orçamento explícito, custo e histórico, utilidade prevista e incerteza heurística; ablação da política e bypass acionado por evidência de custo ou bloqueio. | Não equipara unidades simbólicas, CPU, tempo, tokens ou dificuldade. |
| **HEURESIS / Intuição / Lemas / Conceitos** | Uma falha orienta a busca por uma função potencial; cálculo de leis de conservação; conceitos auxiliares são construídos e checados em contratos finitos. | Não inventa conceitos gerais a partir de qualquer enunciado. |
| **Mathematical Program Synthesis** | Normalizador recursivo limitado por certificado de descida; confluência por pares críticos; mantém a síntese de recorrências da RC3. | O programa sintetizado está numa DSL de dados, não em Python arbitrário. |
| **APHAIRESIS / Analogy Engine** | Transporte de um predicado abstrato para grafos; a abstração de caminhos é refinada pelo primeiro obstáculo concreto. Mantém o transporte de descida entre multiconjuntos e termos. | É uma família de pontes exatas, não transferência geral entre disciplinas nem inferência automática de equivalências. |
| **APORIA / Counterexample-Guided Discovery** | Contraexemplos concretos, caminhos espúrios, requisitos não satisfeitos, detecção de estagnação e invariantes que bloqueiam alcance. | Falha de busca delimitada fica aberta. |
| **APODEIXIS** | Checagem de certificados no escopo original; opção formal restrita por compilação tipada para Lean; adaptadores externos não são autoridade por retorno bruto. | O verificador local não é o kernel de Lean. A via formal não traduz todo o MIR ou todo Mathlib. |
| **Proof Planning / Meta-Reasoning** | `PLAN`, `CYCLE` e `META REVIEW` entregam obrigações com seus contextos, executam passos e distinguem impasse de resultado. | Um plano não é um certificado. |
| **Conjecture Generation** | `CONJECTURES` extrai proposições e testa também variantes tipadas fornecidas, mantendo candidatos não decididos separados. | Não atesta ineditismo nem generaliza automaticamente resultados de amostras. |
| **Proof Compression** | `COMPRESS` procura uma prova menor, `DISTILL` remove premissas somente quando recompõe e revalida a prova. | Não promete prova de tamanho mínimo fora dos casos em que o próprio algoritmo a garante. |

## Aprendizado

O DAG de sintaxe tipada compartilha subexpressões; embeddings e parâmetros de passagem de mensagens são treináveis. Possui estimativas de ação, custo e incerteza; recebe sinal de evidência delimitada e não transforma falhas censuradas em rótulos matemáticos. Currículo e replay local foram testados. É opcional, não muda os pesos do Astra e não executa em todas as operações.

Aprendizagem de longo horizonte, proteção ampla contra esquecimento, meta-adaptação, aprendizagem contrastiva e destilação não devem ser declaradas concluídas sem testes separados da tarefa-alvo. O vínculo entre resultado certificado e recompensa tem escopo explícito. O objetivo é verificar diferença sobre o mesmo modelo com a política congelada, não medir se a rede apenas aprendeu os controles.

## Infraestrutura

- **HERMENEIA/SYNERGIA:** protocolo `HOST HANDOFF` / `HOST REVIEW` vincula respostas ao enunciado. O código aceita zero, quatro ou seis agentes, mas não cria agentes por contagem simulada. O caminho nativo exige autorização, perfil e um hospedeiro integrado.
- **ANAMNESIS/KOSMOS:** `MEMORIZE` grava apenas salvo após replay; `KNOWLEDGE` relaciona premissas e conclusões em escopo tipado; `RECALL` refaz a checagem antes de aceitar. Referência bibliográfica não entra como hipótese implícita.
- **METRON/CHRONOS:** cache por escopo, deduplicação, resumo verificável e compressão de trechos; `CYCLE` usa persistência e orçamento existente. Sem telemetria do hospedeiro, não há alegação de economia de tokens.
- **PRAXIS/PHYLAX:** adaptadores opcionais recebem dados de gramática restrita; registro e replay separados de sugestões externas. Limites de recursos não substituem confinamento de sistema para código arbitrário; o sistema não aceita código arbitrário de um problema.
- **EXELIXIS/KRITERION/TELEIOSIS:** `STRATEGY TRIAL` compara planos em instâncias reservadas, isoladas e com orçamento pareado. Uma proposta pode ser rejeitada por regressão ou ausência de ganho. A aprovação continua explícita; execução não reescreve o núcleo de verificação.

Os registros abaixo distinguem controles operacionais de pesquisa nova, e dependência ausente de capacidade implementada.

## Resultados reproduzidos

- Estruturas finitas: 29 topologias em 256 famílias de subconjuntos de três pontos, em acordo com a referência enumerativa independente.
- Síntese: 125 marcações iniciais conferidas por todas as ordens no sistema de teste. O normalizador fecha a terminação e a confluência do contrato submetido; trocas incompatíveis podem produzir contraexemplos, sem generalização de amostras.
- Transferência: 2.880 comparações de alcance com busca direta, cobrindo grafos dirigidos simples de três vértices, partições observacionais e pares de origem/destino. Isso testa correção no fragmento, não economia.
- Busca: profundidade e otimização são experimentais. Um controle de MCTS fechou em duas expansões contra três da política uniforme. A indução retomou de um checkpoint e revalidou o certificado.
- Aprendizado: 42 atualizações verificadas no currículo; 16 resultados em 16 e 48 unidades de trabalho em ambos os braços no conjunto reservado. O PyTorch CPU executou a inferência opcional com a mesma pontuação da implementação padrão até 12 casas decimais. Não houve evidência de melhora geral.
- Rechecagem externa: Lean 4.35.0 aceitou controles verdadeiros e recusou um falso. SymPy, FLINT, NetworkX, SciPy, Z3 e cvc5 foram exercitados. SageMath, PARI/GP, GAP e Singular ficaram indisponíveis neste ambiente e seus adaptadores não foram validados em execução. Veja `EXACT_BACKENDS.md` para limites e configuração.

## Reprodução

```bash
git apply --check /caminho/FRONTIER.patch
git apply /caminho/FRONTIER.patch
python -B -m frontier.harness 'FRONTIER CHECK'
python -B -m unittest discover -s tests -v
PYTHONPATH=. python -B benchmarks/logos12_showcase.py
PYTHONPATH=. python -B benchmarks/graph_curriculum.py
```

Dependências adicionais são opcionais. Use venv e instale somente o grupo necessário: `.[graphs]`, `.[solvers]`, `.[flint]` ou `.[neural]`. Não aponte o caminho de Mathlib para artefatos de origem não confiável. O ZIP não modifica seu GitHub nem instala serviços.

**Checagem formal reproduzida:** com Lean 4.35.0 e Mathlib no commit `56a005855ea17e0b0958f73ec801ae140b0a1679`, o perfil `ring` certificou uma identidade polinomial universal sobre os racionais. O replay registrou apenas axiomas padrão. Esta checagem não certifica todos os operadores do FRONTIER.
