
INSERT INTO organizations (id,name,slug) VALUES
 ('00000000-0000-0000-0000-000000000001','Analytics benchmark','analytics-benchmark'),
 ('00000000-0000-0000-0000-000000000002','Foreign benchmark','foreign-benchmark');
INSERT INTO restaurants (id,organization_id,name,created_at,updated_at)
SELECT n,
        CASE WHEN n = 3 THEN '00000000-0000-0000-0000-000000000002'::uuid
             ELSE '00000000-0000-0000-0000-000000000001'::uuid END,
        'Benchmark branch ' || n, '2025-12-01', '2025-12-01'
FROM generate_series(1,3) n;
INSERT INTO menus (menu_id,restaurant_id,name)
SELECT branch*100 + n, branch, 'Menu ' || n
FROM generate_series(1,3) branch CROSS JOIN generate_series(1,10) n;
INSERT INTO menu_items (menu_item_id,menu_id,name,price,is_available)
SELECT branch*1000 + n, branch*100 + (n-1)/10 + 1, 'Item ' || n, 11.25, true
FROM generate_series(1,3) branch CROSS JOIN generate_series(1,100) n;

INSERT INTO orders (order_id, restaurant_id, status, payment_status, subtotal, total, created_at, updated_at)
SELECT n, CASE WHEN n <= 100000 THEN 1 WHEN n <= 135000 THEN 2 ELSE 3 END,
       CASE WHEN n%100 < 70 THEN 'COMPLETED' WHEN n%100 < 80 THEN 'READY'
            WHEN n%100 < 90 THEN 'CANCELLED' ELSE 'DRAFT' END,
       CASE WHEN n%3=0 THEN 'PAID' ELSE 'UNPAID' END,
       28.75*(1+n%4), 28.75*(1+n%4), created_at, created_at
FROM generate_series(1,180000) n
CROSS JOIN LATERAL (
    SELECT timestamp '2026-12-05 02:15:00' -
           (1 + (n::bigint*10007)%31536000) * interval '1 second' AS created_at
) t;
INSERT INTO order_items
(order_id, menu_item_id, quantity, unit_price, item_name, line_total,
 item_snapshot_id, menu_snapshot_id, menu_snapshot_name)
SELECT o.order_id, CASE WHEN o.order_id%101=0 THEN NULL ELSE i.menu_item_id END,
       q, amount, i.name, q*amount,
       CASE WHEN o.order_id%17<>0 AND o.order_id%101<>0 THEN i.menu_item_id END,
       CASE WHEN o.order_id%17<>0 AND o.order_id%101<>0 THEN m.menu_id END,
       CASE WHEN o.order_id%17<>0 AND o.order_id%101<>0 THEN m.name END
FROM orders o
CROSS JOIN (VALUES (1,11.25::numeric),(2,17.50::numeric)) line(line_number,amount)
CROSS JOIN LATERAL (SELECT 1 + o.order_id%4 AS q) v
JOIN menu_items i ON i.menu_item_id=o.restaurant_id*1000+(o.order_id*line_number)%100+1
JOIN menus m ON m.menu_id=i.menu_id;

INSERT INTO inventory_ingredients
(id,restaurant_id,name,normalized_name,unit,reorder_threshold,is_active,created_at,updated_at)
SELECT branch*100+n,branch,'Ingredient '||n,'ingredient '||n,
       CASE n%3 WHEN 0 THEN 'g' WHEN 1 THEN 'ml' ELSE 'piece' END,
       5,true,'2025-12-01','2025-12-01'
FROM generate_series(1,3) branch CROSS JOIN generate_series(1,40) n;
INSERT INTO inventory_balances (ingredient_id,quantity,version)
SELECT id, CASE WHEN id%5=0 THEN 0 ELSE 105 END, 1 FROM inventory_ingredients;
INSERT INTO inventory_movements
(ingredient_id,kind,quantity_delta,balance_after,version_after,reason,order_id,idempotency_key,occurred_at)
SELECT o.restaurant_id*100+(o.order_id%40)+1,'consumption',-1,105,1,'Synthetic fixture',
       o.order_id,NULL,o.created_at AT TIME ZONE 'UTC'
FROM orders o WHERE o.order_id%11=0 AND o.status='COMPLETED'
UNION ALL
SELECT i.id,'waste',-1.25,105,1,'Synthetic fixture',NULL,
       'waste-'||k,timestamptz '2026-12-05 01:00Z'- k*interval '8 hours'
FROM inventory_ingredients i CROSS JOIN generate_series(0,199) k;

INSERT INTO analytics_report_coverage (restaurant_id,organization_id,observed_at,source,reason)
SELECT id,organization_id,'2025-12-05 00:00Z','maintenance','Synthetic fixture' FROM restaurants;
INSERT INTO inventory_stockout_intervals
(organization_id,restaurant_id,ingredient_id,opening_origin,opened_at,closed_at,closing_cause)
SELECT r.organization_id,r.id,i.id,
       CASE WHEN k=6 THEN 'baseline' ELSE 'depleted' END,
       t.opened_at, CASE WHEN k<>0 OR i.id%5<>0 THEN t.opened_at+interval '2 hours' END,
       CASE WHEN k<>0 OR i.id%5<>0 THEN 'replenished' END
FROM inventory_ingredients i JOIN restaurants r ON r.id=i.restaurant_id
CROSS JOIN generate_series(0,6) k
CROSS JOIN LATERAL (
    SELECT timestamptz '2026-12-05 00:00Z' - k*interval '52 days' AS opened_at
) t;
INSERT INTO catalog_availability_intervals
(organization_id,restaurant_id,item_id,item_name,enabled,opening_cause,opened_at,closed_at,closing_cause)
SELECT r.organization_id,r.id,i.menu_item_id,i.name,k%2=0,
       CASE WHEN k=6 THEN 'baseline' WHEN k%2=0 THEN 'enabled' ELSE 'disabled' END,
       t.opened_at,CASE WHEN k>0 THEN t.opened_at+interval '52 days' END,
       CASE WHEN k=0 THEN NULL WHEN k%2=0 THEN 'disabled' ELSE 'enabled' END
FROM menu_items i JOIN menus m ON m.menu_id=i.menu_id JOIN restaurants r ON r.id=m.restaurant_id
CROSS JOIN generate_series(0,6) k
CROSS JOIN LATERAL (
    SELECT timestamptz '2026-12-05 00:00Z' - k*interval '52 days' AS opened_at
) t;
ANALYZE;
