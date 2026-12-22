"""Closed first-order formulas, terms and explicit nonempty finite structures.

No Python expressions are evaluated. Bound variables receive distinct integers.
"""
import re

NAME = r"[A-Za-z][A-Za-z0-9_]{0,39}"
TOK = re.compile(rf"!=|->|{NAME}|[(),.!&|=]")


def need(condition, message="invalid first-order packet"):
    if not condition:
        raise ValueError(message)


class Limit(ValueError):
    pass


class Fuel:
    def __init__(self,limit):
        self.limit,self.used = limit,0

    def take(self,n=1):
        if self.used+n>self.limit:
            raise Limit("work budget exhausted")
        self.used += n


class Reader:
    def __init__(self):
        self.signature = {}
        self.variables = []

    def peek(self):
        return self.tokens[self.i] if self.i<len(self.tokens) else ""

    def pop(self,token=None):
        t = self.peek()
        need(t and (token is None or token==t),f"expected {token or 'token'} at position {self.i}")
        self.i += 1
        return t

    def name(self):
        t = self.pop()
        need(re.fullmatch(NAME,t) and t not in ("forall","exists"),"expected identifier")
        return t

    def declare(self,name,kind,n):
        need(n<=6 and self.signature.setdefault(name,(kind,n))==(kind,n),
             "symbol arity or sort conflict: "+name)

    def term(self,env,root=False):
        name = self.name()
        if self.peek()!="(":
            need(name in env,"unbound variable: "+name+" (write constants with parentheses)")
            return env[name]
        need(name not in env,"symbol shadows variable")
        self.pop("(")
        args = []
        if self.peek()!=")":
            args.append(self.term(env))
            while self.peek()==",":
                self.pop()
                args.append(self.term(env))
        self.pop(")")
        if not root:
            self.declare(name,"function",len(args))
        return (name,tuple(args))

    def formula(self,env,precedence=0):
        t = self.peek()
        if t in ("forall","exists"):
            self.pop()
            ids = []
            local = dict(env)
            while True:
                x = self.name()
                need(x not in local,"duplicate bound variable")
                ids.append(len(self.variables))
                local[x] = ids[-1]
                self.variables.append(x)
                if self.peek()!=",":
                    break
                self.pop()
            self.pop(".")
            out = self.formula(local)
            for idx in reversed(ids):
                out = (t,idx,out)
        elif t=="!":
            self.pop()
            out = ("!",self.formula(env,4))
        elif t=="(":
            self.pop()
            out = self.formula(env)
            self.pop(")")
        else:
            a = self.term(env,True)
            if self.peek() in ("=","!="):
                if type(a) is tuple:
                    self.declare(a[0],"function",len(a[1]))
                sign = self.pop()
                out = ("atom","=",(a,self.term(env)))
                if sign=="!=":
                    out = ("!",out)
            else:
                need(type(a) is tuple,"a variable alone is not a proposition")
                self.declare(a[0],"predicate",len(a[1]))
                out = ("atom",a[0],a[1])
        prec = {"->":1,"|":2,"&":3}
        while prec.get(self.peek(),-1)>=precedence:
            op = self.pop()
            out = (op,out,self.formula(env,prec[op]+int(op!="->")))
        return out

    def read(self,text):
        need(type(text) is str and 0<len(text)<=6000)
        self.tokens = []
        pos = 0
        for m in TOK.finditer(text):
            need(not text[pos:m.start()].strip(),"unsupported notation")
            self.tokens.append(m[0])
            pos = m.end()
        need(not text[pos:].strip() and len(self.tokens)<=400,"unsupported notation or token cap")
        self.i = 0
        out = self.formula({})
        need(not self.peek(),"trailing tokens")
        need(len(self.variables)<=80 and len(self.signature)<=32,"signature or binder cap")
        return out


def prenex(form,negative=False):
    """Fresh binder IDs allow quantifier extrusion over either connective."""
    op = form[0]
    if op=="atom":
        return [],("lit",not negative,form[1],form[2])
    if op=="!":
        return prenex(form[1],not negative)
    if op in ("forall","exists"):
        prefix,body = prenex(form[2],negative)
        return [((op=="forall")!=negative,form[1])]+prefix,body
    left,a = prenex(form[1],negative!=(op=="->"))
    right,b = prenex(form[2],negative)
    return left+right,("&" if (op=="&")!=negative else "|",a,b)


def structure(model,sig,extra=False):
    need(type(model) is dict and set(model)=={"order","symbols"})
    n,symbols = model["order"],model["symbols"]
    need(type(n) is int and 1<=n<=64 and type(symbols) is dict and len(symbols)<=24)
    need(set(sig)<=set(symbols) and (extra or set(sig)==set(symbols)),"signature mismatch")
    for name,item in symbols.items():
        need(re.fullmatch(NAME,name) and type(item) is dict and set(item)=={"kind","arity","table"})
        k,a,table = item["kind"],item["arity"],item["table"]
        need(k in ("function","predicate") and type(a) is int and 0<=a<=6)
        need(sig.get(name,(k,a))==(k,a) and type(table) is list and len(table)==n**a<=16000)
        need(all(type(t) is int and 0<=t<(n if k=="function" else 2) for t in table))
    return n


def lookup(model,name,args):
    idx = 0
    for x in args:
        idx = idx*model["order"]+x
    return model["symbols"][name]["table"][idx]


def atomic(name,args,model,env):
    def val(t):
        return env[t] if type(t) is int else lookup(model,t[0],tuple(val(x) for x in t[1]))
    values = tuple(val(x) for x in args)
    return values[0]==values[1] if name=="=" else bool(lookup(model,name,values))


def holds(form,model,fuel,env=None):
    """Direct semantic evaluation, independent of prenex conversion."""
    env = {} if env is None else env
    op = form[0]
    if op=="atom":
        fuel.take()
        return atomic(form[1],form[2],model,env)
    if op in ("forall","exists"):
        for x in range(model["order"]):
            env[form[1]] = x
            if holds(form[2],model,fuel,env)==(op=="exists"):
                return op=="exists"
        return op=="forall"
    a = holds(form[1],model,fuel,env)
    if op=="!":
        return not a
    if op=="&":
        return a and holds(form[2],model,fuel,env)
    return (a if op=="|" else not a) or holds(form[2],model,fuel,env)


def sentence(prefix,body):
    """Render normalized formulas with explicit scope and equality."""
    prefix_name = "v"
    while any(prefix_name+str(i) in repr(body) for _,i in prefix):
        prefix_name += "v"
    def term(t):
        return f"{prefix_name}{t}" if type(t) is int else t[0]+"("+",".join(map(term,t[1]))+")"
    def show(a):
        if a[0]=="lit":
            _,sign,name,args = a
            atom = "=".join(map(term,args)) if name=="=" else term((name,args))
            return atom if sign else "!("+atom+")"
        return "("+show(a[1])+" "+a[0]+" "+show(a[2])+")"
    return "".join(("forall " if u else "exists ")+f"{prefix_name}{i}. " for u,i in prefix)+show(body)
