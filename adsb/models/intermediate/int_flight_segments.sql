with airborne as (
    select
        *,
        lag(position_ts) over (partition by icao24 order by position_ts) as prev_ts
    from {{ ref('stg_adsb_states') }}
    where on_ground is not true
),

flagged as (
    select
        *,
        case
            when prev_ts is null
              or position_ts - prev_ts > interval '5 minutes'
            then 1 else 0
        end as is_new_segment
    from airborne
)

select
    *,
    icao24 || '_' || sum(is_new_segment) over (
        partition by icao24 order by position_ts
    ) as segment_id
from flagged