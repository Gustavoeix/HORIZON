# NOUS 2.0.0 • Arquitetura e integração

O hospedeiro traduz semântica e avalia relevância. O pacote nous controla recursos e armazenamento. O pacote logos contém o cálculo e o aprendizado. Nenhum importa legacy. No centro está o estado imutável S=(O, Γ, G, K, D, B, H). Objetos e portadores, contexto, alvos, evidência aceita, obrigações, obstáculos e histórico são versionados. advance compartilha tuplas e registra uma transição. Um novo estado não transforma sugestões em fatos.

```mermaid
flowchart TD
  U[Codex ou ChatGPT] --> H[HERMENEIA e METRON]
  H -->|bypass| U
  H --> C[CHRONOS e ANAMNESIS]
  H -->|consulta explícita| K[KOSMOS e APHAIRESIS]
  K --> U
  C --> P[PRAXIS e PHYLAX]
  P --> M[MORPHE]
  M --> B[KUBERNESIS]
  B --> Z[ZETESIS]
  Z --> D[DIALEKTIKE]
  Z --> E[HEURESIS]
  Z --> S[SYNTHESIS]
  Z --> A[APORIA]
  D & E & S & A --> V[APODEIXIS]
  V -->|obstáculo| Z
  V --> L[PAIDEIA]
  L --> T[TELEIOSIS]
  T --> C
  T --> U
  C --> X[EXELIXIS]
  X -->|biblioteca aprovada| P
  U -. ponte autorizada .-> Y[SYNERGIA]
  R[KRITERION] -. ambiente separado .-> H
```

## Fronteiras

1. HERMENEIA converte os comandos em dados, sem avaliar strings de programas. O modelo produz a MIR, preservando quantificadores e condições implícitas. A resposta compacta escala lacunas ao hospedeiro.
2. METRON usa a requisição, identidade de missão, cursor, pesos, biblioteca, hashes de código e inventário de dependências. O cache só reutiliza conteúdo com hash válido. O modo LEARNING evita leituras de cache e a telemetria só registra tokens informados. As versões detectadas são um inventário do processo, que deve reiniciar após alterações no ambiente.
3. PRAXIS usa processos Python isolados com entrada JSON, ambiente reduzido, diretório temporário, limites Linux de CPU, espaço de endereçamento de 768 MiB e tamanho de arquivos. O coordenador aplica timeout adicional de dois segundos. PHYLAX limita a linguagem a operadores registrados. Isso não equivale a isolar código hostil em máquina virtual. Não aceite plugins Python de terceiros nem bases SQLite não confiáveis. CHECK compara as fontes com o manifesto local e pressupõe uma revisão Git confiável.
4. ZETESIS seleciona uma operação por vez. O auditor local de provas em logos/apodeixis.py verifica evidência, sem acesso de escrita ao núcleo pelo programa sintetizado. O controle de recursos tem prioridade sobre a tentativa de esgotar problemas abertos.
5. TELEIOSIS encerra por resultado auditado, candidato com obrigações, esgotamento do portfólio ou suspensão. A política recebe consequências apenas em LEARNING. A memória persiste o registro da execução, inclusive tentativas improdutivas, e não incorpora um lema por frequência.

## Persistência

```mermaid
flowchart LR
  M[Missão] --> H[Último snapshot]
  H --> A[Snapshot anterior]
  H --> R[Requisição]
  H --> O[Eventos e evidências]
  H --> W[Pesos e programas]
  B[Bifurcação] --> A
  A --> W
```

SQLite usa transação imediata e blobs JSON compactados endereçados por SHA-256. Compartilhamento por conteúdo evita duplicatas idênticas. Um snapshot referencia quatro blobs e um pai. O último commit completo sobrevive à interrupção. Não existe execução automática em segundo plano. Um timeout preserva o checkpoint anterior. RESUME avança a enumeração pelo índice de base mista. O auditor final revalida o espaço completo. Outras buscas podem exigir nova execução. ROLLBACK altera a cabeça, preservando a trilha e RESTORE permite recuperar o hash anterior. Bancos de dados de experimentos exigem raízes diferentes, pois o índice de referências é comum a cada raiz.

## Integrações

BACKENDS informa disponibilidade testada com sondagens fixas. Para Python use sympy, scipy, cvxpy, python-flint, z3-solver e cvc5. Para executáveis use sage, gp, gap, Singular, lean e Mathlib. Probe de Mathlib exige projeto local confiável. Disponibilidade de executável não implica que uma teoria inteira esteja ligada ao portfólio. SymPy participa de cálculos reais. FORMAL gera apenas exemplos fechados de aritmética inteira e lógica em Lean quando disponível.

A ponte opcional de SYNERGIA requer um objeto nativo com capacity, no_delegation, spawn, receive e close. O coordenador recebe consentimento fora da MIR, reparte orçamento e coleta resultados deduplicados. Os resultados precisam passar pela mesma auditoria. A extensão não cria sessões se a ponte estiver ausente.
