{% macro drop_schemas_by_prefix(prefix) %}
  {#- Cleanup of temporary CI schemas. Only allowed on target 'test'. -#}
  {% if target.name != 'test' %}
    {{ exceptions.raise_compiler_error("drop_schemas_by_prefix only runs on target 'test', not '" ~ target.name ~ "'") }}
  {% endif %}

  {% set find_sql %}
    select schema_name
    from {{ target.database }}.information_schema.schemata
    where schema_name = upper('{{ prefix }}')
       or startswith(schema_name, upper('{{ prefix }}') || '_')
  {% endset %}

  {% for s in run_query(find_sql).columns[0].values() %}
    {% do run_query('drop schema if exists ' ~ target.database ~ '.' ~ s ~ ' cascade') %}
    {{ log('Dropped schema ' ~ target.database ~ '.' ~ s, info=True) }}
  {% endfor %}
{% endmacro %}