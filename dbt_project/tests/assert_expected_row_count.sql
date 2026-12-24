-- Guards against a partial or corrupted load.
select count(*) as n_rows
from {{ ref('stg_criteo__users') }}
having count(*) != 13979592