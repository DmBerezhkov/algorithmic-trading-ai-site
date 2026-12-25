import pandas as pd,numpy as np,glob,os
out=open('d.txt','w'); names=[]
for f in sorted(glob.glob('/home/claude/rdata/data/1h/*.csv.gz')):
    d=pd.read_csv(f).drop_duplicates('ts_ms').sort_values('ts_ms'); lc=np.log(d.close.values); r=np.r_[np.nan,np.diff(lc)]
    gap=np.r_[0,np.diff(d.ts_ms.values)]; r[gap!=3600000]=np.nan
    d['r2']=r**2; d['day']=d.ts_ms//86400000
    g=d.groupby('day').agg(o=('open','first'),h=('high','max'),l=('low','min'),c=('close','last'),n=('close','size'),rv=('r2',lambda x:x.sum(skipna=False)))
    # first hour of the very first day has no previous close: that day is never scored anyway
    out.write(f"C {os.path.basename(f)[:-7]} {len(g)}\n")
    for t,x in zip(g.index,g.itertuples()): out.write(f"{t} {x.o:.10g} {x.h:.10g} {x.l:.10g} {x.c:.10g} {x.rv if x.n==24 and x.rv>0 else -1:.10g}\n")
