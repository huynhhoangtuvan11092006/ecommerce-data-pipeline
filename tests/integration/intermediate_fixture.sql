-- Run only in the empty disposable database after the three design scripts.
BEGIN;
INSERT INTO raw.orders (order_id, customer_id, order_status, order_purchase_timestamp,
    order_delivered_customer_date, order_estimated_delivery_date, _source_file, _load_id)
VALUES ('A','C','delivered','2018-01-01 12:00','2018-01-02 18:00','2018-01-02','fixture',gen_random_uuid()),
       ('B','D','canceled','2018-01-01',NULL,NULL,'fixture',gen_random_uuid());
INSERT INTO raw.order_items (order_id, price, freight_value, _source_file, _load_id)
VALUES ('A','59','13.07','fixture',gen_random_uuid()), ('A','59','13.07','fixture',gen_random_uuid());
INSERT INTO raw.order_payments (order_id, payment_value, _source_file, _load_id)
VALUES ('A','124.14','fixture',gen_random_uuid()), ('A','20','fixture',gen_random_uuid());
INSERT INTO raw.order_reviews (order_id, review_score, _source_file, _load_id)
VALUES ('A','4','fixture',gen_random_uuid()), ('A','2','fixture',gen_random_uuid());
DO $$
BEGIN
    IF (SELECT COUNT(*) FROM intermediate.int_orders_enriched) <> 2
       OR NOT EXISTS (SELECT FROM intermediate.int_orders_enriched WHERE order_id = 'A'
           AND item_total = 118 AND freight_total = 26.14 AND payment_total = 144.14
           AND avg_review_score = 3 AND delivery_days = 1.25 AND is_on_time)
       OR NOT EXISTS (SELECT FROM intermediate.int_orders_enriched WHERE order_id = 'B'
           AND payment_count = 0 AND payment_total IS NULL AND is_on_time IS NULL)
    THEN RAISE EXCEPTION 'Order aggregation or delivery check failed';
    END IF;
END $$;
ROLLBACK;
