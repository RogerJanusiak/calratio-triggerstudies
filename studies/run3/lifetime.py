"""Run 3 CalRatio lifetime study. Read existing ServiceX results only."""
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

root = Path(__file__).resolve().parents[2] if Path(__file__).resolve().parent.name == "run3" else Path.cwd()
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--config", type=Path, default=Path.home() / "Documents/servicex.yaml")
parser.add_argument("--output", type=Path, default=Path("lifetime_results"))
args = parser.parse_args()
cache = Path(yaml.safe_load(args.config.read_text())["cache_path"]).expanduser()
db = {x["title"]: x for x in json.loads((cache / ".servicex/db.json").read_text())["_default"].values()}
datasets = yaml.safe_load((root / "samples.yaml").read_text())["samples"]["run3"]["daod"]["signal"]
chains = ["jJ160", "eTAU40HT", "eTAU60HM"]


def read(title, columns=None):
    entry = db[title]
    paths = sorted((cache / entry["request_id"]).glob("*.root*"))
    assert len(paths) == len(entry["file_list"]) > 0, title
    return uproot.concatenate({p: "atlas_xaod_tree" for p in paths}, expressions=columns)


def fid(pt, eta, r):
    return (pt > 30) & (abs(eta) < 1.4) & (r > 2000) & (r < 3800)


def study(name, d):
    h, m, ct = map(int, re.findall(r"\d+", name))
    assert ak.all(ak.num(d.pt) == 2)
    pt, eta, r = [ak.to_numpy(d[k]).astype(float) for k in ("pt", "eta", "lxy")]
    f = fid(pt, eta, r)
    n = f.sum(1)
    passed = np.logical_or.reduce([ak.to_numpy(d[k]) == 1 for k in chains])
    # Straight flight from the origin. Delay relative to a light ray at the vertex.
    p = pt * np.cosh(eta)
    delay = r * np.cosh(eta) * (np.hypot(p, m) / p - 1) / 299.792458
    proper = r * m / pt
    one = n == 1
    y = passed[one]
    a, b = proper[one][f[one]], proper[one][~f[one]]
    row = dict(sample=name, H=h, S=m, ct=ct, total=len(d), fid=sum(n>0),
               hits=sum(passed[n>0]), acceptance=np.mean(n>0), efficiency=passed[n>0].mean(),
               joint=np.mean((n>0) & passed), two=np.mean(n[n>0]==2),
               eff_one=y.mean(), eff_two=passed[n==2].mean(), mean_pt=pt[f].mean(),
               mean_r=r[f].mean(), median_delay=np.median(delay[f]),
               mean_proper=proper.mean(), mu=np.mean(ak.to_numpy(d.mu)[n>0]))
    # Independent AOD reprocessing, jJ160 chain only. Never join to DAOD by row.
    z = read("Run3_baseline_" + name, ["llp_pt", "llp_eta", "llp_Lxy",
                                      "L1_jJ160", "base_bit", "clean_bit"])
    z = z[ak.any(fid(z.llp_pt, z.llp_eta, z.llp_Lxy), axis=1)]
    row["aod_fid"] = len(z)
    for k in ["L1_jJ160", "base_bit", "clean_bit"]:
        assert ak.all((z[k]==0) | (z[k]==1))
        row[k] = float(ak.mean(z[k]))
    row["clean_given_seed"] = float(ak.mean(z.clean_bit[z.L1_jJ160==1]))
    row["base_given_seed"] = float(ak.mean(z.base_bit[z.L1_jJ160==1]))
    frames = []
    for label, x, edges in [
        ("radius", r[one][f[one]], np.arange(2000,3801,150)),
        ("delay", delay[one][f[one]], [0,1,2,3,4,5,6,8,10,12,15,20,25,35,50,np.inf]),
        ("partner", r[one][~f[one]], [0,1000,2000,3800,5000,8000,np.inf])]:
        counts = np.histogram(x, edges)[0]
        hits = np.histogram(x[y], edges)[0]
        frames.append(pd.DataFrame(dict(sample=name, variable=label, low=edges[:-1],
                                        high=edges[1:], events=counts, passed=hits)))
    # Compare the OR and a single L1 seed on their own event populations.
    for source, mask, times, radii, bits in [
        ("DAOD OR", f, delay, r, passed),
        ("AOD L1", None, None, None, None),
    ]:
        if source == "AOD L1":
            q, e, radii = [ak.to_numpy(z[k]).astype(float)
                           for k in ("llp_pt", "llp_eta", "llp_Lxy")]
            mask = fid(q, e, radii)
            times = radii*np.cosh(e)*(np.hypot(q*np.cosh(e), m)/(q*np.cosh(e))-1)/299.792458
            bits = ak.to_numpy(z.L1_jJ160)==1
        single = mask.sum(1)==1
        selected = mask & single[:,None]
        for lo, hi in [(2000,2600),(2600,3200),(3200,3800)]:
            keep = (radii[selected]>=lo) & (radii[selected]<hi)
            x = times[selected][keep]
            edges = [0,5,10,15,20,25,35,np.inf]
            frames.append(pd.DataFrame(dict(sample=name,variable=f"{source} {lo}-{hi}",
                low=edges[:-1], high=edges[1:], events=np.histogram(x,edges)[0],
                passed=np.histogram(x[bits[single][keep]],edges)[0])))
    if (h,m) in [(600,150),(1000,275)]:
        short = 1840 if h == 600 else 2399
        # Reverse lifetime reweighting avoids extrapolating a sparse long tail.
        # Constant factors cancel in each normalized mean.
        w = np.exp(proper * (1/ct - 1/short))
        row["rw_short"] = np.average(passed[n>0], weights=w.prod(1)[n>0])
        wa, wb = np.exp(np.array([a,b]) * (1/ct - 1/short))
        u, v, both = [np.average(y, weights=t) for t in (wa, wb, wa*wb)]
        row["rw_one"] = both
        row["fid_shift"] = (u-y.mean()+both-v)/2
        row["partner_shift"] = (v-y.mean()+both-u)/2
    return row, pd.concat(frames)


rows, bins = [], []
for did in datasets:
    sample = "mH" + did.split("_mH")[1].split(".")[0]
    data = read("DAOD_CLEAN_mu_" + did.split(".")[1])
    if any(ak.any(data[k]<0) for k in chains):
        print("Missing chain, skipping", sample)
        continue
    result, frame = study(sample, data)
    rows.append(result)
    bins.append(frame)
df = pd.DataFrame(rows).sort_values("ct")
hist = pd.concat(bins, ignore_index=True)
out = args.output
out.mkdir(exist_ok=True)
df.to_csv(out/"samples.csv", index=False)
hist.to_csv(out/"bins.csv", index=False)

plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,
                     "axes.edgecolor":"#9FAFB9","text.color":"#173248","axes.labelcolor":"#173248",
                     "xtick.color":"#354E60","ytick.color":"#354E60","legend.frameon":False})
blue, orange, green = "#1467A0", "#C44C18", "#008576"


def page(title, subtitle):
    fig, ax = plt.subplots(2,2,figsize=(11,7.6))
    fig.subplots_adjust(left=.09,right=.97,bottom=.14,top=.81,wspace=.22,hspace=.49)
    fig.text(.055,.932,title,fontsize=20,weight="bold")
    fig.text(.055,.88,subtitle,fontsize=12)
    for a in ax.flat:
        a.grid(axis="y",color="#DFE7EB")
        a.set_axisbelow(True)
    return fig,ax


def save(fig,name,note):
    fig.text(.055,.026,note,fontsize=10)
    for ext in ["png","pdf"]:
        fig.savefig(out/f"{name}.{ext}",dpi=180)
    plt.close(fig)


def curve(ax,x,t,color,label,marker):
    y=t.passed/t.events
    ax.errorbar(x,100*y,100*np.sqrt(y*(1-y)/t.events),color=color,marker=marker,
                lw=1.8,ms=4,capsize=2,label=label)


fig,axes=page("How much does lifetime change the efficiency?",
              "Run 3  /  DAOD LLP1     •     Same masses within each column     •     Three CLEANllp chains combined")
for j,h in enumerate([600,1000]):
    pair=df[df.H==h].query("ct < 5000")
    ax=axes[0,j]
    ax.set_title(f"Parent {h} GeV   /   LLP {pair.S.iloc[0]} GeV",weight="bold")
    x=np.arange(3)
    for i,(_,s) in enumerate(pair.iterrows()):
        label=f"cτ = {s.ct/1000:g} m"
        color=[blue,orange][i]
        bars=ax.bar(x+(i-.5)*.36,100*np.array([s.acceptance,s.efficiency,s.joint]),
                    .34,label=label,color=color)
        ax.bar_label(bars,fmt="%.1f",padding=2,fontsize=10)
        t=hist[(hist['sample']==s['sample'])&(hist.variable=="radius")]
        curve(axes[1,j],(t.low+t.high)/2000,t,color,label,["o","s"][i])
    ax.set(xticks=x,xticklabels=["Fiducial / all","Pass / fiducial","Both / all"],ylim=(0,82))
    ax.legend(loc="upper left",ncol=2,fontsize=10)
    axes[1,j].set(title="Exactly one fiducial LLP",ylim=(0,90),xlim=(2,3.8),
                  xlabel="Transverse decay radius [m]")
axes[0,0].set_ylabel("Event fraction [%]")
axes[1,0].set_ylabel("Event efficiency [%]")
save(fig,"fixed_mass","Fiducial LLP   •   pT > 30 GeV, |η| < 1.4 and 2.0 < Lxy < 3.8 m.     Error bars show ±1 statistical standard error.")

fig,axes=page("Slower LLPs have lower trigger efficiency at similar radii",
              "Run 3  /  Exactly one fiducial LLP     •     Colours show its transverse decay radius")
for j,ct in enumerate([6039,7700]):
    s=df[df.ct==ct].iloc[0]
    for i,source in enumerate(["AOD L1","DAOD OR"]):
        ax=axes[i,j]
        for lo,color,marker in zip([2000,2600,3200],[blue,green,orange],["o","s","^"]):
            t=hist[(hist['sample']==s['sample'])&(hist.variable==f"{source} {lo}-{lo+600}")]
            curve(ax,np.arange(7),t,color,f"{lo/1000:g}–{(lo+600)/1000:g} m",marker)
        ax.set(ylim=(0,106 if i==0 else 80),xticks=np.arange(7),
               xticklabels=["0–5","5–10","10–15","15–20","20–25","25–35","35+"])
        ax.tick_params(axis="x",labelsize=9)
        if i==0:
            ax.set_title(f"{s.H} / {s.S} GeV     •     cτ = {ct/1000:g} m",weight="bold")
            ax.legend(loc="lower left",fontsize=9,ncol=3,columnspacing=1)
        else:
            ax.set_xlabel("Estimated flight delay [ns]")
axes[0,0].set_ylabel("AOD   •   L1 jJ160 [%]")
axes[1,0].set_ylabel("DAOD   •   CLEANllp OR [%]")
save(fig,"delay","Truth flight delay relative to light, not measured jet time. Separate AOD and DAOD samples. Bars show ±1 statistical SE.")

fig,axes=plt.subplots(1,4,figsize=(12,7),sharey=True,
                      gridspec_kw={"width_ratios":[1.4,1.2,1.1,1.15]})
fig.subplots_adjust(left=.18,right=.97,top=.775,bottom=.115,wspace=.24)
fig.text(.04,.93,"The longest lifetimes also sample different kinematics",fontsize=19,weight="bold")
fig.text(.04,.87,"Run 3   /   Rows ordered by mean proper decay length   •   Each event has at least one fiducial LLP",fontsize=12)
for ax,col,title,cap,color in zip(axes,["efficiency","median_delay","L1_jJ160","clean_given_seed"],
        ["DAOD\nCLEANllp OR [%]","Truth\nMedian delay [ns]","AOD\nL1 jJ160 [%]","AOD   •   jJ160\nHLT given L1 [%]"],
        [78,21,130,85],[blue,orange,green,green]):
    values=df[col].values*(1 if col=="median_delay" else 100)
    y=np.arange(len(df))
    ax.barh(y,values,color=color,height=.56)
    for k,val in enumerate(values):
        ax.text(val+.025*cap,k,f"{val:.1f}" if val>=.05 else "<0.1",va="center",fontsize=10)
    ax.set_title(title,fontsize=11,weight="bold",pad=10)
    ax.set(xlim=(0,cap),ylim=(len(df)-.5,-.5))
    ax.spines[["bottom","left"]].set_visible(False)
    ax.tick_params(left=False,bottom=False,labelbottom=False)
    for k in range(0,len(df),2):
        ax.axhspan(k-.5,k+.5,color="#F0F4F7",zorder=-1)
axes[0].set_yticks(y,[f"{s.H} / {s.S}     {s.ct/1000:.3f}" for s in df.itertuples()])
fig.text(.025,.795,"H / S [GeV]     cτ [m]",weight="bold")
save(fig,"overview","Delay uses all fiducial DAOD LLPs.   AOD uses the single jJ160-seeded CLEANllp chain.   The DAOD OR includes two additional seeds.")
