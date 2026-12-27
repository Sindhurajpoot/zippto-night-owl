import duckdb
con=duckdb.connect()
con.execute(open('sql/clean.sql').read())
for block in open('sql/questions.sql').read().split('-- ')[1:]:
    name,q=block.split('\n',1)
    print(name); print(con.sql(q.strip().rstrip(';')).df().to_string(index=False))
con.execute("COPY (SELECT order_id,customer_id,store_id,city,ts,hr,period,experiment_group,gmv,refund,discount,delivery_fee,net_revenue,rider_cost,packaging,store_cost,(delivered_minutes<=promised_minutes) on_time,since_launch FROM orders) TO 'data/orders_clean.parquet'")
con.execute("COPY store_nights TO 'data/store_nights.csv' (HEADER)")
