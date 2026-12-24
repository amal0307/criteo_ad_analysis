{{ config(severity = 'warn') }}

select *
from {{ ref('mart_experiment_health') }}
where srm_detected