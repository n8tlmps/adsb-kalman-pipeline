import os
import time
from datetime import timedelta

import pendulum
import requests
from airflow.sdk import dag, task
from airflow.providers.postgres.hooks.postgres import PostgresHook

TOKEN_URL = ("https://auth.opensky-network.org/auth/realms/opensky-network"
             "/protocol/openid-connect/token")
URL = "https://opensky-network.org/api/states/all"
BBOX = {"lamin": 33.4, "lomin": -118.6, "lamax": 34.2, "lomax": -117.6}

POLL_SECONDS = 15
DURATION_MINUTES = 30

CREATE_SQL = """
CREATE TABLE IF NOT EXISTS flights (
    icao24 TEXT NOT NULL, callsign TEXT, time_position BIGINT NOT NULL,
    lat DOUBLE PRECISION NOT NULL, lon DOUBLE PRECISION NOT NULL,
    baro_altitude DOUBLE PRECISION, velocity DOUBLE PRECISION,
    true_track DOUBLE PRECISION, vertical_rate DOUBLE PRECISION,
    on_ground BOOLEAN, ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (icao24, time_position)
);
"""

INSERT_SQL = """
INSERT INTO flights (icao24, callsign, time_position, lat, lon,
                     baro_altitude, velocity, true_track, vertical_rate, on_ground)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (icao24, time_position) DO NOTHING
"""


def get_token():
    r = requests.post(TOKEN_URL, data={
        "grant_type": "client_credentials",
        "client_id": os.environ["OPENSKY_CLIENT_ID"],
        "client_secret": os.environ["OPENSKY_CLIENT_SECRET"],
    }, timeout=15)
    r.raise_for_status()
    return r.json()["access_token"]


def to_row(s):
    # OpenSky order: 0 icao24, 1 callsign, 3 time_position, 5 lon, 6 lat,
    # 7 baro_altitude, 8 on_ground, 9 velocity, 10 true_track, 11 vertical_rate
    return (s[0], (s[1] or "").strip() or None, s[3], s[6], s[5],
            s[7], s[9], s[10], s[11], s[8])


@dag(
    schedule="0 7,17 * * *",  # 7am and 5pm, busy LAX periods
    start_date=pendulum.datetime(2026, 12, 1, tz="America/Los_Angeles"),
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=2)},
    tags=["adsb"],
)
def adsb_ingest():

    @task
    def create_table():
        PostgresHook(postgres_conn_id="flights_db").run(CREATE_SQL)

    @task
    def collect():
        conn = PostgresHook(postgres_conn_id="flights_db").get_conn()
        token, token_time = get_token(), time.time()
        end = time.time() + DURATION_MINUTES * 60
        total = 0

        while time.time() < end:
            if time.time() - token_time > 25 * 60:  # refresh before it expires
                token, token_time = get_token(), time.time()
            try:
                r = requests.get(URL, params=BBOX, timeout=30,
                                 headers={"Authorization": f"Bearer {token}"})
                r.raise_for_status()
                states = r.json().get("states") or []
                rows = [to_row(s) for s in states
                        if s[3] is not None and s[5] is not None and s[6] is not None]
                if rows:
                    with conn.cursor() as cur:
                        cur.executemany(INSERT_SQL, rows)
                    conn.commit()
                    total += len(rows)
            except requests.RequestException as e:
                print(f"Poll failed, skipping: {e}")
            time.sleep(POLL_SECONDS)

        conn.close()
        print(f"Done. Sent {total} rows (duplicates skipped by the DB).")

    create_table() >> collect()


adsb_ingest()