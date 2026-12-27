import duckdb,pandas as pd,numpy as np
from scipy import stats
o=pd.read_parquet('data/orders_clean.parquet'); e=pd.read_csv('data/experiment_assignment.csv').merge(pd.read_csv('data/customers.csv'),on='customer_id')
F,C='free_delivery','control'
o['cm']=o.net_revenue-o.rider_cost-o.packaging
o['cm_r']=o.cm-o.refund
def per_user(x,name): return x.groupby('customer_id').size().rename(name)
pre,post=o[~o.since_launch],o[o.since_launch]; night=post[post.period=='night']
u=e.set_index('customer_id').join([per_user(pre,'pre_orders'),pre.groupby('customer_id').gmv.sum().rename('pre_gmv'),
 per_user(night,'night'),per_user(post[post.period=='day'],'day'),per_user(post,'all'),
 night.groupby('customer_id').cm.sum().rename('night_cm'),post.groupby('customer_id').cm.sum().rename('total_cm')]).fillna({k:0 for k in ['pre_orders','pre_gmv','night','day','all','night_cm','total_cm']})
u['converted']=(u.night>0).astype(float)
n=u.experiment_group.value_counts()
print('SRM p',stats.chisquare([n[F],n[C]]).pvalue,dict(n))
print('city p',stats.chi2_contingency(pd.crosstab(u.city,u.experiment_group)).pvalue)
def test(m):
    a,b=u[u.experiment_group==F][m],u[u.experiment_group==C][m]
    d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    print(f'{m}: free={a.mean():.4f} ctrl={b.mean():.4f} diff={d:.4f} CI[{d-1.96*se:.4f},{d+1.96*se:.4f}] lift={100*d/b.mean():.2f}% p={stats.ttest_ind(a,b,equal_var=False).pvalue:.3g}')
for m in ['pre_orders','pre_gmv','converted','night','day','all','night_cm','total_cm']: test(m)
# order-level, standard errors clustered by customer
for m in ['gmv','cm','cm_r']:
    r={}
    for g in [F,C]:
        x=night[night.experiment_group==g]; a=x.groupby('customer_id')[m].agg(['sum','size']); mu=a['sum'].sum()/a['size'].sum()
        se=np.sqrt(((a['sum']-mu*a['size'])**2).sum())/a['size'].sum(); r[g]=(mu,se)
    d=r[F][0]-r[C][0]; se=np.hypot(r[F][1],r[C][1])
    print(f'night per-order {m}: free={r[F][0]:.2f} ctrl={r[C][0]:.2f} diff={d:.2f} CI[{d-1.96*se:.2f},{d+1.96*se:.2f}] p={2*stats.norm.sf(abs(d/se)):.3g}')
w=night.assign(week=(night.ts-pd.Timestamp('2026-09-28')).dt.days//7+1).groupby(['week','experiment_group']).size().unstack()
w=w/n[w.columns]; w['lift_pct']=100*(w[F]/w[C]-1); print(w.round(4).to_string())
print('slope pts/week',stats.linregress(w.index,w.lift_pct))
w.to_csv('data/weekly_lift.csv')
print('--- economics')
sn=pd.read_csv('data/store_nights.csv'); N=len(night)
print('store cost/night order',sn.cost.sum()/N,'orders per store-night',N/len(sn),'var cm night',night.cm.mean(),'breakeven',2300/night.cm.mean(),'refund-adj cm night',(night.cm_r.sum()-sn.cost.sum())/N,'day',post[post.period=='day'].cm_r.mean(),'total night loss',night.cm.sum()-sn.cost.sum())
post=post.assign(band=pd.cut(post.hr,[-1,3,7,11,16,21,23],labels=['00-04','04-08','08-12','12-17','17-22','22-24']))
post['full']=post.cm-post.store_cost
# spread empty store-night cost so night cells reconcile
k=(night.cm.sum()-sn.cost.sum())/N
b=post.groupby(['band','city'],observed=True)['full'].mean().unstack().round(2); b.loc['00-04']=((night.groupby('city').cm.sum()-sn.groupby('city').cost.sum())/night.groupby('city').size()).round(2); print(b.to_string()); b.to_csv('data/margin_band_city.csv')
print(post.groupby(['city','period'])[['gmv','net_revenue','rider_cost','packaging']].mean().round(2).to_string())
print('night discount/fee by group',night.groupby('experiment_group')[['discount','delivery_fee','gmv']].mean())
# bonus: night users' day orders, pre-launch vs after
u['night_user']=u.night>0
g=u.groupby('night_user')[['pre_orders','day']].mean(); print(g/8)
# bonus: forecast - weekday mean of last 4 weeks
s=night.groupby(night.ts.dt.normalize()).size()
wk=s.resample('W-SUN').sum(); print('weekly night orders',wk.tolist())
def fc(tr,h): m=tr[-28:].groupby(tr[-28:].index.dayofweek).mean(); return pd.Series(m.loc[h.dayofweek].values,index=h)
bt=fc(s[:-14],s[-14:].index); print('backtest MAPE',(abs(bt-s[-14:])/s[-14:]).mean()*100)
f=fc(s,pd.date_range('2026-11-23',periods=28)); f.round().rename('forecast').to_csv('data/forecast.csv',index_label='date'); print('4wk forecast',f.sum(),f.resample('W').sum().tolist())
