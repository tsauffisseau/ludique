-- Une fiche BGG par jeu. Les zéros de BGG (« non renseigné ») deviennent des valeurs nulles.
select
    cast(game_id as bigint)                                            as jeu_id,
    game_name                                                          as nom_bgg,
    cast(year_published as integer)                                    as annee_sortie,
    case when playing_time > 0 then cast(playing_time as double) end   as duree_min,
    case when min_players > 0 then cast(min_players as integer) end    as joueurs_min,
    case when max_players > 0 then cast(max_players as integer) end    as joueurs_max,
    case when min_age > 0 then cast(min_age as integer) end            as age_min,
    cast(weight_complexity as double)                                  as complexite_brute,
    cast(num_weights as integer)                                       as nb_votes_complexite,
    cast(users_rated as integer)                                       as nb_notes_bgg,
    case when bgg_rank > 0 then cast(bgg_rank as integer) end          as rang_bgg,
    dans_classement
from {{ source('landing', 'bgg_jeux') }}
