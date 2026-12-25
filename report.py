import duckdb, pandas as pd, re
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import *
from reportlab.lib import colors
S=getSampleStyleSheet(); S['BodyText'].fontSize=9.5; S['BodyText'].leading=12.5; story=[]
H=lambda t:story.append(Paragraph(t,S['Heading2']))
P=lambda t:story.append(Paragraph(t,S['BodyText']))
def T(rows):
    t=Table(rows,repeatRows=1); t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('FONTSIZE',(0,0),(-1,-1),8),('BACKGROUND',(0,0),(-1,0),colors.whitesmoke)])); story.extend([t,Spacer(1,6)])
story.append(Paragraph("CFO memo: Zippto Night Owl",S['Title']))
H("Decision")
P("<b>Keep nights only as a restructured 4-week test, not in their current form.</b> (1) End free night delivery and charge Rs 25. (2) In Gurugram and Hyderabad, cut night stores from 4 to 2 each. (3) Keep Bengaluru and Mumbai, which are close to break-even. (4) Close nights in any city still negative after 4 weeks.")
H("Three pieces of evidence")
P("1. <b>Nights lose money today.</b> Contribution margin is Rs -21.52 per night order against Rs 97.17 by day. Before the store cost a night order earns about Rs 48.7; the Rs 2,300 per store-night costs about Rs 70 per order.")
P("2. <b>Free delivery buys orders at a loss.</b> Night orders per user rose 14.85% (95% CI about 10% to 19%), but night margin per user fell Rs 12.48 and total margin per user fell Rs 7.47 (95% CI Rs 1.16 to 13.77). The lift faded from 37% in week 1 to about 0% in week 8.")
P("3. <b>The problem is store density.</b> Night margin per order is Rs -1.77 in Bengaluru and Rs -9.41 in Mumbai, against Rs -50.65 in Gurugram and Rs -52.14 in Hyderabad.")
H("Risks and what would change the decision")
P("- Charging the fee alone does not reach break-even: at control-group behaviour each store needs about 37 night orders a night, and would get about 30.5.")
P("- Closing stores assumes most demand moves to the remaining ones and delivery stays on time. This has not been tested. Store coverage areas are not in the data.")
P("- Only 8 weeks of data. Customer lifetime value beyond that is unknown. Day orders showed no significant gain (+0.03 per user, p=0.28), so the habit argument has no support yet.")
P("- Refunds are not deducted in the margin formula. Deducting them in full would make night about Rs -34 and day about Rs 87.")
P("<b>Success test after 4 weeks:</b> margin per night order at or above zero in each city, and on-time % not worse than 80%.")
story.append(PageBreak())
H("M1. Data quality (340,249 raw rows)")
c=duckdb.connect(); c.execute(open('sql/01_clean.sql').read())
spell=c.execute("select count(*) from raw where city not in ('Bengaluru','Mumbai','Gurugram','Hyderabad')").fetchone()[0]
T([['Issue','Rows affected','Fix'],['UTC stamps (legacy_pos) mixed with IST','102,224','Add 5h30m before anything else'],
['City spellings (BLR, Bombay, etc.)',f'{spell:,}','Mapped to 4 names'],['Test orders (is_test, C_TEST_QA)','917','Removed'],
['Duplicate (order_id, status) rows','3,685','Kept one; after time-zone fix'],['Refunds as negative "-R" rows','10,005 (after cleaning)','Suffix removed, joined to order'],
['Cancelled orders','8,661','Excluded (delivered only)']])
P("Row count: 340,249 - 917 test - 3,685 duplicates = 335,647 = 316,981 delivered + 10,005 refunds + 8,661 cancelled.")
H("M2. Unit economics since launch")
P("Margin = 22% x (GMV - discount) + delivery fee - rider cost - Rs 7 packaging - night store cost. Store cost: 16 stores x 56 nights x Rs 2,300, including empty store-nights.")
q=c.execute("""with s as (select city,sum(cost) sc from store_nights group by 1),
b as (select city,case when hr<4 then 1 when hr<12 then 2 when hr<17 then 3 when hr<22 then 4 else 5 end band,count(*) n,sum(revenue-rider_cost-packaging) cm from orders where since_launch group by all)
select city,band,round((cm-case when band=1 then sc else 0 end)/n,1) m from b join s using(city)""").df().pivot(index='city',columns='band',values='m')
T([['City','00-04','04-12','12-17','17-22','22-24']]+[[i]+[f'{v:.1f}' for v in r] for i,r in q.iterrows()])
H("M3. Answers (queries in ANSWERS.md and sql/02_questions.sql)")
T([['Question','Answer'],['1 Delivered orders','316,981'],['2 Net GMV (Rs)','Bengaluru 32,123,771.74 > Mumbai 29,164,027.49 > Gurugram 17,017,372.66 > Hyderabad 16,815,852.52'],
['3 Night share','16.89%'],['4 AOV night / day','Rs 475.08 / 575.30'],['5 On-time night / day','80.31% / 66.58%'],['6 Margin per order night / day','Rs -21.52 / 97.17'],
['7 Worst city','Hyderabad (Rs -52.14)'],['8 Night repeat rate','85.72%'],['9 Refund rate night / day','2.719% / 1.810%'],['10 Duplicates removed','3,685'],['11 Raw UTC rows','102,224'],
['12 Night orders/user','free 0.7467, control 0.6501, lift 14.85%']])
story.append(PageBreak())
H("M4. Experiment: free night delivery vs control")
P("Randomisation: 21,098 vs 20,902 users (sample ratio p=0.34); city mix p=0.49; pre-launch orders p=0.83 and GMV p=0.53. One imbalance: free-group signup age is 3 days lower (p=0.009), small in size, about 1% of the average. Effects are intention-to-treat on all assigned users; per-order metrics use customer-clustered errors.")
e=pd.read_csv('data/effects.csv')
T([['Metric','Control','Free','Difference','95% CI','p']]+[[r.metric,f'{r.control:.3f}',f'{r.free:.3f}',f'{r["diff"]:.3f}',f'{r.ci_low:.3f} to {r.ci_high:.3f}',f'{r.p:.4f}'] for _,r in e.iterrows()])
P("<b>Reading:</b> the extra orders come from existing night users ordering more; conversion did not move significantly. AOV is unchanged. Margin falls.")
w=pd.read_csv('data/weekly.csv')
T([['Week','Control','Free','Lift %']]+[[r.week[:10],f'{r.control:.4f}',f'{r.free_delivery:.4f}',f'{r.lift_pct:.1f}'] for _,r in w.iterrows()])
P("Novelty: the lift trend is -4.3 points per week (p=0.002, simple line through 8 weekly points). The 8-week average of 14.85% overstates what would last.")
H("Why the result could be wrong")
P("Users could share accounts or households across groups; 8 weeks is short; the weekly trend test is rough; store cost is fixed, so per-group margins here are before store cost.")
H("Bonus")
P("Night adopters did not raise day ordering compared with non-adopters (difference-in-differences -0.007 orders per user per week). This is observational, not causal.")
P("4-week forecast: about the recent level of 3,550 night orders a week. A flat weekday average (MAPE 2.9% on a 2-week holdout) beat a trend model (4.5%). The test is short and the fee change would shift demand.")
H("M7. AI judgment")
P("<b>Where AI helped:</b> Claude wrote the SQL cleaning pipeline, the statistics, the dashboard and the draft of this report.")
P("<b>How it was checked:</b> row counts reconcile from raw to final; duplicates were checked to agree on time, GMV and city after the time-zone fix; every refund matches a delivered order; all stores' cities match order cities.")
P("<b>Where AI was wrong:</b> its first forecast assumed the downward trend would continue. A 2-week holdout showed a flat weekday average was more accurate (2.9% vs 4.5% error), so the flat forecast is the one reported.")
SimpleDocTemplate('Zippto_Night_Owl_Report.pdf',pagesize=A4,topMargin=40,bottomMargin=40).build(story)
