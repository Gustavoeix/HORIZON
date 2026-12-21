"""Independent oracle checks for the guarded recursive program fragment."""
from itertools import product
import json

from logos.guarded_recursion import compile_recursive, synthesize_recursive


def report():
    fixtures=executions=large=refinements=0
    for scale, bias, increment in product(range(1,6),range(4),range(1,6)):
        d={"dimension":3,"output":2,"branches":[
            {"guard":["any","pos","any"],
             "matrix":[[0,1,0,0],[-1,0,1,0],[increment,0,0,1]]},
            {"guard":["pos","zero","any"],
             "matrix":[[-1,1,0,0],[bias,scale,0,0],[0,0,0,1]]},
        ]}
        result=synthesize_recursive(d)
        assert result["audit"]["correctness"]=="proved", (d,result)
        run,predict=compile_recursive(d,result["certificate"])
        for n,j,r in [(0,1,3),(4,5,2),(12,7,19),(20,0,0),(30,4,6)]:
            expected=r+increment*(j+scale*n*(n+1)//2+bias*n)
            assert run([n,j,r])["value"]==expected
            assert predict([n,j,r])==expected
            executions+=1
        n=10**15+fixtures
        expected=19+increment*(7+scale*n*(n+1)//2+bias*n)
        assert predict([n,7,19])==expected
        large+=1
        fixtures+=1
        refinements+=sum("witness" in c for c in result["refinements"])
    return dict(fixtures=fixtures, independently_checked_executions=executions,
                large_output_identities=large, counterexample_refinements=refinements,
                scope="guarded affine recursion with quadratic postconditions")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True))
