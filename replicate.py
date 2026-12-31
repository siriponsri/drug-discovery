"""Offline verification and sensitivity supplement. No medical data or market estimation."""
from collections import Counter
from decimal import Decimal
from pathlib import Path
import csv
import hashlib
import itertools
import json
import platform
import random
from oracle import reference
from study import digest, numerator, sources, calculate

out=Path("evidence")
plan=json.loads((out/"dossier.json").read_text(encoding="utf8"))["plan"]
snapshot=plan["spec"]["snapshot"]
assert plan["hash"]==digest(plan["spec"])==plan["approval"]["hash"]
result=calculate(snapshot)
assert result==plan["result"] and digest(result)==plan["resultHash"]
assert result["by_day"]==reference()

def lead(row):
    return "".join(x["id"] for x in row if x["score"]==row[0]["score"])

def w(scores):
    return "".join(k for k,n in zip("ABC",scores) if n==max(scores))

transitions={}
for day,row in enumerate(result["sweep"]):
    if day==0 or lead(row)!=lead(result["sweep"][day-1]):
        transitions[day]=lead(row)
with (out/"daily.csv").open("w",newline="") as f:
    csvout=csv.writer(f)
    csvout.writerow(["days","sole_A","sole_B","sole_C","tie","saved_weight_leaders"])
    for d,counts in enumerate(result["by_day"]):
        csvout.writerow([d,*counts,lead(result["sweep"][d])])

# A paired deterministic design controls for priorities. It is not a random sample.
paired=Counter()
for f,r in itertools.product(range(51),repeat=2):
    pair=tuple(w([numerator(row,d,f,r) for row in sources()]) for d in (12,32))
    paired[" to ".join(pair)]+=1

# Perturb all option inputs, independently of the 3 fixed example memos.
rng=random.Random(20261231)
matches,changes=0,0
for _ in range(10000):
    opts=[dict(fit=rng.randrange(101),readiness=rng.randrange(101),days=rng.randrange(41)) for i in range(3)]
    f,r=rng.randrange(51),rng.randrange(51)
    pair=[]
    for d in (12,32):
        candidate=[numerator(x,d,f,r) for x in opts]
        separate=[Decimal(x["fit"])*Decimal(f)/100+Decimal(x["readiness"])*Decimal(r)/100+
          max(Decimal(0),1-max(0,x["days"]-d)*Decimal("0.05"))*(100-f-r) for x in opts]
        assert separate==[Decimal(a)/100 for a in candidate]
        matches+=len(candidate)
        pair.append(w(candidate))
    changes+=pair[0]!=pair[1]

report=dict(python=platform.python_version(),method="synthetic verification",gridRows=41,
    seed=20261231,portfolios=10000,scoreChecks=matches,changedLeaderSets=changes,
    transitions=transitions,paired=paired,totals=result["totals"],digest=plan["resultHash"])
print(json.dumps(report,indent=2))
(out/"replication.json").write_text(json.dumps(report,indent=2),encoding="utf8")
