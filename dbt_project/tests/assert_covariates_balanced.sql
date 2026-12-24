{{ config(severity = 'warn') }}

select *
from {{ ref('mart_covariate_balance') }}
where not is_balanced