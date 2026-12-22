import getpass

import matplotlib.pyplot as plt
import numpy as np
import psycopg2

from filter import kalman_cv, to_latlon, to_xy

# connect to your flights database (it asks for the password, so it's not in the code)
conn = psycopg2.connect(
    host="localhost", port=5433, dbname="flights", user="flights",
    password=getpass.getpass("flights-db password: "),
)

with conn.cursor() as cur:
    # pick the flight with the most points
    cur.execute("""
        select segment_id from analytics.flight_segments
        order by n_points desc limit 1
    """)
    seg = cur.fetchone()[0]

    # get that flight's positions in time order
    cur.execute("""
        select time_position, lat, lon from analytics.flight_segments
        where segment_id = %s order by time_position
    """, (seg,))
    rows = cur.fetchall()
conn.close()

t = np.array([r[0] for r in rows], dtype=float)
lat = np.array([r[1] for r in rows])
lon = np.array([r[2] for r in rows])

# convert to meters, filter, convert back
lat0, lon0 = lat.mean(), lon.mean()
x, y = to_xy(lat, lon, lat0, lon0)
est = kalman_cv(t, x, y)
f_lat, f_lon = to_latlon(est[:, 0], est[:, 1], lat0, lon0)

# how far did the filter move each point?
dist = np.hypot(x - est[:, 0], y - est[:, 1])
print(f"Flight {seg}: {len(t)} points")
print(f"Raw vs filtered: avg {dist.mean():.1f} m, max {dist.max():.1f} m")

# draw raw dots vs the smoothed line
plt.plot(lon, lat, ".", alpha=0.6, label="raw")
plt.plot(f_lon, f_lat, "-", label="kalman")
plt.legend()
plt.title(seg)
plt.axis("equal")
plt.show()