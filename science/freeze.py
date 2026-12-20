import json,pathlib
known="""sylvester-gallai|Num conjunto finito não colinear do plano real há uma reta com exatamente dois pontos do conjunto.
sperner|Para uma anticadeia de subconjuntos de [n], provar que a soma dos inversos de binom(n,|A|) é no máximo um.
de-bruijn-erdos|Se toda subfamília finita de um grafo admite k cores, provar que o grafo admite k cores para k inteiro positivo.
gleason|Para cada matriz complexa A de traço zero, construir B,C com A=BC−CB.
dini|Provar que funções contínuas reais decrescendo pontualmente a um limite contínuo em compacto convergem uniformemente.
radon|Provar que d+2 pontos em R^d admitem partição em duas partes não vazias de fechos convexos intersectantes.
kraft|Construir código binário prefixo com comprimentos inteiros positivos prescritos quando a soma finita de 2^(-l_i) é no máximo um.
cantor-bernstein|A partir de injeções em ambos os sentidos construir uma bijeção, sem escolha.
cycle-lemma|Provar que, entre as rotações indexadas de uma palavra de +1 e −1 de soma k positiva, exatamente k têm todas as somas parciais positivas.
brouwer-fixed|Provar que toda transformação contínua do simplex compacto padrão em si tem ponto fixo.
chevalley-warning|Sobre F_q, se a soma dos graus de polinômios em n variáveis é menor que n, mostrar que a característica divide o número de zeros comuns.
erdos-ko-rado|Para n≥2k>0 provar que uma família de k-subconjuntos de [n] dois a dois intersectantes tem tamanho no máximo binom(n−1,k−1).
burnside-pq|Provar que todo grupo finito de ordem p^a q^b com p,q primos é solúvel.
stone-weierstrass|Provar densidade uniforme de uma subálgebra real unitária de C(K,R) que separa pontos de um compacto Hausdorff K.
john-ellipsoid|Provar que todo corpo convexo simétrico em R^d centrado na origem admite elipsoide centrado E com E⊆K⊆√d E.
menger|Para vértices distintos não adjacentes de grafo finito simples, provar igualdade entre o máximo de caminhos internamente disjuntos e o mínimo de vértices internos separadores.
kolmogorov-three|Demonstrar o critério das três séries para convergência quase certa de soma de variáveis reais independentes, com truncamento em módulo um.
baireness|Provar pelo teorema de categoria que as funções contínuas em [0,1] sem derivada finita em nenhum ponto interior formam um conjunto residual na norma uniforme.
four-squares|Demonstrar que todo inteiro positivo é soma de quatro quadrados inteiros.
poincare-recurrence|Para T mensurável preservando probabilidade e A mensurável, provar que quase todo ponto de A retorna a A infinitas vezes."""
cases=[dict(group=1+i//10,family=s.split('|')[0],statement=s.split('|',1)[1]) for i,s in enumerate(known.replace('gleason','trace-commutator').splitlines())]
for r in json.load(open('/tmp/options.json')):
 if int(r['id']) in (9,15,25,32,39,60,62,68,70,75):
  cases.append(dict(group=3,family='erdos-'+r['id'],**r))
assert len(cases)==30
for j,p in enumerate(cases):p['case']=j+1
json.dump(cases,open('science/problems.json','w'),ensure_ascii=False,indent=2)
