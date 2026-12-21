"""An honest open-problem dossier backed by a checked *local* witness."""
import json
from tempfile import TemporaryDirectory
from frontier.harness import invoke


def main():
    g={"vertices":10,"min_degree":3,
       "edges":[[i,(i+1)%5] for i in range(5)]+[[i,i+5] for i in range(5)]
               +[[i+5,(i+2)%5+5] for i in range(5)]}
    claim={"family":"power_two_cycles","scope":{"min_degree":3,"max_order":None,
            "forbidden_induced_path_order":None},"conclusion":"power_of_two_cycle"}
    with TemporaryDirectory() as root:
        a=invoke("RESEARCH START",dict(mission="erdos64",budget=8000,
            question="Does minimum degree at least 3 force a cycle whose length is a power of two in every finite simple graph?",
            literature_claim=claim,tasks=[dict(kind="power_cycle",label="Petersen local control",work=8000,spec=g)]),root)
        b=invoke("RESEARCH STEP",{"mission":"erdos64"},root)
        c=invoke("RESEARCH REPLAY",{"mission":"erdos64","checkpoint":b["checkpoint"]},root)
        assert b["certified"] and c["checks"][0]["status"]=="proved"
        assert b["global_question"]=="open/unassessed"
        print(json.dumps(dict(registration=a,step=b,replay=c),indent=2))

if __name__=="__main__":
    main()
