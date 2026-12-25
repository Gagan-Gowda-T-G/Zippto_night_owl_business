"""Run after run.py: randomisation checks, effects with 95% CI, novelty, extras."""
import duckdb, numpy as np, pandas as pd
from scipy import stats
o=duckdb.sql("select * from 'data/orders.parquet'").df()
a=pd.read_csv('raw/experiment_assignment.csv').merge(pd.read_csv('raw/customers.csv'),on='customer_id')
sn=pd.read_csv('data/store_nights.csv')
o['cm']=o.revenue-o.rider_cost-o.packaging
post,pre=o[o.since_launch],o[~o.since_launch]
g=a.experiment_group
def per_user(df,col=None):
    s=df.groupby('customer_id').size() if col is None else df.groupby('customer_id')[col].sum()
    return a.customer_id.map(s).fillna(0)
def test(name,x):
    t,c=x[g=='free_delivery'],x[g=='control']; d=t.mean()-c.mean()
    se=np.sqrt(t.var()/len(t)+c.var()/len(c)); p=stats.ttest_ind(t,c,equal_var=False).pvalue
    return dict(metric=name,control=c.mean(),free=t.mean(),diff=d,ci_low=d-1.96*se,ci_high=d+1.96*se,p=p)
def ratio(name,df,col):  # per-order metric, clustered by customer (delta method)
    r={}
    for k in ['control','free_delivery']:
        ids=a.customer_id[g==k]; q=df[df.customer_id.isin(ids)].groupby('customer_id')[col].agg(['sum','count'])
        m=q['sum'].sum()/q['count'].sum(); e=q['sum']-m*q['count']
        r[k]=(m,e.var()/len(q)/q['count'].mean()**2)
    d=r['free_delivery'][0]-r['control'][0]; se=np.sqrt(r['free_delivery'][1]+r['control'][1])
    return dict(metric=name,control=r['control'][0],free=r['free_delivery'][0],diff=d,ci_low=d-1.96*se,ci_high=d+1.96*se,p=2*stats.norm.sf(abs(d/se)))
night=post[post.is_night]
print("BALANCE  group sizes",g.value_counts().to_dict(),"SRM p=",stats.chisquare(g.value_counts()).pvalue)
print("city p=",stats.chi2_contingency(pd.crosstab(g,a.city))[1])
bal=pd.DataFrame([test('pre orders/user',per_user(pre)),test('pre GMV/user',per_user(pre,'gmv')),
  test('signup age days',(pd.Timestamp('2026-09-28')-pd.to_datetime(a.signup_date)).dt.days)])
# night margin after allocating night store cost equally over all night orders
store=sn.cost.sum()/len(night)
night=night.assign(cm_full=night.cm-store)
eff=pd.DataFrame([test('conversion (any night order)',(per_user(night)>0).astype(float)),
  test('night orders/user',per_user(night)),ratio('night AOV',night,'gmv'),
  ratio('margin/night order (before store cost)',night,'cm'),
  test('night margin/user (before store cost)',per_user(night,'cm')),
  test('day orders/user',per_user(post[~post.is_night])),
  test('total margin/user (before store cost)',per_user(post,'cm'))])
n=night.merge(a[['customer_id','experiment_group']])
wk=n.groupby(['week','experiment_group']).size().unstack()/g.value_counts()
wk['lift_pct']=(wk.free_delivery/wk.control-1)*100
slope=stats.linregress(range(len(wk)),wk.lift_pct)
print(bal.round(4).to_string(index=False)); print(eff.round(4).to_string(index=False)); print(wk.round(4)); print("novelty slope/week",slope.slope,"p",slope.pvalue)
for k,df in [('balance',bal),('effects',eff),('weekly',wk.reset_index())]: df.to_csv(f'data/{k}.csv',index=False)
print("store cost/night order",store)
for k in ['control','free_delivery']:
    q=n[n.experiment_group==k]; print(k,'margin/order incl store',q.cm.mean()-store,'on_time',q.on_time.mean())
print(o.assign(band=pd.cut(o.hr,[-1,3,11,16,21,23],labels=['00-04','04-12','12-17','17-22','22-24'])).query('since_launch').groupby('band').cm.agg(['count','mean']))
w=night.groupby('week').agg(orders=('cm','size'),cm=('cm','sum'));w['per_order']=(w.cm-16*7*2300)/w.orders;print(w)
print(night.groupby('city')[['cm','delivery_fee','gmv']].mean())
# Bonus 1: do night adopters order more in the day? compare change vs non-adopters
ad=a.customer_id.isin(night.customer_id)
ch=per_user(post[~post.is_night])/8-per_user(pre)/8
print("DiD day orders/user/week",ch[ad].mean()-ch[~ad].mean(),"pre",per_user(pre)[ad].mean()/8,per_user(pre)[~ad].mean()/8)
# Bonus 2: 4-week forecast = linear trend + weekday effect, tested on last 2 weeks
d=night.groupby(night.ts.dt.floor('D')).size()
def fc(tr,idx):
    t=np.arange(len(tr)); b,c=np.polyfit(t,tr.values,1)
    wd=(tr-(b*t+c)).groupby(tr.index.dayofweek).mean()
    k=(idx-tr.index[0]).days.values
    return pd.Series(b*k+c+wd.reindex(idx.dayofweek).values,index=idx)
hold=d[-14:]; mape=lambda p:(abs(p-hold)/hold).mean()*100
flat=d[:-14][-14:].mean()
print("trend MAPE",mape(fc(d[:-14],hold.index)),"flat MAPE",mape(pd.Series(flat,index=hold.index)))
f=fc(d,pd.date_range(d.index[-1]+pd.Timedelta(days=1),periods=28))
print(d.resample('W').sum(), f.resample('W').sum())
flatf=d[-14:].groupby(d[-14:].index.dayofweek).mean()
pd.DataFrame({'date':f.index,'trend':f.values.round(),'flat':flatf.reindex(f.index.dayofweek).values.round()}).to_csv('data/forecast.csv',index=False)
