-- Le poids de chaque classe de critère dans le score de modernité.
--
-- On compare les jeux du cœur (primés ou vendus) publiés en français depuis 2019 à ceux
-- publiés avant. Poids = log(part de la classe chez les récents / part chez les anciens),
-- avec un lissage de Laplace (+1) pour les classes rares. Positif : la classe est plus
-- fréquente aujourd'hui ; négatif : elle appartient plutôt aux époques passées.
with groupes as (
    select
        s.jeu_id,
        case when s.annee >= {{ var('annee_norme_actuelle') }} then 'récent' else 'ancien' end as groupe
    from {{ ref('int_sorties_fr') }} s
    join {{ ref('int_jeux') }} j on j.jeu_id = s.jeu_id
    where j.dans_coeur
),
c as (
    select m.critere, m.classe, g.groupe
    from {{ ref('int_modernite_criteres') }} m
    join groupes g on g.jeu_id = m.jeu_id
),
classes as (select distinct critere, classe from {{ ref('int_modernite_criteres') }}),
nb_classes as (select critere, count(*) as b from classes group by critere),
effectifs as (select critere, groupe, count(*) as n from c group by critere, groupe),
comptes as (select critere, classe, groupe, count(*) as k from c group by critere, classe, groupe),
parts as (
    select
        cl.critere,
        cl.classe,
        (coalesce(kr.k, 0) + 1.0) / (nr.n + nb.b) as part_recents,
        (coalesce(ka.k, 0) + 1.0) / (na.n + nb.b) as part_anciens
    from classes cl
    join nb_classes nb on nb.critere = cl.critere
    join effectifs nr on nr.critere = cl.critere and nr.groupe = 'récent'
    join effectifs na on na.critere = cl.critere and na.groupe = 'ancien'
    left join comptes kr on kr.critere = cl.critere and kr.classe = cl.classe and kr.groupe = 'récent'
    left join comptes ka on ka.critere = cl.critere and ka.classe = cl.classe and ka.groupe = 'ancien'
)
select critere, classe, part_recents, part_anciens, ln(part_recents / part_anciens) as poids
from parts
