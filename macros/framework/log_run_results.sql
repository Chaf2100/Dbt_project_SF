{% macro log_run_results(results) %}
  {#- Traceability: who ran what, where, from which Git commit, with what result -#}
  {% if execute %}
    {% set ns = namespace(ok=0, failed=0) %}
    {% for r in results %}
      {% if r.status in ['error', 'fail'] %}
        {% set ns.failed = ns.failed + 1 %}
      {% else %}
        {% set ns.ok = ns.ok + 1 %}
      {% endif %}
    {% endfor %}

    {% set audit_schema = target.database ~ '.AUDIT' %}

    {% set create_schema %}
      create schema if not exists {{ audit_schema }}
    {% endset %}

    {% set create_table %}
      create table if not exists {{ audit_schema }}.DBT_RUN_LOG (
          invocation_id  varchar,
          run_started_at timestamp_tz,
          logged_at      timestamp_tz,
          target_name    varchar,
          dbt_command    varchar,
          git_sha        varchar,
          git_ref        varchar,
          triggered_by   varchar,
          nodes_ok       integer,
          nodes_failed   integer
      )
    {% endset %}

    {% set insert_row %}
      insert into {{ audit_schema }}.DBT_RUN_LOG
      select
          '{{ invocation_id }}',
          '{{ run_started_at }}'::timestamp_tz,
          current_timestamp(),
          '{{ target.name }}',
          '{{ flags.WHICH }}',
          '{{ env_var("GIT_SHA", "local") }}',
          '{{ env_var("GIT_REF", "local") }}',
          '{{ env_var("GITHUB_ACTOR", env_var("USERNAME", "unknown")) }}',
          {{ ns.ok }},
          {{ ns.failed }}
    {% endset %}

    {% do run_query(create_schema) %}
    {% do run_query(create_table) %}
    {% do run_query(insert_row) %}
  {% endif %}
{% endmacro %}