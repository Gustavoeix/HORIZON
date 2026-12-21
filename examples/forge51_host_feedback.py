"""A deterministic protocol demonstration, not an AI capability benchmark."""
from frontier.forge.dialogue52 import drive,check_knowledge

SPEC={"goal":"Predict the first two coupled populations, ignoring an unobserved third.",
      "types":{"Population":{"kind":"axis","labels":["a","b","c"]},
               "Dynamics":{"kind":"matrix","source":"Population","target":"Population"}},
      "objects":{"M":{"type":"Dynamics","value":[[1,1,0],[1,0,0],[0,0,3]]}}}

def proposals(request):
    # Replace this fixture with a callable supplied by the actual host. It reads
    # mathematical evidence from previous replies; the FORGE never impersonates it.
    f=request['feedback']; names=f['symbols']
    if not f['counterexamples']:
        return dict(action='annihilator',name='constant',matrix={'ref':'M'},seed=[1,0,1],coefficients=[-1,1])
    if 'observed' not in names:
        return dict(action='transport',name='observed',matrix={'ref':'M'},seed=[1,0,1],observables=[[1,0,0]])
    if 'rule' not in names:
        return dict(action='invent',name='rule',matrix={'from':'observed','field':'U'},seed={'from':'observed','field':'y0'})
    if 'atEight' not in names:
        return dict(action='iterate',name='atEight',procedure='rule',at=8)
    return None

if __name__=='__main__':
    import json
    r=drive(SPEC,proposals)
    print(json.dumps({'events':r['events'],'vocabulary':r['feedback']['symbols'],
                      'audited':check_knowledge(SPEC,r['checkpoint'])['accepted'],
                      'local_fixture_callbacks':r['host_callbacks'],'provider_tokens':None},indent=2))
