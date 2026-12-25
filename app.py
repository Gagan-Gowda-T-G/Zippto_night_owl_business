import streamlit as st, pandas as pd, plotly.express as px
st.set_page_config(page_title="Zippto Night Owl",layout="wide")
BANDS=['00-04 (night)','04-12','12-17','17-22','22-24']
@st.cache_data
def load():
    o=pd.read_parquet('data/orders.parquet')
    o['band']=pd.cut(o.hr,[-1,3,11,16,21,23],labels=BANDS).astype(str)
    o['week']=pd.to_datetime(o.week).dt.strftime('%Y-%m-%d')
    s=pd.read_csv('data/store_nights.csv')
    s['week']=pd.to_datetime(s.night).dt.to_period('W').dt.start_time.dt.strftime('%Y-%m-%d')
    # night store cost per night order, per city-week (empty store-nights included)
    n=o[o.is_night&o.since_launch].groupby(['city','week']).size()
    per=(s.groupby(['city','week']).cost.sum()/n).rename('store_cost')
    o=o.join(per,on=['city','week'])
    o.loc[~(o.is_night&o.since_launch),'store_cost']=0
    o['margin']=o.revenue-o.rider_cost-o.packaging-o.store_cost.fillna(0)
    return o
o=load()
st.title("Zippto Night Owl: are late-night orders making money?")
since=st.sidebar.toggle("Since launch only (28 Sep)",True)
d=o[o.since_launch] if since else o
for col,label in [('city','City'),('band','Hour band'),('week','Week'),('grp','Experiment group')]:
    pick=st.sidebar.multiselect(label,sorted(d[col].unique()),placeholder="All")
    if pick: d=d[d[col].isin(pick)]
if d.empty: st.warning("No orders for this selection."); st.stop()
c=d.customer_id.value_counts()
k=st.columns(6)
for col,(n,v) in zip(k,[("Orders",f"{len(d):,}"),("GMV",f"₹{d.gmv.sum()/1e7:.2f} Cr"),("AOV",f"₹{d.gmv.mean():.0f}"),
  ("Margin / order",f"₹{d.margin.mean():.2f}"),("Repeat rate",f"{(c>=2).mean():.1%}"),("On-time",f"{d.on_time.mean():.1%}")]):
    col.metric(n,v)
def summary(df,by):
    g=df.groupby(by).agg(orders=('gmv','size'),GMV=('gmv','sum'),AOV=('gmv','mean'),margin_per_order=('margin','mean'),on_time=('on_time','mean'))
    r=df.groupby([by,'customer_id']).size()
    g['repeat_rate']=(r>=2).groupby(level=0).mean()
    g['on_time']*=100; g['repeat_rate']*=100
    return g.round(2).reset_index()
t1,t2,t3=st.tabs(["Trends & unit economics","Drill-down","Experiment"])
with t1:
    a,b=st.columns(2)
    a.plotly_chart(px.bar(summary(d,'band'),x='band',y='margin_per_order',title="Margin per order by hour band (₹)"),width='stretch')
    b.plotly_chart(px.bar(summary(d,'city'),x='city',y='margin_per_order',title="Margin per order by city (₹)"),width='stretch')
    w=summary(d,'week')
    metric=st.selectbox("Weekly trend",['orders','GMV','AOV','margin_per_order','on_time','repeat_rate'])
    st.plotly_chart(px.line(w,x='week',y=metric,markers=True),width='stretch')
with t2:
    st.caption("Pick a city, then a store, to drill down. Sidebar filters still apply.")
    st.dataframe(summary(d,'city'),hide_index=True)
    city=st.selectbox("City",sorted(d.city.unique())); dc=d[d.city==city]
    st.dataframe(summary(dc,'store_id'),hide_index=True)
    s=st.selectbox("Store",sorted(dc.store_id.unique()))
    st.dataframe(dc[dc.store_id==s][['order_id','ts','band','grp','gmv','discount','delivery_fee','margin','on_time']].sort_values('ts',ascending=False).head(500),hide_index=True)
with t3:
    st.caption("Fixed analysis since launch, all assigned users (sidebar filters do not apply).")
    st.dataframe(pd.read_csv('data/effects.csv').round(4),hide_index=True)
    w=pd.read_csv('data/weekly.csv')
    st.plotly_chart(px.line(w,x='week',y='lift_pct',markers=True,title="Lift in night orders per user (%): fading novelty"),width='stretch')
    st.subheader("4-week night order forecast")
    st.caption("'flat' = average of the last 2 weeks by weekday. It beat the trend model on a 2-week holdout.")
    st.plotly_chart(px.line(pd.read_csv('data/forecast.csv'),x='date',y=['flat','trend']),width='stretch')
