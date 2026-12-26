import pandas as pd,numpy as np,json
exec(open('ev.py').read().split("print('coin-days'")[0])
t=pd.concat([pd.read_csv('t0.csv'),pd.read_csv('t1.csv')]);a=t.merge(tr,on=['coin','day']);print('1) forecasts identical when the future is cut off:',len(a),float((a['pf_01_0.95_0.2']/a[P]-1).abs().max()),float((a.garch_x/a.garch_y-1).abs().max()))
# rebuild daily table
rows=[];n=None
for x in open('d.txt'):
    p=x.split()
    if p[0]=='C':n=p[1]
    else:rows.append((n,int(p[0]),*map(float,p[1:])))
q=pd.DataFrame(rows,columns='coin day o h l c rv'.split())
# 2) independent python filter, other random numbers and other resampling
def pyf(g,phi=.95,s=.2,N=4000,sd=9):
    R=np.random.default_rng(sd);c=g.c.values;r=np.r_[0,np.diff(np.log(c))];lr=np.log(np.log(g.h.values/g.l.values));mon=pd.to_datetime(g.day.values,unit='D').to_period('M').astype(str);f=np.full(len(g),np.nan);h=None
    for i in range(30,len(g)):
        if h is None or mon[i]!=mon[i-1]:mu=np.log((r[1:i+1]**2).mean())-s*s/2/(1-phi**2)
        if h is None:h=mu+s/np.sqrt(1-phi**2)*R.normal(size=N)
        w=-.5*h-.5*r[i]**2*np.exp(-h)-.5*((lr[i]-.43-h/2)/.29)**2;w=np.exp(w-w.max());h=mu+phi*(h[R.choice(N,N,p=w/w.sum())]-mu)+s*R.normal(size=N);f[i]=np.exp(h).mean()
    return pd.DataFrame({'coin':g.coin.values,'day':g.day.values+1,'py':f})
z=pd.concat([pyf(q[q.coin==c]) for c in ['BTC-USDT-SWAP','ETH-USDT-SWAP','SOL-USDT-SWAP','CRO-USDT-SWAP'] if c in set(q.coin)]).merge(d[['coin','day',P]],on=['coin','day']);print('2) independent version: median ratio %.4f, 99%% within %.1f%%'%((z.py/z[P]).median(),100*(z.py/z[P]-1).abs().quantile(.99)))
# 3) exploratory: simple range and hourly controls, tuned on 2021-2023 the same way
q['pk']=np.log(q.h/q.l)**2/(4*np.log(2));q['r2']=q.groupby('coin').c.transform(lambda x:np.log(x).diff()**2)
q['rvf']=q.rv.where(q.rv>0);G=q.groupby('coin');cand={}
for lam in (.7,.75,.8,.85,.9,.94):
    cand[f'rangeEWMA{lam}']=G.pk.transform(lambda x:x.ewm(alpha=1-lam,adjust=False).mean());cand[f'hourlyEWMA{lam}']=G.rvf.transform(lambda x:x.ewm(alpha=1-lam,adjust=False,ignore_na=True).mean())
for k,v in cand.items():q[k]=v
d=d.merge(q.assign(day=q.day+1)[['coin','day']+list(cand)],on=['coin','day'],how='left');tr=d[d.date<'2024'];te=d[d.date>='2024'].copy()
def ql(D,k,c):x=D.rv/(D[k]*c);return x-np.log(x)-1
C={k:(tr.rv/tr[k]).mean() for k in list(cand)+B+[P]}
tl={k:ql(tr,k,C[k]).groupby(tr.date).mean().mean() for k in cand}
E1=min((k for k in cand if k[0]=='r'),key=tl.get);E2=min((k for k in cand if k[0]=='h'),key=tl.get)
# HAR in logs on hourly variance, pooled, fitted on tuning
q['lv']=np.log(q.rvf);q['d1']=G.lv.transform(lambda x:x.ffill()) if 'lv' in G.obj else q.groupby('coin').lv.ffill();g=q.groupby('coin').d1;q['d5']=g.transform(lambda x:x.rolling(5).mean());q['d22']=g.transform(lambda x:x.rolling(22).mean())
d=d.merge(q.assign(day=q.day+1)[['coin','day','d1','d5','d22']],on=['coin','day']);tr=d[d.date<'2024'];X=lambda D:np.c_[np.ones(len(D)),D.d1,D.d5,D.d22];b=np.linalg.lstsq(X(tr),np.log(tr.rv),rcond=None)[0];d['HAR']=np.exp(X(d)@b);tr=d[d.date<'2024'];te=d[d.date>='2024'].copy();C['HAR']=(tr.rv/tr.HAR).mean()
pd_=ql(te,P,C[P]).groupby(te.date).mean();print('3) exploratory, test loss (tuned on 2021-2023)')
for k in [P,E1,E2,'HAR']:
    x=ql(te,k,C[k]).groupby(te.date).mean();print('  ',k,round(x.mean(),4),'filter better by %.1f%%'%(100*(1-pd_.mean()/x.mean())),'' if k==P else 't %.2f p %.2g'%nw(x-pd_), 'years',{y:round(100*(1-pd_[pd_.index.year==y].mean()/x[x.index.year==y].mean()),1) for y in (2024,2025,2026)})
# 4) stops: long opened at the close, touch next day; k set for a 10 % touch rate on tuning
q['mae']=np.nan;q['nl']=q.groupby('coin').l.shift(-1);q['mae']=1-q.nl/q.c;d=d.merge(q.assign(day=q.day+1)[['coin','day','mae']],on=['coin','day']);tr=d[d.date<'2024'];te=d[d.date>='2024']
print('4) next-day stop touch rate, target 10%, by fifth of forecast level (calm to wild)')
for k in ['atr',E1,P]:
    m_=(tr.mae/np.sqrt(tr[k])).quantile(.9);hit=te.mae>m_*np.sqrt(te[k]);print('  ',k,'mult %.2f all %.1f%%'%(m_,100*hit.mean()),[round(100*v,1) for v in hit.groupby(pd.qcut(te[k]/te.groupby('coin')[k].transform('median'),5,labels=False)).mean()],'mean stop %.2f%%'%(100*(m_*np.sqrt(te[k])).mean()))
