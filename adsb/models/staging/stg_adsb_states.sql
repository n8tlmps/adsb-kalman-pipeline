select
    lower(trim(icao24))            as icao24,
    nullif(trim(callsign), '')     as callsign,
    time_position,
    to_timestamp(time_position)    as position_ts,
    lat,
    lon,
    baro_altitude                  as altitude_m,
    velocity                       as speed_mps,
    true_track                     as heading_deg,
    vertical_rate                  as vertical_rate_mps,
    on_ground,
    ingested_at
from {{ source('raw', 'flights') }}