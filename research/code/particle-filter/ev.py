import pandas as pd,numpy as np,json
from scipy.stats import norm
S=json.load(open('sel.json'));d=pd.concat([pd.read_csv('f0.csv'),pd.read_csv('f1.csv')]);d['date']=pd.to_datetime(d.day,unit='D')
tr=d[d.date<'2024'];te=d[d.date>='2024'].copy();L={}
for k in ['atr',S['ew'],'garch']+[c for c in d if c.startswith('pf')]:
    c=(tr.rv/tr[k]).mean();x=te.rv/(te[k]*c);te['L_'+k]=x-np.log(x)-1
    te['X_'+k]=x
P='pf_01_0.95_0.2_1';B=['atr',S['ew'],'garch'];day=te.groupby('date')[[c for c in te if c.startswith('L_')]].mean();m=day.mean()
def nw(x,l=10):
    x=np.asarray(x);n=len(x);e=x-x.mean();v=e@e/n
    for j in range(1,l+1):v+=2*(1-j/(l+1))*(e[j:]@e[:-j])/n
    t=x.mean()/np.sqrt(v/n);return t,norm.sf(t)
print('coin-days',len(te),'days',len(day),te.date.min().date(),te.date.max().date());print(m.round(5).to_string())
res={b:nw(day['L_'+b]-day['L_'+P]) for b in B};o=sorted(B,key=lambda b:res[b][1]);adj={};q=0
for i,b in enumerate(o):q=max(q,min(1,res[b][1]*(3-i)));adj[b]=q
for b in B:print(b,'improvement %.2f%%'%(100*(1-m['L_'+P]/m['L_'+b])),'t %.2f p %.2g holm %.2g'%(*res[b],adj[b]))
y=day.groupby(day.index.year).mean()[['L_'+b for b in B]+['L_'+P]];print(y.round(5).to_string())
s=min(B,key=lambda b:m['L_'+b]);print('strongest',s)
cm=te.groupby('coin')[['L_'+s,'L_'+P]+['L_'+b for b in B if b!=s]].mean()
for b in B:print('coins better than',b,int((cm['L_'+P]<cm['L_'+b]).sum()),'of',len(cm))
dd=(day['L_'+s]-day['L_'+P]).sort_values();r=dd.iloc[:-10].sort_index();print('without 10 best days: %.2f%%'%(100*r.mean()/day['L_'+s].loc[r.index].mean()),'t %.2f p %.2g'%nw(r));print('10 best days share',round(dd.iloc[-10:].sum()/dd.sum(),2),dd.index[-3:].date)
print('worst coins',(cm['L_'+s]-cm['L_'+P]).sort_values().head(3).round(4).to_dict())
te.to_pickle('te.pkl')
