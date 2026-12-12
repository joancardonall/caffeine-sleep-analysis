import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import statsmodels.formula.api as smf


# we load the final dataset built by build_dataset.py, dates have to be parsed again because csv saves them as text
nights = pd.read_csv("data/processed/nights.csv", parse_dates=["night", "sleep_start", "last_caffeine"])
n_total = len(nights)

# we remove the nights with alcohol, alcohol is only used to exclude nights because it also affects sleep
#and we couldn't analyze the effect of cafeine correctly
n_alcohol = nights["alcohol"].sum()
nights = nights[nights["alcohol"] == 0]

# also remove the nights without sleep data from the watch, we can't analyse a night without sleep score
n_no_sleep = nights["sleep_score"].isna().sum()
nights = nights.dropna(subset=["sleep_score"])

# we set sleep start as hours from midnight of the night (23:30 = -0.5, 00:30 = 0.5)
# so going to sleep later is always a higher number for the regression
nights["sleep_start_h"] = (nights["sleep_start"] - nights["night"]).dt.total_seconds() / 3600

# we remove nights where sleep started after 6:00 in the morning, they are not a normal night of sleep
# (on 24/10 I didn't go to sleep until 7:25, so the low score comes from not sleeping, not from caffeine)
n_no_night_sleep = (nights["sleep_start_h"] > 6).sum()
nights = nights[nights["sleep_start_h"] <= 6]

# we check how many nights fall in each panel group
print(pd.crosstab(nights["exercise"], nights["last_caffeine"].notna(), rownames=["exercise"], colnames=["caffeine"]))

# we keep only nights with caffeine for the scatter, the other nights have no hours since caffeine
caffeine = nights[nights["last_caffeine"].notna()]

# reference line with all the 10 nights without caffeine together, split by panel they would only have 2 and 8 nights
reference = nights[nights["last_caffeine"].isna()]["sleep_score"].mean()

# two panels side by side, same axes so both panels can be compared
fig, axes = plt.subplots(1, 2, figsize=(7, 3), sharex=True, sharey=True)

for ax, exercise, title in zip(axes, [0, 1], ["No exercise", "Exercise"]):
    group = caffeine[caffeine["exercise"] == exercise]

    # each point is a night, the size of the point is the mg of the last caffeine intake
    ax.scatter(group["hours_since_caffeine"], group["sleep_score"], s=group["last_caffeine_mg"], alpha=0.6)

    # linear trend line of sleep score vs hours since caffeine for this group
    slope, intercept = np.polyfit(group["hours_since_caffeine"], group["sleep_score"], 1)
    x = np.linspace(caffeine["hours_since_caffeine"].min(), caffeine["hours_since_caffeine"].max(), 100)
    ax.plot(x, slope * x + intercept)
    print(f"{title}: slope = {slope:.2f} sleep score points per hour (n = {len(group)})")

    # mean sleep score of the nights without caffeine, same line in both panels
    ax.axhline(reference, linestyle="--", color="gray")

    ax.set_title(f"{title} (n = {len(group)})")
    ax.set_xlabel("Hours from last caffeine to sleep")

axes[0].set_ylabel("Sleep Score")

# legend for the point sizes and the reference line, with empty points so it doesn't draw anything on the plot
for mg in [65, 90, 160]:
    axes[1].scatter([], [], s=mg, color="gray", alpha=0.6, label=f"{mg} mg")
axes[1].plot([], [], linestyle="--", color="gray", label="No caffeine (mean)")
axes[1].legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.02, 1))
fig.tight_layout()
fig.savefig("figures/fig1_caffeine_sleep.png", dpi=300)


# we use all nights, the nights without caffeine are marked with has_caffeine = 0
predictors = ["has_caffeine", "hours_since_caffeine", "last_caffeine_mg", "sleep_start_h", "training_load"]
continuous = ["hours_since_caffeine", "last_caffeine_mg", "sleep_start_h", "training_load"]
reg = nights.copy()
reg["has_caffeine"] = reg["last_caffeine"].notna().astype(int)

# we standardize the continuous variables, the mean and std of caffeine variables only use nights with caffeine
reg[continuous] = (reg[continuous] - reg[continuous].mean()) / reg[continuous].std()

# nights without caffeine get 0 (the mean) in the caffeine variables, so they don't change the slope
# and has_caffeine captures the difference between no caffeine and an average caffeine night
reg[["hours_since_caffeine", "last_caffeine_mg"]] = reg[["hours_since_caffeine", "last_caffeine_mg"]].fillna(0)
reg = reg[["sleep_score"] + predictors]


# linear regression with ordinary least squares
model = smf.ols("sleep_score ~ " + " + ".join(predictors), data=reg).fit()

# table 1 for the report: coefficient, 95% confidence interval in one column and p-value
ci = model.conf_int().round(2)
table = pd.DataFrame({
    "coef": model.params.round(2),
    "95% CI": "[" + ci[0].astype(str) + ", " + ci[1].astype(str) + "]",
    "p_value": model.pvalues.round(2),
}).drop("Intercept")

print(table)
print("n =", int(model.nobs), " R2 =", round(model.rsquared, 2))

# we save it so the table in the report comes from the code and is reproducible
table.to_csv("figures/table1_regression.csv")

print(nights["sleep_start_h"].std())
print(nights[["hours_since_caffeine", "sleep_start_h"]].corr())