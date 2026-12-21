"""Verified vocabulary growth across a native, optional host feedback loop.

The wire protocol does not call an LLM. A caller can supply a real callback to
drive(), or send one proposal at a time. Restoring a journal verifies receipts
rather than rerunning candidate searches. A named expression is a definition,
not a theorem; transfer receipts speak only about the supplied finite models.
"""
import json
import re
from fractions import Fraction

from .ir import digest, wire

SCHEMA = 'forge.research.dialogue/1'
MAX_STEPS = 32
MAX_WIRE = 196000
MAX_EXPANSION = 512
NAMES = re.compile(r"^[A-Za-z][A-Za-z0-9_.:/-]{0,63}$")
PRIMITIVES=frozenset('eq le all not add sub compose transpose support indicator domain range card identity trace total scale reindex field record as rational'.split())
ACTIONS = ('declare','define','operator','annihilator','invent','iterate','transport',
           'invent_actions','run_actions','evolve','transfer_program','identity_law','investigate','derive','autonomous')


def require(test, message):
    if not test:
        raise ValueError(message)


def exact(v):
    require(type(v) in (str,int) and len(str(v)) <= 1024, 'bounded exact rational required')
    f=Fraction(v)
    require(f.numerator.bit_length()<=4096 and f.denominator.bit_length()<=4096,'exact scalar too large')
    return f


def copied(v):
    b=wire(v)
    require(len(b) <= MAX_WIRE, 'dialogue wire budget')
    return json.loads(b)


def label(s):
    require(type(s) is str and NAMES.fullmatch(s), 'invalid symbol name')
    return s


def _keys(p, fields):
    require(set(p)==set(fields.split()),'unexpected or missing proposal fields')


def _bind(expr, environment, bindings=None):
    """Bounded substitution, with all leaves checked again by the typed evaluator."""
    size=0
    def visit(e,slots,depth):
        nonlocal size
        size+=1
        require(size<=MAX_EXPANSION and depth<32 and type(e) is dict,'invalid or too large expression')
        if set(e)=={'param'}:
            require(e['param'] in slots,'unbound parameter')
            return slots[e['param']]
        if set(e)=={'ref'}:
            k=label(e['ref']); row=environment.get(k)
            if row is None:return {'ref':k}
            require(row['action']=='define','object reference names a non-object')
            return visit(row['body'],{},depth+1)
        tag=e.get('op')
        if tag=='rational' and set(e)=={'op','value'}:return dict(e)
        if tag=='field' and set(e)=={'op','name','arg'}:
            return {'op':tag,'name':label(e['name']),'arg':visit(e['arg'],slots,depth+1)}
        if tag=='as' and set(e)=={'op','type','arg'}:
            return {'op':tag,'type':label(e['type']),'arg':visit(e['arg'],slots,depth+1)}
        if tag=='record' and set(e)=={'op','type','fields'} and type(e['fields']) is dict:
            return {'op':tag,'type':label(e['type']),'fields':{
                label(k):visit(v,slots,depth+1) for k,v in e['fields'].items()}}
        require(set(e)=={'op','args'} and type(e['args']) is list and len(e['args'])<=16,'malformed operation')
        op=label(e['op']); args=[visit(a,slots,depth+1) for a in e['args']]
        custom=environment.get(op)
        if custom is not None:
            require(custom['action']=='operator' and len(args)==len(custom['params']),'operator arity/category mismatch')
            return visit(custom['body'],dict(zip(custom['params'],args)),depth+1)
        return {'op':op,'args':args}
    # Repeated parameters can duplicate trees. wire() also bounds expanded DAG size.
    result=visit(expr,bindings or {},0)
    require(len(wire(result))<=32000,'expanded expression too large')
    return result


class _Space:
    def __init__(self, compiled): self.current=compiled;self.allowance=100000;self.spent=0
    def evaluate(self,e):
        result=self.current.evaluate(e,budget=self.allowance-self.spent)
        self.spent+=result['work']
        return result


def _info(spec):
    from .objects52 import compile_objects
    require(type(spec) is dict,'typed research specification required')
    require(set(spec)<= {'types','objects','goal'} and type(spec.get('objects')) is dict,'unexpected research specification fields')
    require(type(spec.get('types')) is dict,'named types required')
    if 'goal' in spec: require(type(spec['goal']) is str and len(spec['goal'])<=2048,'goal must be a short description, not assumptions')
    return _Space(compile_objects({k:v for k,v in spec.items() if k!='goal'}))


def _selection(x,env,field):
    require(type(x) is dict and set(x)=={'from','field'} and x['field']==field,'wrong derived field')
    row=env.get(label(x['from']))
    require(row is not None and row['action']=='transport','expected verified transport')
    return row['receipt'][field]


def _axis_matrix(x,env,space):
    if type(x) is dict and 'from' in x: return ('transport',x['from']),_selection(x,env,'U')
    e=space.evaluate(_bind(x,env))
    # No promotion from opaque records, relations or boolean tables merely by shape.
    require(e['type'].get('kind') in ('matrix','rational_matrix','matrix_q'), 'matrix-valued expression required')
    require(e['type']['source']==e['type']['target'],'the action must be an endomorphism of the same nominal carrier')
    return ('input',e['type']['source']),e['value']


def _matrix(x,env,space):
    return _axis_matrix(x,env,space)[1]


def _vector(x,env,axis):
    if type(x) is dict:
        require(axis==('transport',x.get('from')),'derived vector belongs to a different nominal carrier')
        return _selection(x,env,'y0')
    require(type(x) is list and len(x)<=64,'finite rational seed required')
    return [str(exact(v)) for v in x]


def _fresh(p, env, spec):
    name=label(p.get('name'))
    occupied={k for row in env.values() if row['action']=='declare' for k in row['object_names']}
    require(name not in env and name not in spec['objects'] and name not in spec['types']
            and name not in occupied and name not in PRIMITIVES,'symbol already defined or reserved')
    return name


def _suggest(env):
    present={r['action'] for r in env.values()}
    out=['declare','define','operator','identity_law','annihilator','invent','invent_actions','transport','evolve']
    out.extend(['investigate','autonomous'])
    if any('typed_problem' in row for row in env.values()):out.append('derive')
    if 'invent' in present:out.append('iterate')
    if 'invent_actions' in present:out.append('run_actions')
    if 'evolve' in present:out.append('transfer_program')
    return out


def _facts(A,y,coeffs):
    # p(A)y, with exact Horner arithmetic: a witness refutes only this candidate.
    require(1<=len(A)<=32 and len(y)==len(A) and all(len(r)==len(A) for r in A),'square matrix/seed shape')
    require(type(coeffs) is list and 1<=len(coeffs)<=33,'candidate coefficient limit')
    a=[[exact(t) for t in r] for r in A]; seed=[exact(t) for t in y]
    c=[exact(t) for t in coeffs];require(c[-1]==1,'monic candidate required')
    z=[Fraction(0)]*len(y)
    for t in reversed(c):
        z=[sum((b*v for b,v in zip(row,z)),Fraction(0))+t*w for row,w in zip(a,seed)]
        require(all(v.numerator.bit_length()<8192 and v.denominator.bit_length()<8192 for v in z),'exact arithmetic resource limit')
    used=(len(a)**2+len(a))*len(c)
    return z,used


def _apply(spec,space,env,p,budget,saved=None):
    require(type(p) is dict and p.get('action') in ACTIONS, 'unsupported proposal action')
    name=_fresh(p,env,spec); act=p['action']; work=1
    space.allowance=budget;space.spent=0
    receipt, summary, ext = None, {}, {}
    def source(k):
        ident=label(p[k]);require(ident in env,'unknown prior discovery')
        return env[ident]

    if act in ('investigate','derive','autonomous'):
        from . import live53
        ans=live53.apply(p,env,budget,saved)
        if ans['status']=='admitted':
            ans.update(action=act,name=name)
        return ans
    if act=='declare':
        _keys(p,'action name schema objects')
        from .objects52 import compile_objects
        user=p['objects']
        require(type(user) is dict and len(user)<=16,'bounded object set required')
        base=space.current.export()
        names=set(base['types'])|set(base['objects'])|set(env)|set(PRIMITIVES)|{name}
        require(all(label(k) not in names for k in user),'a new object would shadow an existing symbol')
        base['types'][name]=p['schema']
        base['objects'].update({k:{'type':name,'value':v} for k,v in user.items()})
        new=compile_objects(base,budget=min(100000,budget))
        receipt={'schema':p['schema'],'instances':{k:new.fingerprint(k) for k in sorted(user)}}
        summary={'construct':p['schema'].get('kind'),'new_objects':sorted(user),'scope':'checked representation, not a universal assertion'}
        ext={'next_space':new,'object_names':sorted(user)};work=new.compile_work
    elif act=='define':
        _keys(p,'action name expr')
        val=space.evaluate(_bind(p['expr'],env))
        receipt={'type':val['type'],'value_digest':digest(val['value'])}
        summary={'type':val['type'],'value':val['value']}; ext={'body':p['expr']}
    elif act=='operator':
        _keys(p,'action name params body witnesses')
        params,w=p['params'],p['witnesses']
        require(type(params) is list and 1<=len(params)<=6 and len(set(map(label,params)))==len(params)
                and type(w) is list and len(w)==len(params),'invalid parameters or witnesses')
        args=[_bind(a,env) for a in w]
        val=space.evaluate(_bind(p['body'],env,dict(zip(params,args))))
        receipt={'body':p['body'],'parameters':params,'test_value_digest':digest(val['value'])}
        summary={'arity':len(params),'test_type':val['type'],'scope':'definition; typechecked anew at each use'}
        ext={'params':params,'body':p['body']}
    elif act=='identity_law':
        _keys(p,'action name left right')
        from .objects52 import prove_path_identity,verify_path_identity
        left,right=(_bind(p[k],env) for k in ('left','right'))
        if saved is None:
            out=prove_path_identity(space.current,left,right,budget=budget)
            work=out.get('work',1); receipt=out.get('certificate')
            if receipt is None:return {'status':'open','work':work,'reason':'no shared normal form in the supported path fragment'}
        else:receipt=saved
        require(verify_path_identity(space.current,left,right,receipt),'invalid universal path identity')
        summary={'scope':'all finite interpretations of the declared relation symbols and carriers'}
    elif act=='annihilator':
        _keys(p,'action name matrix seed coefficients')
        axis,A=_axis_matrix(p['matrix'],env,space); y=_vector(p['seed'],env,axis)
        require(type(p['coefficients']) is list and (len(A)**2+len(A))*len(p['coefficients'])<=budget,'candidate verification budget')
        z,work=_facts(A,y,p['coefficients'])
        require(work+space.spent<=budget,'candidate verification budget')
        if any(z):
            i=next(i for i,x in enumerate(z) if x)
            return {'status':'refuted_proposal','work':work+space.spent,'witness':{'coordinate':i,'residual':str(z[i])},
                    'reason':'p(A)seed is nonzero; this candidate cannot be used as a lemma',
                    'next_actions':['invent','transport','annihilator']}
        receipt={'coefficients':p['coefficients'],'zero_dimension':len(z)}
        summary={'scope':'p(A)seed = 0, not necessarily p(A) = 0'}
    elif act in ('invent','invent_actions'):
        from . import invent52 as inv
        if act=='invent':
            _keys(p,'action name matrix seed')
            axis,A=_axis_matrix(p['matrix'],env,space); y=None if p['seed'] is None else _vector(p['seed'],env,axis)
            args=(A,y); search,checker=inv.discover,inv.verify
            ext={'matrix':A,'seed':y}
        else:
            _keys(p,'action name actions seed observation')
            require(type(p['actions']) is dict and 1<=len(p['actions'])<=16,'bounded action alphabet')
            typed={label(k):_axis_matrix(v,env,space) for k,v in p['actions'].items()}
            require(len({v[0] for v in typed.values()})==1,'all actions must use the same nominal carrier')
            mats={k:v[1] for k,v in typed.items()}
            axis=next(iter(typed.values()))[0]
            y=_vector(p['seed'],env,axis); obs=_vector(p['observation'],env,axis)
            args=(mats,y,obs);search,checker=inv.discover_actions,inv.verify_actions
            ext={'actions':mats,'seed':y,'observation':obs}
        if saved is None:
            res=search(*args,budget=budget-space.spent)
            work=res.get('work',res.get('work_used',1)); receipt=res.get('certificate')
            if receipt is None:return {'status':'open','work':work+space.spent,'reason':res.get('reason','no admitted procedure')}
        else:receipt=saved
        require(checker(*args,receipt) is True, 'invalid synthesized procedure certificate')
        summary={'scope':'all indices of the certified recurrence' if act=='invent' else 'all finite words of the declared action alphabet',
                 'receipt_digest':digest(receipt)}
        for k in ('degree','coefficients','dimension','rank','order','annihilator'):
            if k in receipt:summary[k]=receipt[k]
    elif act=='transport':
        from .transport52 import discover_transport,verify_transport
        _keys(p,'action name matrix seed observables')
        axis,A=_axis_matrix(p['matrix'],env,space); y=_vector(p['seed'],env,axis); H=p['observables']
        require(type(H) is list and 1<=len(H)<=32,'observables must be nonempty')
        args=(A,y,H)
        if saved is None:
            res=discover_transport(*args,budget=budget-space.spent)
            work=res.get('work',1);receipt=res.get('certificate')
            if receipt is None:return {'status':'open','work':work+space.spent,'reason':res.get('reason','no verified transformation')}
        else:receipt=saved
        require(verify_transport(*args,receipt) is True, 'transport identity rejected')
        summary={'dimension':len(receipt['U']), 'field_access':['U','y0','C'],
                 'scope':'verified observables of the original model for every iterate'}
    elif act in ('evolve','transfer_program'):
        from . import evolution52
        if act=='evolve':
            _keys(p,'action name problem')
            if saved is None:
                out=evolution52.discover(p['problem'],budget=budget);receipt=out.get('certificate')
                work=out.get('work',1)
                if receipt is None:return {'status':'open','work':work,'reason':out.get('reason','no checked invariant')}
            else:receipt=saved
        else:
            _keys(p,'action name source problem')
            prior=source('source');require(prior['action'] in ('evolve','transfer_program'),'not a reusable ranking program')
            out=evolution52.check_program(p['problem'],prior['program']); receipt=out.get('certificate')
            if out.get('status')!='verified' or receipt is None:return {'status':'open','work':1,'reason':'original program not verified on the new contract'}
        require(evolution52.verify(p['problem'],receipt) is True,'ranking replay rejected')
        program=receipt['program']
        ext={'program':program};summary={'program':program,'scope':('exact duration of declared guarded transitions' if p['problem'].get('kind')=='guarded_polynomial_duration'
                                           else 'descent of declared guarded transitions')}
    elif act=='iterate':
        _keys(p,'action name procedure at')
        prior=source('procedure');require(prior['action']=='invent','recurrence procedure required')
        from . import invent52 as inv
        n=p['at'];require(type(n) is int and 0<=n<=1000000,'invalid index')
        degree=len(prior['receipt']['coefficients']); dim=len(prior['matrix'])
        vector_size=dim if prior['seed'] is not None else dim*dim
        work=2*degree*degree*(n.bit_count()+max(0,n.bit_length()-1)) + max(0,degree-1)*dim*vector_size+degree*vector_size
        require(work<=budget, 'iterate exceeds proposal budget')
        value=inv.term(prior['matrix'],prior['seed'],prior['receipt'],n,budget=budget)
        receipt={'procedure':digest(prior['receipt']),'at':n,'value':value};summary={'value':value}
    elif act=='run_actions':
        _keys(p,'action name procedure word')
        prior=source('procedure');require(prior['action']=='invent_actions','action program required')
        from . import invent52 as inv
        require(type(p['word']) is list and len(p['word'])<=512,'invalid word')
        prog=prior['receipt']['program']
        dim=len(prog.get('initial',[]))
        work=max(1,dim*dim*len(p['word']))
        require(work<=budget, 'word exceeds proposal budget')
        value=inv.execute_word(prog,p['word'],budget=budget)
        receipt={'procedure':digest(prior['receipt']),'word':p['word'],'value':value};summary={'value':value}
    require(type(receipt) is dict,'explicit certificate or definition required')
    if saved is not None:require(wire(receipt)==wire(saved),'derived receipt does not match replay')
    return dict(status='admitted',work=work+space.spent,action=act,name=name,receipt=receipt,summary=summary,extra=ext)

ERRORS=(ValueError,KeyError,TypeError,IndexError,ArithmeticError,RecursionError)


def _same(p):
    return digest({k:v for k,v in p.items() if k!='name'})


def _new(spec):
    return {'schema':SCHEMA,'contract':digest(spec),'journal':[]}


def _enroll(env,ans,space):
    ext=dict(ans['extra'])
    if 'next_space' in ext:space.current=ext.pop('next_space')
    env[ans['name']]={'action':ans['action'],'receipt':ans['receipt'],'summary':ans['summary'],**ext}


def _restore(spec,checkpoint):
    space=_info(spec); env={}; seen=set()
    cp=_new(spec) if checkpoint is None else copied(checkpoint)
    require(type(cp) is dict and set(cp)=={'schema','contract','journal'} and
            cp['schema']==SCHEMA and cp['contract']==digest(spec) and type(cp['journal']) is list
            and len(cp['journal'])<=MAX_STEPS,'checkpoint does not bind this original scoped specification')
    for row in cp['journal']:
        require(type(row) is dict and set(row)=={'proposal','status','evidence'},'malformed journal row')
        p=row['proposal']; sig=_same(p);require(sig not in seen,'duplicate journal step');seen.add(sig)
        require((row['status']=='admitted' and type(row['evidence']) is dict) or
                (row['status']=='refuted_proposal' and p.get('action') in ('annihilator','investigate') and type(row['evidence']) is dict),'invalid journal status/evidence')
        outcome=_apply(spec,space,env,p,100000,row['evidence'] if row['status']=='admitted' or p.get('action')=='investigate' else None)
        if row['status']=='admitted':
            require(outcome['status']=='admitted' and wire(outcome['receipt'])==wire(row['evidence']),'invalid journal admission')
            _enroll(env,outcome,space)
        else:
            require(row['status']=='refuted_proposal' and p.get('action') in ('annihilator','investigate') and
                    outcome['status']=='refuted_proposal' and wire(row['evidence'])==wire(outcome['witness']),
                    'invalid counterexample in journal')
    return space,env,seen,cp


def _brief(d):
    # Hash only for presentation: the complete value can be reobtained from
    # the validated journal. Never use a digest as mathematical evidence.
    return {k:(v if len(wire(v))<=1024 else {'digest':digest(v),'omitted_bytes':len(wire(v)),
                                              'details':'replay journal for full value'})
            for k,v in d.items()}


def _feedback(spec,env,cp):
    return {'contract':cp['contract'],'head':digest(cp),'goal_description':spec.get('goal'),
            'given':sorted(spec['objects']),'symbols':{k:{'action':r['action'],**_brief(r['summary'])} for k,r in env.items()},
            'counterexamples':[{'hypothesis':e['proposal']['name'],**e['evidence']} for e in cp['journal']
                               if e['status']=='refuted_proposal'],
            'next_actions':_suggest(env),'remaining_journal_slots':MAX_STEPS-len(cp['journal']),
            'scope':'definitions, derived observations and checked fragment results, not a proof of the prose goal'}


def _boundstep(spec,space,env,seen,cp,proposal,budget):
    if proposal is None:return {'status':'ready','work':0}
    charge=1
    require(type(budget) is int and 1<=budget<=100000,'proposal budget must be 1..100000')
    try:
        p=copied(proposal);require(type(p) is dict,'JSON proposal required')
    except ERRORS as exc:
        return {'status':'rejected','work':charge,'reason':str(exc)[:180]}
    sig=_same(p)
    if sig in seen:return {'status':'duplicate','work':charge,'reason':'same submitted mathematics is already in the journal'}
    if len(cp['journal'])>=MAX_STEPS:return {'status':'resource_limit','work':charge,'reason':'journal bound'}
    try:
        ans=_apply(spec,space,env,p,budget)
        require(type(ans.get('work')) is int and 0<=ans['work']<=budget,'operator exceeded proposal budget')
        charge=max(1,ans['work'])
        if ans['status']=='admitted':
            # Structural value equality is decidable for a single ground constant. No
            # equivalence by matching demonstrations on samples for parametric operators.
            if ans['action']=='define' and any(r['action']=='define' and r['receipt']==ans['receipt'] for r in env.values()):
                return {'status':'duplicate','work':charge,'reason':'equivalent typed ground definition'}
            record={'proposal':p,'status':'admitted','evidence':ans['receipt']}
        elif ans['status']=='refuted_proposal':
            record={'proposal':p,'status':'refuted_proposal','evidence':ans['witness']}
        else:return {k:v for k,v in ans.items() if k not in ('receipt','extra')}
        # Bound transaction before mutating either the vocabulary or the journal.
        require(len(wire({**cp,'journal':cp['journal']+[record]}))<=MAX_WIRE,'checkpoint size limit')
        if ans['status']=='admitted':_enroll(env,ans,space)
        cp['journal'].append(record);seen.add(sig)
        return {k:v for k,v in ans.items() if k not in ('receipt','extra')} | {'work':charge}
    except ERRORS as exc:
        return {'status':'rejected','work':charge,'reason':str(exc)[:180]}


def step(spec,proposal=None,checkpoint=None,*,budget=10000):
    """One caller-driven transaction. No messages are sent and no state is written."""
    spec=copied(spec)
    space,env,seen,cp=_restore(spec,checkpoint)
    event=_boundstep(spec,space,env,seen,cp,proposal,budget)
    return {**event,'checkpoint':cp,'feedback':_feedback(spec,env,cp),'host_calls':0,'host_tokens':None}


def check_knowledge(spec,checkpoint,*,budget=100000):
    try:
        require(type(checkpoint) is dict,'non-null explicit checkpoint required')
        result=step(spec,checkpoint=checkpoint,budget=budget)
        return {'accepted':True,'status':'verified','feedback':result['feedback'],
                'scope':'journal admissions and explicit counterexamples replayed against original inputs'}
    except ERRORS as e:return {'accepted':False,'status':'rejected','reason':str(e)[:180]}


def rollback(spec,checkpoint,keep,*,budget=100000):
    spec=copied(spec)
    _,_,_,cp=_restore(spec,checkpoint)
    require(type(keep) is int and 0<=keep<=len(cp['journal']),'invalid rollback prefix')
    return step(spec,checkpoint={**cp,'journal':cp['journal'][:keep]})


def drive(spec,host,*,budget=10000,max_turns=12,checkpoint=None):
    """Optional native adapter: require a caller-owned callable, no simulated model.

    Each callback receives compact verified state and the preceding event. It may
    return None to stop, or a JSON proposal. Empty inference telemetry is deliberate.
    """
    require(callable(host),'a caller-provided host callback is required')
    require(type(max_turns) is int and 0<=max_turns<=MAX_STEPS and
            type(budget) is int and 1<=budget<=100000,'invalid session bounds')
    spec=copied(spec);space,env,seen,cp=_restore(spec,checkpoint)
    recent=[];calls=0;work=0;reason='turn limit'
    while calls<max_turns:
        if work>=budget:reason='logical budget';break
        if len(cp['journal'])>=MAX_STEPS:reason='journal bound';break
        feedback=_feedback(spec,env,cp)
        request={'feedback':feedback,'previous':recent[-1] if recent else None,'remaining_work':budget-work}
        calls+=1
        p=host(copied(request))
        if p is None:reason='host stopped';break
        a=_boundstep(spec,space,env,seen,cp,p,budget-work)
        work+=max(1,a.get('work',1)); recent.append(a)
        if len(recent)>1 and a.get('status') in ('rejected','duplicate') and a==recent[-2]:
            reason='duplicate or repeated unsuccessful proposal';break
    return {'status':'stopped','stop':reason,'work':work,'checkpoint':cp,
            'host_callbacks':calls,'host_tokens':None,'events':recent,'feedback':_feedback(spec,env,cp)}
