"""
Ingestion layer: load the raw CSV files into Snowflake RAW_DB.LANDING.

Pattern (idempotent, safe to re-run):
  1. create file format + internal stage (if needed)
  2. PUT the local CSV file into the stage
  3. TRUNCATE + COPY INTO the raw table (all columns VARCHAR + audit columns)

New source file?  Add one entry to TABLES. Nothing else changes.

Run:  python ingestion/load_raw.py              -> all tables
      python ingestion/load_raw.py bookings     -> one table
"""
import os
import sys
from pathlib import Path

import snowflake.connector

DATA_DIR = Path(__file__).parent / "data"
DATABASE = "RAW_DB"
SCHEMA = "LANDING"
STAGE = "CSV_STAGE"
FILE_FORMAT = "CSV_FORMAT"
DELIMITER = os.getenv("CSV_DELIMITER", ",")   # set to ; for Dutch Excel exports

# raw table -> (csv file, target columns in the SAME ORDER as the csv columns)
TABLES = {
    "BOOKINGS": ("raw_bookings.csv", [
        "RESERVATION_ID", "LICENSE_PLATE", "CUSTOMER_ID", "KM",
        "BOOKING_DATE", "RESERVATION_START", "RESERVATION_STOP"]),
    "CARS": ("raw_cars.csv", [
        "LICENSE_PLATE", "POSTCODE", "CAR_TYPE", "FLEET_GROUP"]),
    "CUSTOMERS": ("raw_Customers.csv", [
        "CUSTOMER_ID", "SUBSCRIPTION_NAME"]),
}


def connect():
    """Same environment variables as dbt uses (scripts/dev_env.ps1)."""
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        private_key_file=os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"],
        role="DBT_ROLE",
        warehouse="DBT_WH",
        database=DATABASE,
        schema=SCHEMA,
        session_parameters={"QUERY_TAG": "dbt_project_sf|ingestion"},
    )


def prepare(cur):
    cur.execute(f"""
        CREATE OR REPLACE FILE FORMAT {FILE_FORMAT}
          TYPE = CSV
          FIELD_DELIMITER = '{DELIMITER}'
          SKIP_HEADER = 1
          FIELD_OPTIONALLY_ENCLOSED_BY = '"'
          TRIM_SPACE = TRUE
          EMPTY_FIELD_AS_NULL = TRUE
          NULL_IF = ('', 'NULL')""")
    cur.execute(f"CREATE STAGE IF NOT EXISTS {STAGE} FILE_FORMAT = {FILE_FORMAT}")


def load_table(cur, table, file_name, columns):
    path = DATA_DIR / file_name
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")

    column_ddl = ",\n            ".join(f"{c} VARCHAR" for c in columns)
    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {table} (
            {column_ddl},
            _SOURCE_FILE       VARCHAR,
            _SOURCE_ROW_NUMBER NUMBER,
            _LOADED_AT         TIMESTAMP_LTZ
        )""")

    # 1. upload the local file to the internal stage (compressed to .gz)
    cur.execute(f"PUT 'file://{path.resolve().as_posix()}' @{STAGE} "
                f"AUTO_COMPRESS = TRUE OVERWRITE = TRUE")

    # 2. full reload: empty the table, copy by column position + audit columns
    positions = ", ".join(f"${i}" for i in range(1, len(columns) + 1))
    cur.execute(f"TRUNCATE TABLE {table}")
    cur.execute(f"""
        COPY INTO {table} ({", ".join(columns)}, _SOURCE_FILE, _SOURCE_ROW_NUMBER, _LOADED_AT)
        FROM (
            SELECT {positions}, METADATA$FILENAME, METADATA$FILE_ROW_NUMBER, CURRENT_TIMESTAMP()
            FROM @{STAGE}/{file_name}.gz
        )
        FILE_FORMAT = (FORMAT_NAME = {FILE_FORMAT})
        ON_ERROR = 'ABORT_STATEMENT'
        FORCE = TRUE""")

    rows = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"  {table:<10} <- {file_name:<20} {rows:>8} rows")


def main():
    only = [arg.upper() for arg in sys.argv[1:]]
    with connect() as conn, conn.cursor() as cur:
        prepare(cur)
        print(f"Loading into {DATABASE}.{SCHEMA} (delimiter '{DELIMITER}')")
        for table, (file_name, columns) in TABLES.items():
            if only and table not in only:
                continue
            load_table(cur, table, file_name, columns)
    print("Done.")


if __name__ == "__main__":
    main()