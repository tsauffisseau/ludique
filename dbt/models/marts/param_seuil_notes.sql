-- Table déconnectée : le seuil de notes BGG choisi dans le rapport (test de robustesse de H8).
select 30 as seuil, '30 notes BGG ou plus' as libelle
union all select 100, '100 notes BGG ou plus'
union all select 500, '500 notes BGG ou plus'
