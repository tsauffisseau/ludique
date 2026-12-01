-- Un jeu par ligne, plus la ligne -1 « Jeu non rapproché » qui reçoit les faits sans jeu.
select
    j.jeu_id, j.nom_bgg, j.nom_fr, j.nom_affiche,
    j.annee_sortie, j.annee_edition_fr, j.annee_ref, j.delai_traduction_ans,
    j.periode_naissance, j.epoque_naissance,
    j.a_edition_fr, j.est_prime, j.est_vendu, j.dans_coeur, j.est_temoin,
    j.duree_min, j.duree_classe, j.joueurs_min, j.joueurs_max, j.age_min,
    j.complexite, j.nb_votes_complexite, j.nb_notes_bgg, j.rang_bgg,
    j.est_coop, j.est_solo, j.nb_langues, j.editeurs_fr, j.url_bgg,
    s.score_modernite, s.score_visibilite, s.score_fraicheur, s.score_vitrine, s.raison_vitrine
from {{ ref('int_jeux') }} j
left join {{ ref('int_scores_jeu') }} s using (jeu_id)

union all

select
    cast(-1 as bigint), 'Jeu non rapproché', null, 'Jeu non rapproché',
    null, null, null, null,
    null, null,
    false, false, false, false, false,
    null, null, null, null, null,
    null, null, null, null,
    false, false, null, null, null,
    null, null, null, null, null
