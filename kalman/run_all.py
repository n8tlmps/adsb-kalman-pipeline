import getpass
from collections import defaultdict

import numpy as np
import psycopg2
from psycopg2.extras import execute_values

from filter import kalman_cv, to_latlon, to_xy

LAT0, LON0 = 33.8, -118.1  # center of the LA box, used for every flight

conn = psycopg2.connect(
    host="localhost", port=5433, dbname="flights", user="flights",
    password=getpass.getpass("flights-db password: "),
)
cur = conn.cursor()

# 1. read every position from the pipeline's mart
cur.execute("""
    select segment_id, icao24, time_position, lat, lon
    from analytics.flight_segments
    order by segment_id, time_position
""")
flights = defaultdict(list)
for seg, icao, t, lat, lon in cur.fetchall():
    flights[seg].append((icao, t, lat, lon))

# 2. filter each flight
out_rows = []
for seg, pts in flights.items():
    icao = pts[0][0]
    t = np.array([p[1] for p in pts], dtype=float)
    lat = np.array([p[2] for p in pts])
    lon = np.array([p[3] for p in pts])

    x, y = to_xy(lat, lon, LAT0, LON0)
    est = kalman_cv(t, x, y)
    f_lat, f_lon = to_latlon(est[:, 0], est[:, 1], LAT0, LON0)
    err = np.hypot(x - est[:, 0], y - est[:, 1])
    speed = np.hypot(est[:, 2], est[:, 3])

    for i in range(len(t)):
        out_rows.append((
            seg, icao, int(t[i]),
            float(lat[i]), float(lon[i]),
            float(f_lat[i]), float(f_lon[i]),
            float(speed[i]), float(err[i]),
        ))

# 3. save results to their own schema, replacing the last run
cur.execute("create schema if not exists kalman")
cur.execute("drop table if exists kalman.filtered_tracks")
cur.execute("""
    create table kalman.filtered_tracks (
        segment_id    text,
        icao24        text,
        time_position bigint,
        raw_lat       double precision,
        raw_lon       double precision,
        kf_lat        double precision,
        kf_lon        double precision,
        kf_speed_mps  double precision,
        error_m       double precision
    )
""")
execute_values(cur, "insert into kalman.filtered_tracks values %s",
               out_rows, page_size=5000)
conn.commit()
conn.close()

print(f"Filtered {len(flights)} flights, {len(out_rows)} points")