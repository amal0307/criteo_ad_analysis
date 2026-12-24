-- Covariate balance: randomization should make treated and control
-- look alike on every pre-treatment feature. We use the standardized
-- mean difference (SMD), not p-values: with 14M rows, even meaningless
-- differences are "significant", so the effect size is what matters.
-- Rule of thumb: |SMD| < 0.1 = balanced.

{% set features = ['f0','f1','f2','f3','f4','f5','f6','f7','f8','f9','f10','f11'] %}

with users as (

    select * from {{ ref('int_users__experiment') }}

),

stats as (

    {% for f in features %}
    select
        '{{ f }}'                                       as feature,
        avg({{ f }})      filter (where is_treated)     as mean_treated,
        avg({{ f }})      filter (where not is_treated) as mean_control,
        var_samp({{ f }}) filter (where is_treated)     as var_treated,
        var_samp({{ f }}) filter (where not is_treated) as var_control
    from users
    {% if not loop.last %}union all{% endif %}
    {% endfor %}

)

select
    feature,
    mean_treated,
    mean_control,
    (mean_treated - mean_control)
        / sqrt((var_treated + var_control) / 2)         as smd,
    abs((mean_treated - mean_control)
        / sqrt((var_treated + var_control) / 2)) < 0.1  as is_balanced
from stats
order by abs(smd) desc