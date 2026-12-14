# Recalcula margens_por_patente.csv. Uso: python calculo_margens.py margens_por_patente.csv
import csv, json, sys
# ---------- DADOS (fontes no .md) ----------
FAIXAS = [(180e3,.04,0),(360e3,.073,5940),(720e3,.095,13860),(1.8e6,.107,22500),(3.6e6,.143,87300),(4.8e6,.19,378000)]
def simples_ef(rbt12):
    for teto,nom,ded in FAIXAS:
        if rbt12<=teto: return (rbt12*nom-ded)/rbt12
    return None
# taxas de canal (% do preço) em função do ticket
def ml(t):   # clássico 13% (HIP no intervalo 10-14% DADO) + frete vendedor por tabela 0,3 kg
    frete = 7.75 if t<79 else 20.0   # 7,75 DADO (terceiros) ; 20 HIPÓTESE p/ >=79 e ~1 kg
    if t<49: frete=6.85
    return .13 + frete/t
def shopee(t):
    if t<80: return .20+4.5/t
    if t<100: return .14+16/t
    if t<200: return .14+20/t
    return .14+26/t
def amazon(t): return .13 + .10      # 13% (DADO intervalo 10-15%) + 10% frete/DBA HIPÓTESE
def magalu(t): return .16 + 5/t + .08 # 16% (DADO intervalo 10-20%) + R$5/item (DADO teto 3-5) + 8% frete HIP
def propria(t):
    gw = .6*.0449 + .4*.0099           # Mercado Pago 14 d e Pix (DADO)
    return gw + .01 + .08               # +1% plataforma HIP, +8% frete subsidiado HIP
P = [ # nome, min, max, mix(ml,shopee,amz,mag,propria), ticket, midia, fixo_pct
 ("Soldado de e-commerce",2e3,5e3,(.40,.50,0,0,.10),60,.03,None,300),
 ("Cabo do e-commerce",10e3,20e3,(.45,.40,.05,0,.10),75,.04,None,1200),
 ("3º Sargento de armazém",30e3,60e3,(.45,.30,.10,.05,.10),75,.05,.10,None),
 ("2º Sargento de marketplace",70e3,100e3,(.45,.25,.10,.05,.15),75,.05,.10,None),
 ("1º Sargento de e-commerce",100e3,200e3,(.40,.25,.10,.05,.20),75,.06,.10,None),
 ("Tenente",500e3,1e6,(.35,.15,.15,.05,.30),150,.08,.08,None),
 ("Capitão",1e6,5e6,(.30,.10,.15,.05,.40),150,.08,.07,None),
 ("Coronel",5e6,15e6,(.25,.10,.15,.05,.45),150,.08,.06,None),
]
CMV=.50; DEV=.03; ICMS_NET=.10
CMVP={"Tenente":.40,"Capitão":.38,"Coronel":.36}
def calc(nome,fat,mix,t,midia,fixo_pct,fixo_abs,cmv=None):
    if cmv is None: cmv=CMVP.get(nome,.45)
    rbt=fat*12; s=simples_ef(rbt); regime=""; ded=0; irpj=0
    if s is not None:
        regime=f"Simples {s*100:.2f}%"; ded=s
    else:
        if rbt<=78e6:
            regime="Lucro Presumido"
            ded=.0365+ICMS_NET
            irpj=.012+.0108+max(0,(.08*fat-20e3)*.10)/fat
        else:
            regime="Lucro Real"
            ded=.0925*(1-cmv)+ICMS_NET
    canais=[ml(t),shopee(t),amazon(t),magalu(t),propria(t)]
    canal=sum(m*c for m,c in zip(mix,canais))
    bruta=1-ded-cmv
    contrib=bruta-canal-DEV-midia
    fixo = fixo_pct if fixo_pct is not None else fixo_abs/fat
    lair=contrib-fixo
    if regime=="Lucro Real": irpj=max(0,lair)*.34
    liq=lair-irpj
    return dict(regime=regime,ded=ded,canal=canal,bruta=bruta,contrib=contrib,fixo=fixo,irpj=irpj,liq=liq)
out=[]
for nome,mn,mx,mix,t,midia,fp,fa in P:
    mid=(mn+mx)/2 if nome not in("Tenente","Capitão","Coronel") else {"Tenente":750e3,"Capitão":3e6,"Coronel":10e6}[nome]
    r={k:calc(nome,f,mix,t,midia,fp,fa) for k,f in (("min",mn),("mid",mid),("max",mx))}
    out.append((nome,mn,mx,mid,r))
    m=r["mid"]
    print(f"{nome:28s} mid={mid:>10,.0f} {m['regime']:22s} imp={m['ded']*100:5.2f} canal={m['canal']*100:5.2f} bruta={m['bruta']*100:5.1f} contrib={m['contrib']*100:5.1f} fixo={m['fixo']*100:4.1f} ir={m['irpj']*100:4.2f} liq={m['liq']*100:5.1f} | liq min {r['min']['liq']*100:5.1f} max {r['max']['liq']*100:5.1f} | {r['min']['regime']} -> {r['max']['regime']}")
# sensibilidade CMV
print("\nSensibilidade CMV 35/50/55% (margem líquida no ponto médio):")
for nome,mn,mx,mid,r in out:
    p=[x for x in P if x[0]==nome][0]
    a=calc(nome,mid,p[3],p[4],p[5],p[6],p[7],cmv=.35)['liq']; c=calc(nome,mid,p[3],p[4],p[5],p[6],p[7],cmv=.50)['liq']; b=calc(nome,mid,p[3],p[4],p[5],p[6],p[7],cmv=.55)['liq']
    print(f"{nome:28s} CMV35 {a*100:5.1f} CMV50 {c*100:5.1f} CMV55 {b*100:5.1f}")
print("\ncanais @60/75/150:")
for t in (60,75,150): print(t,[round(f(t)*100,1) for f in (ml,shopee,amazon,magalu,propria)])
print("\nSimples efetivo por limite:")
for v in (2e3,5e3,10e3,15e3,20e3,30e3,45e3,60e3,70e3,85e3,100e3,150e3,200e3,300e3,400e3):
    s=simples_ef(v*12); print(v, v*12, None if s is None else round(s*100,3))
w=csv.writer(open(sys.argv[1],"w",newline=""))
w.writerow(["patente","faturamento_min","faturamento_max","margem_bruta_pct","margem_contribuicao_pct","margem_liquida_pct","origem","fonte"])
for nome,mn,mx,mid,r in out:
    m=r["mid"]
    w.writerow([nome,int(mn),int(mx),round(m['bruta']*100,1),round(m['contrib']*100,1),round(m['liq']*100,1),
      "HIPOTESE calculada com DADOS (ponto médio R$ %s/mês; %s; CMV %d%%)"%(f"{mid:,.0f}".replace(",","."),m['regime'],round(CMVP.get(nome,.45)*100)),
      "financeiro_margens_e_unit_economics.md seção 1; Simples Anexo I LC 123/2006 red. LC 155/2016; tarifas ML/Shopee/Amazon/Magalu e Mercado Pago via busca em 14/12/2026"])
