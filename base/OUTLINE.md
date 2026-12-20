# Composição de lemas: prévia outline.1

O seletor estratégico continua incluído. Esta adição procura encadeamentos
diretos de implicações proposicionais fornecidas e auditadas. Procura também
uma separação em casos: só quando as hipóteses da disjunção exaustiva já
foram demonstradas e cada ramo independente chega ao mesmo objetivo. A
composição é traduzida ao motor lógico existente, que produz um certificado;
ele é reexecutado antes de informar checked_outline.

Sem quantificação, substituição, reescrita algébrica ou prova automática da
verdade dos lemas na tradução. A tabela de símbolos, o domínio e o alvo ficam
travados para cada conjunto de revisões. Um teste numérico deve ter um
símbolo pontual distinto de uma afirmação universal. O motor não deduz que
duas descrições livres representam o mesmo enunciado.

## Fluxo pela CLI

Em um banco de teste já inicializado, consulte primeiro:

```sh
python3 -B -m harness --db teste.sqlite outline '{"scope":"x,y reais","symbols":{"x2":"x²≤4","xb":"|x|≤2"},"assumptions":["x2"],"goal":"xb","reviews":[]}'
```

Copie o `lock` retornado. Com o lema e a interpretação já auditados pelo
coordenador, use `record` com id (por exemplo boundx), kind outline-rule,
status audited, scope igual a {"outline":"<lock>"}, claim igual a
{"premises":["x2"],"conclusion":"xb"}, e proof e review identificando a
demonstração e a revisão reais. Para um lema de casos use
{"premises":[...],"cases":["casea","caseb"]}: isso afirma a disjunção
exaustiva, não autoriza adotá-la sem prova. Guarde referências e dependências
da revisão no registro. Repita a consulta com reviews igual a ["boundx"].
As hipóteses declaradas são premissas explícitas, não fatos que o motor
certificou. A extensão aceita até 80 símbolos, 32 revisões e 6 casos num
único desdobramento; tentativa excedendo limites não refuta nada.

* checked_outline: certificado do sequente codificado reexecutado. A
  conclusão é condicional às hipóteses e às traduções revisadas.
* open: o encadeamento disponível não fecha; veja as premissas faltantes
  e os casos abertos. Não significa que o enunciado seja falso.
* kernel_incomplete: o grafo encontrou uma composição, mas a reprodução
  pelo motor lógico não a confirmou dentro desta execução.

A consulta não grava resultado como teorema, não modifica HERMES e não
publica nada. Vem com o hash da revisão de cada dependência usada e da
versão do estado consultado. Após mudanças de escopo ou invalidação, repita a
consulta no novo estado. Um certificado antigo só atesta seu sequente antigo.

Os testes cobrem uso de dois antecedentes, variável errada, ciclo sem apoio,
exclusão de revisão inválida, separação de casos sem misturar hipóteses,
revogação com caminho alternativo e a distinção entre o certificado real
p=1609 e a conjectura universal de Erdős–Straus.
