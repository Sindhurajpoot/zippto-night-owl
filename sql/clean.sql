-- 1. parse time: legacy_pos is UTC ('Z' suffix), app is IST
CREATE TABLE raw AS SELECT *, CASE WHEN created_at LIKE '%Z'
   THEN CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL 330 MINUTE
   ELSE CAST(created_at AS TIMESTAMP) END AS ts
FROM read_csv('data/orders.csv', header=true, types={'created_at':'VARCHAR'});
-- 2. one row per (order_id,status); 3. drop test orders; 4. canonical city
CREATE TABLE clean AS SELECT * EXCLUDE (city, rn),
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
   WHEN 'blr' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
   WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
   WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city
FROM (SELECT *, row_number() OVER (PARTITION BY order_id,status ORDER BY source_system) rn FROM raw)
WHERE rn=1 AND NOT is_test;
CREATE TABLE refunds AS SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refund
FROM clean WHERE status='REFUNDED' GROUP BY 1;
-- 5. one row per delivered order, with economics
CREATE TABLE orders AS
WITH b AS (SELECT c.*, coalesce(r.refund,0) refund, hour(ts) hr,
   CASE WHEN hour(ts)<4 THEN 'night' ELSE 'day' END period,
   ts>=TIMESTAMP '2026-09-28' since_launch
  FROM clean c LEFT JOIN refunds r USING(order_id) WHERE status='DELIVERED'),
rider AS (SELECT * FROM read_csv('data/cost_rider_by_hour.csv')),
stores AS (SELECT * FROM read_csv('data/stores.csv')),
n AS (SELECT store_id, CAST(ts AS DATE) d, count(*) k FROM b WHERE period='night' GROUP BY 1,2)
SELECT b.*, coalesce(e.experiment_group,'unassigned') experiment_group,
  (0.22::DOUBLE*(gmv-discount)+delivery_fee)::DOUBLE AS net_revenue, rider.rider_cost_per_order::DOUBLE rider_cost, 7.0::DOUBLE packaging,
  CASE WHEN period='night' AND since_launch THEN 2300.0::DOUBLE/n.k ELSE 0 END::DOUBLE store_cost
FROM b JOIN rider ON rider.hour=b.hr
LEFT JOIN n ON n.store_id=b.store_id AND n.d=CAST(b.ts AS DATE)
LEFT JOIN read_csv('data/experiment_assignment.csv') e USING(customer_id);
-- night store bill: every night-enabled store x every night since launch (incl. empty ones)
CREATE TABLE store_nights AS
SELECT s.store_id, s.city, CAST(g.d AS DATE) d, 2300.0::DOUBLE AS cost
FROM read_csv('data/stores.csv') s,
 generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) g(d)
WHERE s.night_enabled;
