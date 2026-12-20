# NOUS 1.0 — relatório técnico da Fase I

**Estado** — Núcleo executável para experimentos controlados no Harness nativo. A aprendizagem de artigos está inativa. A preparação para um piloto assistido é parcial. A execução autônoma de uma campanha com 50 artigos não foi validada.

## Origem e integração

O repositório privado [NOUS](https://github.com/Gustavoeix/NOUS) já existia vazio. O projeto preserva em base/ os 169 arquivos da revisão [fa621bd](https://github.com/Gustavoeix/ARITHMOS/commit/fa621bd82490f56ccf1af12d504458d93530125e), versão 6.0.0-rc1+operators.1. Nenhuma escrita foi feita no ARITHMOS. A compatibilidade conserva formatos de missão, histórico, protocolos, verificadores, busca, revisão adversarial e agendamento. O núcleo novo usa essa dependência diretamente para operações de missão. Os nomes internos antigos permanecem confinados à compatibilidade.

## Arquitetura

Todos os componentes novos têm versão 1.0 e compartilham o adaptador [harness.py](nous/harness.py). A divisão abaixo identifica responsabilidades executáveis. Não há quinze processos independentes.

| Componente | Implementação e alcance |
|---|---|
| SOPHIA | [core](nous/core.py), cycle e learn integram prova, extração, aprendizagem e memória. |
| DIANOIA | [logic](nous/logic.py) representa árvores, endereços e provas em dois ramos. [horn](nous/horn.py) deriva conclusões de múltiplas premissas. |
| POIESIS | [poiesis](nous/poiesis.py) cria definições por subexpressões comuns e propõe predicados indutivos. |
| ANALOGIA | [abstraction](nous/abstraction.py) infere padrões por unificação. moves exige os axiomas de cada macro. Horn compartilha parâmetros por forma de regra. |
| EXELIXIS | [evaluation](nous/evaluation.py) agrupa lacunas, amplia a busca, compara bibliotecas, promove, audita e reverte versões. |
| ANAMNESIS | Memory em core armazena estado, experiências, eventos e parâmetros em SQLite. |
| PHRONESIS | Softmax linear, gradiente de política, imitação, replay e seleção contextual UCB de exploração em core. |
| MATHESIS | [mathesis](nous/mathesis.py) seleciona por área, segmenta, indexa e associa anotações a fontes. |
| APODEIXIS | [kernel](nous/kernel.py) verifica instâncias de axiomas sem usar o aplicador da busca. Horn e sistemas finitos possuem verificadores próprios. |
| HEURISTIKE | search explora os dois lados, elimina duplicatas, alterna prioridades e tenta [normalização construtiva](nous/normal.py). |
| METRON | Caches LRU de movimentos e assinaturas, compressão de provas e termos, deduplicação de fragmentos, orçamento estrutural e registro opcional de tokens. |
| SYNERGIA | [synergia](nous/synergia.py) integra papéis ao escalonador persistente da base. Ferramentas reais pertencem ao hospedeiro. |
| CHRONOS | Transações de invoke, cursor de advance, histórico de versões e retomada da missão por runtime.execute. |
| ELEGCHOS | Geração, transporte e reavaliação de testemunhas concretas. Busca por transições que refutam candidatos. |
| TELEIOSIS | Fechamento por verificação dos ramos, eliminação de dependências supérfluas em Horn, checagem de invariância e finish da missão. |

## Seis motores e retroalimentação

1. **Decomposição** verifica cada passo e produz grafo com pais, axiomas, endereços, termos, assinatura e junção. Em Horn, cada fato derivado referencia as premissas utilizadas.
2. **Extração** percorre blocos contíguos de dois ou mais passos, remove o contexto comum e descarta identidades. Um traço longo pode gerar quadraticamente muitas janelas.
3. **Abstração** começa com uma variável livre e impõe apenas as formas exigidas pelos endereços e axiomas. A unificação rejeita ciclos. O resultado é conferido na instância original.
4. **Compilação** gera uma regra declarativa com pattern, requires, result, trace e source. O interpretador verifica o casamento, reexecuta os passos primitivos e compara a conclusão. Não gera código arbitrário. A limitação é a linguagem de termos e axiomas disponível.
5. **Descoberta** combina regras primitivas e aprendidas, testa contraexemplos, registra obrigações residuais e reconstrói provas. A normalização usa rotações, permutações adjacentes, unidades e idempotência quando disponíveis.
6. **Iteração** usa provas verificadas como exemplos, conserva fracassos para novas buscas e testa candidatos em cópias isoladas da biblioteca. A promoção exige melhoria estrita em algum caso sem piora nos demais, comparando prova válida e depois expansões. Auditoria regressiva reverte a última promoção. A mudança é de regras interpretadas, sem autoedição de código ou isolamento por máquina virtual.

As macros promovidas participam de novas buscas. Seus passos expandidos podem compor novos blocos. A seleção de exploração aprende com fechamento e custo. A memória de testemunhas tenta refutar novos problemas por transporte de atribuições, com verificação obrigatória.

## Mecanismos cognitivos

| Mecanismos solicitados | Procedimento e limite |
|---|---|
| Invenção de lemas, geração de hipóteses e descoberta de objetos auxiliares | Fatos intermediários por junções Horn, candidatos por limites, diferenças e comparações entre coordenadas. |
| Descoberta de invariantes, fortalecimento indutivo e estrutura oculta | Eliminação iterativa de predicados que violam fechamento, minimização gulosa, teste exato de alcançabilidade. Apenas sistemas finitos explícitos. |
| Aprendizagem de representações, invenção de conceitos e hierarquia de abstração | Termos, abreviações reversíveis, formas normais, assinaturas e esquemas unificados. São representações construídas por algoritmo. Não há aprendizagem irrestrita de uma nova linguagem. |
| Analogia estrutural, generalização e transferência | Canonização de nomes, unificação e transporte condicional de traços. Depende de leis compartilhadas. |
| Compressão, reconstrução e raciocínio reverso | Corte de fatos fora da prova, macros, expansão em certificados, busca pelo lado direito e seleção retrospectiva de predicados. |
| Análise de obstáculos, aprendizagem com contraexemplos e metarraciocínio | Reabertura de lacunas, reciclagem de atribuições, controle de exploração e testes de regressão. |
| Composição e criatividade matemática | Busca de sequências e novas combinações de regras. Novidade combinatória local não estabelece originalidade científica. |

## Aprendizagem e evidência

A política πθ(a|s) normaliza exponenciais dos escores lineares por ação aplicável. O estado inclui domínio, leis disponíveis, unidade, repetição, profundidade e tamanho relativo. A posição concreta do passo é escolhida pela busca. Os pesos mudam com imitação dos caminhos validados, atualizações ponderadas de sucessores e episódios REINFORCE com desconto 0,95. O bônus terminal é 2 para fechamento verificado e −0,5 para falha, além de variação da distância estrutural e custo por passo. Distância é heurística e não certifica progresso lógico. Horn usa atualização por relevância das derivações. O controlador UCB seleciona entre três escalas de exploração por contexto.

O currículo ordena termos por tamanho. Há regularização, amostragem de até 16 dentre 500 experiências recentes e comparação opcional dos pesos antes/depois em validação. Isso reduz riscos de esquecimento sem garantir estabilidade. A política local é pequena e não modifica o modelo hospedeiro. O treino com artigos depende de anotações verificáveis. Não há inferência automática confiável sobre como um autor descobriu uma prova.

## Testes e medições

Python 3.12.14. NOUS CHECK confirmou 168 entradas do manifesto da base, 97 arquivos do núcleo legado e integridade SQLite. Lean e Lake estavam ausentes. Nenhum agente de modelo foi criado. Uma reserva sintética testou o escalonador.

- [35 testes novos](reports/core-tests.txt) e [47 da base](reports/base-tests.txt) passaram. Incluem recuperação por reabertura de bancos, falha transacional, autorização, regressão, falsificação de certificados, domínio incompatível, UCB, reutilização de testemunhas e rollback. O teste de propriedades cobre 500 árvores pseudoaleatórias e 24 permutações.
- [Ensaio sintético reproduzível](reports/synthetic.json) com dois itens de treino gerou 46 entradas de parâmetros, 15 experiências e duas promoções. As macros removem duas unidades e reduzem repetição idempotente. Os pesos e operadores de teste ficaram em memória temporária. A instalação distribuída começa limpa.
- Um caso de validação transferiu eliminação de unidades da soma para concatenação de palavras. As expansões caíram de duas para uma. A macro ainda requer dois passos primitivos. Esse caso foi usado para promoção e não mede generalização independente.

| Ensaio funcional com três casos separados | Resolvidos |
|---|---:|
| A e B | Sem execuções externas |
| C sem aprendizagem | 3/3 |
| D após aprendizagem | 3/3 |
| Sem política ou sem macros, separadamente | 3/3 |
| Sem normalização | 1/3 |
| Apenas busca direta, também sem normalização bilateral | 1/3 |

D não ganhou casos nem reduziu expansões na avaliação pareada. O número de expansões contabiliza um passo de macro como uma ação da busca e cobra os passos da normalização de contingência. Não mede tempo de CPU. A ablação direta tem efeitos combinados. Tokens reais não foram fornecidos e permanecem nulos. Os [problemas intermediários e avançados](examples/study.json) estão preparados para o protocolo externo e não foram executados. Não há evidência de aumento substancial de inteligência ou de descoberta original.

## Prontidão e lacunas

**Pronto para testes locais e um piloto assistido após autorização.** A leitura futura requer cópia local classificada, revisão das traduções pelo hospedeiro e validação dos operadores por domínio. O índice não interpreta por si só a semântica de LaTeX, Lean ou prosa. O alinhamento entre fragmento e anotação não é certificado pelo verificador matemático. O verificador de equações cobre cinco modelos, e as outras linguagens têm cobertura delimitada. O mecanismo de evolução amplia apenas a biblioteca expressável. A escala de textos longos, a transferência avançada, a persistência entre máquinas e a integração com agentes reais continuam sem validação experimental. A análise dos artigos, o treinamento amplo e a Fase II não foram iniciados.

[Procedimento de aprendizagem e benchmark](APRENDIZAGEM.md) · [Comandos e reprodução](README.md)
