"""A closed arithmetic grammar for exact, single-variable inequalities."""
import ast
import re
from frontier.forge.logic import need


def expand(text,name):
    need(len(text)<=1000 and re.fullmatch(rf"[0-9{name} +*()^-]+",text))
    tree = ast.parse(text.strip().replace("^","**"),mode="eval")

    def multiply(a,b):
        need(len(a)+len(b)<=26)
        row = [0]*(len(a)+len(b)-1)
        for i,x in enumerate(a):
            for j,y in enumerate(b):
                row[i+j] += x*y
        need(all(abs(x)<=10**15 for x in row))
        return row

    def read(t):
        if isinstance(t,ast.Constant):
            need(type(t.value) is int and abs(t.value)<=10**15)
            return [t.value]
        if isinstance(t,ast.Name):
            need(t.id==name)
            return [0,1]
        if isinstance(t,ast.UnaryOp) and isinstance(t.op,ast.USub):
            return [-x for x in read(t.operand)]
        need(isinstance(t,ast.BinOp))
        a = read(t.left)
        if isinstance(t.op,ast.Pow):
            need(isinstance(t.right,ast.Constant) and type(t.right.value) is int and 0<=t.right.value<=24)
            result = [1]
            for _ in range(t.right.value):
                result = multiply(result,a)
            return result
        b = read(t.right)
        if isinstance(t.op,ast.Mult):
            return multiply(a,b)
        need(isinstance(t.op,(ast.Add,ast.Sub)))
        sign = 1 if isinstance(t.op,ast.Add) else -1
        return [x+sign*y for x,y in zip(a+[0]*max(0,len(b)-len(a)),b+[0]*max(0,len(a)-len(b)))]
    return read(tree.body)


def translate_sign(text):
    from frontier.forge.signs import reduce_problem
    match = re.fullmatch(r"(?:forall|para todo|for all|∀) +([a-z]) +(?:in|em|∈) +([RZNℝℤℕ]): *(.+?) *(?:>=|≥) *(.+)",text.strip())
    if not match:
        return None
    var,domain,left,right = match.groups()
    p = dict(kind="global_polynomial_sign",domain=domain.translate(str.maketrans("ℝℤℕ","RZN")))
    try:
        total = re.fullmatch(r"sum\(([a-z])=0\.\."+var+r"-1, *(.+)\)",left)
        if total:
            need(var!=total[1])
            p["summand"] = expand(total[2],total[1])
            left = "0"
        p["coefficients"] = expand("("+left+")-("+right+")",var)
        reduce_problem(p)
        return p
    except (ValueError,SyntaxError,RecursionError):
        return None
