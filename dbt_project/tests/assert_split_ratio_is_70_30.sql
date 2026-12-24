-- The train share should be very close to 70%. With 14M users,
-- anything outside 69.5%-70.5% means the split logic is broken.
with shares as (
    select avg(case when data_split = 'train' then 1.0 else 0.0 end) as train_share
    from {{ ref('int_users__experiment') }}
)
select * from shares
where train_share not between 0.695 and 0.705