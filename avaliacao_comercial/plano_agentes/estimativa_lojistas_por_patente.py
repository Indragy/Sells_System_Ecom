import math
from statistics import NormalDist
N=NormalDist()
faixas=[("Abaixo de Soldado (<2k)",1,2000),("Soldado",2000,5000),("Lacuna 5-10k",5000,10000),("Cabo",10000,20000),("Lacuna 20-30k",20000,30000),
("3o Sargento",30000,60000),("Lacuna 60-70k",60000,70000),("2o Sargento",70000,100000),("1o Sargento",100000,200000),("Lacuna 200-500k",200000,500000),
("Tenente",500000,1000000),("Capitao",1000000,5000000),("Coronel",5000000,15000000),("Acima de Coronel",15000000,1e12)]
def run(U,med,s):
    cdf=lambda x: N.cdf((math.log(x)-math.log(med))/s)
    out=[]
    tot=0
    for n,a,b in faixas:
        p=cdf(b)-cdf(a)
        # revenue share in band: partial expectation
        def pe(x): return med*math.exp(s*s/2)*N.cdf((math.log(x)-math.log(med)-s*s)/s)
        rev=(pe(b)-pe(a))*U*12
        out.append((n,p,p*U,rev)); tot+=rev
    return out,tot
for U,med,s,lab in [(700000,2500,1.6,"baixo"),(1000000,3000,1.8,"central"),(1300000,3000,1.9,"alto")]:
    out,tot=run(U,med,s)
    print(lab,U,med,s,"GMV/ano R$ bi",round(tot/1e9,1))
    for n,p,c,r in out: print(f"  {n:24s} {p*100:6.2f}% {c:>10,.0f}  GMV {r/1e9:6.1f} bi")
