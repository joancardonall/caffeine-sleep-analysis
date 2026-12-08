import pandas as pd
import json

rows = []
with open("data/raw/garmin_daily.jsonl") as f:
    for row in f:
        rows.append(json.loads(row))

days = pd.json_normalize(rows)

#tranform days which has 48 columns to days_reduced with our desired data that only has 5
days_reduced = days[["date","sleep.start_local","sleep.duration_seconds","sleep.score","hrv.last_night_avg_ms"]]

#set column date from string to date
days_reduced["date"] = pd.to_datetime(days_reduced["date"])
days_reduced["sleep.start_local"] = pd.to_datetime(days_reduced["sleep.start_local"])

#change sleep duration from seconds to minutes
days_reduced["sleep.duration_seconds"] = (days_reduced["sleep.duration_seconds"] / 60).round()

#rename columns to simplier names
days_reduced = days_reduced.rename(columns={"sleep.start_local": "sleep_start", "sleep.duration_seconds": "sleep_min", "sleep.score" : "sleep_score", "hrv.last_night_avg_ms" : "hrv" })


