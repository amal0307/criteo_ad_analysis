{% set features = ['f0','f1','f2','f3','f4','f5','f6','f7','f8','f9','f10','f11'] %}

with users as (

    select user_id, {{ features | join(', ') }}
    from {{ ref('stg_criteo__users') }}

),

-- one row holding the 9 decile cut points for every feature
cuts as (

    select
    {% for f in features %}
        quantile_cont({{ f }}, [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]) as {{ f }}_cuts
        {{- "," if not loop.last }}
    {% endfor %}
    from users

),

bucketed as (

    select
        u.user_id,
    {% for f in features %}
        case
        {% for i in range(1, 10) %}
            when u.{{ f }} <= c.{{ f }}_cuts[{{ i }}] then {{ i }}
        {% endfor %}
            else 10
        end as {{ f }}_decile
        {{- "," if not loop.last }}
    {% endfor %}
    from users u
    cross join cuts c

)

select * from bucketed