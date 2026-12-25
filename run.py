"""Run from repo root: python run.py  -> cleans data, answers the 12 questions, saves dashboard data."""
import duckdb, re
con=duckdb.connect()
con.execute(open('sql/01_clean.sql').read())
out=["# Answer table\n"]
for block in re.split(r'(?m)^(?=-- Q)',open('sql/02_questions.sql').read()):
    if not block.strip(): continue
    title,q=block.split('\n',1)
    ans=con.execute(q).df().to_string(index=False)
    print(title,'\n'+ans)
    out.append(f"## {title[3:]}\n\n```\n{ans}\n```\n\n```sql\n{q.strip()}\n```\n")
open('ANSWERS.md','w').write('\n'.join(out))
con.execute("""COPY (SELECT order_id,customer_id,store_id,city,ts,week,hr,is_night,since_launch,gmv,discount,delivery_fee,refund,
 revenue,rider_cost,packaging,(delivered_minutes<=promised_minutes) AS on_time,
 coalesce(experiment_group,'unassigned') AS grp FROM orders LEFT JOIN read_csv('raw/experiment_assignment.csv') USING(customer_id))
 TO 'data/orders.parquet' (FORMAT parquet, COMPRESSION zstd)""")
con.execute("COPY store_nights TO 'data/store_nights.csv' (HEADER)")
