# NOUS 1.0.0 — Scientific Validation Pending

Relatório consolidado da implementação. Base c348f2f. O pacote nativo inclui o fluxo de descoberta, políticas locais, operadores e memória recuperável. A publicação encerra a implementação 1.0.0 com validação científica pendente.

## O que foi consolidado

- O comando NOUS DISCOVER coordena pesquisa por obrigações, análise de tipos e hipóteses, recuperação de contextos análogos, lemas, conceitos, seleção de estratégias, análise de obstáculos e memória. As interfaces anteriores permanecem disponíveis.
- A busca registra alternativas e a proveniência de cada obrigação. O fechamento usa ponto fixo. A revisão do hospedeiro cobre as condições de domínio, a tradução e as lacunas.
- A síntese de invariantes pode elevar ações afins inteiras ao espaço de monômios de grau dois. Nesse espaço a conservação de um funcional linear gera um candidato quadrático nas coordenadas originais. O custo de memória cresce rapidamente com a dimensão. A correspondência com o problema original exige justificativa.
- A gramática restrita de declarações Lean induziu oito esquemas condicionais. As 3.527 declarações distintas fora da gramática ficaram registradas por índice. A extração não certifica as provas.
- O modelo local foi treinado com os grafos das 24.749 trajetórias. Em 24.736 delas houve transições mapeáveis pelo vocabulário de famílias. As 13 restantes ficaram sem rótulo. Foram contabilizadas 192.188 transições e reaproveitadas 933 decisões com custos distintos. A seleção hierárquica incorpora essas políticas no planejador. O sinal de custo representa trabalho interno sobre as dependências.
- Foram preservados os checkpoints de 100, 200 e 756 manuscritos, os 69 esquemas relacionais, os 236 programas de dependências, os 43 contratos manuais e as políticas históricas. A última contagem parcial de 7.244 projeções e 17.505 pendências foi mantida. Os novos contratos não foram adicionados a essa contagem.

## Origem e limites

As gramáticas, os tipos de estratégia e os contratos manuais são escolhas de implementação. Os programas extraídos, assinaturas de declaração, vetores, custos observados e pesos atualizados têm origem nos registros locais. Os escores de política, hipóteses abdutivas, invariantes e construções auxiliares são experimentais. O treinamento não usou artigos novos, subagentes ou inferência adicional para aprendizagem.

O tratamento de prosa, notação sobrecarregada, quantificadores dependentes, hipóteses implícitas e hierarquias de tipos é parcial. As rotas de compacidade, dualidade e descida exigem que o usuário ou coordenador forneça uma representação compatível. As analogias aproximadas podem unir contextos matematicamente distintos. As conexões entre problemas informais, modelos finitos e resultados locais exigem revisão. A busca é limitada pelo orçamento e pelas linguagens suportadas.

## Estado de validação

Somente a integridade dos artefatos, a consistência dos dados de treino e a estabilidade numérica foram objeto de verificações internas nesta missão. Permanecem sem validação nesta versão o fluxo integrado em execução, a correção matemática das regras e das traduções, as políticas adaptativas, a transferência, a recuperação entre ambientes, a coordenação multiagente e a descoberta original. Nenhum benchmark, teste, certificação Lean ou experimento em conjecturas foi executado. Os relatórios de testes históricos pertencem às versões anteriores.

[Ativação](README.md) · [Arquitetura](ARCHITECTURE.md) · [Treinamento](release/learning.json) · [Consolidação](release/convergence.json) · [Contratos](release/contracts.json.gz) · [Pesos](release/training.json.gz)
