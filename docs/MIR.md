# MIR 1 • contrato de dados

JSON determinístico com chaves ordenadas e SHA-256. Use exatamente um alvo entre goal, maps, examples, graph e samples. Termos são árvores prefixas, inteiros, booleanos ou nomes ASCII sem espaços. Não se aceita código. L0–L3 registram termos, tipos nominais, relações e estruturas. L4 preserva contexto e ligadores. L5 é o DAG auditável. L6 codifica estratégias pelo portfólio de operadores. L7 usa padrões com lacunas tipadas.

* objects associa variável livre a Z, Bool ou um identificador nominal. Não reutilize nomes de tipos entre estruturas distintas. domains define portadores finitos por listas não vazias de rótulos distintos. Z nunca vira intervalo implícito. signature associa símbolo opaco a uma lista de tipos de entrada seguida pelo tipo de saída.
* add, sub, mul atuam em Z. le e lt comparam inteiros. eq exige tipos idênticos. and, or, implies, not e booleanos formam proposições. forall e exists recebem nome, tipo e corpo. Escopo lexical, substituição com renomeação e equivalência alfa usam identificadores de ligadores. Operações opacas têm apenas assinatura, sem semântica computável implícita.
* context contém proposições assumidas. goal precisa ser Bool. A introdução de implicação estende somente o contexto filho. Mapas, grafos e amostras exigem contexto vazio. Cada mapa substitui simultaneamente todas as coordenadas inteiras. A base polinomial lista índices de fatores, em ordem de nome. degree admite 1 a 6 e budget trunca a base.
* graph usa vertices de 1 a 32 e edges não direcionadas com índices começando em zero. examples recebe pares inteiros. samples é uma sequência inteira. induct nomeia variável inteira e solicita o esqueleto de indução com ramo negativo. Trata-se de obrigação, sem fechamento automático.

```python
from nous.harness import invoke
from logos.morphe import key
d = dict(mission="dag", objects={"p":"Bool","q":"Bool"},
         context=["p",["implies","p","q"]], goal="q")
r = invoke("NOUS DISCOVER", dict(d, full=True))
audit = invoke("NOUS CERTIFICATION", dict(d, certificate=r["attempts"][-1]))
f = invoke("NOUS DISCOVERY", dict(mission="fit",examples=[[0,0],[1,1],[2,4]]))
# Inspecione f["program"] antes de autorizar promoção com key(f["program"]).
```

E0 designa hipótese ou problema aberto, E1 ajuste observacional, E2 resultado exato, E3 argumento parcial, E4 derivação auditada no cálculo local e E5 aceite pelo Lean no fragmento disponível. proved é relativo às hipóteses. refuted exige modelo. maximum diz respeito somente ao conjunto independente do grafo fornecido. identity verifica a lei simbólica da dinâmica, incluindo eventuais guardas. sample_fit não extrapola amostras. open, suspended e resource_limit não decidem impossibilidade. O campo open contém obrigações externas ou o alvo residual. cuts separa validade de um lema da utilidade no contexto aumentado.

O esquema interno do operador em logos/core.py define nome, versão, origem, tipo de alvo, aplicabilidade, custo, transformação, verificação e obrigações. A execução associa a ele o hash do estado inicial, evidência, limites, custo e transições. Falhas de dados são exceções e revertem a transação. Orçamento lógico é indicativo por operador indivisível. O limite de processo é independente.
