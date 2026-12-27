-- Q1
SELECT count(*) FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*count(*) FILTER (period='night')/count(*),2) FROM orders WHERE since_launch;
-- Q4
SELECT period, round(avg(gmv),2) FROM orders WHERE since_launch GROUP BY 1;
-- Q5
SELECT period, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) FROM orders WHERE since_launch GROUP BY 1;
-- Q6
WITH a AS (SELECT period, count(*) n, sum(net_revenue-rider_cost-packaging) v FROM orders WHERE since_launch GROUP BY 1)
SELECT period, round((v - CASE WHEN period='night' THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/n,2) FROM a;
-- Q7
WITH a AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-packaging) v FROM orders WHERE since_launch AND period='night' GROUP BY 1),
s AS (SELECT city, sum(cost) c FROM store_nights GROUP BY 1)
SELECT city, round((v-c)/n,2) cm_per_order FROM a JOIN s USING(city) ORDER BY 2;
-- Q8
SELECT round(100*avg((n>=2)::INT),2), count(*) FROM (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1);
-- Q9
SELECT period, round(100*sum(refund)/sum(gmv),3) FROM orders WHERE since_launch GROUP BY 1;
-- Q10
SELECT count(*)-count(DISTINCT (order_id,status)) FROM raw;
-- Q11
SELECT count(*) FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT experiment_group g, count(*) users FROM read_csv('data/experiment_assignment.csv') GROUP BY 1),
o AS (SELECT experiment_group g, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1)
SELECT g, users, n, round(n*1.0/users,4) per_user FROM u JOIN o USING(g) ORDER BY g;
