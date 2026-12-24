-- The treatment ratio must be the same in train and test.
-- If it differs by more than 0.2 percentage points, the split
-- is correlated with treatment and would bias the uplift models.
with ratios as (
    select
        data_split,
        avg(case when is_treated then 1.0 else 0.0 end) as treatment_ratio
    from {{ ref('int_users__experiment') }}
    group by data_split
)
select
    max(treatment_ratio) - min(treatment_ratio) as ratio_gap
from ratios
having max(treatment_ratio) - min(treatment_ratio) > 0.002
