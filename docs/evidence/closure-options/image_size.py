"""
Exploratory: raise SizeOfImage (by one alignment, by 16 MiB, to the largest value), then apply every
operation of the catalogue; compare each edited file with the original (net) and with the file before
the operation (per step), against the fill-exports table's M_full column. Also: which of the escape
writes (escapes.WRITES) leave the fill population, and which move a feature against that table.
Results: docs/limitations-analysis.md, element 1.
Run from the repository root (2026-12-16: N=150, 304 files under 1.5 MB, 3.5 min on 16 workers):
    PYTHONHASHSEED=0 env/bin/python docs/evidence/closure-options/image_size.py N
"""
import sys, time, warnings
warnings.filterwarnings("ignore")
from collections import Counter
from multiprocessing import get_context
from pathlib import Path
import numpy as np, polars as pl
from provexp.data.filestore import FileStore
from provexp.featuresets.ember2024.catalogue import passes_precondition
from provexp.featuresets.ember2024.escapes import WRITES, _patch
from provexp.featuresets.ember2024.features import PEFeatureExtractor, fix_quirks
from provexp.featuresets.ember2024.instances import instances, ent_instances, fill_instances, observed_signs, parse_pe, violations
from provexp.featuresets.ember2024.sums import extractor_for_table
B="artifacts/scaleup/"
W={}
SG={"both":"+-","up":"+","down":"-","fixed":""}
def init():
    warnings.filterwarnings("ignore")
    d=pl.read_csv(B+"3-directions/fill-exports/directions_sums.csv",infer_schema=False)
    W.update(sums=extractor_for_table(d["group"].to_list()),m=fix_quirks(PEFeatureExtractor()),full=[SG[s] for s in d["M_full_pre"]],
             a=FileStore(Path(B+"2-features/files/files.sqlite")),i=FileStore(Path(B+"1-audit/fill-sequences/files.sqlite")))
def one(t):
    src,name,label=t
    try:
        z=bytes(W[src].get(name)); pe=parse_pe(z); m=W["m"]; N=W["sums"].feature_names
        if pe is None: return None
        f=lambda b: np.asarray(W["sums"].feature_vector(b))
        start=passes_precondition(m,z,fill=True); x0=f(z); out=[]
        esc={}
        if start:
            for k,w in WRITES.items():
                try: y=w(pe,len(z))
                except OverflowError: y=None
                if y is not None:
                    x=f(y); esc[k]=(passes_precondition(m,y,fill=True),[N[i]+s for i,s,_ in violations(observed_signs(x0,x),W["full"])])
        oh=pe.OPTIONAL_HEADER; sa=oh.SectionAlignment or 0x1000
        rng=np.random.default_rng(0)
        starts=[("orig",z)]
        for k,add in (("+1",sa),("+16M",0x1000000//sa*sa if sa<=0x1000000 else sa),("max",None)):
            v=(0xFFFFFFFF//sa*sa if add is None else oh.SizeOfImage+add)
            if oh.SizeOfImage< v<=0xFFFFFFFF: starts.append((k,_patch(pe,oh,"SizeOfImage",v)))
        for k,y in starts:
            xs=f(y); net=violations(observed_signs(x0,xs),W["full"]); out.append((k,"write",[N[i]+s for i,s,_ in net],[]))
            p=parse_pe(y)
            if p is None: out.append((k,"NOPARSE",[],[])); continue
            pad=int(p.OPTIONAL_HEADER.FileAlignment)<=1<<20
            every=instances(y,p,m.item_table(y),rng,padded=pad)+ent_instances(y,p,rng)+(fill_instances(y,p) if pad else [])
            for op,lab,new,_,_ in every:
                if new is None or new==y: continue
                x=f(new)
                out.append((k,op,[N[i]+s for i,s,_ in violations(observed_signs(x0,x),W["full"])],[N[i]+s for i,s,_ in violations(observed_signs(xs,x),W["full"])]))
        return (src,name,label,start,esc,out)
    except Exception as e: return (src,name,label,None,repr(e),[])
if __name__=="__main__":
    n=int(sys.argv[1]); t0=time.time()
    c=pl.read_parquet(B+"1-audit/population/files.parquet")
    c=c.filter(pl.col("length")<1_500_000)
    pop=c.filter(pl.col("in_population")).sample(n,seed=0)["name"].to_list()
    img=c.filter(pl.col("image_too_large"))["name"].to_list()[:40]
    inc=pl.read_parquet(B+"1-audit/fill-sequences/files.parquet").filter((pl.col("length")+pl.col("missing").clip(0,None)<1_500_000)).sample(n,seed=0)["name"].to_list()
    tasks=[("a",x,"complete") for x in pop]+[("i",x,"incomplete") for x in inc]+[("a",x,"image_too_large") for x in img]
    print(Counter(t[2] for t in tasks))
    with get_context("forkserver").Pool(16,init) as p: R=[r for r in p.imap_unordered(one,tasks)]
    print("errors",[r for r in R if r and r[3] is None][:3], sum(1 for r in R if r and r[3] is None),"sec",time.time()-t0)
    for lab in ("complete","incomplete","image_too_large"):
        G=[r for r in R if r and r[2]==lab and r[3] is not None]
        print("=====",lab,len(G),"start in fill pop",sum(r[3] for r in G))
        E=Counter(); V=Counter(); VF=Counter()
        for r in G:
            for k,(ins,v) in r[4].items():
                E[k,"applied"]+=1; E[k,"stays in fill"]+=ins; E[k,"moves against table"]+=bool(v)
                for q in v: VF[k,q]+=1
        for k in WRITES: print("  escape",k,{a:E[k,a] for a in ("applied","stays in fill","moves against table")},[(q,c) for (kk,q),c in VF.most_common() if kk==k][:5])
        for k in ("orig","+1","+16M","max"):
            o=[(r[1],x) for r in G for x in r[5] if x[0]==k]
            nv=[x for x in o if x[1][2]]; sv=[x for x in o if x[1][3]]
            print("  ",k,"states",len(o),"net viol",len(nv),"files",len({a for a,_ in nv}),"step viol",len(sv),"files",len({a for a,_ in sv}),"net feats",Counter(q for _,x in nv for q in x[2]).most_common(5),"ops",Counter(x[1] for _,x in nv).most_common(4),"step feats",Counter(q for _,x in sv for q in x[3]).most_common(4))
