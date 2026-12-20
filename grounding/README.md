# Fundamentação matemática experimental

Base 43b5071. A execução priorizou os 2.017 representantes e percorreu as 17.705 pendências usando o índice local e os grafos existentes. Nenhuma inferência externa, agente, validação científica, execução Lean ou teste foi usado. O total de tokens da conversa é desconhecido.

## Resultado e interpretação

[Resumo gerado](report.json) · [Catálogo](catalog.json.gz) · [Fila](queue.json.gz)

A união operacional passou de 7.044 para 7.244 trajetórias com alguma projeção (29,27% de 24.749). As 200 novas têm ao menos uma proposição condicional construída de dois fragmentos próximos com extremo compartilhado ou de uma comparação com argumento ou aplicação comum. A fila retém 17.505 trajetórias sem essa projeção. Permanecem possíveis coincidências de nomes e fragmentos fora de escopo. A contagem exclui associações de hipóteses e as simetrias sintetizadas. O critério mede extração parcial e não estabelece compreensão de uma demonstração.

Os IDs são índices de base zero em structural_traces do checkpoint 756. Cada lote constraints contém o contexto, os parâmetros, as dependências de quantificadores simples e as relações com deslocamentos locais. O extrator de parâmetros Lean cobre cabeçalhos simples até a primeira atribuição. Em TeX as marcas de hipótese são pistas textuais. A ordenação de quantificadores no fragmento registra precedência possível. Não equivale à árvore de escopos completa. O prefixo local. no modelo de parâmetros indica um predicado cuja semântica continua desconhecida.

## Regras escritas para esta etapa

Os 43 contratos de ground_rules.py são manuais. Cada contrato declara domínio, alvo e uma lista conjunta de premissas suficientes. A consulta reconstrói obrigações a partir do alvo e faz unificação com as hipóteses disponíveis. O domínio é uma condição adicional obrigatória. A checagem parcial de tipos detecta conflitos de papéis e aridade em parte da linguagem. A compatibilidade dos espaços, a identidade das variáveis e o escopo continuam abertos. Obrigações vazias ainda exigem auditoria da tradução.

- Imagem e pré-imagem preservam inclusão sem injetividade ou sobrejetividade. Para refletir a inclusão de todos os subconjuntos, as condições correspondentes são necessárias e suficientes. Para um par específico há alternativas locais por fibras ou pela parte fora da imagem.
- Os esquemas tratam também compacidade, completude, extremos, colagem, descida, fortalecimento indutivo, quocientes, dualidade, convexidade, composição mensurável, integrabilidade, diferenciabilidade, simetria e fatoração.
- POIESIS propõe lemas por junção de hipóteses e raciocínio reverso. Cada proposta contém premissas, motivação, dependências e obrigações. O corte é gerado pelo cálculo existente em deep.py. Fibras, relações núcleo, quocientes e funcionais de defeito são construções simbólicas condicionais.

## Indução a partir das fontes

Os lotes ideas registram 161 cortes, 71 propostas de cancelamento, 46 construções por núcleo, 25 potenciais, 15 extensões pontuais de igualdade, nove propostas de ordem pontual e uma forma de invariância com transformação explícita candidata. Existem sobreposições. O predicado de reflexão de ordem precisa ser justificado para a relação usada. Toda extensão pontual exige provar universalidade.

grammar.json.gz reúne oito formas de ponte por antiunificação e 253 formas de parâmetros. associations.json.gz preserva 21 pares de predicados com argumentos compartilhados. Cada par pode sugerir uma hipótese a investigar em qualquer direção. Esses pares nunca são adicionados às premissas aceitas. Os símbolos com ? são lacunas de instanciação.

Os lotes polynomials registram o funcional diferença das duas expressões de uma igualdade e a fibra de nível zero. Foram extraídos 1.240 funcionais com 41 assinaturas de coeficientes. A matriz dos coeficientes das derivadas parciais fornece um núcleo de direções v com derivada direcional formal nula. Em característica zero, o polinômio em t obtido por translação x+tv tem derivada zero e é constante. As 1.451 direções incluem repetições e são ações propostas. Exigem que a interpretação escalar, o domínio, as condições iniciais e a ação sejam pertinentes à prova original. Nenhuma congruência foi minerada nesta passagem.

Para ações inteiras fornecidas, a síntese afim em ground_rules.synthesize impõe simultaneamente cᵀ(A−I)=0 e cᵀb=0 para cada ação x↦Ax+b. O MDC dos incrementos por coordenada sugere congruências, inclusive paridade. Translações com sinal uniforme sugerem medidas de descida com obrigação de cota inferior. O sistema não prova que o modelo fornecido representa o problema.

## Aprendizagem e uso

O modelo de parâmetros treinou com 640 exemplos de declarações e duas passagens sobre predicados repetidos. Os 2.080 pesos estimam compatibilidade contextual. A segunda política ajustou 131 pesos em 63 escolhas com custos diferentes, com replay. O custo é a soma do número de fragmentos e do número de obrigações registradas. Trata-se de um custo de representação dependente da granularidade. A política não recebeu recompensas de resolução. decisions.json.gz preserva esses dados. Nenhuma política anterior foi substituída.

Use NOUS RESEARCH com o objeto grounding e um mode. status e catalog leem os artefatos. source recebe index de uma trajetória deste lote, retorna o contexto, as propostas, os polinômios e as preferências de custo. propose recebe goal e context em listas prefixas, params para incógnitas de regra, e opcionalmente roles, sorts, quantifiers e obstacles. O campo map recebe [f,x,y]. O modo invariants recebe variables, actions com matrix e offset inteiros, initial e source. SymPy é necessário para os módulos algébricos. Os resultados são experimentais.

## Recuperação

A fila agrupa representantes por lacuna e guarda intervalo mínimo sugerido, índice e grupo. O texto integral permanece no índice local. Os arquivos GZip e o manifesto SHA256SUMS versionam o aprendizado. O cache .nous/constraints.sqlite evita nova extração de fragmentos na mesma revisão. Os módulos de geração em ordem são nous.ground_mining com o caminho do banco da Fase II, nous.ground_fit, nous.ground_algebra, nous.ground_grammar e nous.ground_context. A geração precisa dos blocos originais e dos fragmentos anteriores de M376 e M499. O uso dos checkpoints publicados independe desse banco. Para rollback, omitir grounding ou reverter o commit desta etapa. Não há promoção automática.
