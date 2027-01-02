from datetime import date, timedelta
from html.parser import HTMLParser
from itertools import groupby
from pathlib import Path
import re
from urllib.request import urlopen


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.counts = {}
        self.tooltip = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs and "data-level" in attrs:
            self.days[date.fromisoformat(attrs["data-date"])] = (int(attrs["data-level"]), attrs["id"])
        if tag == "tool-tip":
            self.tooltip = attrs.get("for")

    def handle_data(self, text):
        if self.tooltip:
            match = re.match(r"([\d,]+|No) contributions? on ", text.strip())
            if match:
                value = match[1]
                self.counts[self.tooltip] = 0 if value == "No" else int(value.replace(",", ""))

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tooltip = None


with urlopen("https://github.com/users/Proxy939/contributions", timeout=30) as response:
    calendar = Calendar()
    calendar.feed(response.read().decode("utf-8"))

days = dict(sorted(calendar.days.items()))
colors = ("#321219", "#711927", "#b42337", "#ea3349", "#ff7079")
if not 350 <= len(days) <= 371 or any(not 0 <= level < len(colors) or key not in calendar.counts for level, key in days.values()):
    raise ValueError("GitHub returned an unexpected contribution calendar")

first, last = min(days), max(days)
if (last - first).days + 1 != len(days):
    raise ValueError("GitHub returned an incomplete contribution calendar")

active_runs = [list(dates) for active, dates in groupby(days, lambda day: days[day][0] > 0) if active]
longest = max(active_runs, key=len, default=[])
recent = active_runs[-1] if active_runs else []
current = len(recent) if recent and (last - recent[-1]).days <= 1 else 0
total = sum(calendar.counts[key] for _, key in days.values())
start = first - timedelta(days=(first.weekday() + 1) % 7)

svg = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="249" viewBox="0 0 1040 249" role="img" aria-labelledby="title">
<title id="title">GitHub contribution streak</title>
<style>.still { display:none } @media(prefers-reduced-motion:reduce) { .lift { display:none } .still { display:inline } }</style>
<rect x=".5" y=".5" width="1039" height="248" rx="17" fill="#12090c" stroke="#482026"/>
<rect x="34" y="24" width="12" height="12" rx="2" fill="#ff484f"/>
<g font-family="ui-monospace,Consolas,monospace" fill="#f3e6e5">
<text x="58" y="37" font-size="23" font-weight="bold">streak</text>
<path d="M830 27v192" stroke="#482026"/>
''']
for y, value, label in ((53, f"{total:,}", "contributions shown"), (111, f"{current} days", "current streak"), (169, f"{len(longest)} days", "longest streak")):
    svg.append(f'<text x="854" y="{y}" font-weight="bold" font-size="25">{value}</text><text x="854" y="{y+23}" font-size="14" fill="#c3a7a9">{label}</text>')
if longest:
    svg.append(f'<text x="854" y="214" font-size="13" fill="#c3a7a9">{longest[0]:%b %d} – {longest[-1]:%b %d}</text>')

month = None
longest = set(longest)
for day, (level, _) in days.items():
    week, row = divmod((day - start).days, 7)
    x, y = 66 + week * 14, 90 + row * 16
    if month != day.month and (row == 0 or month is None):
        svg.append(f'<text x="{x}" y="72" fill="#c3a7a9" font-size="13">{day:%b}</text>')
        month = day.month
    color = colors[level]
    outline = ' stroke="#ffb7b8" stroke-width=".8"' if day in longest else ''
    block = f'<rect width="12" height="12" rx="2" fill="{color}"{outline}/>'
    svg.append(f'<g transform="translate({x} {y})">')
    if level:
        delay = week * 0.049 + row * 0.061
        lift = 3 + level
        svg.append(f'<g class="still">{block}</g><rect width="12" height="12" rx="2" fill="#321219"/>')
        svg.append(f'''<g class="lift">{block}
<animateTransform attributeName="transform" type="translate" values="0 0;0 -{lift};0 0;0 0" keyTimes="0;.11;.24;1" begin="-{delay:.3f}s" dur="4.6s" repeatCount="indefinite"/>
</g>''')
    else:
        svg.append(block)
    svg.append("</g>")

for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
    svg.append(f'<text x="34" y="{100 + row * 16}" fill="#c3a7a9" font-size="12">{label}</text>')
svg.append('<text x="66" y="223" font-size="13" fill="#c3a7a9">Outlined blocks mark the longest streak</text></g></svg>')
Path("assets/contributions.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")
