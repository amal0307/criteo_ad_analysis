{{ config(severity = 'warn') }}

-- Logically, a purchase should come with a site visit.
-- Set to warn (not fail): if violations exist, that's a finding to document,
-- not a reason to stop the pipeline.
select user_id
from {{ ref('stg_criteo__users') }}
where did_convert
  and not did_visit