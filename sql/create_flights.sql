CREATE TABLE IF NOT EXISTS flights (
    icao24         TEXT             NOT NULL,
    callsign       TEXT,
    time_position  BIGINT           NOT NULL,
    lat            DOUBLE PRECISION NOT NULL,
    lon            DOUBLE PRECISION NOT NULL,
    baro_altitude  DOUBLE PRECISION,
    velocity       DOUBLE PRECISION,
    true_track     DOUBLE PRECISION,
    vertical_rate  DOUBLE PRECISION,
    on_ground      BOOLEAN,
    ingested_at    TIMESTAMPTZ      NOT NULL DEFAULT now(),
    PRIMARY KEY (icao24, time_position)
);