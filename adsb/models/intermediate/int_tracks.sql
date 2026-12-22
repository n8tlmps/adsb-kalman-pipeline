with counts as (
    select segment_id, count(*) as n_points
    from {{ ref('int_flight_segments') }}
    group by segment_id
)

select s.*, c.n_points
from {{ ref('int_flight_segments') }} s
join counts c using (segment_id)
where c.n_points >= 10