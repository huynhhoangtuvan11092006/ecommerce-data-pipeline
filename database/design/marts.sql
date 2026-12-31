-- Target grain and integrity contract for dbt models. Design only, not bootstrap SQL.
BEGIN;
CREATE SCHEMA IF NOT EXISTS marts;

-- One buyer across all orders. Do not choose an arbitrary delivery address.
CREATE TABLE marts.dim_customers (
    customer_key TEXT PRIMARY KEY,
    customer_unique_id TEXT NOT NULL UNIQUE
);

CREATE TABLE marts.dim_products (
    product_key TEXT PRIMARY KEY,
    product_id TEXT NOT NULL UNIQUE,
    product_category_name TEXT,
    category_label TEXT NOT NULL,
    product_weight_g INTEGER
);

-- Current seller only.
CREATE TABLE marts.dim_sellers (
    seller_key TEXT PRIMARY KEY,
    seller_id TEXT NOT NULL UNIQUE,
    seller_city TEXT,
    seller_state TEXT,
    seller_zip_code_prefix TEXT
);

CREATE TABLE marts.dim_date (
    date_key INTEGER PRIMARY KEY,
    calendar_date DATE NOT NULL UNIQUE,
    calendar_year INTEGER NOT NULL,
    calendar_quarter SMALLINT NOT NULL CHECK (calendar_quarter BETWEEN 1 AND 4),
    calendar_month SMALLINT NOT NULL CHECK (calendar_month BETWEEN 1 AND 12),
    CHECK (date_key = calendar_year * 10000 + calendar_month * 100 + EXTRACT(DAY FROM calendar_date)),
    CHECK (calendar_year = EXTRACT(YEAR FROM calendar_date)
       AND calendar_quarter = EXTRACT(QUARTER FROM calendar_date)
       AND calendar_month = EXTRACT(MONTH FROM calendar_date))
);

-- One order across all statuses. Totals retain missing values for absent branches.
CREATE TABLE marts.fct_orders (
    order_id TEXT PRIMARY KEY,
    customer_key TEXT NOT NULL REFERENCES marts.dim_customers(customer_key),
    purchase_date_key INTEGER NOT NULL REFERENCES marts.dim_date(date_key),
    order_status TEXT NOT NULL,
    customer_state TEXT,
    customer_city TEXT,
    purchased_at TIMESTAMP NOT NULL,
    approved_at TIMESTAMP,
    handed_to_carrier_at TIMESTAMP,
    delivered_at TIMESTAMP,
    estimated_delivery_at TIMESTAMP,
    item_count INTEGER NOT NULL CHECK (item_count >= 0),
    payment_count INTEGER NOT NULL CHECK (payment_count >= 0),
    review_count INTEGER NOT NULL CHECK (review_count >= 0),
    item_total NUMERIC(18,2),
    freight_total NUMERIC(18,2),
    payment_total NUMERIC(18,2),
    avg_review_score NUMERIC,
    delivery_days NUMERIC CHECK (delivery_days >= 0),
    is_on_time BOOLEAN,
    CHECK (delivered_at IS NULL OR delivered_at >= purchased_at)
);

-- One item line, including separate lines with the same product and price.
CREATE TABLE marts.fct_order_items (
    order_id TEXT NOT NULL,
    order_item_id INTEGER NOT NULL,
    customer_key TEXT NOT NULL REFERENCES marts.dim_customers(customer_key),
    purchase_date_key INTEGER NOT NULL REFERENCES marts.dim_date(date_key),
    product_key TEXT NOT NULL REFERENCES marts.dim_products(product_key),
    seller_key TEXT NOT NULL REFERENCES marts.dim_sellers(seller_key),
    order_status TEXT NOT NULL,
    price NUMERIC(12,2) NOT NULL CHECK (price >= 0),
    freight_value NUMERIC(12,2) NOT NULL CHECK (freight_value >= 0),
    PRIMARY KEY (order_id, order_item_id)
);

-- One payment sequence. Payment timestamps are not supplied in Olist.
CREATE TABLE marts.fct_payments (
    order_id TEXT NOT NULL,
    payment_sequential INTEGER NOT NULL,
    customer_key TEXT NOT NULL REFERENCES marts.dim_customers(customer_key),
    purchase_date_key INTEGER NOT NULL REFERENCES marts.dim_date(date_key),
    order_status TEXT NOT NULL,
    payment_type TEXT NOT NULL,
    payment_installments INTEGER NOT NULL CHECK (payment_installments >= 0),
    payment_value NUMERIC(12,2) NOT NULL CHECK (payment_value >= 0),
    PRIMARY KEY (order_id, payment_sequential)
);
COMMIT;
