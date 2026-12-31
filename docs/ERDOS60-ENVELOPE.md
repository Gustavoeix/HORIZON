# Um limite uniforme para uma subfamília do problema 60 de Erdős

## Resultado e alcance

Seja \(q\) par, \(n=q^2+q+1\) e \(G\) um grafo simples de ordem \(n\) com pelo menos \(q(q+1)^2/2+1\) arestas. Seja \(C\) o número de ciclos de comprimento quatro, sem orientação e admitindo cordas. O mecanismo em [envelopes.py](../frontier/forge/envelopes.py) produz, entre outros, os limites

\[
 C\ge q/6 \quad(q\ge28),\qquad 4C\ge q-6 \quad(q\ge48).
\]

Para potências de dois, a hipótese sobre as arestas segue de ter uma aresta a mais que o máximo livre de quadriláteros, como demonstrado ao final. A conclusão tem ordem \(\sqrt n\) nessa subsequência. A questão para todas as ordens suficientemente grandes continua aberta nesta investigação. Não se reivindica prioridade ou ineditismo na literatura.

O argumento combinatório abaixo foi desenvolvido durante a implementação. As desigualdades de partida entram como lemas matemáticos na arquitetura. O programa procura as constantes, o corte entre regimes, as sequências de contração e os limiares. O verificador refaz a aritmética exata desses certificados. A redução do grafo às desigualdades é uma demonstração em linguagem matemática, sem formalização em assistente de provas.

## Do obstáculo a um novo observável

Por monotonicidade, apague arestas até haver exatamente \(q(q+1)^2/2+1\). Escreva \(A\) para a matriz de adjacência, \(d_i\) para os graus e \(B=q+1\). Separe os desvios positivos dos negativos e meça a massa de déficit na vizinhança de cada vértice.

\[
 w_i=(B-d_i)_+,\quad u_i=(d_i-B)_+,\quad
 D=\sum_i w_i,\quad H=\sum_i u_i,\quad V=\sum_i w_i^2,\quad s=Aw.
\]

A soma dos graus dá \(D=q-1+H\). Denote por \(U\) o conjunto dos vértices de grau acima de \(B\), por \(t\) seu tamanho e por \(F\) a quantidade de vértices de grau exatamente \(B\). Temos \(t\le H\) e \(F\ge n-D-t\).

Escreva \(c_{ij}\) para o número de vizinhos comuns, \(p_i=\sum_{j\ne i}(c_{ij}-1)_+\) e \(z_i=\#\{j\ne i:c_{ij}=0\}\). Cada ciclo contribui em dois pares de vértices opostos. Logo

\[
 \sum_i p_i\le 2\sum_{i<j}\binom{c_{ij}}2=4C.
\]

Contar os caminhos de comprimento dois que saem de \(i\) dá
\[
 p_i-z_i=\sum_{j\ne i}(c_{ij}-1)=q(d_i-B)+(Au)_i-s_i.
\]

Em \(U\), segue \(s_i\ge q u_i-p_i\). Se \(d_i=B\) e \(p_i=0\), o grafo induzido na vizinhança tem grau máximo um, pois o grau de cada vizinho \(j\) nesse grafo é \(c_{ij}\). Como \(B\) é ímpar, algum vizinho está isolado. Portanto \(z_i\ge1\). Vale \(s_i\ge1-p_i\) para todo vértice de grau \(B\), inclusive quando \(p_i\ge1\).

Somando sobre classes disjuntas obtemos
\[
 \sum_{i\in U}s_i\ge qH-4C,\qquad
 (q+1)D-V=\sum_i s_i\ge qH+F-4C.
\]
Daí
\[
 D\le V\le (q+2)D+t-qH-n+4C\le 3H+4C-3,
 \qquad 2H+4C\ge q+2. \tag{1}
\]
A primeira desigualdade usa a integralidade de \(w\).

## Como controlar concentrações

Expandindo \(\|Aw\|_2^2\), cada termo diagonal usa \(d_i\le q\) no suporte de \(w\). Nos demais termos, substitua \(c_{ij}\) por \(1+(c_{ij}-1)_+\). O custo extra é no máximo \(2CV\), pois \(2w_iw_j\le V\) e \(\sum_{i<j}(c_{ij}-1)_+\le 2C\). Assim
\[
 \|s\|_2^2\le D^2+(q-1+2C)V. \tag{2}
\]
Por Cauchy, \((\sum_{i\in U}s_i)^2\le t\|s\|_2^2\). Outra aplicação aos vértices com déficit dá \(D^2\le(n-t)V\).

Suponha \(4C<cq\) com \(0<c\le1\). Por (1), \(H>0\). Defina \(x=q/H\), \(K=3+cx\), \(P=(1+x)^2+(1+c/2)Kx\). Então \(V\le KH\), \(H\le D\le (1+x)H\) e \(\|s\|_2^2\le PH^2\). Desde que \(q>cx\), podemos elevar ao quadrado o limite inferior positivo para a soma em \(U\). Usando também \(H\ge t\), resulta

\[
 \frac{(q-cx)^2}{P}\le t\le\frac{K}{K+1}(q^2+q+1),
 \qquad x\le\frac{qP}{(q-cx)^2}. \tag{3}
\]

## Certificado afim

Suponha \(4C<q-6\). Por (1), \(H>4\), logo \(x\le q/5\). Em (3) use \(c=1\), de modo que \(P=1+13x/2+5x^2/2\).

* Se \(x\le1/23\), os limites para \(t\) já são incompatíveis. Após dividir por \(q^2\), o limite inferior mínimo e o superior máximo ocorrem em \(q=48,x=1/23\). Basta conferir \(2(48\cdot23-1)^2(4\cdot23+1)>(3\cdot23+1)(48^2+48+1)(2\cdot23^2+13\cdot23+5)\).
* Se \(1/23\le x\le q/5\), a última parte de (3) implica \(16q/25\le 13/2+1/x+5x/2\). A função à direita é convexa. Em \(1/23\) vale \(13/2+23+5/46\). Em \(q/5\) vale \(13/2+5/q+q/2\). Ambas ficam estritamente abaixo de \(16q/25\) para \(q\ge48\).

Isto prova \(4C\ge q-6\). O programa testa outros valores inteiros do limite inferior para \(H\) e do denominador do corte, e compara os limiares resultantes.

## Certificado proporcional

Para \(c=2/3\), (1) dá \(x\le6\). Se \(x\le b\), a última desigualdade de (3) fornece um novo teto \(Q P(b)/(Q-cb)^2\) válido para todo \(q\ge Q>cb\), pois o lado direito cresce em \(b\) e decresce em \(Q\). Com \(Q=28\), uma cadeia de tetos arredondados para cima tem numeradores

\[
60000,51042,37411,21470,8961,2944,1062,596,489,465,460,459
\]

e denominador comum 10000. Em \(b=459/10000\) os dois limites para \(t/q^2\) em (3) se contradizem mesmo para \(q=28\). Logo \(C\ge q/6\). O certificado guarda cada teto como uma fração reduzida. O verificador também confere as cadeias para as outras inclinações.

## Relação com o número extremal

Para \(q=2^k\), tome os pontos do plano projetivo sobre o corpo de ordem \(q\). Ligue pontos distintos quando os representantes forem ortogonais para o produto escalar usual em dimensão três. Há \(n\) pontos. Duas retas polares distintas se encontram em um único ponto, de modo que dois vértices têm no máximo um vizinho comum. O grafo é livre de quadriláteros. Cada polar contém \(q+1\) pontos. Em característica dois os pontos auto-ortogonais satisfazem \((x+y+z)^2=0\) e formam uma reta de \(q+1\) pontos. Excluindo os laços, o grafo tem \((n-1)(q+1)/2=q(q+1)^2/2\) arestas. Isso basta para a hipótese sobre \(\operatorname{ex}(n,C_4)+1\) nessa subsequência.

## Reprodução

Execute na raiz do repositório.

```sh
python -B -m horizon.harness 'HORIZON RESEARCH' - < examples/inquiry54_erdos60.json
python -B -m unittest discover -s tests -p test_laboratory.py
```

O campo `direction.auxiliary[0].law.supersaturation` contém a conclusão restrita. O campo `text_status` permanece aberto.
