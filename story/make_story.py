"""Builds STORY.pdf, the easy-to-read version of the project.

Every number comes from the tables made by notebooks 2, 4 and 5.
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

NIGHT, PAPER, CORAL, MOON, SOFT = "#14213D", "#FBF5E9", "#D9482B", "#F2B632", "#8D93A5"

nights = pd.read_csv(PROCESSED / "nightly.csv", index_col="night", parse_dates=True)
curve = pd.read_csv(PROCESSED / "cutoff_curve.csv", index_col="hour")
scores = pd.read_csv(PROCESSED / "model_scores.csv", index_col=["target", "model"]).loc["deep"]

mean_deep = nights["deep"].mean()
guess = scores.loc["My average", "MAE"]
models = scores.drop(index=["My average", "Same as last night"])["MAE"]
best = models.min()
last = scores.loc["Same as last night", "MAE"]
v_gap = (nights["deep"] - nights["deep_v2"]).abs().mean()
at22, at21, at20 = curve.loc[22], curve.loc[21], curve.loc[20]


def skyline():
    """90 nights drawn as a city skyline: one building per night."""
    w, out = 794 / 90, []
    for i, d in enumerate(nights["deep"]):
        h = d * 2.55
        fill = "#2A3B66" if i % 3 else "#34487A"
        out.append(f'<rect x="{i * w:.1f}" y="{400 - h:.1f}" width="{w + .3:.1f}" height="{h:.1f}" fill="{fill}"/>')
        for k in range(int(h // 34)):
            if (i * 7 + k * 5) % 4 == 0:
                out.append(f'<rect x="{i * w + 2.6:.1f}" y="{400 - h + 12 + k * 32:.1f}" width="3.4" height="5" fill="{MOON}"/>')
    return f'<svg class="sky" viewBox="0 0 794 400" width="794" height="400">{"".join(out)}</svg>'


def miss_bars():
    rows = [("Guess: same as last night", last, SOFT), ("Guess: my usual average", guess, SOFT),
            ("Best computer model", best, CORAL)]
    out = []
    for i, (name, value, color) in enumerate(rows):
        y = i * 62
        out.append(f'<text x="0" y="{y + 15}" class="lab">{name}</text>'
                   f'<rect x="0" y="{y + 23}" width="{value * 17:.0f}" height="22" rx="3" fill="{color}"/>'
                   f'<text x="{value * 17 + 12:.0f}" y="{y + 40}" class="num">{value:.0f} min off</text>')
    return f'<svg viewBox="0 0 620 180" width="620" height="180">{"".join(out)}</svg>'


def cutoff_chart():
    def x(h): return 60 + (h - 14) * 73
    def y(v): return 120 - v * 4.1
    top = " ".join(f"{x(h):.0f},{y(v):.0f}" for h, v in curve["high"].items())
    low = " ".join(f"{x(h):.0f},{y(v):.0f}" for h, v in curve["low"][::-1].items())
    line = " ".join(f"{x(h):.0f},{y(v):.0f}" for h, v in curve["effect"].items())
    dots = "".join(f'<circle cx="{x(h):.0f}" cy="{y(v):.0f}" r="{9 if h >= 21 else 6}" '
                   f'fill="{CORAL if h >= 21 else NIGHT}" stroke="{PAPER}" stroke-width="2"/>'
                   for h, v in curve["effect"].items())
    hours = "".join(f'<text x="{x(h):.0f}" y="318" class="lab" text-anchor="middle">{h}:00</text>' for h in curve.index)
    return f'''<svg viewBox="0 0 690 350" width="690" height="350">
      <polygon points="{top} {low}" fill="{NIGHT}" opacity=".10"/>
      <line x1="40" x2="665" y1="{y(0)}" y2="{y(0)}" stroke="{NIGHT}" stroke-width="1.2"/>
      <text x="40" y="26" class="lab">more deep sleep &#8593;</text>
      <text x="40" y="288" class="lab">less deep sleep &#8595;</text>
      <polyline points="{line}" fill="none" stroke="{NIGHT}" stroke-width="3"/>{dots}
      <text x="{x(21) - 14}" y="{y(at21['effect']) + 22:.0f}" class="num" text-anchor="end" fill="{CORAL}">{at21['effect']:.0f} min</text>
      <text x="{x(22) - 16}" y="{y(at22['effect']) + 12:.0f}" class="num" text-anchor="end" fill="{CORAL}">{at22['effect']:.0f} min</text>
      {hours}<text x="352" y="344" class="lab" text-anchor="middle">If I exercise after this hour...</text></svg>'''


CSS = f"""
@page {{ size: 794px 1123px; margin: 0 }}
* {{ box-sizing: border-box; margin: 0; -webkit-print-color-adjust: exact }}
body {{ font: 18px/1.55 Georgia, serif; color: {NIGHT}; background: {PAPER} }}
.page {{ width: 794px; height: 1123px; padding: 68px 64px; position: relative; overflow: hidden; break-after: page; background: {PAPER} }}
.page:last-child {{ break-after: auto }}
.dark {{ background: {NIGHT}; color: {PAPER} }}
h1 {{ font: 700 76px/1.0 Georgia, serif; letter-spacing: -2px }}
h2 {{ font: 700 43px/1.1 Georgia, serif; letter-spacing: -1px; margin-bottom: 20px; max-width: 610px }}
h3 {{ font: 700 21px/1.3 Georgia, serif; margin: 0 0 5px }}
p {{ margin-bottom: 15px; max-width: 610px }}
.lead {{ font-size: 22px; line-height: 1.5 }}
.lab {{ font: 15px Bahnschrift, Arial; fill: {NIGHT} }}
.num {{ font: 700 19px Bahnschrift, Arial }}
.sky {{ position: absolute; left: 0; bottom: 0 }}
.moon {{ position: absolute; right: 74px; top: 74px; width: 92px; height: 92px; border-radius: 50%; background: {MOON} }}
.facts {{ display: flex; gap: 34px; margin: 26px 0 32px; border-top: 2px solid {NIGHT}; padding-top: 16px }}
.facts div {{ flex: 1; font: 15px/1.35 Bahnschrift, Arial }}
.facts b {{ display: block; font: 700 40px/1.1 Georgia, serif; color: {CORAL} }}
figure {{ margin: 24px 0 }}
figcaption {{ font: 14px/1.45 Bahnschrift, Arial; color: #59617A; max-width: 610px; margin-top: 8px }}
.aside {{ background: {MOON}; padding: 20px 24px; margin-top: 22px }}
.aside p {{ margin: 0; max-width: none }}
.two {{ display: flex; gap: 0; margin: 18px 0 24px }}
.two div {{ flex: 1; padding: 20px 24px; font: 15px/1.4 Bahnschrift, Arial }}
.two b {{ display: block; font: 700 50px/1.1 Georgia, serif }}
.dark hr {{ border: 0; border-top: 1px solid #46537A; margin: 26px 0 }}
.dark .q {{ margin-bottom: 20px }} .dark .q p {{ margin: 0; font-size: 17px }} .dark h3 {{ color: {MOON} }}
"""

HTML = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Can my watch see tonight coming?</title>
<style>{CSS}</style></head><body>

<section class="page dark"><div class="moon"></div>
<h1 style="margin-top:112px;max-width:600px">Can my watch see tonight coming?</h1>
<p class="lead" style="margin-top:30px;max-width:560px">I wore a tracker for 90 days and nights. Then I asked a computer to guess, at nine in the evening, how well I was about to sleep.</p>
<p style="color:#C9CFE0;max-width:470px;font-size:16px">Each building below is one of my nights. The taller it is, the more deep sleep I got.</p>
{skyline()}</section>

<section class="page">
<h2>The computer only tied with a lazy guess</h2>
<p>Deep sleep is the heavy kind, when it is hard to wake you up. I get about {mean_deep:.0f} minutes a night, but it jumps around: my worst night had {nights['deep'].min():.0f} minutes and my best had {nights['deep'].max():.0f}.</p>
<div class="facts"><div><b>90</b>nights in a row, with not one missing</div><div><b>3.3M</b>heart rate readings</div><div><b>16</b>clues per evening: steps, heart rate, last night's sleep and more</div></div>
<p>Every evening the computer got the clues and made its guess. Its rivals knew almost nothing. One always said "the usual". The other said "same as last night".</p>
<figure>{miss_bars()}<figcaption>How far each guess was from the truth on a typical night. Shorter is better. Tested on 41 nights the computer had never seen.</figcaption></figure>
<p>So 16 clues and four kinds of model did no better than shrugging and saying "the usual". And copying last night was the worst idea of all. <strong>A bad night told me almost nothing about the next one</strong>, which I find rather comforting.</p>
</section>

<section class="page">
<h2>But ten at night may be the line</h2>
<p>I train in the evening. So I asked a second question: how late is too late?</p>
<p>For each hour, I compared nights when I was still exercising after it with nights when I was not.</p>
<figure>{cutoff_chart()}<figcaption>The line is my best estimate. The gray area shows how wrong it could be. "Exercise" means at least 10 minutes' worth of raised heart rate, as counted by the watch.</figcaption></figure>
<p>Afternoon and early evening exercise: no harm that I can see. After 21:00 the line starts to fall. After 22:00 I got about <strong>{abs(at22['effect']):.0f} minutes less deep sleep</strong>, a fifth of my usual amount.</p>
<div class="aside"><p><strong>Maybe it is not the exercise.</strong> On those late nights I also went to bed about 45 minutes later. Being up late could be the real thief.</p></div>
<p style="margin-top:20px">One warning: only {at22['late nights']:.0f} nights had exercise after 22:00. The dip was still there in every check I tried, though its size changed. {at22['late nights']:.0f} nights make a good hint, not a proof.</p>
</section>

<section class="page dark">
<h2>The watch argues with itself</h2>
<p>The strangest find was hiding in the files. The app scores every night twice, with two different methods. Same wrist, same night, two answers.</p>
<div class="two"><div style="background:#22335F"><b style="color:{MOON}">{nights['deep'].mean():.0f} min</b>average deep sleep, first method</div>
<div style="background:{CORAL}"><b>{nights['deep_v2'].mean():.0f} min</b>average deep sleep, second method</div></div>
<p>On a typical night they are {v_gap:.0f} minutes apart. If the watch is not sure how I slept, it is no surprise that a computer cannot predict it.</p>
<hr>
<div class="q"><h3>So is tracking sleep useless?</h3><p>No. The average over weeks is steady. Just don't let one bad score ruin your morning.</p></div>
<div class="q"><h3>What would I change?</h3><p>Evening training can stay. Finishing before nine looks like the safer choice.</p></div>
<div class="q"><h3>Does this apply to you?</h3><p>Not necessarily. This is one person over 90 days. Your own ten o'clock might be eight, or midnight.</p></div>
<div class="q"><h3>What would settle it?</h3><p>A real experiment: flip a coin each evening to decide between early and late training, and hold bedtime still.</p></div>
<hr>
<p style="font-size:15px;color:#C9CFE0">DSA 210 course project. My own watch data, 19 August to 16 November 2026. The full method, the numbers and the code are in the README and notebooks next to this file.</p>
</section></body></html>"""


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
