# Seletor experimental do ARITHMOS 6.0

Prévia compatível com o diário do 6.0.0-rc1 (base GitHub
ce05b8e622f923d90c3cb020ff95eb02fcbe97e4). Nenhuma alteração no núcleo 5.2,
HIVE, limites, scheduler, reconhecimento de certificados ou publicação.

## Como usar

Use um banco próprio ou a cópia de um banco existente. Na raiz da cópia:

```sh
python3 -B -m harness check
python3 -B -m harness --db teste.sqlite init '{"target":{"statement":"Enunciado exato"}}'
python3 -B -m harness --db teste.sqlite strategy-gap '{"id":"seed","obligation":"Construir solução direta para toda entrada restante","closure_test":"Demonstração com quantificadores e hipóteses completos"}'
python3 -B -m harness --db teste.sqlite strategy-route '{"id":"norma","gap":"seed","family":"representacao","mechanism":"Representação por norma","falsifier":"Provar que o seletor falha no domínio congelado"}'
python3 -B -m harness --db teste.sqlite strategy-route '{"id":"extremal","gap":"seed","family":"inducao","mechanism":"Redução extremal com indução","falsifier":"Exibir falha exata da regra de redução"}'
python3 -B -m harness --db teste.sqlite next '{"strategy_gap":"seed","strategy_route":"norma"}'
```

Use sempre a mesma identificação para variantes da mesma família. O programa
rejeita duplicatas textuais normalizadas e famílias repetidas na mesma lacuna;
equivalência matemática exige revisão. Roteamento padrão sem opções não muda.
A recomendação não aciona agentes, não encerra rotas automaticamente e não
reinicia a pesquisa.

Antes de registrar um ensaio, o coordenador confere o enunciado e registra a
evidência na memória existente, depois lê status.head.id (identificador da
revisão mais recente). Envie strategy-trial com id, route, result, summary,
expected_head e evidence (ID da memória). O SQLite valida a revisão e grava
o ensaio atomicamente. Depois de uma mudança de revisão, reavalie a evidência
antes de reenviar.

* local, partial_lemma e no_progress: exigem memória revisada ou verificada;
  não contam como avanço na lacuna.
* gap_advance ou route_refuted: exigem um registro auditado de tipo lemma,
  proof ou strategy-audit e scope exatamente igual a
  {"target":"hash do alvo travado","gap":"seed","route":"norma","effect":"gap_advance"}
  (use route_refuted se for o caso). Uma refutação vale só para aquela rota.
* budget_exhausted e review_needed: não são resultados matemáticos.
  Não requerem evidência, não somam falhas. Se o ensaio impõe um ponto de
  revisão, registre no resumo exatamente o que falta conferir.
* strategy-next e next com opções são consultas. As recomendações possíveis
  são explore, continue, review, switch e hold. Nenhuma fecha o alvo.
  Evidência invalidada não dá crédito; obtenha nova revisão. Por segurança,
  o componente não verifica por si a independência do revisor nem a
  implicação matemática de um lema. Esses controles são responsabilidade
  do coordenador e do verificador de provas existente.

Caso exato de regressão: dois certificados distintos para o mesmo primo de
Erdős–Straus são dois ensaios locais, não duas novas classes nem uma prova
geral. A troca de rota é recomendada; a missão continua ativa. Há também
testes de escopo, duplicata, revisão concorrente, invalidação, limite e replay.

## Benchmark proposto (não executado)

Compare modelo sozinho, 6.0 original e esta prévia. Para isolar o seletor,
as duas versões do harness usam o mesmo modelo/effort, seis agentes e o
mesmo orçamento agregado, não seis vezes o orçamento. Separe doze problemas
privados de famílias distintas, gabarito reservado, sem histórico, estados
compartilhados ou ferramentas que revelem respostas. Fixe commits, ordem
balanceada e orçamento antes da avaliação. Use revisão cega dos resultados,
replay de certificados e revisão de escopo. Conte só provas e contraexemplos
aceitos; reporte separadamente erros, abstenções, tokens observáveis e tempo.
Não use problemas em aberto sem resposta como gabarito. Antes de alegar
ganho, repita com outro conjunto reservado.
