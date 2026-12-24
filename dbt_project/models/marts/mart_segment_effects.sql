{% set features = ['f0','f1','f2','f3','f4','f5','f6','f7','f8','f9','f10','f11'] %}

with joined as (

    select
        e.is_treated,
        e.did_visit,
        e.did_convert,
        d.*
    from {{ ref('int_users__experiment') }}       e
    join {{ ref('int_users__feature_deciles') }}  d using (user_id)

),

segments as (

    {% for f in features %}
    select
        '{{ f }}'                                                       as feature,
        {{ f }}_decile                                                  as decile,
        count(*) filter (where is_treated)                              as n_treated,
        count(*) filter (where not is_treated)                          as n_control,
        avg(case when did_visit then 1.0 else 0.0 end)
            filter (where is_treated)                                   as visit_treated,
        avg(case when did_visit then 1.0 else 0.0 end)
            filter (where not is_treated)                               as visit_control,
        avg(case when did_convert then 1.0 else 0.0 end)
            filter (where is_treated)                                   as conv_treated,
        avg(case when did_convert then 1.0 else 0.0 end)
            filter (where not is_treated)                               as conv_control
    from joined
    group by {{ f }}_decile
    {% if not loop.last %}union all{% endif %}
    {% endfor %}

)

select
    feature,
    decile,
    n_treated,
    n_control,
    visit_treated,
    visit_control,
    visit_treated - visit_control                                       as visit_itt,
    sqrt(
        visit_treated * (1 - visit_treated) / n_treated
      + visit_control * (1 - visit_control) / n_control
    )                                                                   as visit_itt_se,
    conv_treated,
    conv_control,
    conv_treated - conv_control                                         as conv_itt,
    sqrt(
        conv_treated * (1 - conv_treated) / n_treated
      + conv_control * (1 - conv_control) / n_control
    )                                                                   as conv_itt_se
from segments
order by feature, decile