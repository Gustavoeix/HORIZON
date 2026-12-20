from .core import probabilities

def suggest(w,freq,k,ctx):
 return probabilities(w,[k,k+':'+ctx[-1],k+':'+','.join(ctx[-2:])],sorted(freq[k]))
def plan(model,k,ctx,depth=3):
 w,freq,motifs=model
 beam=[(1,ctx)]
 for _ in range(depth):
  beam=sorted([(score*prob,prefix+[a]) for score,prefix in beam for a,prob in suggest(w,freq,k,prefix).items() if k+':'+','.join(prefix[-2:]+[a]) in motifs],reverse=True)[:5]
 return beam
