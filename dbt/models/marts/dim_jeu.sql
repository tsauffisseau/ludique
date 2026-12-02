-- Un jeu par ligne, plus la ligne -1 « Jeu non rapproché » qui reçoit les faits sans jeu.
select
    j.jeu_id, j.nom_bgg, j.nom_fr, j.nom_affiche,
    j.annee_sortie, j.annee_edition_fr, j.annee_ref, j.delai_traduction_ans,
    j.periode_naissance, j.epoque_naissance,
    j.a_edition_fr, j.est_prime, j.est_vendu, j.dans_coeur, j.est_temoin,
    j.duree_min, j.duree_classe, j.joueurs_min, j.joueurs_max, j.age_min,
    j.complexite, j.nb_votes_complexite, j.nb_notes_bgg, j.rang_bgg,
    j.est_coop, j.est_solo, j.nb_langues, j.editeurs_fr, j.url_bgg,
    j.volume_boite_l, j.taille_boite, j.nb_illustrateurs, j.est_finance_participatif, j.a_figurines,
    sg.segment_id,
    g.jeu_id is not null as est_suivi_recherches,
    px.prix_median_constant,
    s.score_modernite, s.score_visibilite, s.score_fraicheur, s.score_vitrine, s.raison_vitrine
from {{ ref('int_jeux') }} j
left join {{ ref('int_scores_jeu') }} s using (jeu_id)
left join {{ ref('int_segments_jeux') }} sg using (jeu_id)
left join (select distinct jeu_id from {{ ref('stg_trends__metriques') }}) g using (jeu_id)
left join (
    select bgg_id as jeu_id, round(median(prix_public_constant), 2) as prix_median_constant
    from {{ ref('int_prix_ventes') }}
    where bgg_id is not null and type_ligne = 'jeu'
    group by bgg_id
) px using (jeu_id)

union all

select
    cast(-1 as bigint), 'Jeu non rapproché', null, 'Jeu non rapproché',
    null, null, null, null,
    null, null,
    false, false, false, false, false,
    null, null, null, null, null,
    null, null, null, null,
    false, false, null, null, null,
    null, null, 0, false, false,
    null,
    false,
    null,
    null, null, null, null, null
