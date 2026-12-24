-- Control users were held out from ads, so none of them should be exposed.
-- Any rows returned here mean the experiment's holdout leaked.
select user_id
from {{ ref('stg_criteo__users') }}
where not is_treated
  and is_exposed