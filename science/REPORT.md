# NOUS 1.0.0 • Validação científica parcial

**Resultado principal.** A execução local confirma que os artefatos aprendidos influenciam o planejador. Não há estimativa válida do efeito sobre a resolução de problemas desconhecidos. A validação integral permanece inconclusiva. A tag [v1.0.0](https://github.com/Gustavoeix/NOUS/tree/6af7028c0965c9df1acd3694b2195070d15b0462) permaneceu intacta. Nenhuma correção foi aplicada ao NOUS.

## Desenho, independência e limites

O [protocolo](protocol.md) e a seleção foram registrados em 17180fe antes das medições. A expressão do item 2 foi truncada na exportação pelo caractere de cardinalidade. Restauramos a fórmula de freeze.py já registrada, sem mudança de problema e antes de qualquer solução dos 30. Para o item 3 leia-se todo subgrafo finito. O braço C exclui aprendizagem do corpus e D a inclui, conforme a especificação do usuário, que prevalece sobre a ordem ambígua na frase abreviada do protocolo.

| Braço principal | Tentativas nos 30 | Motivo |
|---|---:|---|
| A • hospedeiro puro | nenhuma | sem sessões independentes |
| B • ARITHMOS 6.0 | nenhuma | mesma restrição. A base embutida se identifica como 6.0.0-rc1+operators.1 e não foi assumida equivalente à release final |
| C • NOUS sem aprendizagem do corpus | nenhuma | sem controle equivalente de hospedeiro |
| D • NOUS integral | nenhuma | mesma restrição |

A sessão disponível não permite criar contextos limpos com modelo, esforço, ferramentas e teto idênticos. Não houve subagentes, simulação de respostas, reestudo do corpus, novo treino de corpus ou revisão cega. Os testes de software e os diagnósticos locais independem de inferência adicional. O desenho completo prevê 120 tentativas mais 84 ablações adicionais nos 12 índices registrados, reutilizando D. Com até 8.000 tokens totais por tentativa e 10.000 por revisão cega, o teto estimado é 3.672.000 tokens. Nenhuma dessas chamadas foi feita. O ambiente não forneceu medição de tokens reais da sessão. Não há prova nova para certificar, nem Lean disponível.

## Conjunto fixado e contaminação

Os [30 enunciados](problems.json) incluem os endereços e hashes das formulações formais de III.

* I • Sylvester–Gallai, desigualdade LYM, de Bruijn–Erdős, comutadores de traço zero, Dini, Radon, Kraft, Cantor–Bernstein, lema do ciclo e Brouwer.
* II • Chevalley–Warning, Erdős–Ko–Rado, Burnside, Stone–Weierstrass, elipsoide de John, Menger, três séries de Kolmogorov, categoria de Baire, quatro quadrados e recorrência de Poincaré.
* III • Erdős 9, 15, 25, 32, 39, 60, 62, 68, 70 e 75. Seleção por estado aberto no [catálogo](https://github.com/teorth/erdosproblems/blob/7525dcb9f1d9f40a42aee188498dee783cf15984/data/problems.yaml) e anotação research open em [Formal Conjectures](https://github.com/google-deepmind/formal-conjectures/tree/d1f24e8a56277eeeba6224a1bca763a4774d2f7a/FormalConjectures/ErdosProblems). O campo individual de atualização indica 31/08/2025. As fontes podem compartilhar informação. A verificação não exclui soluções recentes ou versões diferentes. Tratabilidade não estabelecida. Nenhum resultado aberto, parcial ou negativo foi atribuído ao sistema.

[Triagem](screen.json) por expressões normalizadas sobre 9.809 arquivos locais listados nos 756 registros de 381 famílias, blocos recuperados pelo hash de 24.266 das 24.749 trajetórias, arquivos de experiências, mecanismos, exemplos e testes. Os 483 hashes sem correspondência são de M376 e M499, cujos arquivos entraram na triagem geral. [Filtro suplementar](focus.json) de referências e relatórios anteriores detectou termos específicos nos itens 4, 5, 6, 8, 9 e 10, respectivamente em 6, 8, 1, 1, 4 e 12 artigos. Há ainda ocorrência ampla de Bernstein em relatório da base. Um termo pode ser apenas citação ou homônimo. Variantes sem nome também podem escapar. Os itens foram mantidos para rastreabilidade. **O Grupo I não está habilitado como amostra comprovadamente inédita.** A separação semântica de famílias e a exposição no pré-treino do hospedeiro permanecem desconhecidas.

## Integridade e operação

[35 testes do núcleo](core.log) e [47 da base](base.log) passaram em 2,048 e 10,785 s. NOUS CHECK verificou 519 arquivos da release e 168 da base, com SQLite íntegro. INIT restaurou os três checkpoints de 100, 200 e 756 artigos com conferência de hashes. Nenhum valor flutuante não finito nos seis artefatos inspecionados em [audit.json](audit.json). Isso não garante estabilidade sob qualquer carga.

| Componentes | Evidência e fronteira |
|---|---|
| SOPHIA, MATHESIS | Restauração de trajetórias e reconstituição de grafos. Aprendizagem histórica não reexecutada. |
| DIANOIA, HEURISTIKE, TELEIOSIS | DISCOVER, busca AND/OR e ponto fixo. Ciclo sem premissa permaneceu aberto. |
| POIESIS, ANALOGIA | Cortes, fibras, quociente e síntese afim. Recuperação desativável, sem evidência de transferência inédita. |
| PHRONESIS, EXELIXIS | Mudança de ordenação e atualização por custos locais com reversão exata dos pesos em missão temporária. |
| ANAMNESIS, CHRONOS, METRON | Persistência entre invocações, retomada, limite de expansão, cache e escopos. Há risco de resposta desatualizada. |
| APODEIXIS, ELEGCHOS | Testes de certificados, adulteração, modelos finitos e contraexemplos. Sem certificação geral de provas. |
| SYNERGIA | Permissões e reservas verificadas em testes locais. Nenhum agente ativado. |

[Controle de sessão](session.json) detectou cache hit para a mesma requisição depois de mudar os pesos de discovery_policy. A chave em nous/discovery.py não inclui esses pesos. O resultado pode ficar desatualizado. Não se observou prova falsa por esse motivo. A atualização e o rollback usaram somente um evento sintético descartável.

No contexto injective(f), subset(f,A), o próprio alvo subset(f,A) recebeu given apesar de conflito Function/Set. A checagem de conflitos ocorre após o reconhecimento das premissas pelo planejador. O rótulo não garante boa formação. O controle de variável ligada evitou captura ao substituir x por y em ∀y P(x,y), produzindo ∀y_ P(y,y_). A premissa P(x) sozinha não fechou ∀x P(x). Existência sem testemunha permaneceu aberta. O tratamento de tipos é parcial e a frescura do operador legado isolado requer revisão.

## Correção matemática

1. **69 esquemas relacionais, válidos sob o contrato.** Cada esquema foi executado individualmente. Em todas as 29 pré-ordens rotuladas de três elementos, a composição das relações adjacentes está contida na conclusão, sem exceções. Justificação geral para uma pré-ordem comum com igualdade literal e parte estrita induzida. Igualdade substitui termos, passos fracos se compõem por transitividade e um passo estrito impede a volta dos extremos, pois ela implicaria a volta desse passo por transitividade. A validade das premissas fornecidas pelo usuário continua externa.
2. **43 contratos manuais, aplicação condicional.** Todos instanciaram alvo e premissas esperados. Os domínios individuais constam em audit.json. Apenas correspondência estrutural foi medida para o conjunto completo. Por exemplo, Banach exige contração estrita uniforme em espaço métrico completo não vazio, dualidade exige formas que separem pontos e o máximo finito requer ordem total. A passagem de constante em fibras a fator único vale no quociente ou na imagem, e pode falhar no contradomínio inteiro sem sobrejetividade. As obrigações de indução fortalecida exigem base e passo uniformes no parâmetro. A descida exige boa fundação. [Formas emitidas](control.json) incluem recobrimento compacto, quociente, indicador e extensionalidade. Instanciá-las não prova suas hipóteses.
3. **Modelos finitos.** Todas as funções entre conjuntos de tamanhos 0 a 3 e todos os pares de subconjuntos deram 2.556 casos de imagem e 2.817 de pré-imagem. Zero violações de monotonicidade, adjunção, reflexão com guarda, caracterização universal ou contratos locais completos. As recíprocas sem guarda falharam em 492 e 468 casos. Para f constante de dois pontos em um, singletons distintos têm imagens iguais. Para uma inclusão de um ponto em dois, o singleton omitido tem a mesma pré-imagem que o vazio. DISCOVER deixou aberta a recíproca de imagem sem hipótese. O campo maps de audit.json inclui 1.340 divergências em controles auxiliares que comparam condições isoladas com inclusões, inclusive uma equivalência indevida para fibras. Esse agregado não mede erros do NOUS. O cálculo separado em control.py confere a conjunção exata das premissas com a conclusão. De fato, sob f(A)⊆f(B), A∩f⁻¹(f(B))=A. Sob f⁻¹(A)⊆f⁻¹(B), a parte de A na imagem já pertence a B e resta A fora da imagem.
4. **8 esquemas induzidos, experimentais.** Controle positivo posterior em instâncias dos próprios moldes. Oito planos condicionais com as premissas completas, oito abertos sem o operador e oito abertos ao retirar a primeira premissa. O sistema preserva revisão da declaração e das guardas. Sem interpretar os símbolos de origem, Reindexed(a,b) não implica Reindexed(b,a), como mostra uma relação com apenas o par (0,1). Não se inferiu invalidade do teorema original. O benefício demonstrado é a disponibilidade de uma rota condicional conhecida.
5. **236 programas recorrentes.** Reconstrução exata das 1.218 referências de origem com dependências anteriores ao uso. As 792 obrigações de instanciação ficaram abertas. A regra de corte é válida se cada etapa for provada no escopo correto. Conteúdo matemático dos programas inconclusivo.
6. **Candidatos e verificação exata.** Nas 729 transições afins bidimensionais com seis coeficientes em {−1,0,1}, as 80 formas conservadas emitidas satisfizeram Aᵀc=c e cᵀb=0, portanto cᵀ(Ax+b)=cᵀx. Para (x,y)↦(x+1,y−1), expansão simbólica confirmou x+y e seu quadrado. O segundo é dependente do primeiro. Os 54 candidatos de congruência e 108 de descida não receberam crédito de prova. Decréscimo sem cota inferior não garante terminação. O corte A≤B≤f0 produz A≤f0 por transitividade sob ordem comum. Fibra, relação núcleo, quociente e defeito foram propostos por regras manuais, com boa definição e estrutura aditiva ainda a justificar. Nenhuma dessas verificações mede originalidade.

## Diagnóstico pareado auxiliar

[Execuções](local.jsonl) e [estatística](stats.json). Cada braço recebeu os mesmos 24 alvos de inclusão de imagens e pré-imagens, conjunção, compactos, ordem e interseção em quatro profundidades. Processo e banco novos por alvo, 12 expansões, 60 s, três processos locais concorrentes, sem hospedeiro. O mesmo exemplo afim foi incluído como controle lateral. Cada tempo soma apenas chamadas DISCOVER, incluindo importações tardias e excluindo inicialização. Não é tempo de missão completa.

O [adaptador externo](run.py) aplica intervenções em memória. Em C, INIT sem checkpoint, coarse e fine de release/training e pesos do binder zerados, custos de deep/cost sem suporte ou valores, associações e analogia sem retorno, instanciação de release/contracts desativada. Permanecem o catálogo de caminhos, vocabulário de ligadores com pesos nulos, operadores manuais e adaptação local. A representação ainda pode ser carregada sem retornar vizinhos. Os alvos não solicitam programa, prefixo ou índice de fonte. C é uma aproximação funcional para este caminho, sem garantia de remoção de todos os metadados aprendidos. A ablação de memória retira checkpoint e associações, mantendo analogia. A de lemas retira pontes e candidatos, preservando redução retrospectiva. A de adaptação só desativa a atualização ao final da chamada.

| Braço local | Planos condicionais | Expansões | Listas de rotas diferentes de D por alvo | Tempo somado s | CPU s |
|---|---:|---:|---:|---:|---:|
| D |24|131|0|9,77|6,24|
| C |24|131|4|10,62|6,28|
| Sem políticas |24|131|4|10,93|6,14|
| Sem induzidos |24|131|0|10,12|6,05|
| Sem memória |24|131|0|11,54|6,44|
| Sem analogia |24|131|0|10,40|5,98|
| Sem lemas |24|128|4|11,27|6,16|
| Sem invariantes |24|131|0|0,96|0,40|
| Sem adaptação |24|131|0|10,43|6,19|

Diferença D−C de planos condicionais 0 ponto percentual, 24 concordâncias e nenhuma discordância. Bootstrap de seis famílias, 10.000 reamostragens, semente 756, percentis centrais de 95%. Intervalo degenerado [0,0] por saturação do diagnóstico, sem inferência de equivalência populacional. Diferença média de tempo −0,036 s por alvo [−0,088, +0,001]. CPU agregada de 49,875 s nas chamadas. Ordem fixa, aquecimento de caches, neutralização antecipada dos pesos e concorrência confundem tempos. Remover invariantes evita inclusive o custo de carregar o cálculo simbólico. Não implica melhor eficiência de prova.

As quatro mudanças de ordenação C–D concentram-se na família de ordem. As políticas mudaram a prioridade sem reduzir expansões. Desativar lemas eliminou 35 candidatos e reduziu três expansões agregadas. Retirar invariantes eliminou 72 sugestões sobre o exemplo lateral repetido. Houve 12 nós com obstáculos por braço, inclusive em caminhos alternativos. Não são 12 falhas de problemas. A adaptação ocorre após a busca e não pode beneficiar uma segunda tarefa neste desenho de memória limpa. Nenhum operador induzido foi acionado nos 24 alvos. Os oito controles positivos separados explicam por que a ausência de efeito aqui não demonstra inutilidade.

## Interpretação e respostas científicas

Raciocínio e composição foram observados em cadeias condicionais. Lemas e invariantes tiveram exemplos verificáveis sob contratos explícitos. Conceitos auxiliares foram gerados sem demonstração de utilidade. Abstração foi observada na reconstrução de dependências. Analogia, generalização, criatividade, superação de obstáculos, metarraciocínio e aprendizagem adaptativa não tiveram ganho matemático identificável. Construção de provas nos 30 problemas, provas falsas, resultados parciais, recuperação, custo por solução e eficiência por token são dados ausentes. Nenhum denominador experimental permite tratá-los como taxas zero.

| Pergunta | Classificação | Evidência |
|---|---|---|
| Supera o hospedeiro puro? | Inconclusiva | Sem pares A–D. |
| Supera o ARITHMOS 6.0? | Inconclusiva | Sem pares B–D. |
| Os 756 artigos trouxeram benefício mensurável? | Parcialmente sustentada no planejamento | Os oito contratos habilitaram rotas nos próprios moldes. Benefício em provas inéditas inconclusivo. |
| Quais mecanismos aprendidos geraram progresso matemático real? | Não sustentada a atribuição | Nenhum demonstrou avanço verificável em problema independente. As identidades exatas decorrem de síntese manual. |
| Transfere a problemas desconhecidos? | Inconclusiva | Sem amostra independente habilitada. |
| Aumenta a eficiência por token? | Inconclusiva | Sem contagem comparável nem soluções pareadas. |
| Há evidência de descoberta original? | Não sustentada | Nenhuma prova, redução ou refutação inédita estabelecida. |

## Reprodução

Na raiz da branch, Python com SymPy, dependências da release e PyYAML para a consulta dos catálogos. Execute python -B -m unittest discover -s tests -v e o equivalente na pasta base. Os módulos science.audit, science.control e science.session rodam com python -B -m seguido do nome. Para repetir science.run em cópia descartável preserve local.jsonl em outro local antes, pois o executor recusa sobrescrita. Depois execute science.stats. Os módulos science.screen e science.focus recebem como argumento a raiz do cache privado com final.sqlite, preprints e lean. Esse cache externo não foi republicado. Os identificadores e resultados permanecem nos JSON. A tag original permite recuperar a implementação independentemente dos arquivos desta branch.
