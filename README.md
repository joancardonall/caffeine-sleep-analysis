# Late coffee, bad night? Caffeine timing, training load and my sleep

Personal data-mining project for the *Massive Data Mining* course (UPF, 2026).
It asks whether caffeine taken closer to bedtime is associated with a lower Garmin
Sleep Score, and whether this changes on days when I train.

All data in this repository are my own (one person, self-tracked). There is no data
about other people.

## Main results

Data: 43 nights, 33 with caffeine and 10 without.

- **Caffeine:** the timing of the last caffeine intake, its dose and whether I had
  caffeine at all show no significant association with the Sleep Score. All three
  95% confidence intervals include zero.
- **Bedtime:** this is the only significant predictor. Going to sleep later is
  associated with a lower Sleep Score, about 3.8 points per hour later (p < 0.01).
- **Training load:** shows a negative trend (p = 0.07) that is not significant at
  α = 0.05.

Almost all caffeine intakes were taken more than five hours before bed, so these
results say nothing about very late caffeine.

## Repository structure

```
caffeine-sleep-analysis/
├── data/
│   ├── raw/
│   │   ├── registre.csv              # my caffeine and alcohol log, one row per intake
│   │   ├── garmin_daily.jsonl        # Garmin daily data, one JSON line per day
│   │   └── garmin_activities.json    # Garmin activities (runs, rides, walks)
│   └── processed/
│       └── nights.csv                # one row per night, built by build_dataset.py
├── figures/
│   ├── fig1_caffeine_sleep.png       # Figure 1 of the report
│   └── table1_regression.csv         # Table I of the report
├── src/
│   ├── build_dataset.py              # raw data -> data/processed/nights.csv
│   └── analysis.py                   # nights.csv -> figure, table and counts
├── requirements.txt
└── README.md
```

## How to reproduce

Requires Python 3.12. Run every command from the repository root.

```bash
git clone https://github.com/joancardonall/caffeine-sleep-analysis.git
cd caffeine-sleep-analysis

python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python3 src/build_dataset.py      # creates data/processed/nights.csv
python3 src/analysis.py           # creates figures/fig1_caffeine_sleep.png and figures/table1_regression.csv
```

`analysis.py` also prints the counts used in the report: the excluded nights, the
nights per group, the slopes of Figure 1, the regression table, n, R², the standard
deviation of the sleep start time and the correlation check.

## Data

| File | Source | Content |
|---|---|---|
| `registre.csv` | Notes app on my phone, 13 Oct – 3 Dec 2026 | One row per intake: `date`, `time`, `type` (caffeine/alcohol), `caffeine_mg`, `alcohol_drinks` |
| `garmin_daily.jsonl` | Garmin Forerunner 255, 4 Oct – 3 Dec 2026 | One line per day, labelled with the date I wake up: sleep (start, duration, score), HRV and other daily metrics |
| `garmin_activities.json` | Garmin Forerunner 255 | One entry per activity: type, start time, duration, training load, aerobic training effect |

Notes on the log:

- When a note gave a time range (for example 19–21 h), the middle of the range is used.
- The vodka with Red Bull on 1 Nov (01:23) was half and half. It counts as 80 mg of
  caffeine and as alcohol.
- Two beers on 13 Nov have no time. They are assigned to the night after their date.
- Days inside the log period with no entry are true zero-caffeine and zero-alcohol days.

## Pipeline

### `build_dataset.py`

1. **Garmin sleep.** Reads `garmin_daily.jsonl` and keeps the date (the day I wake
   up, renamed `night`), sleep start, duration, Sleep Score and HRV.
2. **Period.** Keeps only the nights covered by the log (14 Oct – 3 Dec, 51 nights).
   Earlier Garmin nights have no log, so they are not counted as caffeine-free.
3. **Log.** Combines date and time into a datetime and assigns each intake to a night
   with a **04:00 boundary**: `night = (datetime − 4 h).date + 1 day`. A coffee at
   00:50 still belongs to the previous day. No intake falls between 01:24 and 06:42,
   so the exact boundary does not change any assignment.
4. **Per night:** the time and dose of the last caffeine intake (`last_caffeine`,
   `last_caffeine_mg`) and an alcohol flag (`alcohol`).
5. **Activities.** The same 04:00 rule. Per night: `training_load`, the sum of all
   activities of the day before, including walks, with 0 on rest days. `exercise` is 1
   if at least one activity has an aerobic training effect ≥ 1, Garmin's threshold for
   an activity with a training effect.
6. **Derived:** `hours_since_caffeine` = sleep start − last caffeine intake.
7. Saves `data/processed/nights.csv` with one row per night. No night is removed here:
   exclusions are made in the analysis, so they stay visible.

### `analysis.py`

1. **Exclusions:** nights after alcohol (5), nights without sleep data (2) and nights
   where sleep started after 06:00 (1, on 24 Oct). This leaves 43 nights.
2. `sleep_start_h`: sleep start in hours from the midnight of the night (23:30 = −0.5,
   00:30 = 0.5), so going to bed later is always a larger number.
3. **Figure 1:** Sleep Score against `hours_since_caffeine`, in two panels (days
   without and with exercise). It shows one least-squares line per panel, point size
   equal to the dose of the last intake, and a dashed line with the mean of all
   caffeine-free nights.
4. **Table I:** OLS regression on all 43 nights:

   ```
   sleep_score ~ has_caffeine + hours_since_caffeine + last_caffeine_mg + sleep_start_h + training_load
   ```

   Continuous predictors are standardized. On nights without caffeine, the two
   caffeine variables are set to their mean (0 after standardizing), so `has_caffeine`
   compares no caffeine with an average caffeine night. The table reports 95%
   confidence intervals, with α = 0.05 fixed in advance.

## Columns of `nights.csv`

| Column | Meaning |
|---|---|
| `night` | Date I wake up |
| `sleep_start` | Time I fell asleep (Garmin) |
| `sleep_min` | Sleep duration in minutes |
| `sleep_score` | Garmin Sleep Score (0–100) |
| `hrv` | Average overnight HRV (ms) |
| `alcohol` | 1 if there was alcohol that night |
| `last_caffeine` | Datetime of the last caffeine intake (empty if none) |
| `last_caffeine_mg` | Dose of the last intake (mg) |
| `hours_since_caffeine` | Hours from the last intake to sleep start |
| `training_load` | Summed Garmin training load of the day before |
| `max_aerobic_effect` | Highest aerobic training effect of the day before |
| `exercise` | 1 if `max_aerobic_effect` ≥ 1 |

## Limitations

- One person and 43 nights: the results show associations, not causes.
- Caffeine doses are self-reported estimates.
- The Sleep Score is a proprietary Garmin metric.
- Only 10 nights had no caffeine, and 8 of them came after an exercise day.

## Use of generative AI

I used Claude (Anthropic) during the project. Claude transcribed my phone notes into
`registre.csv`, which I checked against the originals, and downloaded my Garmin data.
I made the analysis decisions. Claude wrote part of the code at my request and
explained it, and I reviewed and ran all of it. Claude also drafted this README.
The report includes the full Generative AI Statement.
