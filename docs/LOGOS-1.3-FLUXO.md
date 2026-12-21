# LOGOS 1.3: fluxo operacional

```mermaid
flowchart TD
    H[Modelo hospedeiro: formaliza e escolhe o contrato] --> M[MORPHE: tipos, escopo e hipóteses]
    M --> K[KUBERNESIS: orçamento e prior]
    P[PAIDEIA: política congelada] -. só ordena .-> K
    K --> D[DIALEKTIKE: prova por ramos]
    K --> R[HEURESIS: invariantes e programas]
    K --> T[APHAIRESIS: ponte e obrigações]
    D --> A[APODEIXIS: replay e, quando suportado, Lean]
    R --> A
    T --> A
    A -->|certificado rechecado| C[CHRONOS / ANAMNESIS: checkpoint]
    A -->|aberto ou contramodelo| O[APORIA: barreiras e alternativas]
    O --> K
    C -->|somente treino explícito| P
    C --> E[KRITERION: avaliação separada]
    E --> X[EXELIXIS: proposta versionada e revisão]
```

Um palpite não cruza diretamente a fronteira de prova. O verificador recebe o enunciado, tipos, hipóteses, declaração de escopo e evidência. Um resultado com a semântica errada deve ser recusado mesmo que outro problema relacionado seja verdadeiro.

## Comandos novos

- `FRONTIER DISCOVER` com um contrato tipado, em vez de combinar metas ou importar uma hipótese.
- `FRONTIER SEARCH` com `algorithm:"mixed"` para composição hierárquica. As condições de uma ponte precisam fechar e testemunhas locais não podem vazar para outro ramo.
- `FRONTIER VERIFY` com o mesmo contrato e certificado para replay; `FRONTIER FORMAL` chama Lean no fragmento suportado.
- `FRONTIER RECOGNIZE` com um reconhecedor já certificado.
- `FRONTIER LEARN METHODS`, `FRONTIER LEARN ROUTE`, `FRONTIER RL TRAIN` e `FRONTIER RL EVAL`: treino offline, seleção opcional, diferença entre suporte e avaliação e silêncio sobre casos abertos.

## Reproduzir

Aplique o patch em uma cópia limpa do commit `47cd41b9872d4a56a90f8c59c0d87edeea51bac3`.
```bash
git apply --check /caminho/FRONTIER.patch
git apply /caminho/FRONTIER.patch
python -B -m frontier.harness 'FRONTIER CHECK'
python -B -m unittest discover -s tests -v
PYTHONPATH=. python -B benchmarks/proof_reinforcement_control.py
PYTHONPATH=. python -B benchmarks/graph_advanced_learning.py
PYTHONPATH=. python -B -m benchmarks.concept_generalization
```

Lean, Mathlib e PyTorch são opcionais. Instalações aprovadas pelo operador habilitam testes que, de outro modo, ficam explicitamente marcados como não executados. Exemplos de chamadas e os limites de cada contrato acompanham os documentos dos módulos. Os controles de desenvolvimento não equivalem a descoberta autônoma de uma conjectura nem a um benchmark de vantagem sobre o Astra.
