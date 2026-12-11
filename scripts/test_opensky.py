import requests

URL = "https://opensky-network.org/api/states/all"
BBOX = {"lamin": 33.4, "lomin": -118.6, "lamax": 34.2, "lomax": -117.6}  # LAX to SNA

r = requests.get(URL, params=BBOX, timeout=30)
r.raise_for_status()
data = r.json()

states = data["states"] or []
print(f"{len(states)} aircraft")

for s in states[:5]:
    icao24, callsign, time_pos, lon, lat = s[0], s[1], s[3], s[5], s[6]
    print(icao24, (callsign or "").strip(), time_pos, lat, lon)