import os
import requests
from dotenv import load_dotenv

load_dotenv()  # reads .env into environment variables

TOKEN_URL = ("https://auth.opensky-network.org/auth/realms/opensky-network"
             "/protocol/openid-connect/token")
URL = "https://opensky-network.org/api/states/all"
BBOX = {"lamin": 33.4, "lomin": -118.6, "lamax": 34.2, "lomax": -117.6}  # LAX to SNA


def get_token():
    r = requests.post(TOKEN_URL, data={
        "grant_type": "client_credentials",
        "client_id": os.getenv("OPENSKY_CLIENT_ID"),
        "client_secret": os.getenv("OPENSKY_CLIENT_SECRET"),
    }, timeout=15)
    r.raise_for_status()
    return r.json()["access_token"]


token = get_token()
headers = {"Authorization": f"Bearer {token}"}

r = requests.get(URL, params=BBOX, headers=headers, timeout=30)
r.raise_for_status()
states = r.json()["states"] or []
print(f"{len(states)} aircraft")

for s in states[:5]:
    icao24, callsign, time_pos, lon, lat = s[0], s[1], s[3], s[5], s[6]
    print(icao24, (callsign or "").strip(), time_pos, lat, lon)