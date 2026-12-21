# FRONTIER 3.0 RC2 — prévia de pesquisa

Base: FRONTIER `47cd41b9872d4a56a90f8c59c0d87edeea51bac3`. Esta cópia não foi publicada.

| Frente | Implementação | Escopo |
|---|---|---|
| Busca | Distância estrutural relaxada no fragmento de conjunção e implicação; cota admissível no A*, política anterior por ablação | Ranking não comprova nada; o verificador anterior continua decidindo se o certificado fecha o objetivo |
| Aprendizado | Codificação estrutural compartilhada, 96 canais, 16 unidades, cabeças por operação, repetição determinística de eventos | Muda o ranking local, não os pesos do modelo hospedeiro; pode não melhorar a escolha |
| Transferência | Interpretação de termos em recursos e transferência de uma função potencial estritamente decrescente; certificado do transporte e nova checagem do alvo | Uma ponte explícita de reescrita de multiconjuntos para reescrita de termos; não é transferência arbitrária |
| Síntese | Programas de Newton para recorrências de diferenças finitas; verificador por identidades em polinômios racionais; inferência limitada de programas afins por partes | Recorrências são verificadas para todo natural sob a especificação. Inferência a partir de amostras continua marcada apenas como ajuste |
| Avaliação | Controles com rótulos verificados independentemente e política congelada; proteção de BATCH e RESUME contra voltar a treinar durante avaliação | Sem chamadas ao modelo e sem alegação de melhoria em conjecturas abertas |

## Usar

```bash
python -B -m frontier.harness 'FRONTIER CHECK'
python -B -m frontier.harness 'FRONTIER SYNTHESIZE' '{"difference_spec":{"initial":[0],"forcing":[0,0,1]}}'
python -B -m unittest discover -s tests -v
PYTHONPATH=. python -B benchmarks/frontier_delta.py --suite all
```

O exemplo sintetiza a função `F(n)=0²+1²+…+(n−1)²`. Reavalie com `FRONTIER VERIFY`, enviando a mesma `difference_spec` e o objeto `certificate` retornado. Para transferência, use `FRONTIER TRANSFER` com `source` e `target`; envie o certificado com a mesma entrada para o replay. Exemplos de esquemas e de entradas inválidas estão nos testes. Esses dois comandos tipados são ferramentas explícitas; a política não seleciona nem aprende a usá-los autonomamente.

A busca admite `search_heuristic:"legacy"`. Use `ablate:["structural_policy"]` para retirar apenas o novo preditor e preservar a política anterior. Use `unlearned:true` para desativar a política e a biblioteca aprendidas nesta comparação. `LEARN` não deve ser usado com dados reservados. Use raízes independentes.

## Evidência registrada

- Busca: em dez controles sintéticos reservados, cinco certificados corretos contra quatro com a heurística anterior; 365 contra 537 unidades agregadas de trabalho, sem falsas alegações nesses controles. As unidades não são segundos nem tokens.
- Aprendizado: 8/10 nos três braços (sem treino, preditor antigo e novo preditor). Nenhum ganho detectado neste conjunto.
- Transferência: um certificado universal para o sistema de regras submetido; um sistema cíclico permaneceu aberto e não aceitou o certificado transplantado.
- Síntese: cinco especificações de diferenças finitas verificadas, nenhuma das cinco versões com condições iniciais adulteradas aceita. Testes independentes também conferem os primeiros valores e rejeitam alterações do programa.

Estes resultados não provam ganho em pesquisa aberta. O próximo experimento deve distinguir ganho simbólico de ganho do aprendizado, com o mesmo hospedeiro, orçamento, fontes e revisão independente.

Uma segunda auditoria, gerada com semente fixa, avaliou 100 sequentes de Horn acíclicos por tabelas-verdade completas. Entre os 66 válidos, a busca estrutural fechou 66 e a antiga 41, usando a mesma largura e limite de expansões. Nenhuma das duas provou falsamente os 34 inválidos. É um teste de um fragmento restrito. Reproduza com `PYTHONPATH=. python -B benchmarks/audit_horn_search.py`.

Nota sobre o orçamento: no controle de aprendizado, um caso contabilizou 13 unidades apesar da meta de 12, igualmente nos três braços. O limite nominal local não deve ser anunciado como teto rígido neste protocolo.
