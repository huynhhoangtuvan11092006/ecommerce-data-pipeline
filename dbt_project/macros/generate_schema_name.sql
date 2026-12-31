{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if target.name == 'local' and target.database == 'ecommerce_dw'
           and node.package_name == 'ecommerce' -%}
        {%- set schema = (custom_schema_name or target.schema) | trim -%}
        {%- if schema not in ['staging', 'intermediate', 'marts', 'reporting'] -%}
            {{ exceptions.raise_compiler_error('Unexpected warehouse schema: ' ~ schema) }}
        {%- endif -%}
        {{ ('daily_' if var('replay_date', '') else '') ~ schema }}
    {%- else -%}
        {{ default__generate_schema_name(custom_schema_name, node) }}
    {%- endif -%}
{%- endmacro %}
