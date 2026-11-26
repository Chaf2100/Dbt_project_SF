{% macro generate_schema_name(custom_schema_name, node) -%}
    {#- ACC/PROD: clean layer names. DEV/TEST: <prefix>_<layer> -#}
    {%- set default_schema = target.schema -%}
    {%- if custom_schema_name is none -%}
        {{ default_schema }}
    {%- elif target.name in ['acc', 'prod'] -%}
        {{ custom_schema_name | trim | upper }}
    {%- else -%}
        {{ default_schema }}_{{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}