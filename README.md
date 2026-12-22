# ADS-B Kalman Pipeline
**Description**: An end-to-end pipeline that collects live aircraft positions over Los Angeles, cleans them up, and serves them as individual flights ready for analysis. A separate Kalman filter then uses that data to smooth each track.

**Status**: Done! Ingestion, transformation, Tableau dashboard, and the Kalman filter all work.

![Pipeline diagram](pipeline.png)

## wait... who would actually ask for this
assume ur an aviation analyst who needs clean, reliable flight tracks over LA and you need to gain insights on

1. where planes actually flew, once the noise is smoothed out and the missing stretches are filled in
2. where and when the data is missing or unreliable
3. how far off the raw positions are from the smoothed track

you don't want no plane crashes and you MOST CERTAINLY don't want no nasty raw ADS-B data, u want curated tables and story telling visualization.

## data engineering lifecycle
so i been doin some reading and the stages of the DE lifecycle are

generation → storage → ingestion → transformation → serving

## generation
planes broadcast ADS-B signals: their position, altitude, speed, heading, and ID (`icao24`). ground receivers pick these up, and the **OpenSky Network** collects them and can be fetched through their REST API. so OpenSky is that girl.

im just gonna be fetching from their API, but these raw signals can be noisy, have gaps, and sometimes repeat. UH OH! so we gotta process this raw data so its ready for that good analysis honey.

## storage
this data is stored in a Postgres database called `flights`, running in a Docker container called `flights-db`.

- it's separated from Airflow's own database
- outside Docker (dbt, Tableau) i connect on port 5433. inside Docker (Airflow) it's 5432
- Postgres is good cuz the data is structured rows, it fits on one machine, and dbt runs on it.

storage isn't really a step, it's more of the home base. every phase reads from it or writes to it: the raw data, the cleaned-up views, and eventually the final tables.

## ingestion
Airflow is the scheduler that makes sure data keeps coming in. It decides when to grab the latest plane positions from OpenSky, pulls them in, and drops them into storage.

## transformation
the raw data gets cleaned, split into flights, and turned into final tables the analyst can use.

every model has tests (no missing values, valid coordinates, every gap belongs to a real flight, every gap is between 30 s and 5 min) that run on every `dbt build`.

### dbt models

**staging** (just cleaning, no decisions)

- `stg_adsb_states`: cleans the raw data (trims IDs, fixes timestamps, labels units)

**intermediate** (in-between where i make choices)

- `int_flight_segments`: splits each plane's data into separate flights whenever there's a gap over 5 minutes
- `int_tracks`: drops flights with fewer than 10 positions, since those are too short to be useful

**marts** (the final tables the analyst actually uses)
- `flight_segments`: every clean position, grouped by flight, with how long since the last one
- `data_gaps`: every time a plane went quiet for over 30 seconds mid-flight, with where and for how long. so far: 841 gaps, about 76 seconds on average .

## serving
tableau reads from the marts so the analyst never has to touch the messy stuff. the dashboard answers all 3 questions, with KPIs up top (3,203 flights, 116k positions, 911 dropouts, 95% of corrections under 10 m).

![Dashboard](dashboard.png)

## Kalman filter
the kalman filter is not part of the pipeline. it's a separate thing that uses the clean flights the pipeline serves, kinda like how a data scientist would use data an engineer prepared.

it's a constant-velocity filter written in python with numpy. it reads every flight from `flight_segments`, smooths each one, and saves raw + smoothed positions side by side in `kalman.filtered_tracks`.

what i found: 95% of points moved less than 10 m, so the raw GPS is already pretty accurate. the filter's main job is catching the occasional bad reading. it struggles a bit with helicopters circling, since it assumes planes fly straight.

## running it
1. copy .env.example to .env and add your OpenSky credentials
2. run docker compose up -d
3. open Airflow at localhost:8080 and turn on the adsb_ingest DAG
4. go into the adsb folder and run dbt build.
5. go into the kalman folder and run `python run_all.py`
6. open `adsb_dashboard.twb` in Tableau

## credits and license (or wtv)
flight data from OpenSky Network. MIT license.