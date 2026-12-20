# Validação da candidata 6.0.0-rc1

## Resultado

A candidata preserva a base e executa missões com registro transacional.
A aceitação integral continua aberta. Os testes de engenharia não medem a
probabilidade de descobrir matemática original.

### Auditoria e regressões

Foram percorridos os 100 arquivos do ZIP. O inventário está em audit e a
saída original em health. O verificador interno reportou 97 arquivos
verificados e 13 suítes aprovadas. Os 100 arquivos foram comparados byte
a byte com o ZIP. Os scripts usam bibliotecas padrão, importações locais e
subprocessos, com rede opcional para fontes externas. O núcleo tem
verificadores específicos de certificados, buscas com limites de trabalho,
SQLite, adaptação local e processos de cálculo. A cobertura dos protocolos
é maior que a dos algoritmos. Procedimentos de pesquisa bibliográfica e
invenção aberta ainda exigem julgamento do hospedeiro.

As 17 regressões em tests.txt passaram. O teste de queda interrompe um
processo com transação aberta. A política candidata foi aprovada e revertida
em dados sintéticos. O teste de ciclo de vida usa dados de contrato.
Encontramos uma falha na ordenação de chaves numéricas no hash de replay.
Normalizamos a representação JSON, adicionamos o teste e reconstruímos os
registros a partir das reservas e respostas observadas. Os registros HIVE
são reconstruções posteriores, sem carimbo temporal de cada chamada.

### Benchmark de desigualdades

Para k de 1 a 12, decidir se 64x² − 16kx + k² + (−1)^k ≥ 0 em [0,1].
O quadrado (8x − k)² tem mínimo zero para k até 8. Para k maior que 8 o
mínimo é (k − 8)². Os quatro contraexemplos são x = k/8 para k em
{1,3,5,7}. Os oito casos restantes são verdadeiros, com igualdade possível
em k = 9. Todos os resultados foram confrontados com box_verify.

| Modalidade | Casos corretos | Tempo local somado | Observação |
|---|---:|---:|---|
| 5.2.0 direto | 12/12 | 4,656 ms | analysis49.box_search |
| 6.0 sem agentes | 12/12 | 76,700 ms | inclui gravação e verificação |
| 6.0 sem agentes, repetição | 12/12 | 8,062 ms | 12 recuperações |
| 6.0 com 4 agentes | 12/12 | indisponível | 3 casos por agente |
| 6.0 com 6 agentes | 12/12 | indisponível | 2 casos por agente |

bench.json registra nanossegundos por caso em uma passagem, sem tempo de
bootstrap ou auditoria comparativa externa. A persistência custa mais que
o cálculo neste tamanho. Não se pode extrapolar para missões longas.
Em hive4.json e hive6.json cada agente recebeu índices congruentes módulo
o tamanho da equipe. Nenhum índice duplicado dentro da rodada. O coordenador
usou criação nativa para quatro, depois reutilizou os quatro e criou mais
dois. As respostas continham quadrados ou testemunhas corretas. Para k=9
e k=11 a revisão explícita do extremo complementa as respostas curtas.
As tarefas terminaram rapidamente, sem comprovação de simultaneidade
máxima. Não houve medição isolada de latência, tokens, custo do contexto
ou ganho por token. Os agentes reutilizados conheciam parte do problema.
Os ensaios locais determinísticos e as respostas de modelo são modalidades
diferentes. Não se pode atribuir vantagem causal aos agentes. Não houve
avaliação cega, conjunto amplo de problemas abertos ou certificação Lean.

### Matriz por ambiente

| Capacidade | Codex desta sessão | ChatGPT |
|---|---|---|
| Leitura, execução e persistência | Python e SQLite exercitados | Dependem de arquivos, executor e armazenamento |
| Git | HEAD remoto consultado e bootstrap local por commit aprovado | Conector de leitura não assegura checkout ou execução |
| Subagentes | 6 identidades nativas utilizadas | Desativados sem delegação confirmada |
| Configuração e skill | Arquivos validados estruturalmente, sem reinstalação do cliente | Leitura orientada da skill, sem instalação validada |
| Continuidade | Retomada de banco após reabertura | Requer devolver o mesmo banco a um executor |
| Lean e Lake | Ausentes | Não verificados |
| Consumo real de tokens por agente | Indisponível | Não verificado |

### Limitações para aceitação

- A versão 6 não foi publicada. O HEAD consultado foi
  88c18dee766353a0a0907c11378c5fa39aa09e69. Nenhuma tag 6 foi observada.
- A skill liga o coordenador ao host. O Python não descobre sozinho o
  catálogo nativo, não autentica recibos e não impõe limites fora do banco.
  Não há garantia de controle recursivo em hosts sem isolamento.
- A retomada recupera dados, sem restaurar a execução interna de um modelo.
  O histórico é reproduzido integralmente. Não há continuidade em segundo plano.
- O cache cobre equivalências limitadas. Não há deduplicação semântica geral
  de literatura ou provas. Alocação em unidades de trabalho e análise de
  rendimento não constituem controle real de tokens.
- A evolução testa pesos de prioridade e propõe instruções de tarefa.
  A comparação histórica não valida a eficácia do prompt nem generalização.
  Não há evolução irrestrita de algoritmos matemáticos, publicação automática
  ou treinamento do modelo. Falhas são agrupadas pelo motivo registrado.
- Só parte dos motores tem adaptadores tipados no novo ciclo. Os demais
  conservam interfaces originais. A bibliografia, revisão substantiva,
  escolha de problemas e uso de ferramentas nativas dependem do coordenador.
- A auditoria de código foi estrutural, com inspeção dirigida dos fluxos
  críticos. Não houve revisão manual linha a linha de todos os módulos.

### Documentação oficial consultada

- [Skills de repositório](https://developers.openai.com/codex/skills/)
- [Subagentes](https://developers.openai.com/codex/subagents/)
- [Configuração do Codex](https://developers.openai.com/codex/config-reference/)
- [GitHub no ChatGPT](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt)
