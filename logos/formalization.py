"""Controlled mathematical English to typed MIR; correspondence is not proof."""
import re
from fractions import Fraction

from .morphe import key, read

VERSION = "controlled_english_mir_v1"
MATH = frozenset(("N", "Z", "Q", "R"))
SORTS = MATH | {"Bool"}
IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,63}\Z")
TOKEN = re.compile(r"\s+|<=|>=|!=|[0-9]+|[A-Za-z_][A-Za-z_0-9]*|[=<>+*/().,;-]")
BINARY = {"+":"add", "-":"sub", "*":"mul"}
NAMES = {
    "natural":"N", "naturals":"N", "natural number":"N", "natural numbers":"N",
    "integer":"Z", "integers":"Z", "rational":"Q", "rationals":"Q",
    "rational number":"Q", "rational numbers":"Q", "real":"R", "reals":"R",
    "real number":"R", "real numbers":"R", "boolean":"Bool", "booleans":"Bool",
}
WORDS = set("and all at cancelling canceling cancel equal equals every exists false for gives greater if in is least less negative nonnegative nonpositive nonzero not number numbers of or positive such than that then there to true zero".split())
REL = {
    "=":"eq","!=":"ne","<":"lt","<=":"le",">":"gt",">=":"ge",
    "equals":"eq","is equal to":"eq","is not equal to":"ne",
    "is less than":"lt","is greater than":"gt","is at most":"le","is at least":"ge",
}
QUALIFIERS = frozenset(("positive","negative","nonnegative","nonpositive","nonzero","zero"))
SIGN = {"is positive":"gt","is negative":"lt","is nonnegative":"ge",
        "is nonpositive":"le","is zero":"eq","is nonzero":"ne"}
EOF = "<end>"


class Clarify(ValueError):
    def __init__(self, code, detail, position=None):
        super().__init__(detail)
        self.code, self.detail, self.position = code, detail, position


def lex(source):
    if type(source) is not str or not source.strip() or len(source) > 4096:
        raise ValueError("source must be 1..4096 characters of controlled mathematical English")
    i, out = 0, []
    while i < len(source):
        m = TOKEN.match(source, i)
        if m is None:
            raise Clarify("unsupported_character", "Use the controlled English notation.", i)
        w = m[0]
        if not w.isspace():
            out.append((w,i))
            if len(out) > 384 or len(w) > 64:
                raise Clarify("size_bound","Use fewer than 385 tokens and identifiers of at most 64 characters.",i)
        i=m.end()
    return out + [(EOF,len(source))]


def types(glossary):
    d=dict(NAMES)
    if glossary is None:
        return d
    if type(glossary) is not dict or len(glossary)>24:
        raise ValueError("glossary aliases must be an object with at most 24 entries")
    for word,typ in glossary.items():
        if (type(word) is not str or not re.fullmatch(r"[A-Za-z]+(?: [A-Za-z]+){0,3}",word)
            or len(word)>48 or type(typ) is not str or typ not in SORTS):
            raise ValueError("a glossary entry maps an English noun phrase to N/Z/Q/R/Bool")
        a=word.lower()
        blocked = (WORDS - {"number","numbers"}) | {"odd","even","prime","distinct","bounded","divisible","strictly"}
        if a in d and d[a]!=typ or set(a.split()) & blocked:
            raise ValueError("glossary cannot redefine a built-in sort or grammar word")
        d[a]=typ
    return d


def suffix(k, left, right):
    return ({"gt":"lt","ge":"le"}[k],right,left) if k in ("gt","ge") else (
        ("not",("eq",left,right)) if k=="ne" else (k,left,right))


def scalar(n, denominator, k):
    f=Fraction(n,denominator)
    if k in ("N","Z") and f.denominator!=1:
        raise Clarify("fraction_requires_rational_or_real","State a rational or real sort for a nonintegral literal.")
    if k=="N" and f<0:
        raise Clarify("negative_natural","A negative literal cannot have natural sort.")
    return ("literal",k,f.numerator,f.denominator)


def typed(raw, k):
    op,*a=raw
    if op=="num":
        return scalar(*a,k)
    if op=="v":
        if a[1]!=k:
            raise Clarify("mixed_sorts","State and justify an explicit coercion; none is automatic.")
        return raw
    if op=="bool":
        if k!="Bool":
            raise Clarify("mixed_sorts","A Boolean is not a number.")
        return raw
    if k=="Bool":
        raise Clarify("mixed_sorts","Arithmetic on propositions or Boolean values is not supported.")
    if op=="sub" and k=="N":
        raise Clarify("natural_subtraction","Specify truncated natural subtraction or an integer embedding; neither is assumed.")
    return op, *(typed(t,k) for t in a)


def kinds(raw):
    op,*a=raw
    if op=="v":
        return {a[1]}
    if op=="bool":
        return {"Bool"}
    if op=="num":
        return set()
    return set().union(*(kinds(x) for x in a))


class Parser:
    def __init__(self, source, glossary):
        self.ts=lex(source)
        self.i=0
        self.syn=types(glossary)
        self.type_names=sorted(self.syn,key=lambda w:(-len(w.split()),w))
        self.env=[]
        self.guards=[]
        self.obligations=[]
        self.depth=0

    def peek(self):
        return self.ts[self.i][0].lower()

    def error(self,k,msg):
        raise Clarify(k,msg,self.ts[self.i][1])

    def sees(self, phrase):
        words=phrase.split()
        return [a.lower() for a,_ in self.ts[self.i:self.i+len(words)]]==words

    def take(self, phrase):
        if self.sees(phrase):
            self.i+=len(phrase.split())
            return True
        return False

    def need(self, phrase):
        if not self.take(phrase):
            self.error("grammar", "Expected '"+phrase+"'.")

    def identifier(self):
        name=self.ts[self.i][0]
        if not IDENT.fullmatch(name) or name.lower() in WORDS:
            self.error("expected_variable","Use an explicit variable name.")
        self.i+=1
        return name

    def binding(self):
        for phrase in self.type_names:
            if self.take(phrase):
                return self.syn[phrase],self.identifier()
        self.error("unknown_sort","Name the sort exactly (natural, integer, rational, real, Boolean), or supply a glossary alias.")

    def lookup(self, n):
        for i,(name,typ) in enumerate(reversed(self.env)):
            if name==n:
                return ("v",i,typ)
        self.error("undeclared_variable","Declare "+n+" explicitly with a quantifier and sort.")

    def with_depth(self, fn):
        self.depth+=1
        try:
            if self.depth>36:
                self.error("nesting_bound","The supported nesting depth is 36.")
            return fn()
        finally:
            self.depth-=1

    def atom(self):
        if self.take("("):
            t=self.with_depth(self.expression)
            self.need(")")
            return t
        if self.take("-"):
            t=self.with_depth(self.atom)
            if t[0]=="num":
                return ("num",-t[1],t[2])
            return ("sub",("num",0,1),t)
        if self.take("true"):
            return ("bool",True)
        if self.take("false"):
            return ("bool",False)
        value=self.ts[self.i][0]
        if value.isascii() and value.isdigit():
            self.i+=1
            return ("num",int(value),1)
        return self.lookup(self.identifier())

    def expression(self, floor=0):
        left=self.atom()
        bp={"+":1,"-":1,"*":2,"/":2}
        while self.peek() in bp and bp[self.peek()]>=floor:
            op=self.peek()
            self.i+=1
            right=self.expression(bp[op]+1)
            if op=="/":
                if right[0]=="num" and right[1]==0:
                    self.error("zero_denominator","A denominator of zero is not formalized.")
                if right[0]!="num":
                    self.error("symbolic_division", "A variable divisor needs a nonzero proof; symbolic division is outside this MIR fragment.")
                if left[0]!="num":
                    self.error("symbolic_division", "Division of a symbolic numerator is outside this MIR fragment.")
                left=("num",left[1]*right[2],left[2]*right[1])
                if max(abs(left[1]).bit_length(),abs(left[2]).bit_length())>500:
                    self.error("size_bound","The fraction exceeds the literal bound.")
            else:
                left=(BINARY[op],left,right)
        return left

    def relation(self):
        a=self.expression()
        ordered=sorted({**REL,**SIGN},key=lambda w:-len(w.split()))
        for r in ordered:
            if self.take(r):
                b=("num",0,1) if r in SIGN else self.expression()
                ts=kinds(a)|kinds(b)
                if len(ts)>1:
                    self.error("mixed_sorts","Explicitly use one carrier; no implicit coercion.")
                k=next(iter(ts), "Z")
                op=({**REL,**SIGN})[r]
                if k=="Bool" and op not in ("eq","ne"):
                    self.error("mixed_sorts","Order is not defined on Boolean variables here.")
                return suffix(op,typed(a,k),typed(b,k))
        if kinds(a)=={"Bool"}:
            return typed(a,"Bool")
        self.error("missing_relation","A numeric term is not a complete mathematical assertion.")

    def clause(self):
        if self.take("for every") or self.take("for all") or self.take("for each"):
            q="forall"
        elif self.take("there exists"):
            q="exists"
            self.take("an") or self.take("a")
        else:
            q=None
        if q:
            restriction=self.peek() if self.peek() in QUALIFIERS else None
            if restriction is not None:
                self.i+=1
            k,n=self.binding()
            if restriction is not None and k not in MATH:
                self.error("mixed_sorts","A numerical quantifier restriction needs a numerical sort.")
            if n in {name for name,_ in self.env}:
                self.error("shadowed_variable","Use distinct nested binder names.")
            if q=="forall":
                self.need(",")
            else:
                self.need("such that")
            saved=self.guards
            # Earlier antecedents were encoded relative to the previous scope.
            # Shift their FREE de Bruijn indices across the new binder.
            self.guards=[lift(g,1) for g in saved]
            self.env.append((n,k))
            guard=(suffix(SIGN["is "+restriction],("v",0,k),scalar(0,1,k))
                   if restriction is not None else None)
            if guard is not None:
                self.guards.append(guard)
            try:
                body=self.with_depth(self.statement)
                if guard is not None:
                    body=("implies" if q=="forall" else "and",guard,body)
            finally:
                self.env.pop()
                self.guards=saved
            return (q,k,body)
        if self.take("if"):
            cond=self.with_depth(self.statement)
            self.take(",")
            self.need("then")
            is_cancel=self.take("cancelling") or self.take("canceling")
            if is_cancel:
                name=self.identifier()
                factor=self.lookup(name)
                self.need("gives")
            saved=self.guards
            self.guards=saved+list(flat_and(cond))
            try:
                goal=self.with_depth(self.statement)
                if is_cancel:
                    self.check_cancellation(name,factor,goal)
            finally:
                self.guards=saved
            return ("implies",cond,goal)
        if self.take("not"):
            self.need("(")
            x=self.with_depth(self.statement)
            self.need(")")
            return ("not",x)
        # Left parenthesis can start an arithmetic term or grouped proposition.
        if self.peek()=="(":
            saved=(self.i,len(self.obligations))
            try:
                return self.relation()
            except Clarify:
                self.i=saved[0]
                del self.obligations[saved[1]:]
                self.need("(")
                x=self.with_depth(self.statement)
                self.need(")")
                return x
        return self.relation()

    def statement(self):
        a=self.clause()
        left=self.peek()
        if left not in ("and","or"):
            return a
        while self.take(left):
            a=(left,a,self.clause())
        if self.peek() in ("and","or"):
            self.error("ambiguous_connectives","Use parentheses to say how 'and' and 'or' are grouped.")
        return a

    def check_cancellation(self,name,factor,goal):
        if factor[-1]=="Bool" or goal[0]!="eq":
            self.error("unsupported_cancellation","Cancellation requires an explicitly stated numerical equality conclusion.")
        _,a,b=goal
        patterns={( "eq",("mul",a,factor),("mul",b,factor)),
                  ( "eq",("mul",factor,a),("mul",factor,b)),
                  ( "eq",("mul",factor,a),("mul",b,factor)),
                  ( "eq",("mul",a,factor),("mul",factor,b))}
        if not any(x in patterns or x[0]=="eq" and ("eq",x[2],x[1]) in patterns for x in self.guards):
            self.error("missing_product_equality","Explicitly state both products with the common factor before cancelling it.")
        zero=scalar(0,1,factor[-1])
        needed=("not",("eq",factor,zero))
        supported={needed,("not",("eq",zero,factor)),("lt",factor,zero),("lt",zero,factor)}
        if not set(self.guards)&supported:
            self.obligations.append({
                "kind":"nonzero_factor","variable":name,"sort":factor[-1],
                "needed":"State that "+name+" is nonzero in the hypotheses before cancelling.",
            })

    def parse(self):
        x=self.statement()
        self.take(".")
        if self.peek()!=EOF:
            self.error("unsupported_or_ambiguous_tail","The full sentence must be accounted for; parenthesize grouped clauses.")
        return x


def flat_and(g):
    if g[0]=="and":
        yield from flat_and(g[1])
        yield from flat_and(g[2])
    else:
        yield g


def lift(x,n,cut=0):
    if x[0]=="v":
        return ("v",x[1]+n,x[2]) if x[1]>=cut else x
    if x[0] in ("literal","bool"):
        return x
    if x[0] in ("forall","exists"):
        return x[0],x[1],lift(x[2],n,cut+1)
    return x[0],*(lift(y,n,cut) for y in x[1:])


def emit(x, env=()):
    op,*a=x
    if op in ("forall","exists"):
        v="v"+str(len(env))
        return [op,v,a[0],emit(a[1],(v,)+env)]
    if op=="v":
        return env[a[0]]
    if op=="bool":
        return a[0]
    if op=="literal":
        k,n,b=a
        return n if k=="Z" else ["nat",n] if k=="N" else ["rat" if k=="Q" else "real",n,b]
    return [op,*(emit(y,env) for y in a)]


def decode_mir(mir):
    """Independently read typed candidate, reverse its binders and exact literals.

    This does not reparse English or trust a candidate's correspondence flag.
    Only the same finite syntax of formulas is allowed; no extra hypotheses.
    """
    if type(mir) is not dict or not {"goal"}<=set(mir)<={"goal","objects","signature","domains","context"}:
        raise ValueError("single explicitly scoped MIR proposition required")
    if any(mir.get(k) for k in ("objects","signature","domains","context")):
        raise ValueError("candidate added a free object, interpretation, or extra premise")
    seen,stack=0,[(mir["goal"],0)]
    while stack:
        x,l=stack.pop()
        seen+=1
        if seen>2000 or l>64:
            raise ValueError("candidate MIR bound")
        if isinstance(x,(list,tuple)):
            stack.extend((y,l+1) for y in x)
    state=read(mir)

    def reverse(t, scope=()):
        if type(t) is int:
            return ("literal","Z",t,1)
        if type(t) is str:
            for j,(name,kind) in enumerate(scope):
                if name==t:
                    return "v",j,kind
            raise ValueError("candidate has a free variable")
        op,*a=t
        if op in ("forall","exists"):
            name,k,body=a
            if k not in SORTS:
                raise ValueError("unsupported quantified sort")
            return op,k,reverse(body,((name,k),)+scope)
        if op in ("true","false"):
            return "bool",op=="true"
        if op=="nat":
            return "literal","N",a[0],1
        if op in ("rat","real"):
            f=Fraction(*a)
            return ("literal","Q" if op=="rat" else "R",f.numerator,f.denominator)
        if op in ("add","sub","mul","eq","lt","le","and","or","not","implies"):
            return op,*(reverse(y,scope) for y in a)
        raise ValueError("candidate contains an unsupported operator")
    return reverse(state.G[0])


def describe_difference(a,b,position="goal"):
    if a==b:
        return None
    if not isinstance(a,tuple) or not isinstance(b,tuple) or not a or not b:
        return {"at":position,"expected":a,"candidate":b}
    if a[0]!=b[0] or len(a)!=len(b) or a[0] in ("literal","v","bool"):
        return {"at":position,"expected":a,"candidate":b}
    for i,(p,q) in enumerate(zip(a[1:],b[1:],strict=True),1):
        out=describe_difference(p,q,f"{position}.{i}")
        if out:
            return out


def needs_mathlib(x):
    if not isinstance(x,tuple):
        return False
    return x[0] in {"v","literal","forall","exists"} and "R" in x or any(
        needs_mathlib(y) for y in x[1:])



def omega_profile(x):
    """Suggest omega for linear universally quantified Nat/Int formulae only."""
    universal = False

    def arithmetic(t):
        p,*a=t
        if p=="v":
            return 1 if a[1] in {"N","Z"} else None
        if p=="literal":
            return 0 if a[0] in {"N","Z"} else None
        if p not in ("add","sub","mul"):
            return None
        i,j=map(arithmetic,a)
        if i is None or j is None or p=="mul" and i+j>1:
            return None
        return max(i,j)

    def logic(node):
        nonlocal universal
        p,*a=node
        if p=="forall":
            universal=True
            return a[0] in {"N","Z"} and logic(a[1])
        if p in ("and","or","not","implies"):
            return all(logic(y) for y in a)
        if p in ("eq","lt","le"):
            return all(arithmetic(t) is not None for t in a)
        return p=="bool"

    return logic(x) and universal

def formalize(source, glossary=None, candidate=None):
    """Translate a controlled mathematical sentence or check a proposed MIR."""
    try:
        p=Parser(source,glossary)
        semantics=p.parse()
        pending=[(semantics,0)]
        while pending:
            node,depth=pending.pop()
            if depth>55:
                raise Clarify("size_bound","The typed sentence exceeds the replay depth bound.")
            if isinstance(node,tuple) and node:
                pending.extend((a,depth+1) for a in node[1:] if isinstance(a,tuple))
        if p.obligations:
            return {"status":"needs_clarification","code":"hidden_hypothesis",
                    "obligations":p.obligations,"scope":"no omitted assumption added; no accepted MIR"}
        mir={"goal":emit(semantics)}
        if decode_mir(mir)!=semantics:
            raise AssertionError("generated MIR changed controlled-language meaning")
    except Clarify as e:
        return {"status":"needs_clarification","code":e.code,"reason":e.detail,
                "offset":e.position,"scope":"no accepted MIR"}
    certificate={"version":VERSION,"source":key([source,glossary]),
                 "meaning":key(semantics)}
    if candidate is not None:
        try:
            other=decode_mir(candidate)
        except (KeyError,ValueError,TypeError,IndexError,RecursionError) as e:
            return {"status":"rejected","reason":str(e)[:180],"scope":"MIR correspondence, not proof"}
        diff=describe_difference(semantics,other)
        if diff:
            return {"status":"rejected","reason":"not equivalent by the alpha/literal correspondence criterion",
                    "difference":diff,"scope":"MIR correspondence, not proof"}
    lean_request={**mir,"formal_backend":"mathlib" if needs_mathlib(semantics) else "lean"}
    if omega_profile(semantics):
        lean_request["tactic"]="omega"
    return {"status":"corresponds" if candidate is not None else "formalized",
            "scope":"controlled-English correspondence under the declared sort glossary, not a truth or proof claim",
            "sort_glossary":{} if glossary is None else dict(glossary),
            "mir":mir,"lean_request":lean_request,
            "correspondence":certificate}
