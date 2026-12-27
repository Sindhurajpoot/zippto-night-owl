from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
import pandas as pd

S = getSampleStyleSheet()
s = []

H = lambda t: s.append(Paragraph(t, S['Heading2']))
P = lambda t: s.append(Paragraph(t, S['BodyText']))

def T(rows, w=None):
    c = S['BodyText'].clone('c', fontSize=8, leading=10)
    s.append(Table(
        [[Paragraph(str(x), c) for x in r] for r in rows],
        colWidths=w,
        repeatRows=1,
        style=[
            ('GRID', (0, 0), (-1, -1), .4, colors.grey),
            ('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke),
            ('VALIGN', (0, 0), (-1, -1), 'TOP')
        ]
    ))

# ------------------------------------------------------------
# CFO memo
# ------------------------------------------------------------
H('CFO memo: night delivery')

P(
    '<b>Decision:</b> Stop free night delivery now. Run a paid night-service '
    'trial in Bengaluru and Mumbai for four weeks, and pause night delivery '
    'in Gurugram and Hyderabad. Continue in a city only if it makes a positive '
    'contribution after refunds.'
)

P('<b>Evidence</b>')

P(
    '<b>1. Night delivery is losing money.</b> Night orders lose Rs 21.52 per '
    'order, compared with a gain of Rs 97.17 by day. The service lost about '
    'Rs 6.3 lakh in its first eight weeks. Rider cost is higher at Rs 58 '
    '(compared with about Rs 35 by day), the average night order is smaller '
    '(Rs 475 compared with Rs 575), and store costs add about Rs 70 per order. '
    'A store needs about 47 night orders to cover its cost, but receives about 33.'
)

P(
    '<b>2. Free delivery brings more orders but lowers returns.</b> Night orders '
    'per user increased by 14.85% in the free-delivery group. However, night '
    'contribution before store cost was Rs 24.73 lower per order and Rs 12.48 '
    'lower per user than in the control group. Total contribution per user '
    'was also lower by Rs 7.47.'
)

P(
    '<b>3. The increase did not last.</b> The weekly increase in night orders '
    'fell from 36.6% in week 1 to 0% in week 8. Night customers placed almost '
    'the same number of daytime orders as other customers, about 0.43 per week. '
    'The data does not show that night delivery created extra daytime demand.'
)

P(
    '<b>Expected result (estimate, not a measured result).</b> Based on the '
    'control group, charging the night fee in all four cities is still expected '
    'to lose about Rs 13 per night order overall. Keeping only Bengaluru and '
    'Mumbai is estimated to make about Rs 0.6 lakh over eight weeks, compared '
    'with the current loss of about Rs 6.3 lakh.'
)

P(
    '<b>Trial targets.</b> Run the paid service in Bengaluru and Mumbai for '
    'four weeks. Review orders per store-night, contribution per order, refunds '
    'and on-time delivery every week. Keep a city only if its contribution is '
    'positive after refunds. Possible changes to test include fewer night '
    'stores, a higher delivery fee or a minimum order value.'
)

P(
    '<b>Risks.</b> Bengaluru and Mumbai are still close to break-even. Including '
    'refunds in full changes overall night contribution from Rs -21.52 to about '
    'Rs -34.43 per order. Pausing service may affect customer activity, and '
    'eight weeks may be too short to judge long-term habits. The plan also '
    'assumes night store costs can be avoided when night delivery stops.'
)

s.append(PageBreak())

# ------------------------------------------------------------
# Data quality
# ------------------------------------------------------------
H('Data quality')

T([
    ['Issue', 'Rows affected', 'What I did'],
    [
        'Duplicate rows with the same order ID and status',
        '3,702 removed',
        'Kept one row for each order ID and status after checking the records.'
    ],
    [
        'UTC (legacy_pos) and IST (app) timestamps mixed',
        '102,224 raw rows',
        'Added 5 hours and 30 minutes to timestamps ending in Z to convert them to IST.'
    ],
    [
        'Different city spellings (Bombay, BLR, Gurgaon, Hyd, lower case and extra spaces)',
        '102,359 raw rows',
        'Changed the different spellings to the four standard city names.'
    ],
    [
        'Test orders',
        '917 raw; 900 after de-duplication',
        'Removed test orders, including rows marked as test and customer C_TEST_QA.'
    ],
    [
        'Refunds stored as negative rows',
        '10,128 raw; 10,005 after cleaning',
        'Matched each refund to its original order and used the original order date.'
    ],
    [
        'Cancelled orders',
        '8,793 raw; 8,661 after cleaning',
        'Excluded cancelled orders from the delivered-order analysis.'
    ],
    [
        'Row counts',
        '340,249 raw; 336,547 after duplicates; 335,647 after tests',
        'The final cleaned data contained 316,981 delivered orders.'
    ]
], [170, 115, 185])

# ------------------------------------------------------------
# Unit economics
# ------------------------------------------------------------
H('Unit economics: contribution per order since launch (Rs)')

P(
    'Net revenue = 22% of the order value after discounts, plus the delivery '
    'fee. From this, rider cost and Rs 7 packaging cost were subtracted. For '
    'night orders only, the calculation also includes Rs 2,300 per night-enabled '
    'store per night, across 16 stores and 56 nights. The full store cost is '
    'included even on nights when a store had no orders. The cost sheet does '
    'not provide a separate daytime store cost, so day contribution may look '
    'higher than it would if daytime store costs were included.'
)

m = pd.read_csv('data/margin_band_city.csv')
T(
    [list(m.columns)] +
    [[r[0]] + [f'{v:.2f}' for v in r[1:]] for r in m.values.tolist()]
)

P(
    'Night orders are not contribution-positive in any city. Before store '
    'cost, they earn Rs 48.71 per order. A store needs about 47 night orders '
    'to cover its Rs 2,300 cost, but averages about 33.'
)

# ------------------------------------------------------------
# Answers to the 12 questions
# ------------------------------------------------------------
H('Answers to the 12 business questions')

A = [
    '316,981',
    'Bengaluru Rs 32,123,771.74; Mumbai Rs 29,164,027.49; '
    'Gurugram Rs 17,017,372.66; Hyderabad Rs 16,815,852.52',
    '16.89%',
    'Night Rs 475.08; day Rs 575.30',
    'Night 80.31%; day 66.58%',
    'Night Rs -21.52; day Rs 97.17',
    'Hyderabad (Rs -52.14)',
    '85.72% (of 8,968 night customers)',
    'Night 2.719%; day 1.810%',
    '3,702',
    '102,224',
    'Free 0.7467; control 0.6501; increase 14.85%'
]

Q = open('sql/questions.sql').read().split('-- Q')[1:]
T(
    [['#', 'Answer', 'Query (DuckDB, using the cleaned tables)']] +
    [
        [
            i + 1,
            A[i],
            q.split('\n', 1)[1].strip().replace('<', '&lt;').replace('>', '&gt;')
        ]
        for i, q in enumerate(Q)
    ],
    [20, 145, 305]
)

# ------------------------------------------------------------
# Experiment readout
# ------------------------------------------------------------
H('Free-delivery experiment')

P(
    '<b>Checking the groups:</b> The free-delivery group had 21,098 users and '
    'the control group had 20,902 users. The checks for group size (p = 0.34), '
    'city mix (p = 0.49), earlier orders (p = 0.83) and earlier spending '
    '(p = 0.53) did not show a meaningful difference. The fee was applied as '
    'planned: Rs 0 at night for the free group and Rs 25 at night for the '
    'control group. Both groups paid Rs 15 during the day.'
)

T([
    ['Measure since launch', 'Free', 'Control', 'Difference (95% range)', 'p'],
    ['Users with any night order', '21.53%', '21.18%', '+0.35 points (-0.43, 1.14)', '0.38'],
    ['Night orders per user', '0.747', '0.650', '+0.097 (0.067, 0.126)', '<0.001'],
    ['Day orders per user', '3.454', '3.421', '+0.033 (-0.026, 0.091)', '0.28'],
    ['All orders per user', '4.201', '4.071', '+0.129 (0.064, 0.195)', '<0.001'],
    ['Night order value (Rs)', '475.54', '474.54', '+0.99 (-4.21, 6.19)', '0.71'],
    ['Night contribution per order before store cost (Rs)', '37.26', '61.99', '-24.73 (-25.87, -23.59)', '<0.001'],
    ['Night contribution per user before store cost (Rs)', '27.82', '40.30', '-12.48 (-14.16, -10.80)', '<0.001'],
    ['Total contribution per user before store cost (Rs)', '364.37', '371.84', '-7.47 (-13.77, -1.16)', '0.02']
], [155, 48, 48, 145, 35])

P(
    'The order-level ranges account for the fact that the same customer can '
    'place more than one order. <b>Change over time:</b> the increase in night '
    'orders was 36.6%, 27.2%, 12.0%, 14.4%, 10.2%, 12.5%, 7.5% and 0.0% from '
    'week 1 to week 8. The average increase therefore hides the fact that the '
    'effect became smaller over time.'
)

P(
    '<b>What could affect the result?</b> Both groups used the same stores and '
    'riders, so one group may have affected the other. Weekly results can also '
    'change by chance, and week 8 is only one week of data. The p = 0.02 result '
    'should be treated carefully because several measures were tested.'
)

# ------------------------------------------------------------
# Bonus analysis
# ------------------------------------------------------------
H('Bonus analysis')

P(
    '<b>Do night customers order more during the day?</b> Not based on these '
    'figures. Night customers placed 0.4299 day orders per week, while other '
    'customers placed 0.4297. Before launch, the figures were 0.432 and 0.425. '
    'These numbers are very close. This comparison describes the data but does '
    'not prove that night delivery caused a change.'
)

P(
    '<b>Four-week night demand forecast:</b> If fees and stores stay the same, '
    'the forecast is about 3,570 night orders per week, or 14,280 over four '
    'weeks from 23 November. The forecast uses the average for each day of the '
    'week over the last 28 days. Its error on a 14-day test period was 3.7%.'
)

# ------------------------------------------------------------
# AI use and work checks - updated to match the revised report
# ------------------------------------------------------------
H('AI use and checks')

P(
    '<b>How AI helped:</b> I used Antigravity, an AI assistant, to review the '
    'dashboard and prepare an initial report. This helped me understand the '
    'data, notice important patterns and organise the main findings.'
)

P(
    '<b>What I checked:</b> I reviewed the results before using them in the '
    'report. I checked duplicate records after standardising dates and city '
    'names, matched refund rows to their original orders, checked the delivery '
    'fee for each experiment group, and made sure the row counts matched after '
    'each cleaning step.'
)

P(
    '<b>One issue and how it was fixed:</b> The first SQL output stored the '
    'money columns as DECIMAL values, while the experiment script used '
    'floating-point values. The script stopped when it tried to subtract these '
    'different data types. I changed the money columns to DOUBLE and ran the '
    'experiment again. The script then worked.'
)

P(
    'AI was used as a support tool. I reviewed the data checks and results and '
    'used them to understand the business problem and prepare the final findings.'
)

# ------------------------------------------------------------
# Final conclusion
# ------------------------------------------------------------
H('Final conclusion')

P(
    'The current free night delivery offer brings more night orders, but those '
    'orders do not make enough money to cover their costs. The increase in '
    'orders also became smaller over the eight weeks, and the data does not '
    'show extra daytime ordering by night customers. Zippto should stop free '
    'night delivery, pause the service in Gurugram and Hyderabad, and test a '
    'paid service in Bengaluru and Mumbai for four weeks. The service should '
    'continue only where it makes a positive contribution after refunds.'
)

SimpleDocTemplate(
    'report.pdf',
    topMargin=40,
    bottomMargin=40,
    leftMargin=50,
    rightMargin=50
).build(s)