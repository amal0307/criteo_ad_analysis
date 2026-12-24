with source as (

    select * from {{ source('raw', 'criteo_uplift') }}

),

renamed as (

    select
        -- identifier
        row_id                      as user_id,

        -- anonymized pre-treatment features
        f0, f1, f2, f3, f4, f5,
        f6, f7, f8, f9, f10, f11,

        -- experiment assignment and delivery
        treatment = 1               as is_treated,
        exposure  = 1               as is_exposed,

        -- outcomes
        visit      = 1              as did_visit,
        conversion = 1              as did_convert

    from source

)

select * from renamed