# Predicting tonight's sleep from a full day of body signals

**Main finding: at 21:00, my watch data could not predict tonight's deep sleep any better than guessing my average. But exercising after about 22:00 was linked to roughly 21 minutes less deep sleep (a hint from 7 nights, not a proof).**

![Cutoff-hour curve](figures/cutoff_curve.png)

*How to read it: each dot compares nights with exercise after that hour to nights without. The shaded area is the 95% uncertainty range. Hollow dots rest on fewer than 15 late nights.*

<table>
<tr>
<td width="32%"><a href="STORY.pdf"><img src="figures/story_cover.png" alt="Cover of the illustrated story"></a></td>
<td>

### New to data science? Start here

**[Read the 4-page illustrated story](STORY.pdf)**

It has no jargon and takes about three minutes. It opens right here on GitHub.

The rest of this page is the full version, with the method and all the numbers.

</td>
</tr>
</table>

![Models against simple guesses](figures/models_vs_baselines.png)

![90 nights of deep sleep](figures/deep_sleep_90_nights.png)

<p align="center"><img src="figures/two_algorithms.png" width="430" alt="Two sleep algorithms disagree"></p>

## The question

It is 21:00. I know how much I moved today, how my heart behaved, and how I slept last night. **Can I predict tonight's deep sleep and sleep efficiency?**

And a twist: **is there an hour after which exercise starts to cost me deep sleep?**

## The data

- **Source:** only my own wearable export (Google Health). No outside data.
- **Window:** **19 August 2026 to 16 November 2026, exactly 90 days.** The export starts on 18 August, but that day is only 20% complete.
- **Size:** about 3.3 million heart rate readings, plus minute-by-minute steps, distance, calories, active minutes and Active Zone Minutes (AZM, minutes with a raised heart rate).
- **Privacy:** the raw data and the nightly table are private and not in this repository.

[DATA_REPORT.md](DATA_REPORT.md) lists every metric and every problem I found.

### Cleaning rules

| Rule | Why |
|---|---|
| Drop 18 August | Partial day |
| Convert every timestamp from UTC to my local clock | I was in UTC+4, then UTC+3, with a short trip in UTC+2. "21:00" must mean my 21:00 |
| A day runs from 05:00 to 05:00 | I usually go to bed after midnight |
| Give each sleep to the evening it belongs to | A sleep starting 00:40 on the 20th is the night of the 19th |
| Flag days when the watch was worn less than 80% of the time before 21:00, or less than 50% of the evening | Missing is not zero. 3 days flagged and removed |
| Keep the larger value when a calorie minute appears twice | 9 days in October were stored twice, once with only the resting value |
| Use one sleep algorithm (`v1`) everywhere | The export stores each night twice with different results. `v1` keeps nights in one piece |
| Remove 19 August from prediction | It has no "last night" inside the window |

That leaves **86 nights** for prediction.

## The method

**No peeking.** Features stop at 21:00, about two hours before my earliest bedtime (22:59). Last night's sleep, HRV, breathing rate and skin temperature are allowed, tonight's are not. For resting heart rate and Cardio Load I use yesterday's. Google's own scores are never used.

**Two simple guesses to beat:** "my average so far" and "same as last night".

**Models:** ridge, lasso, K-nearest neighbours and gradient boosting, on 16 features.

**Testing:** walk forward in time. Train on the first 45 nights, predict the next one, add it, repeat. Nothing is shuffled.

**Uncertainty:** bootstrap ranges that redraw blocks of nights in a row, because neighbouring nights are related.

## Results

### 1. The models do not beat a simple guess

MAE is the typical miss (smaller is better). R² is 1 for perfect and 0 for "no better than the average".

| Deep sleep, 41 test nights | MAE in minutes (95% range) | R² (95% range) |
|---|---|---|
| **My average so far** | **16.8** (12.3 to 21.4) | -0.03 (-0.28 to 0.00) |
| Same as last night | 26.6 (18.6 to 33.8) | -1.72 (-2.15 to -0.93) |
| K-nearest nights | 16.5 (12.0 to 20.8) | -0.01 (-0.25 to 0.12) |
| Lasso | 16.6 (11.8 to 21.8) | -0.04 (-0.39 to 0.05) |
| Ridge | 17.2 (12.3 to 22.3) | -0.13 (-0.42 to 0.01) |
| Gradient boosting | 18.7 (13.7 to 23.5) | -0.29 (-0.86 to -0.04) |

**Efficiency** is the same story: my average misses by 2.9 points, the best model (lasso) by 3.0.

This is a negative result, and I did not keep tuning until something looked good.

![Predicted and real nights](figures/predicted_vs_actual.png)

### 2. Why not?

- **The answer itself is blurry.** Two algorithms scored the same nights and agree only weakly on deep sleep (correlation 0.46). After removing their constant gap they still differ by about 17 minutes, as much as my models miss.
- **Sleep has almost no memory.** The correlation between one night and the next is 0.06.
- **Few nights.** With 86 nights only strong effects are visible.
- **Missing causes.** Caffeine, stress, meals, light and naps are not in the features.

### 3. The cutoff hour

For each hour I compare nights with at least 10 AZM after it to the others, adjusting for earlier exercise, last night's sleep length and weekends.

| Exercise after | Late nights | Change in deep sleep | 95% range |
|---|---|---|---|
| 17:00 | 37 | +4.9 min | -5.2 to +16.3 |
| 19:00 | 30 | -0.2 min | -10.3 to +10.9 |
| 20:00 | 22 | +2.1 min | -8.3 to +15.6 |
| 21:00 | 12 | -11.1 min | -27.6 to +7.0 |
| **22:00** | **7** | **-21.4 min** | **-39.9 to -0.2** |

- **Could it be luck?** Shuffling my nights 2,000 times gives a dip this strong in about 3% of cases (p = 0.029, looking only for a cost and counting all nine hours).
- **Does it hold?** It stays at -20 when I adjust for my move, between -13 and -28 when I drop any one late night, and at -28 with the second algorithm. With a softer definition of exercise (5+ AZM) it shrinks to -8.
- **Is exercise the cause?** I cannot say. On those nights I also went to bed about 45 minutes later, so the late night itself may be the reason.
- **At 19:00, four causal methods** (naive, matching, inverse propensity weighting, outcome model) all give an effect within 1 minute of zero.

### 4. Which single signals carry anything?

![Single signals](figures/single_signals.png)

I tested 48 pairs. Nine looked interesting, but **only one survives** correction for so many tests: breathing rate last night and tonight's HRV (+0.37). None survives for deep sleep or efficiency.

### 5. Other things I looked at

- **Tonight's HRV:** ridge misses slightly less than my average (0.27 against 0.30 on a log scale), but its R² is below zero and it does not clearly beat "same as last night". I do not count it as a success.
- **Second sleep algorithm:** K-nearest nights beat my average by 1.8 minutes (0.8 to 3.5), but R² is still below zero (-0.06), and it is one good result among many comparisons.
- **After a hard day** (top quarter of Cardio Load): no change in deep sleep or HRV on the following three nights survives correction.
- **The move:** deep sleep was about 11 minutes lower after 25 September (corrected p = 0.03). Season, routine and time zone all changed together, so I cannot name the cause.
- **Going to bed later than usual** went with about 13 minutes less deep sleep (corrected p = 0.02).

<details>
<summary><b>What the models look at (coefficients and SHAP)</b></summary>

![Coefficients and SHAP](figures/what_models_look_at.png)

Ridge pushed every coefficient close to zero: the largest changes the prediction by a quarter of a minute. Gradient boosting leans most on afternoon heart rate. Since neither beats the average, this describes the models, not a law about my body.

</details>

## Limits

- One person, one device, 90 days. This does not say anything about other people.
- The most interesting result rests on 7 nights.
- This is observation, not an experiment. A fair test would decide early or late training by coin flip and keep bedtime fixed.
- A wrist tracker estimates sleep stages. It is not a sleep lab.

## Course tools I used

| Notebook | From the recitations | Added for this project |
|---|---|---|
| [1. Data check](notebooks/01_data_check.ipynb) | pandas, first inspection, missing values, scatter plot | time zone test |
| [2. Nightly table](notebooks/02_build_nightly_table.ipynb) | loops, functions, `groupby`, cleaning, `describe` | leakage checks |
| [3. Explore and test](notebooks/03_explore_and_test.ipynb) | histograms, bar charts, Spearman heatmap, Welch's t-test, chi-square, K-Means, PCA, silhouette | correction for many tests |
| [4. Cutoff hour](notebooks/04_cutoff_hour.ipynb) | linear regression, propensity scores, matching, IPW, potential outcome model | block bootstrap, shuffle test |
| [5. Prediction](notebooks/05_predict_sleep.ipynb) | `train_test_split`, linear regression, KNN, `StandardScaler`, `GridSearchCV`, RMSE, R², overfitting | ridge, lasso, gradient boosting, walk-forward test, SHAP |

## How to run

You need your own export, because mine is private. Put the metric folders from `Physical Activity_GoogleData` in `data/raw/`, and the `UserSleeps` and `UserSleepStages` files in `data/raw/Sleep/`. The study dates are set in `notebooks/helpers.py`.

```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace notebooks/0*.ipynb
python story/make_story.py
```

I used Python 3.12. The last line needs Microsoft Edge or Google Chrome.

## AI assistance

AI was used in this project.
