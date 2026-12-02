{#- Les rares fonctions qui diffèrent entre duckdb et Databricks SQL. -#}

{# Éclate « Éditeur A | Éditeur B » en une ligne par éditeur (à utiliser dans un SELECT). #}
{% macro explode_publishers(col) %}{{ return(adapter.dispatch('explode_publishers', 'ludique')(col)) }}{% endmacro %}
{% macro default__explode_publishers(col) %}unnest(string_split({{ col }}, ' | ')){% endmacro %}
{% macro databricks__explode_publishers(col) %}explode(split({{ col }}, ' \| ')){% endmacro %}

{# Valeurs distinctes triées, jointes par un séparateur. #}
{% macro string_agg_sorted(col, sep) %}{{ return(adapter.dispatch('string_agg_sorted', 'ludique')(col, sep)) }}{% endmacro %}
{% macro default__string_agg_sorted(col, sep) %}string_agg(distinct {{ col }}, '{{ sep }}' order by {{ col }}){% endmacro %}
{% macro databricks__string_agg_sorted(col, sep) %}array_join(array_sort(collect_set({{ col }})), '{{ sep }}'){% endmacro %}

{# Une ligne par entier de lo à hi inclus, colonne n. #}
{% macro integer_range(lo, hi) %}{{ return(adapter.dispatch('integer_range', 'ludique')(lo, hi)) }}{% endmacro %}
{% macro default__integer_range(lo, hi) %}select cast(range as integer) as n from range({{ lo }}, ({{ hi }}) + 1){% endmacro %}
{% macro databricks__integer_range(lo, hi) %}select explode(sequence({{ lo }}, {{ hi }})) as n{% endmacro %}

{# Le premier jour du mois d'une date, en type date. #}
{% macro month_start(col) %}cast(date_trunc('month', {{ col }}) as date){% endmacro %}

