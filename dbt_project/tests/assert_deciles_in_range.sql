{% set features = ['f0','f1','f2','f3','f4','f5','f6','f7','f8','f9','f10','f11'] %}

-- Every decile must be an integer from 1 to 10.
select user_id
from {{ ref('int_users__feature_deciles') }}
where
{% for f in features %}
    {{ f }}_decile not between 1 and 10
    {{- " or" if not loop.last }}
{% endfor %}