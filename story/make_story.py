"""Builds STORY.pdf, the presentation of the project in simple words.

Every number comes from the tables made by notebooks 2 to 6.
Run after the notebooks:  python story/make_story.py
Needs Microsoft Edge or Google Chrome to turn the page into a PDF.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"

NIGHT, PAPER, CORAL, MOON, SOFT, BLUE = "#14213D", "#FBF5E9", "#D9482B", "#F2B632", "#8D93A5", "#2F6DB5"

nights = pd.read_csv(PROCESSED / "nightly.csv", index_col="night", parse_dates=True)
hourly = pd.read_csv(PROCESSED / "azm_by_hour.csv", index_col="night", parse_dates=True)
hourly.columns = hourly.columns.astype(int)
curve = pd.read_csv(PROCESSED / "cutoff_curve.csv", index_col="hour")
scores = pd.read_csv(PROCESSED / "model_scores.csv", index_col=["target", "model"]).loc["deep"]
guesses = pd.read_csv(PROCESSED / "predictions_deep.csv")
day = pd.read_csv(PROCESSED / "average_day.csv", index_col="hour")
memory = pd.read_csv(PROCESSED / "sleep_memory.csv", index_col="nights back")["deep"]
signals = pd.read_csv(PROCESSED / "signal_tests.csv")
types = pd.read_csv(PROCESSED / "day_types.csv", index_col="day_type").sort_values("azm_day")

deep = nights["deep"]
mean_deep = deep.mean()
guess = scores.loc["My average", "MAE"]
best = scores.drop(index=["My average", "Same as last night"])["MAE"].min()
last = scores.loc["Same as last night", "MAE"]
v_gap = (deep - nights["deep_v2"]).abs().mean()
v_corr = deep.corr(nights["deep_v2"])
at22, at21 = curve.loc[22], curve.loc[21]

usable = nights[nights["usable"]]
is_late = hourly.loc[usable.index, 22:].sum(axis=1) >= 10
late, other = usable[is_late], usable[~is_late]
below = int((late["deep"] < other["deep"].median()).sum())
later_bed = 60 * (late["bed_hour"].mean() - other["bed_hour"].mean())

looked_good = int((signals["p"] < 0.05).sum())
survived = int((signals["p corrected"] < 0.05).sum())

third = guesses["actual"].quantile([1 / 3, 2 / 3])
miss = (guesses["actual"] - guesses["K-nearest nights"]).abs()
miss_middle = miss[guesses["actual"].between(*third, inclusive="neither")].mean()
miss_edges = miss[~guesses["actual"].between(*third, inclusive="neither")].mean()


def text(x, y, words, css="lab", anchor="start", fill=None):
    color = f' style="fill:{fill}"' if fill else ""
    return f'<text x="{x:.0f}" y="{y:.0f}" class="{css}" text-anchor="{anchor}"{color}>{words}</text>'


def svg(w, h, body):
    return f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}">{body}</svg>'


def dot(x, y, r, color, opacity=1):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}" fill-opacity="{opacity}" stroke="{PAPER}" stroke-width="1.5"/>'


def skyline(size=1.0):
    """90 nights drawn as a city skyline: one building per night."""
    w, out = 794 / 90, []
    for i, d in enumerate(deep):
        h = d * 2.55 * size
        fill = "#2A3B66" if i % 3 else "#34487A"
        out.append(f'<rect x="{i * w:.1f}" y="{400 - h:.1f}" width="{w + .3:.1f}" height="{h:.1f}" fill="{fill}"/>')
        for k in range(int(h // 34)):
            if (i * 7 + k * 5) % 4 == 0:
                out.append(f'<rect x="{i * w + 2.6:.1f}" y="{400 - h + 12 + k * 32:.1f}" width="3.4" height="5" fill="{MOON}"/>')
    return f'<svg class="sky" viewBox="0 0 794 400" width="794" height="400">{"".join(out)}</svg>'


def day_chart():
    """Heart rate over an average day. The part after 21:00 is hidden from the computer."""
    def x(h): return 44 + (h - 5) * 25.6
    def y(v): return 270 - (v - 50) * 4.6
    band = " ".join(f"{x(h):.0f},{y(v):.0f}" for h, v in day["high"].items())
    band += " " + " ".join(f"{x(h):.0f},{y(v):.0f}" for h, v in day["low"][::-1].items())
    line = " ".join(f"{x(h):.0f},{y(v):.0f}" for h, v in day["middle"].items())
    body = f'<rect x="{x(21):.0f}" y="10" width="{x(29) - x(21):.0f}" height="260" fill="{NIGHT}"/>'
    body += f'<polygon points="{band}" fill="{CORAL}" opacity=".18"/>'
    body += f'<polyline points="{line}" fill="none" stroke="{CORAL}" stroke-width="3.5"/>'
    for v in (60, 80, 100):
        body += text(34, y(v) + 5, v, anchor="end")
    for h in (6, 9, 12, 15, 18, 21, 24, 27):
        body += text(x(h), 292, f"{h % 24:02d}:00", anchor="middle")
    body += text(44, 24, "heart beats per minute") + text(x(21) + 14, 34, "The computer", fill=PAPER)
    body += text(x(21) + 14, 53, "sees nothing here", fill=PAPER)
    return svg(672, 300, body)


def night_dots():
    """Each night is one dot, stacked by minutes of deep sleep."""
    def x(v): return 20 + (v - 30) * 5.1
    body, height = "", {}
    for d in sorted(deep):
        b = int(d // 5) * 5
        height[b] = height.get(b, 0) + 1
        body += dot(x(b + 2.5), 190 - height[b] * 13, 6.3, BLUE)
    body += f'<line x1="10" x2="650" y1="186" y2="186" stroke="{NIGHT}"/>'
    for v in (40, 60, 80, 100, 120, 140):
        body += text(x(v), 206, f"{v} min", anchor="middle")
    return svg(666, 214, body)


def memory_chart():
    """How much each earlier night looks like tonight (autocorrelation)."""
    edge = 1.96 / len(nights) ** 0.5
    def y(v): return 82 - v * 150
    body = f'<rect x="20" y="{y(edge):.0f}" width="630" height="{y(-edge) - y(edge):.0f}" fill="{NIGHT}" opacity=".09"/>'
    for k in range(1, 15):
        v, x = memory.loc[k], 24 + (k - 1) * 45
        body += f'<rect x="{x}" y="{min(y(v), y(0)):.0f}" width="24" height="{max(abs(v) * 150, 1.5):.1f}" fill="{BLUE}"/>'
        body += text(x + 12, 142, k, anchor="middle")
    body += f'<line x1="20" x2="650" y1="{y(0)}" y2="{y(0)}" stroke="{NIGHT}"/>'
    return svg(666, 166, body + text(335, 163, "nights back", anchor="middle") + text(20, 42, "gray zone = could be pure chance"))


def miss_bars():
    rows = [("Guess: same as last night", last, SOFT), ("Guess: my usual average", guess, SOFT),
            ("Best computer model", best, CORAL)]
    body = ""
    for i, (name, value, color) in enumerate(rows):
        y = i * 58
        body += text(0, y + 15, name) + f'<rect x="0" y="{y + 22}" width="{value * 17:.0f}" height="20" rx="3" fill="{color}"/>'
        body += text(value * 17 + 12, y + 39, f"{value:.1f} min off", "num")
    return svg(640, 168, body)


def guess_lines():
    """41 test nights: what happened and what the computer said."""
    def x(i): return 40 + i * 15.4
    def y(v): return 218 - (v - 30) * 1.55
    real = " ".join(f"{x(i):.0f},{y(v):.0f}" for i, v in enumerate(guesses["actual"]))
    said = " ".join(f"{x(i):.0f},{y(v):.0f}" for i, v in enumerate(guesses["K-nearest nights"]))
    body = "".join(f'<line x1="36" x2="660" y1="{y(v):.0f}" y2="{y(v):.0f}" stroke="{NIGHT}" opacity=".12"/>'
                   + text(30, y(v) + 5, v, anchor="end") for v in (40, 80, 120))
    body += f'<polyline points="{real}" fill="none" stroke="{NIGHT}" stroke-width="1.6"/>'
    body += "".join(dot(x(i), y(v), 4.5, NIGHT) for i, v in enumerate(guesses["actual"]))
    body += f'<polyline points="{said}" fill="none" stroke="{CORAL}" stroke-width="4"/>'
    body += dot(48, 10, 5, NIGHT) + text(60, 15, "what really happened")
    body += f'<line x1="232" x2="262" y1="10" y2="10" stroke="{CORAL}" stroke-width="4"/>' + text(270, 15, "what the computer said")
    return svg(666, 222, body)


def two_days():
    """Quiet days against busy days. Each row has its own scale, starting at zero."""
    quiet, busy = types.iloc[0], types.iloc[-1]
    rows = [("Zone minutes (raised heart rate)", "azm_day", "{:.0f}"), ("Active minutes", "active_min", "{:.0f}"),
            ("Steps", "steps", "{:,.0f}"), ("Evening heart rate", "hr_evening", "{:.0f}"),
            ("Deep sleep that night (min)", "deep", "{:.0f}"), ("Sleep efficiency (%)", "efficiency", "{:.0f}")]
    body = ""
    for i, (name, col, form) in enumerate(rows):
        y = i * 70 + (22 if i > 3 else 0)
        top = max(quiet[col], busy[col])
        body += text(0, y + 15, name)
        for k, (row, color) in enumerate([(quiet, SOFT), (busy, CORAL if i < 4 else BLUE)]):
            w = 540 * row[col] / top
            body += f'<rect x="0" y="{y + 22 + k * 19}" width="{w:.0f}" height="16" rx="3" fill="{color}"/>'
            body += text(w + 10, y + 36 + k * 19, form.format(row[col]), "num")
    body += f'<line x1="0" x2="640" y1="290" y2="290" stroke="{NIGHT}" stroke-dasharray="4 5"/>'
    return svg(666, 440, body)


def cutoff_chart():
    def x(h): return 60 + (h - 14) * 73
    def y(v): return 120 - v * 4.1
    top = " ".join(f"{x(h):.0f},{y(v):.0f}" for h, v in curve["high"].items())
    low = " ".join(f"{x(h):.0f},{y(v):.0f}" for h, v in curve["low"][::-1].items())
    line = " ".join(f"{x(h):.0f},{y(v):.0f}" for h, v in curve["effect"].items())
    body = f'<polygon points="{top} {low}" fill="{NIGHT}" opacity=".10"/>'
    body += f'<line x1="40" x2="665" y1="{y(0)}" y2="{y(0)}" stroke="{NIGHT}" stroke-width="1.2"/>'
    body += text(40, 26, "more deep sleep &#8593;") + text(40, 288, "less deep sleep &#8595;")
    body += f'<polyline points="{line}" fill="none" stroke="{NIGHT}" stroke-width="3"/>'
    for h, row in curve.iterrows():
        body += dot(x(h), y(row["effect"]), 9 if h >= 21 else 6, CORAL if h >= 21 else NIGHT)
        body += text(x(h), 318, f"{h}:00", anchor="middle") + text(x(h), 364, f"{row['late nights']:.0f}", anchor="middle")
    body += text(x(21) - 14, y(at21["effect"]) + 22, f"{at21['effect']:.0f} min", "num", "end", CORAL)
    body += text(x(22) - 16, y(at22["effect"]) + 12, f"{at22['effect']:.0f} min", "num", "end", CORAL)
    body += text(352, 341, "If I exercise after this hour... (below: how many nights I have)", anchor="middle")
    return svg(690, 370, body)


def late_dots():
    """Deep sleep on every night, with and without exercise after 22:00."""
    def x(v): return 16 + (v - 30) * 5.3
    body = ""
    for row, (name, group, color) in enumerate([(f"Exercise after 22:00 ({len(late)} nights)", late, CORAL),
                                                (f"All other nights ({len(other)})", other, SOFT)]):
        base = 58 + row * 92
        body += text(16, base - 34, name)
        for i, v in enumerate(group["deep"]):
            body += dot(x(v), base + ((i * 7) % 5 - 2) * (7 if row else 0), 7, color, 0.85)
        m = x(group["deep"].median())
        body += f'<line x1="{m:.0f}" x2="{m:.0f}" y1="{base - 24}" y2="{base + 24}" stroke="{NIGHT}" stroke-width="3"/>'
    for v in (40, 60, 80, 100, 120, 140):
        body += text(x(v), 202, f"{v} min", anchor="middle")
    return svg(666, 210, body)


def paths():
    """The two possible stories behind the dip."""
    def box(x, y, words, color, ink=PAPER):
        return (f'<rect x="{x}" y="{y}" width="168" height="46" rx="6" fill="{color}"/>'
                + text(x + 84, y + 29, words, "lab", "middle", ink))
    def arrow(x1, y1, x2, y2, dash=""):
        return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{NIGHT}" stroke-width="2.5" '
                f'marker-end="url(#tip)" stroke-dasharray="{dash}"/>')
    tip = f'<defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="{NIGHT}"/></marker></defs>'
    body = tip + box(0, 84, "Late exercise", CORAL) + box(249, 4, "Going to bed later", MOON, NIGHT) + box(498, 84, "Less deep sleep", BLUE)
    body += arrow(100, 82, 246, 32) + arrow(419, 32, 560, 82) + arrow(170, 107, 494, 107, "7 6")
    return svg(670, 140, body + text(333, 98, "directly?", anchor="middle"))


def test_grid():
    """48 tests as 48 circles."""
    body = ""
    for i in range(len(signals)):
        x, y = 26 + (i % 12) * 54, 28 + (i // 12) * 54
        if i < survived:
            body += dot(x, y, 21, CORAL)
        elif i < looked_good:
            body += f'<circle cx="{x}" cy="{y}" r="19" fill="{MOON}" stroke="#9A6B00" stroke-width="2"/>'
        else:
            body += f'<circle cx="{x}" cy="{y}" r="19" fill="none" stroke="{SOFT}" stroke-width="2"/>'
    return svg(666, 222, body)


def two_answers():
    """Same night, two scores: one dot per night."""
    def x(v): return 60 + (v - 20) * 3.1
    def y(v): return 330 - (v - 20) * 2.2
    body = f'<line x1="{x(20)}" y1="{y(20)}" x2="{x(155)}" y2="{y(155)}" stroke="{MOON}" stroke-width="2" stroke-dasharray="6 6"/>'
    body += "".join(f'<circle cx="{x(a):.0f}" cy="{y(b):.0f}" r="6" fill="{PAPER}" fill-opacity=".8"/>'
                    for a, b in zip(deep, nights["deep_v2"]))
    for v in (40, 80, 120):
        body += text(x(v), 352, v, anchor="middle", fill="#C9CFE0") + text(48, y(v) + 5, v, anchor="end", fill="#C9CFE0")
    body += text(280, 374, "first method (minutes)", anchor="middle", fill="#C9CFE0")
    body += text(60, 16, "second method (minutes)", fill="#C9CFE0")
    body += text(x(155) + 10, y(155) + 6, "both methods", fill=MOON) + text(x(155) + 10, y(155) + 24, "agree here", fill=MOON)
    return svg(620, 380, body)


CSS = f"""
@page {{ size: 794px 1123px; margin: 0 }}
* {{ box-sizing: border-box; margin: 0; -webkit-print-color-adjust: exact }}
body {{ font: 18px/1.55 Georgia, serif; color: {NIGHT}; background: {PAPER} }}
.page {{ width: 794px; height: 1123px; padding: 68px 64px; position: relative; overflow: hidden; break-after: page; background: {PAPER} }}
.page:last-child {{ break-after: auto }}
.dark {{ background: {NIGHT}; color: {PAPER} }}
.page > .no {{ position: absolute; right: 64px; bottom: 34px; font: 14px Bahnschrift, Arial; color: {SOFT} }}
h1 {{ font: 700 76px/1.0 Georgia, serif; letter-spacing: -2px }}
h2 {{ font: 700 43px/1.1 Georgia, serif; letter-spacing: -1px; margin-bottom: 20px; max-width: 620px }}
h3 {{ font: 700 21px/1.3 Georgia, serif; margin: 0 0 5px }}
p {{ margin-bottom: 15px; max-width: 620px }}
.lead {{ font-size: 22px; line-height: 1.5 }}
.lab {{ font: 15px Bahnschrift, Arial; fill: {NIGHT} }}
.num {{ font: 700 18px Bahnschrift, Arial; fill: {NIGHT} }}
.sky {{ position: absolute; left: 0; bottom: 0 }}
.moon {{ position: absolute; right: 74px; top: 74px; width: 92px; height: 92px; border-radius: 50%; background: {MOON} }}
.facts {{ display: flex; gap: 34px; margin: 26px 0 28px; border-top: 2px solid {NIGHT}; padding-top: 16px }}
.facts div {{ flex: 1; font: 15px/1.35 Bahnschrift, Arial }}
.facts b {{ display: block; font: 700 40px/1.1 Georgia, serif; color: {CORAL} }}
figure {{ margin: 22px 0 }}
figcaption {{ font: 14px/1.45 Bahnschrift, Arial; color: #59617A; max-width: 620px; margin-top: 8px }}
.dark figcaption {{ color: #C9CFE0 }}
.key {{ display: inline-block; width: 13px; height: 13px; border-radius: 3px; margin: 0 6px 0 0; vertical-align: -1px }}
.aside {{ background: {MOON}; padding: 20px 24px; margin-top: 22px }}
.aside p {{ margin: 0; max-width: none }}
.two {{ display: flex; gap: 0; margin: 18px 0 20px }}
.two div {{ flex: 1; padding: 18px 24px; font: 15px/1.4 Bahnschrift, Arial }}
.two b {{ display: block; font: 700 46px/1.1 Georgia, serif }}
.dark hr {{ border: 0; border-top: 1px solid #46537A; margin: 28px 0 }}
.dark .q {{ margin-bottom: 26px }} .dark .q p {{ margin: 0 }} .dark h3 {{ color: {MOON} }}
"""

PAGES = [
f"""<div class="moon"></div>
<h1 style="margin-top:112px;max-width:600px">Can my watch see tonight coming?</h1>
<p class="lead" style="margin-top:30px;max-width:570px">I took 90 days of data from my own watch. Then I asked a computer to guess, at nine in the evening, how well I will sleep.</p>
<p style="color:#C9CFE0;max-width:470px;font-size:16px">Each building below is one of my nights. The taller it is, the more deep sleep I got.</p>
{skyline()}""",

f"""<h2>Guess my night at 21:00</h2>
<p>This is my average day, seen by the watch. The line is my heart rate. It is low in the morning, goes up during the day and is highest around 19:30.</p>
<figure>{day_chart()}<figcaption>The middle of 90 days, for every half hour. The shaded part around the line covers half of my days.</figcaption></figure>
<p>At 21:00 everything stops. The computer gets the day until that moment, and also last night's sleep. Then it has to say how much <strong>deep sleep</strong> I will get tonight.</p>
<p>Deep sleep is the heavy kind, when it is hard to wake you up.</p>
<div class="facts"><div><b>90</b>nights in a row, no night missing</div><div><b>3.3M</b>heart rate readings</div><div><b>16</b>clues each evening: steps, heart rate, last night's sleep and more</div></div>
<p>The rule is simple: no looking into the future. If the computer sees anything from tonight, it is cheating.</p>""",

f"""<h2>My nights are hard to guess</h2>
<p>I get about {mean_deep:.0f} minutes of deep sleep on average. But it changes a lot. My worst night had {deep.min():.0f} minutes and my best had {deep.max():.0f}.</p>
<figure>{night_dots()}<figcaption>One dot is one night. Most nights are between 80 and 125 minutes.</figcaption></figure>
<p>Maybe good and bad nights come in groups? Then I could just look at last night. So I compared every night with the nights before it.</p>
<figure>{memory_chart()}<figcaption>A tall bar would mean "that night helps to guess tonight". All 14 bars stay inside the gray zone.</figcaption></figure>
<p>There is no pattern. <strong>A bad night does not mean that the next one will be bad too.</strong> That is good news for me, but bad news for the computer.</p>""",

f"""<h2>The computer did not beat a simple guess</h2>
<p>I tried four kinds of models on 41 nights they had never seen. I compared them with two very simple guesses.</p>
<figure>{miss_bars()}<figcaption>How far each guess was from the truth on a typical night. Shorter is better.</figcaption></figure>
<p>The best model was {guess - best:.1f} minutes better than just saying "my usual average". This is so small that it can be luck.</p>
<figure>{guess_lines()}<figcaption>Deep sleep in minutes on the 41 test nights. The computer line is from the best model.</figcaption></figure>
<p>You can see the problem here. My real nights jump up and down, but the computer always stays near the middle. On normal nights it is about {miss_middle:.0f} minutes off. On very good or very bad nights it is about {miss_edges:.0f} minutes off, and those are the nights I wanted to know about.</p>""",

f"""<h2>A busy day did not change my night</h2>
<p>I let the computer sort my days into groups by itself, without telling it what to look for. It found two kinds: quiet days ({types.iloc[0]['nights']:.0f}) and busy days ({types.iloc[-1]['nights']:.0f}).</p>
<figure>{two_days()}<figcaption><span class="key" style="background:{SOFT}"></span>quiet day &nbsp;&nbsp; <span class="key" style="background:{CORAL}"></span>busy day &nbsp;&nbsp; <span class="key" style="background:{BLUE}"></span>the night after a busy day. Every pair of bars has its own scale.</figcaption></figure>
<p>Above the dotted line the days are very different. On busy days my heart rate is raised for about {types.iloc[-1]['azm_day'] / types.iloc[0]['azm_day']:.0f} times as many minutes.</p>
<p>Below the line is the sleep. It is almost the same. <strong>How active I was did not really matter.</strong> So next I looked at the hour.</p>""",

f"""<h2>After 22:00 my deep sleep looks lower</h2>
<p>Most of my exercise is in the evening, so I asked a second question: how late is too late?</p>
<p>For each hour, I compared nights when I still exercised after it with nights when I did not.</p>
<figure>{cutoff_chart()}<figcaption>The line is my best estimate. The gray area shows how wrong it could be. "Exercise" means at least 10 zone minutes, so minutes with a raised heart rate.</figcaption></figure>
<p>Until about 20:00 I see no problem. After 21:00 the line goes down. After 22:00 I got about <strong>{abs(at22['effect']):.0f} minutes less deep sleep</strong>, which is a fifth of my usual amount.</p>
<div class="aside"><p><strong>Be careful with this one.</strong> Only {at22['late nights']:.0f} nights had exercise after 22:00. If I shuffle my nights randomly, I get a dip this strong about {100 * at22['p_curve']:.0f} times out of 100.</p></div>""",

f"""<h2>But is it really the exercise?</h2>
<p>An average can hide a lot, so here are all the nights one by one.</p>
<figure>{late_dots()}<figcaption>One dot is one night. The dark line is the middle night of each group.</figcaption></figure>
<p>Only {below} of the {len(late)} late nights were below my usual. One of them was my worst night of all, and it pulls the average down. Without that night the dip is about 13 minutes, not {abs(at22['effect']):.0f}.</p>
<p>There is a second problem. On those nights I also went to bed about {round(later_bed / 5) * 5:.0f} minutes later.</p>
<figure style="margin:26px 0">{paths()}</figure>
<p>So maybe the exercise takes my deep sleep directly. Or maybe it only keeps me up late, and the late hour does the rest. Or I was already staying up late on those days. <strong>My data cannot tell these apart.</strong></p>
<p>I call it a hint, not a proof.</p>""",

f"""<h2>If you ask {len(signals)} questions, some answers are luck</h2>
<p>I also checked every clue against my sleep, one by one. Steps and deep sleep, heart rate and deep sleep, and so on. That made {len(signals)} tests.</p>
<figure>{test_grid()}<figcaption><span class="key" style="background:{MOON}"></span>looked interesting at first ({looked_good - survived}) &nbsp;&nbsp; <span class="key" style="background:{CORAL}"></span>still there after the strict check ({survived}) &nbsp;&nbsp; empty circle: nothing ({len(signals) - looked_good})</figcaption></figure>
<p>{looked_good} of them looked interesting. But when you ask {len(signals)} questions, two or three will look interesting just by chance. So I used a stricter check that knows how many questions I asked.</p>
<p><strong>Only {survived} stayed.</strong> When I breathed a bit faster last night, my HRV tonight was usually higher. HRV shows how much the time between heart beats changes.</p>
<div class="aside"><p>For deep sleep, no clue passed the strict check. If I had shown only the {looked_good} nice ones, this page would look better, but it would be wrong.</p></div>""",

f"""<h2>The watch does not agree with itself</h2>
<p>I found something strange in the files. Google scores every night twice, with two different methods. Same watch, same night, two answers.</p>
<div class="two"><div style="background:#22335F"><b style="color:{MOON}">{deep.mean():.0f} min</b>average deep sleep, first method</div>
<div style="background:{CORAL}"><b>{nights['deep_v2'].mean():.0f} min</b>average deep sleep, second method</div></div>
<figure>{two_answers()}<figcaption>One dot is one night. If both methods agreed, all dots would be on the yellow line.</figcaption></figure>
<p>On a typical night they are {v_gap:.0f} minutes apart. My best model was {best:.0f} minutes off. If the watch itself is not sure how I slept, it is hard for a computer to guess it better.</p>""",

f"""<h2>What I take from this</h2>
<div class="q" style="margin-top:30px"><h3>Can the watch see tonight coming?</h3><p>No. With my 90 days, "you will sleep like usual" is as good as any model I tried.</p></div>
<div class="q"><h3>Is there a cutoff hour for exercise?</h3><p>Maybe around 22:00. It is {at22['late nights']:.0f} nights, so I would not promise it. Finishing earlier is the safer choice.</p></div>
<div class="q"><h3>Should I trust one night's score?</h3><p>Not too much. Two methods give two answers for the same night. An average over weeks is better.</p></div>
<div class="q"><h3>Is it the same for you?</h3><p>I don't know. This is one person, one watch and 90 days.</p></div>
<div class="q"><h3>What would give a real answer?</h3><p>An experiment. Flip a coin every evening: exercise early or late. Go to bed at the same time. Do it for many more nights.</p></div>
<hr>
<p style="font-size:16px;color:#C9CFE0">DSA 210 course project. My own watch data, 19 August to 16 November 2026. The raw data is private. The code, the method and all numbers are in the README and the notebooks.</p>
{skyline(0.62)}""",
]
DARK = {1, 9, 10}

HTML = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Can my watch see tonight coming?</title>'
        f'<style>{CSS}</style></head><body>'
        + "".join(f'<section class="page{" dark" if i in DARK else ""}">{page}'
                  f'{"" if i in (1, 10) else f"<div class=no>{i}</div>"}</section>' for i, page in enumerate(PAGES, 1))
        + "</body></html>")


def main():
    options = [shutil.which(n) for n in ("msedge", "chrome", "google-chrome", "chromium")]
    options += [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
    browser = next((b for b in options if b and Path(b).exists()), None)
    if browser is None:
        sys.exit("Edge or Chrome is needed to build the PDF.")
    page = PROCESSED / "story.html"
    page.write_text(HTML, encoding="utf-8")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run([browser, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={profile}",
                        f"--print-to-pdf={ROOT / 'STORY.pdf'}", page.as_uri()],
                       check=True, capture_output=True, timeout=90)
    with pymupdf.open(ROOT / "STORY.pdf") as pdf:
        print("STORY.pdf pages:", len(pdf))
        pdf[0].get_pixmap(dpi=110).save(ROOT / "figures" / "story_cover.png")


if __name__ == "__main__":
    main()
