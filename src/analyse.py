import sqlite3, pandas as pd, json
con=sqlite3.connect(":memory:")
pd.read_csv("data/raw/claims_raw.csv").to_sql("claims_raw",con,index=False)
pd.read_csv("data/raw/policies_raw.csv").to_sql("policies_raw",con,index=False)
con.executescript(open("sql/clean.sql").read())
raw=con.execute("select count(*) from claims_raw").fetchone()[0]
cl=pd.read_sql("select * from claims",con,parse_dates=["loss_date","report_date"])
po=pd.read_sql("select * from policies",con)
log={"raw_rows":raw,"clean_rows":len(cl),"removed":raw-len(cl)}
d=cl.merge(po,left_on=["policy_id","policy_year"],right_on=["policy_id","year"],how="left")
def freq_sev(by):
    e=po.groupby(by).exposure.sum()
    g=d.groupby(by).amount.agg(claims="count",avg="mean",total="sum")
    g["exposure"]=e; g["freq"]=g.claims/g.exposure*100
    g["cost_per_policy"]=g.total/g.exposure
    return g.round(2)
yr=freq_sev("year"); reg=freq_sev("region"); age=freq_sev("age_band"); typ=d.groupby("claim_type").amount.agg(claims="count",avg="mean",total="sum").round(0)
d["m"]=d.loss_date.dt.month
mon=d.groupby("m").size()/d.groupby("m").size().mean()
dub=d[d.region=="Dublin"].groupby(["year","claim_type"]).size().unstack().fillna(0)
tot=d.amount.sum()
print(log);print(yr);print(reg);print(age);print(typ);print(mon.round(2).tolist());print(dub)
print("share of cost by type",(typ.total/typ.total.sum()).round(3).to_dict())
out={"log":log,"year":yr.reset_index().to_dict("list"),"region":reg.reset_index().to_dict("list"),
"age":age.reset_index().to_dict("list"),"type":typ.reset_index().to_dict("list"),"season":mon.round(3).tolist(),"total":round(tot)}
json.dump(out,open("data/processed/results.json","w"))
d.to_csv("data/processed/claims_clean.csv",index=False)
po.to_csv("data/processed/policies_clean.csv",index=False)
