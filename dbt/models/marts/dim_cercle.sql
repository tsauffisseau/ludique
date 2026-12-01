-- Les cercles de jeux comparés dans le rapport. Un jeu appartient à plusieurs cercles
-- (pont_jeu_cercle) : mettre le cercle en légende donne une courbe par cercle.
select 1 as cercle_id, 'Catalogue' as cercle, 'Tous les jeux publiés en français' as description
union all select 2, 'Cœur', 'Jeux primés ou dans les meilleures ventes en France'
union all select 3, 'Primés', 'Jeux primés (As d''Or, prix allemands)'
union all select 4, 'Meilleures ventes', 'Jeux entrés dans les meilleures ventes françaises'
