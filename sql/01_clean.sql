-- 1. Load raw data
CREATE TABLE raw AS SELECT * FROM read_csv('raw/orders.csv.gz', header=true,
  types={'created_at':'VARCHAR'});
-- 2. One time zone (IST), one spelling per city, refund ids linked to the order
CREATE TABLE std AS SELECT
  regexp_replace(order_id,'-R$','') AS order_id, customer_id, store_id, rider_id,
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CASE WHEN created_at LIKE '%Z'
    THEN CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL 330 MINUTE
    ELSE CAST(created_at AS TIMESTAMP) END AS ts,
  status, gmv, discount, delivery_fee, promised_minutes, delivered_minutes, is_test
FROM raw;
-- 3. Drop test orders, then keep one row per (order, status)
CREATE TABLE dedup AS SELECT * FROM std WHERE NOT is_test
  QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY ts)=1;
CREATE TABLE refunds AS SELECT order_id, -sum(gmv) AS refund FROM dedup WHERE status='REFUNDED' GROUP BY 1;
CREATE TABLE rider AS SELECT * FROM read_csv('raw/cost_rider_by_hour.csv');
-- 4. Final table: delivered orders with unit economics
CREATE TABLE orders AS SELECT d.* EXCLUDE (status,is_test),
  hour(ts) AS hr, hour(ts)<4 AS is_night, ts>=TIMESTAMP '2026-09-28' AS since_launch,
  CAST(date_trunc('week',ts) AS DATE) AS week, coalesce(r.refund,0) AS refund,
  (0.22*(gmv-discount)+delivery_fee)::DOUBLE AS revenue, k.rider_cost_per_order::DOUBLE AS rider_cost, 7.0::DOUBLE AS packaging
FROM dedup d LEFT JOIN refunds r USING(order_id) JOIN rider k ON k.hour=hour(d.ts)
WHERE d.status='DELIVERED';
-- 5. Night store cost: every night-enabled store, every night since launch (even with 0 orders)
CREATE TABLE store_nights AS
SELECT s.store_id, s.city, CAST(n.d AS DATE) AS night, 2300.0::DOUBLE AS cost
FROM read_csv('raw/stores.csv') s,
 generate_series(TIMESTAMP '2026-09-28', (SELECT max(CAST(date_trunc('day',ts) AS TIMESTAMP)) FROM orders), INTERVAL 1 DAY) n(d)
WHERE s.night_enabled;
