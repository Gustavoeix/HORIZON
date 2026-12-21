# Auditoria matemática ampliada da prévia FRONTIER

Base: `47cd41b9872d4a56a90f8c59c0d87edeea51bac3`. A auditoria cobre as regras executáveis e seus limites. Não é uma prova formal da correção de todo o motor.

## Critério

1. Um veredito precisa especificar o enunciado, o domínio, as hipóteses e o certificado.
2. Um certificado rejeitado ou uma busca esgotada deixam a questão aberta. Nenhum desses resultados refuta a hipótese.
3. Nenhum acerto finito vira identidade universal. Um procedimento sintetizado a partir de dados é apenas um ajuste, a menos que exista uma verificação separada da especificação.
4. As métricas distinguem unidades de trabalho, tempo de parede, CPU e tokens. A validação local não mede o hospedeiro.

## Controles de avaliação

Casos com rótulos, orçamento ou ordem de premissas diferentes, mas com os mesmos dados matemáticos, deixam de contar como casos distintos no protocolo local. Um braço não pode trocar o enunciado ou pedir treinamento durante a avaliação. A barreira não detecta toda equivalência semântica, e um estudo científico continua a exigir separação por famílias e revisão cega.

## Limitações estruturais remanescentes

- O hospedeiro ainda traduz os enunciados em linguagem natural para o formalismo do motor. Não existe redução geral, automática e verificada de enunciados matemáticos arbitrários.
- Os procedimentos decisórios, a síntese e a transferência valem para fragmentos declarados. Aprendizagem não altera regras de prova ou pesos do Astra.
- A checagem interna não substitui um kernel independente para o escopo geral. Esta execução não dispôs de Lean/Mathlib para uma comparação de certificação externa.
- Resolver conjecturas abertas, transferir métodos de modo amplo e melhorar desempenho por token exigem uma comparação independente que não foi executada aqui.

## Ajustes sob revisão

- Busca: encadeamento de premissas universais, testemunhas tipadas para existenciais, introdução de negação, rechecagem de caminhos e retomada encerrada quando a busca se esgota.
- Representação: igualdade entre vetores, matrizes, conjuntos e sequências tem escopo explícito; condicionais exigem ambos os ramos do mesmo tipo. Simplificação só é aceita com tipos e passos aritméticos verificados.
- Verificação: certificados de invariantes devem preservar ordem das variáveis e as condições de não anulação do denominador; grafos e contraexemplos finitos têm validação explícita.
- Política: tentativas sem orçamento não podem virar prova, e uma tentativa interrompida não treina o seletor como se tivesse fracassado matematicamente.
- Transferência: uma regra de destino pode corresponder a uma sequência de regras de origem; todas as transições e seus recursos são rechecados.
- Síntese: em recorrências lineares de primeira ordem com coeficientes polinomiais, a fórmula construída só é aceita depois de uma identidade polinomial e da condição inicial. Falhar no grau permitido não refuta a existência de solução.

## Resultados da segunda rodada

- Na cadeia de duas hipóteses universais, `FRONTIER SEARCH` fechou em 13 expansões e `VERIFY` aceitou a prova. A base não fechou a cadeia.
- A bateria controlada de dez sequentes se manteve: 5 resultados certificados e 365 expansões na busca estrutural, contra 4 e 537 na busca anterior; nenhum falso aceito.
- Na comparação de aprendizado, os três braços fizeram 8/10 e 73 unidades cada após a correção de orçamento. O preditor neural não demonstrou vantagem nesse conjunto.
- O replay de máximos de grafos e identidades de mapas agora verifica o mesmo objeto matemático, independentemente das opções da chamada. Certificados errados, fórmulas com denominador identicamente nulo e situações fora do domínio não recebem validação.

Esta cópia contém a preferência do projeto por seis subagentes Astra 6.2 Ultra quando disponíveis; nenhuma atualização remota foi feita.
