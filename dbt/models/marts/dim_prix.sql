with p as (select distinct prix_id, prix_code, categorie_code from {{ ref('int_prix_rapproches') }})
select p.prix_id, r.prix, c.categorie, r.pays, c.public
from p
join {{ ref('ref_prix') }} r on r.award = p.prix_code
join {{ ref('ref_categories_prix') }} c on c.category = p.categorie_code
