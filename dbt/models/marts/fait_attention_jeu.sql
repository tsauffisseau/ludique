-- Une ligne par jeu suivi sur Google. Non mesurable : trop peu cherché, homonyme, ou pic
-- avant la sortie (le terme désignait autre chose).
select
    m.jeu_id,
    m.mesurable_brut and not m.pic_avant_sortie as mesurable,
    m.pic_avant_sortie,
    m.mois_pic,
    m.indice_pic,
    m.demi_vie_mois,
    m.retention,
    m.attention_totale,
    m.indice_12_mois,
    m.strategie_requete,
    q.query as requete,
    m.ambigu
from {{ ref('stg_trends__metriques') }} m
left join {{ ref('trends_queries') }} q on cast(q.game_id as bigint) = m.jeu_id
