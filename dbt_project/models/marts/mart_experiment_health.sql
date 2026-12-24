-- Sample Ratio Mismatch (SRM) check.
-- If the observed treated/control split differs from the intended split
-- more than chance allows, randomization or logging may be broken and
-- every downstream result is suspect.

{% set p = var('expected_treatment_ratio') %}

with users as (

    select * from {{ ref('int_users__experiment') }}

),

counts as (

    select
        count(*)                                        as n_total,
        count(*) filter (where is_treated)              as n_treated,
        count(*) filter (where not is_treated)          as n_control,
        count(*) filter (where not is_treated and is_exposed) as n_control_exposed,
        count(*) filter (where is_treated and is_exposed)     as n_treated_exposed
    from users

),

srm as (

    select
        *,
        n_treated * 1.0 / n_total                       as observed_treatment_ratio,
        {{ p }}                                         as expected_treatment_ratio,
        {{ p }} * n_total                               as expected_treated,
        (1 - {{ p }}) * n_total                         as expected_control
    from counts

)

select
    n_total,
    n_treated,
    n_control,
    observed_treatment_ratio,
    expected_treatment_ratio,

    -- chi-square goodness-of-fit statistic with 1 degree of freedom
    power(n_treated - expected_treated, 2) / expected_treated
      + power(n_control - expected_control, 2) / expected_control
                                                        as srm_chi2,

    -- 10.83 is the critical value for p < 0.001 (the standard SRM threshold)
    (power(n_treated - expected_treated, 2) / expected_treated
      + power(n_control - expected_control, 2) / expected_control) > 10.83
                                                        as srm_detected,

    -- delivery checks
    n_control_exposed,
    n_treated_exposed * 1.0 / n_treated                 as compliance_rate

from srm