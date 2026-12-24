with users as (

    select * from {{ ref('stg_criteo__users') }}

),

labelled as (

    select
        *,

        -- three-way experiment arm:
        -- control           = held out from ads
        -- treated_exposed   = eligible for ads and actually saw one
        -- treated_unexposed = eligible for ads but never saw one
        case
            when not is_treated then 'control'
            when is_exposed     then 'treated_exposed'
            else                     'treated_unexposed'
        end as experiment_arm,

        -- deterministic 70/30 split based on an MD5 hash of user_id.
        -- md5 (unlike duckdb's hash()) is stable across versions, so the
        -- split never changes between runs or machines. Because the hash
        -- is unrelated to treatment, the treatment ratio is preserved in
        -- both splits.
        case
            when md5_number(cast(user_id as varchar)) % 100 < 70 then 'train'
            else 'test'
        end as data_split

    from users

)

select * from labelled