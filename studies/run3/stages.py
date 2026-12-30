"""Run from the studies repository root after fetch_stages.py. No network access."""
import argparse
import json
import re
from pathlib import Path

import awkward as ak
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import uproot
import yaml

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, default=Path("stage_results"))
parser.add_argument("--require-complete", action="store_true", help="Reject partial stage coverage")
args = parser.parse_args()
out = args.output
out.mkdir(parents=True, exist_ok=True)
cache = Path(yaml.safe_load((Path.home()/"Documents/servicex.yaml").read_text())["cache_path"])
db = {v["title"]: v for v in json.loads((cache/".servicex/db.json").read_text())["_default"].values()}
dids = yaml.safe_load(Path("samples.yaml").read_text())["samples"]["run3"]["daod"]["signal"]
chains = ["jJ160","eTAU40HT","eTAU60HM"]
seeds = ["l1j","l140","l160"]


def files(title):
    entry = db.get(title,{})
    return {Path(p).name: cache/entry["request_id"]/Path(p).name for p in entry.get("file_list",[])}


def read(path):
    with uproot.open(path) as f:
        return f["atlas_xaod_tree"].arrays()


def flags(data, fields):
    bits = np.column_stack([ak.to_numpy(data[k]) for k in fields])
    assert np.isin(bits,[0,1]).all()
    return bits.astype(bool)


delay_rows = []


def count(dsid,S):
    old = files("DAOD_CLEAN_mu_"+dsid)
    joint = files("DAOD_CLEAN_stages_"+dsid)
    menu = files("DAODMenu_"+dsid)
    assert old
    # Each transform uses the same input-file hashes. Deduplicate overlapping files.
    joint = {**menu, **joint}
    if args.require_complete and set(joint) != set(old):
        raise ValueError(f"{dsid} incomplete joint transform, {len(joint)}/{len(old)} files")
    assert joint and set(joint)<=set(old)
    totals = np.zeros((2,5),dtype=int)
    for key,path in old.items():
        d = read(path)
        n = ak.to_numpy(ak.sum((d.pt>30)&(abs(d.eta)<1.4)&(d.lxy>2000)&(d.lxy<3800),axis=1))
        assert n.max()<=2
        h = flags(d,chains)
        full = h.any(axis=1)
        for k in [1,2]:
            totals[k-1,:2] += [(n==k).sum(),full[n==k].sum()]
        if key not in joint:
            continue
        j = read(joint[key])
        if "event" in j.fields:
            for field in ["run","event","pt","eta","lxy"]:
                assert ak.almost_equal(d[field],j[field]), (dsid,field)
            assert np.array_equal(flags(j,chains),h)
        else:
            assert np.array_equal(flags(j,["cleanJ","clean40","clean60"]),h)
        l = flags(j,seeds)
        assert not (h & ~l).any(), dsid
        for k in [1,2]:
            totals[k-1,2:] += [(n==k).sum(),l.any(axis=1)[n==k].sum(),full[n==k].sum()]
        if dsid in ("537850","571254"):
            mask = (d.pt>30)&(abs(d.eta)<1.4)&(d.lxy>2000)&(d.lxy<3800)
            cosh = np.cosh(d.eta)
            momentum = d.pt*cosh
            dt = d.lxy*cosh*(np.hypot(momentum,S)/momentum-1)/299.792458
            time = ak.to_numpy(ak.min(dt[mask][n>0],axis=1))
            for k in [1,2]:
                selected = n[n>0]==k
                for lo,hi in zip([0,10,15,25],[10,15,25,np.inf]):
                    sel = selected & (time>=lo) & (time<hi)
                    delay_rows.append([dsid,k,lo,hi,sel.sum(),l.any(1)[n>0][sel].sum(),full[n>0][sel].sum()])
    return totals


rows = []
for did in dids:
    dsid = did.split(".")[1]
    if dsid=="537567":
        continue  # no CLEANllp menu
    H,S,ct = map(int,re.search(r"mH(\d+)_mS(\d+)_ct(\d+)",did).groups())
    totals = count(dsid,S)
    for k,vals in zip([1,2,0],[*totals,totals.sum(axis=0)]):
        rows.append([dsid,H,S,ct,k,*vals])
counts = ["fid","passed","checked","seeded","accepted"]
df = pd.DataFrame(rows,columns=["dsid","H","S","ct","n",*counts]).sort_values(["H","S","ct","n"])
assert df.loc[df.n==0,["fid","passed"]].sum().tolist()==[505073,282218]
for k in [1,2,0]:
    df.loc[len(df)] = ["Pooled",0,0,0,k,*df[df.n==k][counts].sum()]
for key,num,den in [("full","passed","fid"),("L1","seeded","checked"),("HLT","accepted","seeded")]:
    p = df[num]/df[den]
    df[key] = p*100
    df[key+"_se"] = 100*np.sqrt(p*(1-p)/df[den])
df["two_pct"] = 100*df.dsid.map(df[df.n==2].set_index("dsid").fid)/df.dsid.map(df[df.n==0].set_index("dsid").fid)
df["matched_full"] = 100*df.accepted/df.checked
assert np.allclose(df.matched_full,df.L1*df.HLT/100)
df.to_csv(out/"stages.csv", index=False, float_format="%.6f")
print(df[["dsid","n","fid","checked","seeded","accepted","full","L1","HLT","two_pct"]].round(2).to_string(index=False))

# Exact symmetric decomposition of the full efficiency change at fixed masses.
parts = []
for (H,S), group in df[df.H>0].groupby(["H","S"]):
    if group.ct.nunique()!=2:
        continue
    a,b = [t.set_index("n") for _,t in group.groupby("ct")]
    w = (a.two_pct[0]+b.two_pct[0])/200
    mix = (a.two_pct[0]-b.two_pct[0])/100*(a.full[2]-a.full[1]+b.full[2]-b.full[1])/2
    one = (1-w)*(a.full[1]-b.full[1])
    two = w*(a.full[2]-b.full[2])
    drop = a.full[0]-b.full[0]
    assert np.isclose(drop,mix+one+two)
    parts.append(dict(H=H,S=S,total_pp=drop,mix_pp=mix,one_pp=one,two_pp=two,
                      mix_percent=100*mix/drop))
pd.DataFrame(parts).to_csv(out/"composition.csv",index=False,float_format="%.5f")

sets = {n:df[(df.n==n)&(df.H>0)].reset_index(drop=True) for n in (0,1,2)}
labels = [f"{r.H} / {r.S}     {r.ct}" for r in sets[0].itertuples()]
plt.rcParams.update({"font.size":12,"axes.spines.top":False,"axes.spines.right":False,
                     "axes.spines.left":False,"axes.edgecolor":"#8f9ca5","text.color":"#16344a",
                     "axes.labelcolor":"#16344a","ytick.color":"#16344a","xtick.color":"#16344a"})
fig,axes = plt.subplots(1,3,figsize=(11,6.3),sharey=True)
fig.subplots_adjust(left=.21,right=.985,bottom=.115,top=.82,wspace=.11)
y = np.arange(len(labels))
for ax,title,key in zip(axes,["Full chain OR","L1 OR","HLT OR given L1"],["full","L1","HLT"]):
    ax.set(xlim=(0,103),ylim=(len(y)-.5,-.5),xticks=[0,25,50,75,100])
    ax.set_title(title,weight="bold",pad=10)
    ax.set_yticks(y,labels)
    ax.grid(axis="x",color="#dce3e8",lw=.7)
    ax.tick_params(axis="y",length=0,pad=12)
    for k in range(0,len(y),2):
        ax.axhspan(k-.5,k+.5,color="#f0f4f7",zorder=-3)
    ax.hlines(y,sets[1][key],sets[2][key],color="#93a4b3",lw=1.5,zorder=1)
    for n,c,m in [(1,"#00669D","o"),(2,"#C4440D","s")]:
        t=sets[n]
        ax.errorbar(t[key],y,xerr=t[key+"_se"],fmt=m,color=c,ms=5,capsize=3,
                    label=f"{n} fiducial LLP"+("s" if n==2 else ""),zorder=3)
fig.text(.02,.844,r"$m_H / m_S$     $c\tau$",weight="bold")
fig.text(.02,.933,"Run 3   /   CalRatio CLEANllp",weight="bold",fontsize=16)
fig.legend(*axes[0].get_legend_handles_labels(),ncol=2,loc="upper right",frameon=False,
           bbox_to_anchor=(.98,.985))
fig.text(.02,.035,"Masses in GeV, cτ in mm",fontsize=10)
fig.text(.6,.025,"Event efficiency [%]",ha="center")
for ext in ["pdf","png"]:
    fig.savefig(out/f"run3-stages.{ext}",dpi=180)
plt.close(fig)

delay = pd.DataFrame(delay_rows,columns=["dsid","n","low","high","checked","seeded","accepted"])
delay = delay.groupby(["dsid","n","low","high"],as_index=False).sum()
delay["L1"] = delay.seeded/delay.checked*100
delay["HLT"] = delay.accepted/delay.seeded*100
delay.to_csv(out/"stage_delay.csv",index=False,float_format="%.4f")

def table(k):
    title = {0:"At least one fiducial LLP",1:"Exactly one fiducial LLP",2:"Exactly two fiducial LLPs"}[k]
    lines = [r"\begin{table}[!htbp]\centering\small",
             r"\caption{"+title+r". Efficiencies are percentages.}\label{tab:stage"+str(k)+"}",
             r"\setlength{\tabcolsep}{3.4pt}\begin{tabular}{rrr|rr|rrrrrr}\hline",
             r"$m_H$ & $m_S$ & $c\tau$ & Fid. & Full & Checked & L1 pass & HLT pass & L1 & HLT$\mid$L1 & Matched \\ \hline"]
    t=df[df.n==k]
    t.to_csv(out/f"table_{k}.csv",index=False,float_format="%.4f")
    for row in t.itertuples():
        prefix = f"{row.H} & {row.S} & {row.ct}" if row.H else r"\hline\multicolumn{3}{l|}{Pooled}"
        lines.append(prefix+f" & {row.fid:,} & {row.full:.2f} & {row.checked:,} & {row.seeded:,} & {row.accepted:,} & {row.L1:.2f} & {row.HLT:.2f} & {row.matched_full:.2f} "+r"\\")
    lines.append(r"\hline\end{tabular}\end{table}")
    return "\n".join(lines)

for k in [0,1,2]:
    (out/f"run3-table-{k}.tex").write_text(table(k)+"\n")

fig,axes=plt.subplots(1,2,figsize=(10,3.8),sharey=True)
fig.subplots_adjust(left=.09,right=.985,top=.76,bottom=.24,wspace=.12)
for ax,key,title in zip(axes,["L1","HLT"],["L1 OR","HLT OR given L1"]):
    for n,color,marker in [(1,"#00669D","o"),(2,"#C4440D","s")]:
        t = delay[(delay.dsid=="537850")&(delay.n==n)]
        den = t.checked if key=="L1" else t.seeded
        p = t[key]/100
        # Wilson interval with z=1. The last two-LLP HLT bin has only six seeds.
        mid = (p+.5/den)/(1+1/den)
        half = np.sqrt(p*(1-p)/den+.25/den**2)/(1+1/den)
        ax.errorbar(np.arange(4)+(n-1.5)*.07,p*100,
                    yerr=100*np.array([p-mid+half,mid+half-p]),fmt=marker+"-",
                    color=color,ms=6,lw=1.7,capsize=4,label=f"{n} fiducial LLP"+("s" if n==2 else ""))
    ax.set(ylim=(0,105),xlim=(-.35,3.35),xticks=range(4),xticklabels=["0–10","10–15","15–25","≥25"])
    ax.set_title(title,weight="bold")
    ax.grid(axis="y",color="#dce3e8")
axes[0].set_ylabel("Event efficiency [%]")
fig.text(.025,.92,"1000 / 475 GeV     •     cτ = 6039 mm",weight="bold",fontsize=14)
fig.legend(*axes[0].get_legend_handles_labels(),loc="upper right",ncol=2,frameon=False)
fig.text(.54,.05,"Earliest estimated fiducial LLP delay [ns]",ha="center")
for ext in ["pdf","png"]:
    fig.savefig(out/f"run3-stage-delay.{ext}",dpi=180)
plt.close(fig)
