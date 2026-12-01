-- Le calendrier mensuel de Google Trends et des ventes, de janvier 2004 à décembre 2026.
with n as (
    {{ integer_range(0, (var('annee_fin_calendrier') - 2004) * 12 + 11) }}
),
m as (
    select 2004 + cast(floor(n / 12) as integer) as annee, cast(n % 12 as integer) + 1 as mois
    from n
)
select
    make_date(annee, mois, 1) as mois_id,
    annee,
    mois,
    case mois
        when 1 then 'janv.' when 2 then 'févr.' when 3 then 'mars' when 4 then 'avr.'
        when 5 then 'mai' when 6 then 'juin' when 7 then 'juil.' when 8 then 'août'
        when 9 then 'sept.' when 10 then 'oct.' when 11 then 'nov.' else 'déc.'
    end || ' ' || cast(annee as varchar(4)) as libelle,
    mois in (11, 12, 1) as saison_fetes
from m
