-- Le calendrier commun des faits annuels : de la plus ancienne parution française datée à
-- la plus récente (au moins jusqu'à 2026, fin des palmarès et des ventes).
{%- set bornes_sql -%}
    select min(annee), greatest(max(annee), {{ var('annee_fin_calendrier') }}) from {{ ref('int_sorties_fr') }}
{%- endset -%}
{%- if execute -%}
    {%- set bornes = run_query(bornes_sql).rows[0] -%}
    {%- set premiere, derniere = bornes[0], bornes[1] -%}
{%- else -%}
    {%- set premiere, derniere = 1900, 2026 -%}
{%- endif %}

with annees as (
    {{ integer_range(premiere, derniere) }}
)
select
    a.n as annee,
    p.periode_id,
    e.epoque_id
from annees a
left join {{ ref('periodes') }} p on a.n <= p.annee_fin and (p.annee_debut is null or a.n >= p.annee_debut)
left join {{ ref('epoques') }} e on a.n <= e.annee_fin and (e.annee_debut is null or a.n >= e.annee_debut)
