# Data report

What is in my wearable export, what I used, and what I left out.

**Source:** my own Google Health export (one wrist tracker). No outside data.
**Export covers:** 18 Aug 2026 to 28 Nov 2026.
**Study window:** **19 Aug 2026 to 16 Nov 2026, exactly 90 days.** The tracker only has 20% of 18 Aug, so 19 Aug is the first complete day.

The raw files are private and are not in this repository.

## Which metrics exist?

| Metric | In export? | One value every... | Missing days in window | Used? |
|---|---|---|---|---|
| Heart rate (all day) | yes | ~2 seconds (3.7 million rows) | 0 | yes |
| Steps | yes | minute | 0 | yes |
| Distance | yes | minute | 0 | yes |
| Calories | yes | minute | 0 | yes, after a fix (below) |
| Active minutes | yes | minute | 0 | yes |
| Active Zone Minutes (AZM) | yes | minute | 1 day with none earned | yes |
| Cardio Load | yes | minute | 0 | yes, yesterday's only |
| HRV | yes | day | 1 | yes |
| Resting heart rate | yes | day | 0 | yes, yesterday's only |
| Breathing rate | yes | day | 1 | yes |
| Skin temperature | yes | day | 1 | yes |
| Sleep stages (awake, light, deep, REM) | yes | 30 seconds to minutes | 0 nights | yes |
| Time in bed, minutes asleep | yes | night | 0 nights | yes |
| Sleep efficiency | not stored | night | 0 nights | calculated: minutes asleep / minutes in bed |
| SpO2 | partly | day | 38 (starts 26 Sep) | **no**, too many gaps |

Hour-by-hour data exists, so the cutoff-hour question can be answered.

**Left out on purpose:** Daily Readiness, Sleep score and other Google scores (they are built from the sleep I try to predict), stress score, location, weather, weight, account and device files.

**Not used although they exist:** daytime naps. They could matter for deep sleep, but they were not part of the planned feature list.

## Four problems I found

### 1. Three time zones, not two
All timestamps are stored in UTC. I tested this: with no shift I take about 29 steps per night "while asleep", and with a shift of 3 or 4 hours it becomes 1,300 or more.
The sleep file gives my offset for each night:

| Nights | Offset |
|---|---|
| 19 Aug to 24 Sep | UTC+4 |
| 25 Sep to 30 Sep | UTC+3 |
| 1 Oct to 6 Oct | UTC+2 (a short trip) |
| 7 Oct to 16 Nov | UTC+3 |

Each day is converted with the offset of the place where I slept that night, so "21:00" always means 21:00 on my own clock.

### 2. Every night is stored twice
Google scored each night with two algorithms, `v1` and `v2`. They do not agree well:

| | v1 average | v2 average | Correlation | Typical gap |
|---|---|---|---|---|
| Deep sleep (min) | 103.0 | 83.8 | 0.46 | 22 min |
| Efficiency (%) | 85.2 | 88.0 | 0.23 | 7.5 points |

I use `v1` everywhere because it keeps every night in one piece (`v2` sometimes splits a night). I chose this before modelling, and I repeat the key results with `v2`.
It also means that the "right answer" is blurry, which limits any model.

### 3. Doubled calories
On 9 days in October every minute appears twice. One copy is just the resting value or zero. Adding both gives about 3,350 kcal a day, far above normal. I keep the larger value per minute, which gives about 2,600 kcal, close to my normal 2,800.

### 4. Which night does a sleep belong to?
I usually fall asleep after midnight. A sleep that starts at 00:40 on 20 Aug belongs to the **night of 19 Aug**. The last night (16 Nov) therefore ends on the morning of 17 Nov.
