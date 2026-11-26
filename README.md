# Dbt_project_SF

dbt project on Snowflake for car-sharing bookings.
Layers: ingestion (RAW_DB) -> staging -> intermediate -> datamart.

## Run locally
1. `.\.venv\Scripts\Activate.ps1`
2. `. .\scripts\dev_env.ps1`
3. `dbt deps` then `dbt build`

## Environments
DEV = DBT_DEV (feature branches) | TEST = DBT_TEST (pull requests)
ACC = DBT_ACC (develop) | PROD = DBT_PROD (main, approval required)

## Way of working
feature/* -> PR into develop -> release PR develop -> main -> tag vX.Y.Z