# NOUS 2.0.0 • Relatório consolidado de implementação
**LOGOS 1.0 • validação científica pendente**

O código de desenvolvimento está em dev/logos-1. Use git rev-parse dev/logos-1 ou o identificador publicado na entrega para fixar a revisão. A árvore legacy/ tem hash Git 28a1ddc78ebf127e20a0c8724b30abd457a64e63, idêntico aos 710 arquivos de 2261473. Permanecem históricos os checkpoints associados a 756 artigos e 24.749 trajetórias, os relatórios, a [validação](https://github.com/Gustavoeix/NOUS/tree/validation/v1.0.0) e a tag v1.0.0. O cache local privado e os artigos brutos não foram enviados. Não houve releitura bibliográfica nem transferência automática de parâmetros.

## Estado funcional

| Subsistema | Implementação e evidência local | Limitação |
|---|---|---|
| MORPHE | Tipos nominais, escopo lexical, substituição, termos internados, estados congelados. Exercitados conflitos e captura | Sem cálculo dependente geral |
| KUBERNESIS | Ranking por custo e incerteza, bypass e política local | Coeficientes sem calibração científica |
| DIALEKTIKE | Implicação, conjunção, modus ponens, igualdade e fecho por congruência com teste de composição | Cálculo incompleto |
| HEURESIS | Núcleo polinomial, congruências, razões, sinais, ideais, recorrências e grafos pequenos | Base truncada, sem descoberta geral em análise ou geometria |
| SYNTHESIS | Funções, fibras, cortes e indução com obrigações. Ajuste quadrático verificado nos dados | Espaço de programas restrito |
| APHAIRESIS | Anti-unificação e correspondência com lacunas repetidas, recuperação tipada testada | Transferência conservadora em assinaturas idênticas, sem prova de utilidade entre disciplinas |
| ZETESIS | Portfólio adaptativo, DAG memoizado, controle de ciclos e cursor finito testado | Sem MCTS e sem retomada interna de Gröbner |
| APORIA | Modelos finitos, testemunhas inteiras e SAT, núcleo contraditório e reparos não vacuosos testados | Ausência de modelo em amostra não estabelece independência |
| APODEIXIS | Auditoria de DAG adulterado, relações e testemunhas. Tradutor Lean restrito | Sem kernel formal universal. Verificadores compartilham parte do parser e do CAS |
| PAIDEIA | Atualização contextual, pequeno preditor neural e replay determinístico de eventos locais | Sem modelo pré-treinado da versão 1, sem análise longitudinal |
| HERMENEIA | Adaptador Python e contrato da skill exercitados localmente | Tradução semântica pelo hospedeiro. Instalação ChatGPT não verificada |
| KOSMOS | Índices, referência bibliográfica explícita, famílias, analogias e procedência | Sem busca bibliográfica automática |
| ANAMNESIS | SQLite transacional, hashes, compactação e detecção de corrupção testada | Requer armazenamento privado confiável |
| METRON | Cache dependente de política, fontes, ambiente e contexto. Testada mudança de pesos | Sem telemetria direta do modelo |
| CHRONOS | Ramificação, rollback e retomada local | Sem execução em segundo plano |
| SYNERGIA | Controle de consentimento testado e ponte para hospedeiro | Nenhum subagente acionado. Ciclo real depende do hospedeiro |
| PRAXIS | Workers locais e lote paralelo exercitados. SymPy e SciPy responderam às sondagens | Outras integrações limitadas à detecção e sondagens, Lean e cvc5 ausentes |
| PHYLAX | Limites de processo, JSON, gramática fechada, integridade. Rejeição de entrada inválida verificada | Não é sandbox para código Python arbitrário |
| EXELIXIS | Promoção explícita com rejeição de regressão e reuso demonstrados em amostras | Não modifica o núcleo nem garante generalização |
| KRITERION | Bloqueio por família e estatística pareada testados. Comparação por sessões externas | Independência e revisão cega dependem de provedores reais |
| TELEIOSIS | Fechamento, refutação, corte por orçamento e obrigações integrados ao adaptador | Sem estimativa validada de progresso científico |

## Verificação e reprodução

Execute na raiz com Python 3.11 ou superior em Linux, SymPy instalado e árvore confiável.

```sh
python -B -m nous.harness 'NOUS CHECK'
python -B -m unittest discover -s tests -v
python -B -m nous.harness 'NOUS BACKENDS' '{"names":["sympy","scipy","lean","cvc5"]}'
```

Os testes usam raízes temporárias e exemplos controlados. Cobrem identidade de portadores, propagação de hipóteses, escopo, enumeração, auditoria, propriedades booleanas, isolamento, cache, parâmetros e reversão. A ativação e os formatos completos estão em [README](../README.md), [MIR](MIR.md), [algoritmos](ALGORITHMS.md) e [diagramas](../ARCHITECTURE.md).

## Protocolo científico disponível

Em nous/kriterion.py, freeze registra o hash dos casos e impede repetição exata e interseção de famílias rotuladas. A rotulagem e a revisão de vazamento semântico permanecem externas. local aplica variantes em diretórios temporários. Para experimentos de transferência com pesos, a ponte deve fornecer cópias independentes do checkpoint de treino. compare exige host.isolated, fresh, limites iguais e IDs distintos. A usa o hospedeiro puro, B o Harness histórico, C o novo com unlearned=true e D a configuração completa. O revisor independente recebe problema e prova sem o rótulo do braço. O ambiente real precisa garantir isolamento, orçamentos e identidades. aggregate só calcula taxas por solução se existir denominador e dados. paired calcula diferença média e teste binomial bilateral exato nas discordâncias. Sem inferência sobre potência ou validade externa de amostras pequenas.

Nenhuma campanha A–D, treinamento massivo, experimento aberto, bateria extensa de ablações ou formalização em escala foi realizada. Esta entrega evidencia execução local nas classes testadas. Não estabelece superioridade sobre o hospedeiro, descoberta original, ganho por token nem transferência inédita.

### Registro da entrega

[25 verificações locais aprovadas](local-checks.txt) com Python 3.12.14 e SymPy 1.14.0. O [checkpoint sintético](synthetic-checkpoint.json) conserva os blobs e pesos de duas solicitações mínimas de integração. O hash dos parâmetros mudou, os pesos de saída da rede foram atualizados e o replay reproduziu o estado final. Esse arquivo não é carregado por padrão. Nenhum dado de missão privada entrou no registro.
