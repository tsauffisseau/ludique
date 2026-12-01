-- Une ligne par jeu et par mois d'intérêt Google. Un jeu témoin suivi aussi comme jeu primé
-- garde sa série « jeu » : c'est elle qui a servi aux métriques.
with jeux as (
    select jeu_id, mois_id, indice_dixit, valeur_brute, requete, 'jeu' as serie
    from {{ ref('stg_trends__mensuel') }}
),
temoins as (
    select t.jeu_id, s.mois_id, s.indice_dixit, s.valeur_brute, s.requete, 'témoin' as serie
    from {{ ref('stg_trends__temoins') }} s
    join {{ ref('int_temoins') }} t on t.nom_temoin = s.nom_temoin
    where t.jeu_id not in (select jeu_id from jeux)
)
select * from jeux
union all
select * from temoins
