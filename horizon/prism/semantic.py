"""Source-aligned controlled-language translation. Unknown text stays visible."""
import re
from frontier.forge.ir import digest
from frontier.forge.logic import Reader,need,prenex,sentence
from frontier.forge.first_order import KIND,parse

ROLES = {
    "assumption":"axiom","hypothesis":"axiom","axiom":"axiom","hipótese":"axiom","axioma":"axiom",
    "lemma":"lemma","lema":"lemma","theorem":"goal","teorema":"goal","conjecture":"goal",
    "conjectura":"goal","conclusion":"goal","conclusão":"goal","goal":"goal","objetivo":"goal",
    "proof step":"lemma","passo":"lemma",
}


def normalize(text,lexicon=None):
    value = text.strip().removesuffix(".").strip()
    if value.startswith("$") and value.endswith("$"):
        value = value[1:-1].strip()
        operators = {"forall":"forall ", "exists":"exists ", "land":" & ", "lor":" | ",
                     "neg":"!", "to":" -> ", "implies":" -> ", "ne":"!=", "neq":"!="}
        value = re.sub(r"\\([a-zA-Z]+)",lambda m:operators.get(m[1],m[0]),value)
        value = re.sub(r"\b(forall|exists)\s+([a-zA-Z]\w*)\s*,\s+(?=[A-Za-z!]\w*\s*\(|forall\b|exists\b)",
                       r"\1 \2. ",value)
    pattern = re.fullmatch(r"(Every|Some|Todo|Toda|Algum|Alguma) (\w+) (\w+) (every|some|todo|toda|algum|alguma) (\w+)",value,re.I)
    if pattern and lexicon:
        left,a,rel,right,b = [x.casefold() for x in pattern.groups()]
        need(all(name in lexicon for name in (a,rel,b)),"missing dictionary entry")
        def quantified(word,var,sort,rest):
            if word in ("every","todo","toda"):
                return f"forall {var}. ({sort}({var}) -> ({rest}))"
            return f"exists {var}. ({sort}({var}) & ({rest}))"
        obj = quantified(right,"y",lexicon[b],lexicon[rel]+"(x,y)")
        return quantified(left,"x",lexicon[a],obj)
    # No unmarked side conditions are stripped.
    prop = re.fullmatch(r"(?:the function |a função )?([A-Za-z][A-Za-z0-9_]*) (?:is |é )(?:an? |uma? )?(injective|injetora|surjective|sobrejetora|involution|involução|bijective|bijetora)",value,re.I)
    if prop:
        f,word = prop.group(1),prop.group(2).lower()
        x,y = ("u","v") if f in ("x","y") else ("x","y")
        inj = f"forall {x},{y}. {f}({x})={f}({y}) -> {x}={y}"
        sur = f"forall {x}. exists {y}. {f}({y})={x}"
        if word in ("injective","injetora"):
            return inj
        if word in ("surjective","sobrejetora"):
            return sur
        if word in ("bijective","bijetora"):
            return "("+inj+") & ("+sur+")"
        return f"forall {x}. {f}({f}({x}))={x}"
    relation = re.fullmatch(r"([A-Za-z][A-Za-z0-9_]*) (?:is |é )(transitive|transitiva|symmetric|simétrica|reflexive|reflexiva|associative|associativa|commutative|comutativa)",value,re.I)
    if relation:
        f,word = relation.group(1),relation.group(2).lower()
        x,y,z = ("a","b","c") if f in ("x","y","z") else ("x","y","z")
        if word.startswith("trans"):
            return f"forall {x},{y},{z}. {f}({x},{y}) & {f}({y},{z}) -> {f}({x},{z})"
        if word.startswith("ref"):
            return f"forall {x}. {f}({x},{x})"
        if word.startswith("ass"):
            return f"forall {x},{y},{z}. {f}({f}({x},{y}),{z})={f}({x},{f}({y},{z}))"
        if word.startswith("com"):
            return f"forall {x},{y}. {f}({x},{y})={f}({y},{x})"
        return f"forall {x},{y}. {f}({x},{y}) -> {f}({y},{x})"
    value = value.replace("∀","forall ").replace("∃","exists ").replace("¬","!").replace("≠","!=")
    value = value.replace("→","->").replace("∧","&").replace("∨","|")
    name = r"([A-Za-z][A-Za-z0-9_]*)"
    value = re.sub(r"\b(?:for every|for all|para todo|para cada|forall)\s+"+name+r"\s*(?:,\s+(?=there exists|existe|for every|para todo|para cada|forall|exists)|:\s*)",
                   r"forall \1. ",value,flags=re.I)
    value = re.sub(r"\b(?:there exists|existe|exists)\s+"+name+r"\s*(?:such that\b|tal que\b|:)",r"exists \1. ",value,flags=re.I)
    value = re.sub(r"\b(?:for every|for all|para todo|para cada)\s+"+name+r"\s*,\s*",r"forall \1. ",value,flags=re.I)
    value = re.sub(r"\s+(?:and|e)\s+"," & ",value,flags=re.I)
    value = re.sub(r"\s+(?:or|ou)\s+"," | ",value,flags=re.I)
    value = re.sub(r"\s+(?:implies|implica)\s+"," -> ",value,flags=re.I)
    return value.strip()


def translate(text,lexicon=None):
    if lexicon is None:
        lexicon = {}
    need(type(lexicon) is dict and len(lexicon)<=64 and all(
        type(k) is str and k==k.casefold() and type(v) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}",v)
        for k,v in lexicon.items()),"invalid lexicon")
    need(type(text) is str and 0<len(text)<=32000)
    density = re.fullmatch(
        r"(?:Maximum upper density in N avoiding 3-term arithmetic progressions with differences|"
        r"Densidade superior máxima em N sem progressões aritméticas de 3 termos com razões) "
        r"([1-9][0-9]?(?:, *[1-9][0-9]?)*)[?]?",text.strip(),re.I)
    if density and not lexicon:
        steps = sorted(set(map(int,density[1].split(","))))
        if max(steps)<=63 and sum(2*d+1 for d in steps)<=2048:
            return dict(source_digest=digest(text),source=text,lexicon={},statements=[],unresolved=[],
                        status="translated",scope="Upper asymptotic density on N",
                        problem=dict(kind="avoidance_density",shapes=[[0,d,2*d] for d in steps]))
    from .polynomial import translate_sign
    sign = translate_sign(text) if not lexicon else None
    if sign:
        return dict(source_digest=digest(text),lexicon={},statements=[],unresolved=[],
                    problem=sign,status="translated",source=text,scope="Global polynomial sign. N includes zero.")
    from .patterns import translate_progression
    progression = translate_progression(text) if not lexicon else None
    if progression:
        return dict(source_digest=digest(text),lexicon={},statements=[],unresolved=[],
                    problem=progression,status="translated",source=text,
                    scope="Existence of an infinite coloring avoiding the listed differences")
    rows,unresolved,questions = [],[],[]
    offset = 0
    lines = iter(enumerate(text.splitlines(keepends=True),1))
    for number,raw in lines:
        # Preserve the full source span of labeled display mathematics.
        if re.fullmatch(r"[^:]+:\s*\\\[\s*",raw):
            for _,continuation in lines:
                raw += continuation
                if continuation.strip() == r"\]":
                    break
        source = raw.rstrip("\r\n")
        loc = dict(line=number,start=offset,end=offset+len(source),source=source)
        offset += len(raw)
        if not source.strip():
            continue
        if not lexicon and source.rstrip().endswith("?"):
            question = translate_progression(source)
            if question:
                questions.append(dict(loc,problem=question))
                unresolved.append(dict(loc,reason="separate infinite question, review surrounding hypotheses"))
                continue
        label,colon,rest = source.partition(":")
        numbered = re.fullmatch(r"([A-Za-zÀ-ÿ ]+) +[0-9]+(?:[.][0-9]+)*[.:] +(.+)",source.strip())
        if numbered and numbered[1].lower() in ROLES:
            label,colon,rest = numbered[1],":",numbered[2]
        role = ROLES.get(label.strip().lower()) if colon else None
        if role is None and len(text.strip().splitlines())==1:
            role,rest = "goal",source
        if not role:
            unresolved.append(dict(loc,reason="unclassified context"))
            continue
        try:
            if rest.strip().startswith(r"\[") and rest.strip().endswith(r"\]"):
                rest = "$" + " ".join(rest.strip()[2:-2].split()) + "$"
            expr = normalize(rest,lexicon)
            reader = Reader()
            form = reader.read(expr)
            normalized = sentence(*prenex(form))
            rows.append(dict(loc,role=role,formula=expr,normal_form=normalized))
        except (ValueError,RecursionError) as exc:
            unresolved.append(dict(loc,reason=str(exc)[:150]))
    goals = [r["formula"] for r in rows if r["role"]=="goal"]
    axioms = [r["formula"] for r in rows if r["role"]=="axiom"]
    packet = None
    if len(goals)!=1:
        unresolved.append(dict(reason="one explicit conclusion is required"))
    first_claim = next((i for i,r in enumerate(rows) if r["role"]!="axiom"),len(rows))
    if any(r["role"]=="axiom" for r in rows[first_claim:]):
        unresolved.append(dict(reason="late assumption requires explicit scope"))
    if len(goals)==1 and not unresolved:
        candidate = dict(kind=KIND,axioms=axioms,goal=goals[0])
        try:
            parse(candidate)
            reader = Reader()
            for row in rows:
                reader.read(row["formula"])
            packet = candidate
        except (ValueError,RecursionError) as exc:
            unresolved.append(dict(reason=str(exc)[:150]))
    return dict(source_digest=digest(text),lexicon=lexicon,infinite_questions=questions,statements=rows,unresolved=unresolved,
                problem=packet,status="translated" if packet else "needs_review",
                scope="Controlled first-order reading. Lemma lines are proposals only. Review the original meaning.")


def dispatch(data):
    need(type(data) is dict and set(data)-{"lexicon"}=={"text"},"supply text")
    return translate(**data)
