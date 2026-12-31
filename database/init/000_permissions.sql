-- Run as the setup user before creating raw tables.
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS intermediate;
CREATE SCHEMA IF NOT EXISTS marts;
CREATE SCHEMA IF NOT EXISTS reporting;

GRANT USAGE ON SCHEMA raw TO ecommerce_loader, ecommerce_transformer;
ALTER DEFAULT PRIVILEGES IN SCHEMA raw
    GRANT SELECT, INSERT, TRUNCATE ON TABLES TO ecommerce_loader;
ALTER DEFAULT PRIVILEGES IN SCHEMA raw
    GRANT SELECT ON TABLES TO ecommerce_transformer;

GRANT USAGE, CREATE ON SCHEMA staging, intermediate, marts, reporting TO ecommerce_transformer;
GRANT USAGE ON SCHEMA reporting TO ecommerce_reader;
ALTER DEFAULT PRIVILEGES FOR ROLE ecommerce_transformer IN SCHEMA reporting
    GRANT SELECT ON TABLES TO ecommerce_reader;
