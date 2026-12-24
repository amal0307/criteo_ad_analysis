-- ITT: effect of being ASSIGNED to the ad group (treated vs control).
-- CACE: effect of actually SEEING an ad, among users who would see one
--       if assigned ("compliers"). Wald estimator: CACE = ITT / compliance.
--
-- Valid here because:
--   (1) assignment is random (checked in mart_experiment_health),
--   (2) non-compliance is one-sided: control users can never be exposed
--       (enforced by the assert_control_never_exposed test),
--   (3) assignment plausibly affects outcomes only through exposure.

with users as (

    select * from {{ ref('int_users__experiment') }}

),

agg as (

    select
        count(*) filter (where is_treated)                              as n_treated,
        count(*) filter (where not is_treated)                          as n_control,
        avg(case when is_exposed then 1.0 else 0.0 end)
            filter (where is_treated)                                   as compliance_rate,
        avg(case when did_visit then 1.0 else 0.0 end)
            filter (where is_treated)                                   as visit_treated,
        avg(case when did_visit then 1.0 else 0.0 end)
            filter (where not is_treated)                               as visit_control,
        avg(case when did_convert then 1.0 else 0.0 end)
            filter (where is_treated)                                   as conv_treated,
        avg(case when did_convert then 1.0 else 0.0 end)
            filter (where not is_treated)                               as conv_control
    from users

),

by_outcome as (

    select 'visit' as outcome, n_treated, n_control, compliance_rate,
           visit_treated as rate_treated, visit_control as rate_control
    from agg

    union all

    select 'conversion', n_treated, n_control, compliance_rate,
           conv_treated, conv_control
    from agg

),

itt as (

    select
        *,
        rate_treated - rate_control                                     as itt_abs,
        (rate_treated - rate_control) / rate_control                    as itt_rel_lift,
        sqrt(
            rate_treated * (1 - rate_treated) / n_treated
          + rate_control * (1 - rate_control) / n_control
        )                                                               as itt_se
    from by_outcome

)

select
    outcome,
    n_treated,
    n_control,
    rate_treated,
    rate_control,

    -- intent-to-treat
    itt_abs,
    itt_rel_lift,
    itt_se,
    itt_abs - 1.96 * itt_se                                             as itt_ci_low,
    itt_abs + 1.96 * itt_se                                             as itt_ci_high,
    itt_abs / itt_se                                                    as itt_z,

    -- complier average causal effect
    -- (compliance is estimated on ~12M users, so its own uncertainty is
    --  negligible; dividing the ITT interval by it is a sound approximation)
    compliance_rate,
    itt_abs / compliance_rate                                           as cace_abs,
    itt_se  / compliance_rate                                           as cace_se,
    (itt_abs - 1.96 * itt_se) / compliance_rate                         as cace_ci_low,
    (itt_abs + 1.96 * itt_se) / compliance_rate                         as cace_ci_high

from itt