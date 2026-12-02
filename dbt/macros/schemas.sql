{#- Les schémas portent leur nom de couche (staging, intermediate, marts, seeds),
    sans préfixe : ludique.marts.dim_jeu sur Databricks, marts.dim_jeu dans duckdb. -#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name if custom_schema_name else target.schema }}
{%- endmacro %}
