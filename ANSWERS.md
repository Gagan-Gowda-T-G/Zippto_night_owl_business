# Answer table

## Q1 Delivered orders after cleaning

```
 delivered_orders
           316981
```

```sql
SELECT count(*) AS delivered_orders FROM orders;
```

## Q2 Net GMV by city since launch

```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```

```sql
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
```

## Q3 Night share since launch (%)

```
 night_share_pct
           16.89
```

```sql
SELECT round(100*avg(is_night::INT),2) AS night_share_pct FROM orders WHERE since_launch;
```

## Q4 AOV night vs day

```
 is_night    aov
     True 475.08
    False 575.30
```

```sql
SELECT is_night, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q5 On-time % night vs day

```
 is_night  on_time_pct
     True        80.31
    False        66.58
```

```sql
SELECT is_night, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q6 Contribution margin per order night vs day

```
 is_night  margin_per_order
     True            -21.52
    False             97.17
```

```sql
WITH t AS (SELECT is_night, count(*) n, sum(revenue-rider_cost-packaging) cm FROM orders WHERE since_launch GROUP BY 1)
SELECT is_night, round((cm - CASE WHEN is_night THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/n,2) AS margin_per_order FROM t ORDER BY 1 DESC;
```

## Q7 Night margin per order by city (most negative first)

```
     city  night_margin_per_order
Hyderabad                  -52.14
 Gurugram                  -50.65
   Mumbai                   -9.41
Bengaluru                   -1.77
```

```sql
WITH t AS (SELECT city, count(*) n, sum(revenue-rider_cost-packaging) cm FROM orders WHERE since_launch AND is_night GROUP BY 1),
s AS (SELECT city, sum(cost) sc FROM store_nights GROUP BY 1)
SELECT city, round((cm-sc)/n,2) AS night_margin_per_order FROM t JOIN s USING(city) ORDER BY 2;
```

## Q8 Night repeat rate

```
 night_repeat_pct
            85.72
```

```sql
WITH c AS (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1)
SELECT round(100*avg((n>=2)::INT),2) AS night_repeat_pct FROM c;
```

## Q9 Refund rate night vs day

```
 is_night  refund_rate_pct
     True            2.719
    False            1.810
```

```sql
SELECT is_night, round(100*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q10 Duplicate rows removed (non-test rows)

```
 duplicate_rows
           3685
```

```sql
SELECT (SELECT count(*) FROM std WHERE NOT is_test) - (SELECT count(*) FROM dedup) AS duplicate_rows;
```

## Q11 Raw rows stamped in UTC

```
 utc_rows
   102224
```

```sql
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
```

## Q12 Night orders per assigned user, and lift

```
            g  users  night_orders  per_user  lift_pct
      control  20902       13589.0    0.6501      0.00
free_delivery  21098       15754.0    0.7467     14.85
```

```sql
WITH u AS (SELECT a.customer_id, a.experiment_group g, count(o.order_id) n
  FROM read_csv('raw/experiment_assignment.csv') a
  LEFT JOIN orders o ON o.customer_id=a.customer_id AND o.is_night AND o.since_launch GROUP BY 1,2),
m AS (SELECT g, count(*) users, sum(n) night_orders, avg(n) per_user FROM u GROUP BY 1)
SELECT g, users, night_orders, round(per_user,4) AS per_user,
  round(100*(per_user/(SELECT per_user FROM m WHERE g='control')-1),2) AS lift_pct FROM m ORDER BY 1;
```
