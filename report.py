from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
S=getSampleStyleSheet(); s=[]
H=lambda t:s.append(Paragraph(t,S['Heading2']))
P=lambda t:s.append(Paragraph(t,S['BodyText']))
def T(rows,w=None):
    c=S['BodyText'].clone('c',fontSize=8,leading=10)
    s.append(Table([[Paragraph(str(x),c) for x in r] for r in rows],colWidths=w,repeatRows=1,style=[('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.whitesmoke),('VALIGN',(0,0),(-1,-1),'TOP')]))
H('CFO memo: night delivery')
P('<b>Decision: end free night delivery now. Keep a paid-fee night service in Bengaluru and Mumbai on a 4-week trial with targets. Pause nights in Gurugram and Hyderabad.</b>')
P('<b>Evidence</b>')
P('1. Nights lose money. Contribution is Rs -21.52 per night order against Rs +97.17 by day, a loss of about Rs 6.3 lakh in 8 weeks. Rider cost is Rs 58 against about Rs 35 by day, AOV is lower (Rs 475 vs 575), and the store bill adds Rs 70 per order. A store needs about 47 night orders to break even before refunds; it averages 33.')
P('2. Free delivery buys unprofitable volume, and the effect faded. Night orders per user rose 14.9%, but the weekly lift fell from 37% in week 1 to 0% in week 8. Night contribution per assigned user (before store cost) fell 31% (Rs -12.5, 95% CI -14.2 to -10.8). Total contribution per user fell 2.0% (p = 0.02).')
P('3. No sign of a growth habit. Weekly night orders went from 3,946 to 3,538. Users who ordered at night placed about as many day orders as users who did not (0.430 per week each), the same as before launch.')
P('<b>Expected effect (projection, not a measurement).</b> Using control-group behaviour scaled to all users, charging everyone the fee still loses Rs 13 per night order overall: Bengaluru +7.6, Mumbai -1.1, Hyderabad -43, Gurugram -46. On the same basis, keeping only Bengaluru and Mumbai gives about Rs +0.6 lakh per 8 weeks, against the current loss of Rs 6.3 lakh.')
P('<b>Trial targets.</b> After 4 weeks, keep a city only if it is margin-positive after refunds. Test fewer night stores per city, a higher fee or a minimum basket.')
P('<b>Risks.</b> Bengaluru and Mumbai are only about break-even, and refunds (2.7% of night GMV) push them lower: deducting refunds in full takes overall night contribution from Rs -21.5 to -34.4. Closing cities may lose some customers. 8 weeks may be too short to see long-term retention. The store cost is assumed to be avoidable if nights stop.')
s.append(PageBreak())
H('Data quality')
T([['Issue','Rows affected','Fix'],
 ['Duplicate rows (same order_id and status; pairs match on all fields once time and city are normalised)','3,702 removed','Keep one per order_id + status'],
 ['UTC (legacy_pos) and IST (app) timestamps mixed','102,224 raw rows','Add 5h30m to rows ending in Z'],
 ['City spellings (Bombay, BLR, Gurgaon, Hyd, lower case, trailing space)','102,359 raw rows','Map to 4 cities'],
 ['Test orders (is_test, customer C_TEST_QA)','917 raw; 900 after de-duplication','Removed'],
 ['Refunds as negative rows (order_id ending -R)','10,128 raw; 10,005 after cleaning','Attached to the parent order; dated by the parent'],
 ['Cancelled orders','8,793 raw; 8,661 after cleaning','Excluded'],
 ['Row counts','340,249 raw; 336,547 de-duplicated; 335,647 without tests','316,981 delivered orders']],[250,110,110])
H('Unit economics: margin per order since launch (Rs), by hour band and city')
P('Net revenue = 22% x (GMV - discount) + delivery fee. Less rider cost by hour, Rs 7 packaging, and (00-04 only) Rs 2,300 per night-enabled store per night, 16 stores x 56 nights. Day bands carry no store cost because the cost sheet gives none, so day margin is overstated relative to a fully loaded figure.')
import pandas as pd
m=pd.read_csv('data/margin_band_city.csv')
T([list(m.columns)]+[[r[0]]+[f'{v:.2f}' for v in r[1:]] for r in m.values.tolist()])
P('Night orders are not margin-positive in any city. Before store cost they earn Rs 48.71.')
H('Answers to the 12 questions')
A=['316,981','Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52','16.89%','Night Rs 475.08; day Rs 575.30','Night 80.31%; day 66.58%','Night Rs -21.52; day Rs 97.17','Hyderabad (Rs -52.14)','85.72% (of 8,968 night customers)','Night 2.719%; day 1.810%','3,702','102,224','Free 0.7467; control 0.6501; lift 14.85%']
Q=open('sql/questions.sql').read().split('-- Q')[1:]
T([['#','Answer','Query (DuckDB, on tables built in sql/clean.sql)']]+[[i+1,A[i],q.split('\n',1)[1].strip().replace('<','&lt;').replace('>','&gt;')] for i,q in enumerate(Q)],[20,120,330])
H('Experiment readout')
P('<b>Randomisation.</b> 21,098 free vs 20,902 control (sample ratio test p = 0.34). City mix p = 0.49. Pre-launch orders (p = 0.83) and GMV (p = 0.53) are balanced. The fee was applied as designed: Rs 0 vs Rs 25 at night, Rs 15 by day for both.')
T([['Metric since launch','Free','Control','Difference (95% CI)','p'],
['Conversion (any night order)','21.53%','21.18%','+0.35 pts (-0.43, 1.14)','0.38'],
['Night orders per user','0.747','0.650','+0.097 (0.067, 0.126)','&lt;0.001'],
['Day orders per user','3.454','3.421','+0.033 (-0.026, 0.091)','0.28'],
['All orders per user','4.201','4.071','+0.129 (0.064, 0.195)','&lt;0.001'],
['Night AOV (Rs)','475.54','474.54','+0.99 (-4.21, 6.19)','0.71'],
['Night margin per order before store cost (Rs)','37.26','61.99','-24.73 (-25.87, -23.59)','&lt;0.001'],
['Night margin per user before store cost (Rs)','27.82','40.30','-12.48 (-14.16, -10.80)','&lt;0.001'],
['Total margin per user before store cost (Rs)','364.37','371.84','-7.47 (-13.77, -1.16)','0.02']],[170,55,55,140,50])
P('Order-level intervals are clustered by customer. <b>Novelty:</b> lift by week 1 to 8 was 36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5, 0.0%. The trend is -4.3 points per week (p = 0.002). The 14.9% average overstates the lasting effect.')
P('<b>Could it be wrong?</b> Groups share the same stores and riders, so one group can affect the other. Weekly estimates are noisy and the week 8 zero is a single point. Secondary metrics are not corrected for multiple testing, so treat p = 0.02 with caution.')
H('Bonus')
P('<b>Do night users order more by day?</b> No: 0.4297 (non-night) vs 0.4299 (night users) day orders per week since launch; before launch 0.425 vs 0.432. This comparison is descriptive, not causal.')
P('<b>4-week night demand forecast</b> (from 23 Nov): about 3,570 orders a week, 14,280 in total. Method: day-of-week mean of the last 28 days. Error on a 14-day holdout (MAPE) 3.7%. It assumes no change to fees or stores.')
H('AI judgment')
P('<b>Where AI helped:</b> Claude (an AI assistant) profiled the data and wrote the cleaning SQL, analysis, dashboard and this report.')
P('<b>Checks run:</b> duplicate pairs compared field by field after time conversion; every refund matched to a delivered parent exactly 6 hours earlier; fee by group confirmed the experiment setup; row counts reconciled from raw to clean.')
P('<b>Where it was wrong:</b> its first SQL produced decimal-typed money columns, and the experiment script crashed subtracting them from floating-point values. The columns were cast to DOUBLE and everything was rerun.')
SimpleDocTemplate('report.pdf',topMargin=40,bottomMargin=40,leftMargin=50,rightMargin=50).build(s)
