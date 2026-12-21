"""Translate the exact typed claim to fresh Lean; accept only kernel-checked output.

The rendering grammar is trusted and deliberately small. No user Lean source,
identifier, tactic program or toolchain path is interpolated from the request.
"""
import os, re, shutil, tempfile
from hashlib import sha256
from pathlib import Path
from logos.morphe import free, read, sort
from .limited import run

ALLOWED_AXIOMS = frozenset({"propext","Classical.choice","Quot.sound"})
PROFILES = {
    "decide": "decide",
    "omega": "intros\n  omega",
    "simp": "intros\n  simp_all",
    "ring": "intros\n  ring",
    "norm_num": "intros\n  norm_num at *",
    "linarith": "intros\n  linarith",
    "nlinarith": "intros\n  nlinarith",
    "tauto": "intros\n  tauto",
}
MATHLIB_ONLY = {"ring","norm_num","linarith","nlinarith","tauto"}

class Fragment(ValueError):
    pass

def prepare(request):
    backend=request.get("formal_backend","lean")
    if backend not in ("lean","mathlib"):
        raise ValueError("formal backend")
    # Check size/depth iteratively before recursively parsing the typed terms.
    pending=[(request.get(k),0) for k in ("goal","context","objects","signature","domains")]
    nodes=0
    while pending:
        value,depth=pending.pop()
        nodes+=1
        if nodes>12000 or depth>64:
            raise Fragment("translation size bound")
        if isinstance(value,(tuple,list)):
            pending.extend((x,depth+1) for x in value)
        elif type(value) is dict:
            pending.extend((x,depth+1) for x in value.values())
    s=read(request)
    domains=request.get("domains",{})
    sorts=dict(request.get("objects",{}))
    signature=dict(request.get("signature",{}))
    symbol_names={name:f"f{i}" for i,name in enumerate(sorted(signature))}
    # Only scope-preserving standard interpretations are available.
    def lean_sort(k):
        if k in ("Bool","Z","N","Q"):
            return {"Bool":"Bool","Z":"Int","N":"Nat","Q":"Rat"}[k]
        if k=="R" and backend=="mathlib":
            return "ℝ"
        if k in domains:
            return f"(Fin {len(domains[k])})"
        raise Fragment("unsupported or undeclared carrier")
    binary={"add":"+","sub":"-","mul":"*","le":"≤","lt":"<",
            "implies":"→","and":"∧","or":"∨"}
    visits=0; counter=0
    def fresh():
        nonlocal counter
        v=f"v{counter}"
        counter+=1
        return v
    def application(t,h,depth):
        op,*args=t
        sig=signature[op]
        rendered=[bool_term(a,h,depth+1) if k=="Bool" else scan(a,h,depth+1)
                  for a,k in zip(args,sig[:-1],strict=True)]
        return ("("+symbol_names[op]+" "+" ".join(rendered)+")" if rendered else symbol_names[op])

    def bool_term(t,h,depth):
        if type(t) is str:
            return h[t][0]
        op,*args=t
        if op in ("true","false"):
            return op
        if op in signature:
            return application(t,h,depth+1)
        if op=="not":
            return "(! "+bool_term(args[0],h,depth+1)+")"
        if op in ("and","or","implies"):
            a,b=[bool_term(x,h,depth+1) for x in args]
            if op=="implies": return f"((! {a}) || {b})"
            return f"({a} {'&&' if op=='and' else '||'} {b})"
        # A typed proposition may be used as a Boolean via a Lean decision
        # procedure. If instances are missing, Lean does not certify it.
        return "(decide "+scan(t,h,depth+1)+")"

    def scan(t,h,depth=0):
        nonlocal visits
        visits+=1
        if visits>5000 or depth>64:
            raise Fragment("translation size bound")
        if type(t) is int:
            return f"({t} : Int)"
        if type(t) is str:
            v,k=h[t]
            return f"({v} = true)" if k=="Bool" else v
        op,*a=t
        sub=lambda v:scan(v,h,depth+1)
        if op in ("forall","exists"):
            x,k,b=a
            v=fresh()
            inner=scan(b,{**h,x:(v,k)},depth+1)
            return f"({'∀' if op=='forall' else '∃'} {v} : {lean_sort(k)}, {inner})"
        if op in ("true","false"): return op.capitalize()
        if op=="not": return "(¬ "+sub(a[0])+")"
        if op=="eq":
            local={x:k for x,(_,k) in h.items()}
            cmp="↔" if sort(a[0],local,signature)=="Bool" else "="
            return f"({sub(a[0])} {cmp} {sub(a[1])})"
        if op in signature:
            app=application(t,h,depth+1)
            return f"({app} = true)" if signature[op][-1]=="Bool" else app
        if op=="mod":
            # MIR only forms residues at a fixed positive modulus and equality
            # never mixes moduli. Integer emod is exactly its value in [0,n).
            return f"(Int.emod {sub(a[0])} {sub(a[1])})"
        if op in ("vec","seq","matrix"):
            if op=="seq":
                local={x:k for x,(_,k) in h.items()}
                item=bool_term if sort(a[0],local,signature)=="Bool" else scan
                return "["+", ".join(item(v,h,depth+1) for v in a)+"]"
            return "["+", ".join(map(sub,a))+"]"
        if op=="dot":
            return f"(List.sum (List.zipWith (fun (w0 w1 : Int) => w0 * w1) {sub(a[0])} {sub(a[1])}))"
        if op=="nat":
            return f"({a[0]} : Nat)"
        if op in ("rat","real"):
            k=lean_sort("Q" if op=="rat" else "R")
            return f"(({a[0]} : {k}) / ({a[1]} : {k}))"
        if op=="if":
            return f"(if {sub(a[0])} then {sub(a[1])} else {sub(a[2])})"
        if op in binary:
            return f"({sub(a[0])} {binary[op]} {sub(a[1])})"
        raise Fragment("unsupported typed operator")

    varnames=sorted(set().union(*(free(t) for t in (*s.gamma,*s.G))))
    env={name:(fresh(),sorts[name]) for name in varnames}
    vars_=[f"({v} : {lean_sort(k)})" for v,k in env.values()]
    functions=[f"({v} : "+" → ".join(map(lean_sort,signature[k]))+")"
               for k,v in symbol_names.items()]
    binders=" ".join([*vars_,*functions])
    props=[scan(t,env) for t in (*s.gamma,*s.G)]
    proposition=("∀ "+binders+", " if binders else "")+" → ".join(props)
    tactic=request.get("tactic")
    if tactic is None:
        tactic=("simp" if signature else "decide" if not varnames else "omega")
    if type(tactic) is not str or tactic not in PROFILES or tactic in MATHLIB_ONLY and backend!="mathlib":
        raise Fragment("unsupported tactic profile for this backend")
    source="import Lean.Elab.Tactic.Omega\n"
    if backend=="mathlib":
        tactic_modules={"ring":"Ring","norm_num":"NormNum","linarith":"Linarith",
                        "nlinarith":"Linarith","tauto":"Tauto"}
        source+="import Mathlib.Basic.Real.Basic\n"
        if tactic in tactic_modules:
            source+=f"import Mathlib.Tactic.{tactic_modules[tactic]}\n"
    source+="set_option maxHeartbeats 400000\nset_option maxRecDepth 2048\n"
    proof=" decide" if tactic=="decide" else "\n  "+PROFILES[tactic]
    source+=f"theorem frontier_target : {proposition} := by{proof}\n#print axioms frontier_target\n"
    return {"backend":backend,"profile":tactic,"source":source,
            "statement_sha256":sha256(proposition.encode()).hexdigest(),
            "source_sha256":sha256(source.encode()).hexdigest()}

def axiom_report(out):
    lines=[x.strip() for x in out.splitlines() if x.strip()]
    if lines==["'frontier_target' does not depend on any axioms"]:
        return []
    if len(lines)==1:
        m=re.fullmatch(r"'frontier_target' depends on axioms: \[([\w., ]*)\]",lines[0])
        if m is not None:
            a=[x.strip() for x in m[1].split(",") if x.strip()]
            if len(set(a))==len(a) and set(a)<=ALLOWED_AXIOMS:
                return a
    return None

def verify(request):
    try:
        result=prepare(request)
    except Fragment as e:
        return {"status":"unsupported","reason":str(e)}
    receipt=request.get("receipt")
    if receipt is not None and (type(receipt) is not dict
         or any(receipt.get(k)!=result[k] for k in ("statement_sha256","source_sha256"))):
        return {"status":"rejected","reason":"receipt does not match fresh typed translation"}
    seconds=request.get("seconds",20)
    if type(seconds) is not int or not 1<=seconds<=120:
        raise ValueError("formal seconds")
    path=shutil.which("lean")
    if not path:
        return dict(result,status="unavailable",reason="Lean not installed")
    extra={}
    if result["backend"]=="mathlib":
        # Operator-owned precompiled trusted installation; never invoke Lake
        # on a mission's project or inherit its Mathlib dependencies.
        configured=os.environ.get("FRONTIER_MATHLIB_LEAN_PATH","")
        if not configured:
            return dict(result,status="unavailable",reason="trusted Mathlib path not configured")
        paths=configured.split(os.pathsep)
        if any(not Path(p).is_absolute() or not Path(p).is_dir() for p in paths):
            return dict(result,status="unavailable",reason="trusted Mathlib paths must be existing absolute directories")
        if not any((Path(p)/"Mathlib/Basic/Real/Basic.olean").is_file() for p in paths):
            return dict(result,status="unavailable",reason="trusted Mathlib path does not contain precompiled Mathlib")
        extra["LEAN_PATH"]=os.pathsep.join(paths)
    try:
        with tempfile.TemporaryDirectory() as cwd:
            r=run([path,"-j1","--stdin"],result["source"],cwd,seconds=seconds,memory_mib=8192,trusted_env=extra)
    except OSError:
        return dict(result,status="unavailable",reason="Lean could not be launched")
    if r["status"]!="finished":
        return dict(result,status=r["status"])
    report=axiom_report(r["stdout"])
    if r["code"] or r["stderr"].strip() or report is None:
        return dict(result,status="unverified",diagnostics=(r["stdout"]+"\n"+r["stderr"]).strip()[:3000])
    return dict(result,status="certified",level="E5",axioms=report)

