"""Synthetic motor-insurance data with realistic patterns and deliberate dirt."""
import numpy as np, pandas as pd
rng = np.random.default_rng(42)
regions = {"Dublin":1.25,"Cork":0.95,"Galway":0.9,"Limerick":1.0,"Rural":0.8}
ages = {"18-24":2.0,"25-39":1.0,"40-59":0.8,"60+":0.9}
vehs = {"Hatchback":1.0,"SUV":1.1,"Van":1.2,"Sports":1.5}
MP=np.array([1.3,1.1,.9,.8,.8,.8,.8,.8,.9,1.1,1.2,1.4]);MP=MP/MP.sum()
rows=[]
pid=0
for _ in range(12000):
    pid+=1
    r=rng.choice(list(regions),p=[.3,.2,.1,.1,.3]); a=rng.choice(list(ages),p=[.1,.3,.4,.2]); v=rng.choice(list(vehs),p=[.5,.3,.12,.08])
    for y in range(2021,2026):
        if rng.random()<0.12: continue
        rows.append((f"P{pid:05d}",y,r,a,v,round(rng.uniform(.5,1),2) if rng.random()<.1 else 1.0))
pol=pd.DataFrame(rows,columns=["policy_id","year","region","age_band","vehicle_type","exposure"])
types=["Collision","Theft","Windscreen","Injury","Weather"]
base_sev={"Collision":3800,"Theft":4200,"Windscreen":320,"Injury":14000,"Weather":1500}
cl=[]
for p in pol.itertuples():
    f=.085*regions[p.region]*ages[p.age_band]*vehs[p.vehicle_type]*p.exposure*(1+.03*(p.year-2021))
    for _ in range(rng.poisson(f)):
        w=np.array([.5,.12,.2,.06,.12])
        if p.region=="Dublin" and p.year>=2024: w=np.array([.45,.22,.18,.05,.10])  # theft spike
        t=rng.choice(types,p=w/w.sum())
        m=rng.choice(range(1,13),p=MP)
        d=pd.Timestamp(p.year,m,int(rng.integers(1,28)))
        amt=rng.lognormal(np.log(base_sev[t]),.6)*1.07**(p.year-2021)
        cl.append((p.policy_id,p.year,t,d,d+pd.Timedelta(days=int(rng.integers(0,20))),round(amt,2)))
c=pd.DataFrame(cl,columns=["policy_id","policy_year","claim_type","loss_date","report_date","claim_amount"])
c.insert(0,"claim_id",[f"C{i:06d}" for i in range(len(c))])
# --- inject dirt ---
n=len(c)
c["claim_amount"]=c["claim_amount"].astype(object)
i=rng.choice(n,int(.03*n),replace=False); c.loc[i,"claim_amount"]=c.loc[i,"claim_amount"].map(lambda x:f"€{x:,.2f}")
c.loc[rng.choice(n,int(.02*n),replace=False),"claim_amount"]=None
c.loc[rng.choice(n,int(.01*n),replace=False),"claim_amount"]=0
c.loc[rng.choice(n,int(.01*n),replace=False),"report_date"]=pd.Timestamp("2019-01-01")
c=pd.concat([c,c.sample(int(.015*n),random_state=1)])
for df,col in [(c,"claim_type")]:
    k=rng.random(len(df))<.1; df.loc[k,col]=df.loc[k,col].str.upper()
k=rng.random(len(pol))<.08; pol.loc[k,"region"]=" "+pol.loc[k,"region"].str.lower()+" "
c.to_csv("data/raw/claims_raw.csv",index=False); pol.to_csv("data/raw/policies_raw.csv",index=False)
print(len(pol),"policy-years;",len(c),"raw claim rows")
