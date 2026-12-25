-- Q1 Delivered orders after cleaning
SELECT count(*) AS delivered_orders FROM orders;
-- Q2 Net GMV by city since launch
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3 Night share since launch (%)
SELECT round(100*avg(is_night::INT),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4 AOV night vs day
SELECT is_night, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q5 On-time % night vs day
SELECT is_night, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q6 Contribution margin per order night vs day
WITH t AS (SELECT is_night, count(*) n, sum(revenue-rider_cost-packaging) cm FROM orders WHERE since_launch GROUP BY 1)
SELECT is_night, round((cm - CASE WHEN is_night THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/n,2) AS margin_per_order FROM t ORDER BY 1 DESC;
-- Q7 Night margin per order by city (most negative first)
WITH t AS (SELECT city, count(*) n, sum(revenue-rider_cost-packaging) cm FROM orders WHERE since_launch AND is_night GROUP BY 1),
s AS (SELECT city, sum(cost) sc FROM store_nights GROUP BY 1)
SELECT city, round((cm-sc)/n,2) AS night_margin_per_order FROM t JOIN s USING(city) ORDER BY 2;
-- Q8 Night repeat rate
WITH c AS (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1)
SELECT round(100*avg((n>=2)::INT),2) AS night_repeat_pct FROM c;
-- Q9 Refund rate night vs day
SELECT is_night, round(100*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q10 Duplicate rows removed (non-test rows)
SELECT (SELECT count(*) FROM std WHERE NOT is_test) - (SELECT count(*) FROM dedup) AS duplicate_rows;
-- Q11 Raw rows stamped in UTC
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12 Night orders per assigned user, and lift
WITH u AS (SELECT a.customer_id, a.experiment_group g, count(o.order_id) n
  FROM read_csv('raw/experiment_assignment.csv') a
  LEFT JOIN orders o ON o.customer_id=a.customer_id AND o.is_night AND o.since_launch GROUP BY 1,2),
m AS (SELECT g, count(*) users, sum(n) night_orders, avg(n) per_user FROM u GROUP BY 1)
SELECT g, users, night_orders, round(per_user,4) AS per_user,
  round(100*(per_user/(SELECT per_user FROM m WHERE g='control')-1),2) AS lift_pct FROM m ORDER BY 1;
