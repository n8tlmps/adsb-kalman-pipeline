{{ config(materialized='table') }}

with positions as (
    select
        segment_id,
        icao24,
        callsign,
        position_ts,
        lat,
        lon,
        altitude_m,
        seconds_since_prev,
        lag(position_ts) over w as gap_start_ts,
        lag(lat)         over w as gap_start_lat,
        lag(lon)         over w as gap_start_lon
    from {{ ref('flight_segments') }}
    window w as (partition by segment_id order by position_ts)
)

select
    segment_id,
    icao24,
    callsign,
    gap_start_ts,
    position_ts        as gap_end_ts,
    seconds_since_prev as gap_seconds,
    gap_start_lat,
    gap_start_lon,
    lat                as gap_end_lat,
    lon                as gap_end_lon,
    altitude_m
from positions
where seconds_since_prev > 30