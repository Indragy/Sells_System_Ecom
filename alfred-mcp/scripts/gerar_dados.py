"""Gera dados fictícios (90 dias) para testar o Alfred MCP."""
import csv, random, datetime as dt
random.seed(42)
FIM = dt.date(2026, 9, 28); DIAS = 90
# sku, nome, categoria, vendas/dia base, estoque, em_transito, custo, preco_venda
P = [
 ("FON-BT-001","Fone Bluetooth TWS Pro","Eletrônicos",9.0,40,0,32.50,89.90),
 ("CAR-USB-C20","Carregador Turbo USB-C 20W","Eletrônicos",12.0,310,0,14.20,39.90),
 ("CAB-USBC-2M","Cabo USB-C 2m Reforçado","Eletrônicos",15.0,120,200,4.80,19.90),
 ("SUP-CEL-MES","Suporte de Celular de Mesa","Acessórios",4.0,95,0,6.10,24.90),
 ("CAP-IP15-TR","Capinha iPhone 15 Transparente","Acessórios",7.5,18,0,2.30,17.90),
 ("PEL-3D-IP15","Película 3D iPhone 15","Acessórios",8.0,260,0,1.10,12.90),
 ("SMW-D20-PRT","Smartwatch D20 Preto","Eletrônicos",3.2,12,30,48.00,129.90),
 ("RING-LED-26","Ring Light 26cm com Tripé","Foto e Vídeo",2.5,44,0,29.90,79.90),
 ("MIC-LAP-DUP","Microfone de Lapela Duplo s/ Fio","Foto e Vídeo",3.8,9,0,38.00,99.90),
 ("HUB-USB-4P","Hub USB 3.0 4 Portas","Informática",1.6,70,0,15.50,44.90),
 ("MOU-SF-SIL","Mouse Sem Fio Silencioso","Informática",5.5,150,0,11.90,34.90),
 ("TEC-MEC-RGB","Teclado Mecânico RGB","Informática",1.2,6,0,79.00,199.90),
 ("LUM-LED-USB","Luminária LED USB Flexível","Casa",0.0,130,0,5.40,19.90),
 ("GAR-TER-500","Garrafa Térmica 500ml Inox","Casa",2.8,58,0,18.70,54.90),
 ("ORG-CAB-KIT","Kit Organizador de Cabos","Acessórios",0.1,210,0,3.20,14.90),
 ("POW-10K-SLM","Power Bank 10.000mAh Slim","Eletrônicos",4.6,22,0,34.00,89.90),
 ("ADP-HDMI-C","Adaptador USB-C para HDMI","Informática",1.9,33,0,21.00,59.90),
 ("CX-SOM-MINI","Caixa de Som Bluetooth Mini","Eletrônicos",3.0,80,0,27.50,69.90),
 ("TRI-FLEX-30","Tripé Flexível 30cm","Foto e Vídeo",0.05,95,0,9.80,29.90),
 ("MOC-NOTE-15","Mochila para Notebook 15.6","Acessórios",1.1,27,0,42.00,119.90),
]
with open("data/estoque.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["sku","nome","categoria","estoque_atual","estoque_em_transito","custo_medio","preco_venda"])
    for s,n,c,_,e,t,cu,pv in P: w.writerow([s,n,c,e,t,f"{cu:.2f}",f"{pv:.2f}"])
pid=100000
with open("data/vendas.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["data","pedido_id","canal","sku","quantidade","preco_unitario"])
    for d in range(DIAS):
        dia=FIM-dt.timedelta(days=DIAS-1-d)
        tend=0.75+0.5*d/DIAS  # vendas crescendo ao longo do período
        for s,_,_,base,_,_,_,pv in P:
            q=max(0,round(random.gauss(base*tend, max(0.3,base*0.35))))
            if base<0.2: q = 1 if random.random()<base else 0
            while q>0:
                pid+=1; qi=min(q, random.choice([1,1,1,2,3])); q-=qi
                canal="mercado_livre" if random.random()<0.6 else "shopee"
                preco=pv if canal=="mercado_livre" else round(pv*0.95,2)
                w.writerow([dia.isoformat(),f"P{pid}",canal,s,qi,f"{preco:.2f}"])
F=[("Shenzhen Import Ltda","vendas@szimport.com.br",25),("Distribuidora Paulista","compras@distpaulista.com.br",7),("TechBR Atacado","atendimento@techbr.com.br",12)]
with open("data/fornecedores.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["fornecedor","contato","sku","preco_unitario","lead_time_dias","pedido_minimo","multiplo"])
    for i,(s,_,_,_,_,_,cu,_) in enumerate(P):
        opts=random.sample(F, 2 if i%3==0 else 1)
        for nome,ct,lt in opts:
            fator={25:0.92,7:1.12,12:1.0}[lt]
            mult=random.choice([1,5,10,10,20,50]) if cu<20 else random.choice([1,2,5])
            w.writerow([nome,ct,s,f"{cu*fator:.2f}",lt,mult*random.choice([1,2,5]),mult])
print("ok")
