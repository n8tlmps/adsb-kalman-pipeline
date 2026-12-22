{{ config(materialized='table') }}

select
    segment_id,
    icao24,
    callsign,
    position_ts,
    time_position,
    lat,
    lon,
    altitude_m,
    speed_mps,
    heading_deg,
    vertical_rate_mps,
    case
        when is_new_segment = 1 then null
        else extract(epoch from position_ts - prev_ts)
    end as seconds_since_prev,
    row_number() over (partition by segment_id order by position_ts) as point_num,
    n_points
from {{ ref('int_tracks') }}