"""Provision isolated replay schemas once, after loading the Olist snapshot."""
from src.batches import KEYS
from src.load_raw import FILES
from src.warehouse import warehouse_engine


def main() -> None:
    with warehouse_engine("setup").begin() as conn:
        sql = conn.exec_driver_sql
        if sql("SELECT current_database()").scalar_one() != "ecommerce_dw":
            raise ValueError("Expected ecommerce_dw")
        sql("CREATE SCHEMA daily_raw")
        sql("CREATE SCHEMA daily_ops")
        for schema in ("daily_raw", "daily_ops"):
            sql(f"GRANT USAGE ON SCHEMA {schema} TO ecommerce_loader, ecommerce_transformer")
        for layer in ("staging", "intermediate", "marts", "reporting", "published"):
            sql(f"CREATE SCHEMA daily_{layer} AUTHORIZATION ecommerce_transformer")
        sql("GRANT USAGE ON SCHEMA daily_published TO ecommerce_reader")
        sql("""ALTER DEFAULT PRIVILEGES FOR ROLE ecommerce_transformer IN SCHEMA daily_published
               GRANT SELECT ON TABLES TO ecommerce_reader""")
        for name in FILES:
            if name in KEYS:
                cols = ", ".join(KEYS[name])
                sql(f"""CREATE TABLE daily_raw.{name}
                        (LIKE raw.{name} INCLUDING DEFAULTS, PRIMARY KEY ({cols}))""")
                sql(f"GRANT SELECT, INSERT, UPDATE ON daily_raw.{name} TO ecommerce_loader")
            else:
                sql(f"CREATE TABLE daily_raw.{name} AS TABLE raw.{name}")
                if not sql(f"SELECT EXISTS(SELECT 1 FROM daily_raw.{name})").scalar():
                    raise ValueError(f"Load the original raw.{name} first")
        sql("GRANT SELECT ON ALL TABLES IN SCHEMA daily_raw TO ecommerce_transformer")
        sql("""CREATE TABLE daily_ops.batches (
               day date PRIMARY KEY, digest text NOT NULL, row_count integer NOT NULL,
               scheduled_for date UNIQUE,
               status text NOT NULL CHECK (status IN ('loaded','published')),
               loaded_at timestamptz DEFAULT now(), published_at timestamptz)""")
        sql("""CREATE TABLE daily_ops.alerts (
               failed_at timestamptz DEFAULT now(), day date NOT NULL,
               stage text NOT NULL, error_type text NOT NULL)""")
        sql("CREATE TABLE daily_ops.changed_orders (order_id text PRIMARY KEY)")
        sql("GRANT SELECT, INSERT ON daily_ops.batches TO ecommerce_loader")
        sql("GRANT INSERT ON daily_ops.alerts TO ecommerce_loader")
        sql("GRANT INSERT, DELETE, SELECT ON daily_ops.changed_orders TO ecommerce_loader")
        sql("GRANT SELECT ON ALL TABLES IN SCHEMA daily_ops TO ecommerce_transformer")
        sql("GRANT UPDATE(status,published_at) ON daily_ops.batches TO ecommerce_transformer")
        sql("GRANT USAGE ON SCHEMA daily_ops TO ecommerce_reader")
        sql("GRANT SELECT ON daily_ops.batches, daily_ops.alerts TO ecommerce_reader")


if __name__ == "__main__":
    main()
