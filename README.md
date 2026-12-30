# Predicting tonight's sleep from a full day of body signals

### 👉 [Open the presentation (10 pages, simple words)](STORY.pdf)

*If GitHub does not show it, [download it here](STORY.pdf?raw=true). No data science knowledge needed.*

<p align="center"><a href="STORY.pdf"><img src="figures/story_cover.png" width="300" alt="Cover of the presentation"></a></p>

My DSA 210 project. I took 90 days of data from my own watch and asked two questions:

1. It is 21:00. **Can I predict how much deep sleep I will get tonight?**
2. **Is there an hour when it is too late to exercise?**

## Short answer

- **No, I could not predict it.** My best model was wrong by 16.5 minutes on a typical night. Just saying "my usual average" was wrong by 16.8. That is basically the same.
- **Maybe around 22:00.** When I exercised after 22:00, I got about 21 minutes less deep sleep. But this is only 7 nights, and only 4 of them were below my usual. So it is a hint, not a proof.
- **The watch is not sure either.** It scores every night with two methods, and they are 22 minutes apart on a typical night.

![Cutoff-hour curve](figures/cutoff_curve.png)

*Each dot compares nights with exercise after that hour to nights without. The shaded area shows how wrong the estimate could be (95% range). Empty dots have fewer than 15 late nights.*

## 1. The data

It is only my own Google Health export. I did not use any outside data.

- **When:** 19 August to 16 November 2026, exactly 90 days
- **What:** about 3.3 million heart rate readings, plus steps, distance, calories, active minutes, Active Zone Minutes and sleep stages
- **Private:** the raw data and the table with my nights are not in this repo, because it is my health data

"Active Zone Minutes" (AZM) are minutes with a raised heart rate. I use them to decide if I exercised.

![My average day](figures/average_day.png)

*My average day. About two thirds of my zone minutes are after 17:00, so I mostly exercise in the evening. That is why I asked the second question.*

### Problems I had to fix

The data was not clean. These are the main things I changed, and why:

| Problem | What I did |
|---|---|
| All times are in UTC, and I was in three time zones | Changed every day to my local time, so 21:00 is really my 21:00 |
| I usually go to bed after midnight | My day goes from 05:00 to 05:00, so a sleep at 00:40 still belongs to the evening before |
| On 9 days in October the calories were saved twice | Kept the bigger value for each minute |
| Every night has two sleep scores (`v1` and `v2`) | Used `v1` everywhere, then checked the main results again with `v2` |
| On 3 days I did not wear the watch enough | Removed them, because missing data is not zero |
| 18 August was only 20% complete | Started from 19 August |
| The first night has no "last night" | Removed it from the prediction |

After this I had **86 nights** to work with. The full list is in [DATA_REPORT.md](DATA_REPORT.md).

## 2. How I tested it

**No looking into the future.** The models only see what I could know at 21:00: my day until then, and last night's sleep. My earliest bedtime was 22:59, so there are about two hours in between. I also did not use Google's own scores, because they are made from the sleep I want to predict.

**Simple guesses first.** A model is only useful if it beats something very simple. I used two: "my average so far" and "same as last night".

**Four models:** ridge, lasso, K-nearest neighbours and gradient boosting, with 16 features.

**One night at a time.** I trained on the first 45 nights and predicted the next one. Then I added that night and predicted the next, until the end. I never shuffled the nights, because then the model would learn from the future.

## 3. What I found

### The models did not beat a simple guess

![Models against simple guesses](figures/models_vs_baselines.png)

| Deep sleep, 41 test nights | Typical miss in minutes (95% range) | R² (95% range) |
|---|---|---|
| **My average so far** | **16.8** (12.3 to 21.4) | -0.03 (-0.28 to 0.00) |
| Same as last night | 26.6 (18.6 to 33.8) | -1.72 (-2.15 to -0.93) |
| K-nearest neighbours | 16.5 (12.0 to 20.8) | -0.01 (-0.25 to 0.12) |
| Lasso | 16.6 (11.8 to 21.8) | -0.04 (-0.39 to 0.05) |
| Ridge | 17.2 (12.3 to 22.3) | -0.13 (-0.42 to 0.01) |
| Gradient boosting | 18.7 (13.7 to 23.5) | -0.29 (-0.86 to -0.04) |

The typical miss is the MAE. An R² of 1 is perfect, and 0 means "not better than the average". All of mine are below 0.

Sleep efficiency gave the same result. My average misses by 2.9 points and the best model by 3.0.

I did not keep changing the models until something looked good. This is the result I got.

### Why it did not work

**My sleep has no memory.** Last night tells almost nothing about tonight. I checked 14 nights back and every bar is inside the gray zone, so it can all be chance (Ljung-Box p = 0.86).

![Does my sleep have a memory](figures/sleep_memory.png)

**The model is wrong on the nights that matter.** It always stays near the middle. On normal nights the best model is about 8 minutes off, but on my best and worst nights it is about 21 minutes off.

![Predicted and real nights](figures/predicted_vs_actual.png)

**The answer itself is not clear.** The two sleep scores of the same night do not agree well (correlation 0.46). Even if I remove the constant gap between them, they are still about 17 minutes apart. My models miss by about the same.

<p align="center"><img src="figures/two_algorithms.png" width="430" alt="Two sleep algorithms disagree"></p>

**Some things are missing.** I have no data about caffeine, stress, food or light. I also did not use naps. And 86 nights is not a lot.

### The 22:00 question

For each hour I compared nights with at least 10 zone minutes after it to the other nights. I also took into account exercise earlier that day, how long I slept last night, and weekends.

| Exercise after | Nights | Change in deep sleep | 95% range |
|---|---|---|---|
| 17:00 | 37 | +4.9 min | -5.2 to +16.3 |
| 19:00 | 30 | -0.2 min | -10.3 to +10.9 |
| 20:00 | 22 | +2.1 min | -8.3 to +15.6 |
| 21:00 | 12 | -11.1 min | -27.6 to +7.0 |
| **22:00** | **7** | **-21.4 min** | **-39.9 to -0.2** |

Then I tried to break this result:

- **Can it be luck?** I shuffled my nights 2,000 times. A dip this strong came out about 3% of the time (p = 0.029).
- **Is it only one bad night?** Partly. My worst night is one of the 7. Without it the dip goes from 21 to 13 minutes.
- **Is it because I moved?** I moved on 25 September. When I take that into account, the dip is still 20 minutes.
- **Does the other sleep score show it?** Yes, 28 minutes.
- **What if I count lighter exercise too?** With 5 zone minutes instead of 10, it drops to 8 minutes.

![Late exercise nights one by one](figures/late_nights.png)

**I can't say that exercise is the reason.** On those 7 nights I also went to bed about 48 minutes later. Maybe the late exercise pushed my bedtime, or maybe I was staying up late anyway. I did not adjust for bedtime on purpose. In the causal inference lecture we learned not to adjust for something the treatment can change.

I also used the causal methods from the lecture for 19:00, where the groups are more equal (30 against 56 nights). The naive comparison, matching, IPW and the outcome model all gave less than 1 minute of difference. So exercise around that time looks fine for me.

### Other things I checked

- **48 single signals.** Nine looked interesting, but only one stayed after the correction for many tests: last night's breathing rate and tonight's HRV (+0.37). Nothing stayed for deep sleep or efficiency.
- **Quiet and busy days.** K-Means found two kinds of days. On busy days I had 73 zone minutes, on quiet days 10. Deep sleep was almost the same: 106 and 102 minutes.
- **Going to bed later than usual** came with about 13 minutes less deep sleep (corrected p = 0.02).
- **After I moved** my deep sleep was about 11 minutes lower (corrected p = 0.03). The season, my routine and the time zone changed at the same time, so I don't know which one it was.
- **Hard training days** did not clearly change my sleep or HRV on the next three nights.

<details>
<summary><b>More charts and smaller results</b></summary>

**All 90 nights**

![90 nights of deep sleep](figures/deep_sleep_90_nights.png)

**All 48 signal tests**

![Single signals](figures/single_signals.png)

**What the models look at.** Ridge made every coefficient almost zero. Gradient boosting looks mostly at afternoon heart rate. But these models did not beat the average, so this says something about the models, not about my body.

![Coefficients and SHAP](figures/what_models_look_at.png)

**Tonight's HRV.** Ridge was a bit better than my average (0.27 against 0.30 on a log scale). But its R² is below zero and it does not clearly beat "same as last night", so I don't count it as a success.

**The second sleep score.** With `v2`, K-nearest neighbours beat my average by 1.8 minutes (0.8 to 3.5). But R² is still below zero, and this is one good result out of many tries.

</details>

## 4. What this project can't tell

- It is one person, one watch and 90 days. It may be different for you.
- The 22:00 result comes from 7 nights.
- I only watched what happened, I did not run an experiment. A better test would be to flip a coin every evening (early or late exercise) and keep the same bedtime.
- A watch only estimates sleep stages. It is not a sleep lab.
- All 41 test nights are after I moved, so the models were not tested on my life before that.

## 5. What I used from the course

| Lecture | Where I used it |
|---|---|
| Introduction to EDA | Checking missing, doubled and strange values ([notebook 1](notebooks/01_data_check.ipynb), [2](notebooks/02_build_nightly_table.ipynb)) |
| Data Visualization | One meaning for each colour, showing uncertainty, text labels next to colours |
| Hypothesis Testing | Welch's t-test, ANOVA, confidence intervals, correction for many tests ([notebook 3](notebooks/03_explore_and_test.ipynb)) |
| Chi-Square Tests | Late exercise and poor nights: no link found, p = 0.37 (notebook 3) |
| Clustering, Dimensionality Reduction | K-Means, silhouette score and PCA on my days (notebook 3) |
| Causal Inference | Confounders, propensity score, matching, IPW, outcome model ([notebook 4](notebooks/04_cutoff_hour.ipynb)) |
| Regression | Linear, ridge and lasso regression, baseline, data leakage, overfitting ([notebook 5](notebooks/05_predict_sleep.ipynb)) |
| Classification | K-nearest neighbours and scaling, but for a number and not a class (notebook 5) |
| Time Series | Testing only on later nights, naive forecast, ACF, Ljung-Box test (notebook 5, [6](notebooks/06_extra_checks.ipynb)) |
| Data Privacy & Ethics | Keeping my raw data private, looking at errors by group (notebook 6) |

I also used a few things on top of the lectures and recitations: gradient boosting, SHAP, block bootstrap and the shuffle test.

## 6. How to run it

You need your own export, because mine is private.

1. Put the metric folders from `Physical Activity_GoogleData` in `data/raw/`
2. Put the `UserSleeps` and `UserSleepStages` files in `data/raw/Sleep/`
3. Change the dates in `notebooks/helpers.py`
4. Run:

```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace notebooks/0*.ipynb
python story/make_story.py
```

I used Python 3.12. The last line makes the presentation and needs Microsoft Edge or Google Chrome.

## AI assistance

AI was used in this project.
