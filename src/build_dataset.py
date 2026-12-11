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

#now we read the caffeine and alcohol log
log = pd.read_csv("data/raw/registre.csv")
log["date"] = pd.to_datetime(log["date"])
log["datetime"] = pd.to_datetime(log["date"].dt.strftime("%Y-%m-%d") + " " + log["time"])

# the garmin data loaded more nights than the ones I registered on caffeine so we set it to the same range of nights
# I added 1 to the first_night and last_night because night date is the day after, the day of waking up
first_night = log["date"].min() + pd.Timedelta(days=1)
last_night = log["date"].max() + pd.Timedelta(days=1)
days_reduced = days_reduced[days_reduced["date"].between(first_night, last_night)]



#change sleep duration from seconds to minutes
days_reduced["sleep.duration_seconds"] = (days_reduced["sleep.duration_seconds"] / 60).round()

#rename columns to simpler names
days_reduced = days_reduced.rename(columns={"sleep.start_local": "sleep_start", "sleep.duration_seconds": "sleep_min", "sleep.score" : "sleep_score", "hrv.last_night_avg_ms" : "hrv", "date": "night" })


# night is the day i woke up, so the day after, the threshold that decides each day is if the intake
#is before or after 4 am.
log["night"] = (log["datetime"] - pd.Timedelta(hours=4)).dt.normalize() + pd.Timedelta(days=1)

# rows without time have been assigned to the next day, the hour is not necessary as alcohol will
#only be used to remove rows that will act as outliers. The only intakes without time are alcohol ones
log["night"] = log["night"].fillna(log["date"] + pd.Timedelta(days=1))


#we wnant a new table that logs the last caffeine intake per night

#we keep only caffeine rows
caffeine = log[log["type"] == "caffeine"]

# then order intakes by time so the last one of each night is at the end
caffeine = caffeine.sort_values("datetime")

# create log_last_intake with groupby, that has the last intake per night 
log_last_intake = caffeine.groupby("night").last()

# night is now the index: turn it back into a normal column
log_last_intake = log_last_intake.reset_index()

# keep only the columns we need and give them clear names
log_last_intake = log_last_intake[["night", "datetime", "caffeine_mg"]]
log_last_intake = log_last_intake.rename(columns={"datetime": "last_caffeine", "caffeine_mg": "last_caffeine_mg"})

# nights that I had drank alcohol
alcohol_nights = log[log["type"] == "alcohol"]["night"].unique()

# create a column bool on days_reduced on weather I had alcohol or not per night
days_reduced["alcohol"] = days_reduced["night"].isin(alcohol_nights).astype(int)

# the final table with one row per night that will store all the needed data for that night
#columns on nights are: night, sleep_start, sleep_min, sleep_score, hrv, alcohol(bool), last_caffeine(datetime) and last_caffeine_mg
nights = days_reduced.merge(log_last_intake, on="night", how="left")

#we add now the column of hours_since_last caffeine
nights["hours_since_caffeine"] = (nights["sleep_start"] - nights["last_caffeine"]).dt.total_seconds() / 3600

# load Garmin activities (one row per activity)
with open("data/raw/garmin_activities.json") as f:
    #activities are inside a json file under a column named activities
    activities = pd.json_normalize(json.load(f)["activities"])


# assign each activity to the night after it, same 4:00 rule as the log
activities["start_local"] = pd.to_datetime(activities["start_local"])
activities["night"] = (activities["start_local"] - pd.Timedelta(hours=4)).dt.normalize() + pd.Timedelta(days=1)

# the same as before, one row per night with the sum of training loads and the highest aerobic effect of the day
activities_by_night = activities.groupby("night").agg(
    training_load=("training_load", "sum"),
    max_aerobic_effect=("aerobic_effect", "max"),
).reset_index()

# we add it to the final table, nights without activities get 0
nights = nights.merge(activities_by_night, on="night", how="left")
nights[["training_load", "max_aerobic_effect"]] = nights[["training_load", "max_aerobic_effect"]].fillna(0)

# exercise day if at least one activity has aerobic effect >= 1 (garmin says that below 1 has no training effect)
nights["exercise"] = (nights["max_aerobic_effect"] >= 1).astype(int)

nights.to_csv("data/processed/nights.csv", index=False)