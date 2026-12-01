-- Les scores de la vitrine (définition : docs/05_construction.md, section Les scores).
--
-- Modernité (0 à 100) : à quel point le jeu ressemble aux jeux qui percent depuis 2019 plutôt
--   qu'à ceux qui perçaient avant. Somme des poids de ses classes de critères
--   (int_modernite_poids), ramenée entre 0 et 100 par une sigmoïde : 50 = neutre.
-- Visibilité (0 à 100) : le plus fort de trois signaux français, chacun entre 0 et 1.
-- Fraîcheur (0 à 100) : 100 pour l'année en cours, divisée par deux tous les 6 ans.
-- Vitrine (0 à 100) : moyenne géométrique de la modernité et de la visibilité, multipliée par
--   un bonus de fraîcheur continu (décision D2), pour les jeux publiés en français depuis 2005
--   (avant, ce sont des classiques que le public connaît déjà).
with j as (select * from {{ ref('int_jeux') }}),
modernite as (
    -- Deux attributs connus au moins (sur durée, complexité, âge, joueurs), sinon pas de score.
    select
        c.jeu_id,
        case when sum(case when c.est_mecanique then 0 else 1 end) >= 2 then
            round(100 / (1 + exp(-sum(p.poids))), 1)
        end as score_modernite
    from {{ ref('int_modernite_criteres') }} c
    join {{ ref('int_modernite_poids') }} p on p.critere = c.critere and p.classe = c.classe
    group by c.jeu_id
),
-- Signal prix : lauréat 1, prix spécial 0,8, nommé 0,6, recommandé 0,4 ; un prix allemand
-- compte 0,6 fois un As d'Or ; le poids est divisé par deux tous les 8 ans.
prix as (
    select
        bgg_id as jeu_id,
        max(
            case statut_code when 'winner' then 1.0 when 'special' then 0.8 when 'nominee' then 0.6 else 0.4 end
            * case when prix_code = 'as_dor' then 1.0 else 0.6 end
            * power(0.5, ({{ var('annee_fin_calendrier') }} - annee) / {{ var('demi_vie_prix_ans') }}.0)
        ) as signal_prix
    from {{ ref('int_prix_rapproches') }}
    where fiable
    group by bgg_id
),
meilleur_prix as (
    select jeu_id, libelle_prix
    from (
        select
            p.bgg_id as jeu_id,
            case
                when p.statut_code = 'winner' then r.prix || ' ' || cast(p.annee as varchar(4))
                else 'sélection ' || r.prix || ' ' || cast(p.annee as varchar(4))
            end as libelle_prix,
            row_number() over (
                partition by p.bgg_id
                order by
                    case when p.statut_code = 'winner' then 0 else 1 end,
                    case when p.prix_code = 'as_dor' then 0 else 1 end,
                    p.annee desc
            ) as r
        from {{ ref('int_prix_rapproches') }} p
        join {{ ref('ref_prix') }} r on r.award = p.prix_code
        where p.fiable
    ) x
    where r = 1
),
-- Ventes et recherches en échelle logarithmique : passer de 1 à 4 captures compte plus que
-- de 15 à 19, et un pic à 100 (Trio) vaut 0,83 quand Dixit (245) vaut 1.
ventes as (
    select
        bgg_id as jeu_id,
        count(distinct date_capture) as nb_captures,
        least(ln(1 + count(distinct date_capture)) / ln(1 + {{ var('captures_ventes_pleines') }}), 1.0)
            as signal_ventes
    from {{ ref('int_ventes_rapprochees') }}
    where bgg_id is not null
    group by bgg_id
),
recherches as (
    select jeu_id, least(ln(1 + indice_pic) / ln(1 + {{ var('indice_pic_plein') }}), 1.0) as signal_recherches
    from {{ ref('stg_trends__metriques') }}
    where mesurable_brut and not pic_avant_sortie and not ambigu  -- homonymes (« Fight jeu ») écartés
),
scores as (
    select
        j.jeu_id,
        j.annee_ref,
        j.a_edition_fr,
        j.duree_min,
        j.est_coop,
        j.est_solo,
        m.score_modernite,
        coalesce(p.signal_prix, 0)        as signal_prix,
        coalesce(v.signal_ventes, 0)      as signal_ventes,
        coalesce(r.signal_recherches, 0)  as signal_recherches,
        v.nb_captures,
        mp.libelle_prix
    from j
    left join modernite m on m.jeu_id = j.jeu_id
    left join prix p on p.jeu_id = j.jeu_id
    left join ventes v on v.jeu_id = j.jeu_id
    left join recherches r on r.jeu_id = j.jeu_id
    left join meilleur_prix mp on mp.jeu_id = j.jeu_id
),
visibilite as (
    select
        *,
        round(100 * greatest(signal_prix, signal_ventes, signal_recherches), 1) as score_visibilite,
        round(100 * power(0.5, greatest({{ var('annee_fin_calendrier') }} - annee_ref, 0)
            / {{ var('demi_vie_fraicheur_ans') }}.0), 1) as score_fraicheur
    from scores
),
vitrine as (
    select
        *,
        case
            when a_edition_fr and annee_ref >= {{ var('annee_classiques') }} and score_modernite is not null
            then round(sqrt(score_modernite * score_visibilite)
                * (1 - {{ var('poids_fraicheur') }} + {{ var('poids_fraicheur') }} * score_fraicheur / 100), 1)
        end as score_vitrine
    from visibilite
)
select
    jeu_id,
    score_modernite,
    score_visibilite,
    score_fraicheur,
    score_vitrine,
    case when score_vitrine > 0 then
        case
            when annee_ref >= {{ var('annee_norme_actuelle') }} then 'Jeu de l’époque actuelle'
            when score_modernite >= 70 then 'En avance sur son époque'
            else 'Valeur sûre'
        end
        || ' : '
        || concat_ws(', ',
            case when duree_min is not null then cast(cast(round(duree_min) as integer) as varchar(5)) || ' minutes' end,
            case when est_coop then 'coopératif' when est_solo then 'jouable en solo' end,
            case
                when signal_prix > 0 and signal_prix >= signal_ventes and signal_prix >= signal_recherches
                    then libelle_prix
                when signal_ventes > 0 and signal_ventes >= signal_recherches
                    then cast(nb_captures as varchar(5)) || ' fois dans les meilleures ventes'
                when signal_recherches > 0 then 'très recherché en France'
            end
        )
    end as raison_vitrine
from vitrine
