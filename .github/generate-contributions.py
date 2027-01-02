from datetime import date, timedelta
from html.parser import HTMLParser
from itertools import groupby
import re
from urllib.request import urlopen

from profile_theme import write_panel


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
<style>
.tile { transform-box:fill-box; transform-origin:center; animation:reveal 6s both infinite; }
.highlight { animation:streak 6s both infinite; }
@keyframes reveal {
    0%, 100% { opacity:.04; transform:translateY(4px) scale(.32) }
    8% { opacity:1; transform:translateY(-2px) scale(1) }
    14%, 70% { opacity:1; transform:translateY(0) scale(1) }
    79% { opacity:.04; transform:translateY(3px) scale(.35) }
}
@keyframes streak {
    0%, 100% { opacity:0 }
    7%, 51% { opacity:.95 }
    65% { opacity:0 }
}
@media(prefers-reduced-motion:reduce) {
    .tile, .highlight { animation:none }
    .highlight { opacity:.85 }
}
</style>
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
label_week = -4
longest = set(longest)
for day, (level, key) in days.items():
    week, row = divmod((day - start).days, 7)
    x, y = 66 + week * 14, 90 + row * 16
    if day.day <= 7 and month != day.month and week - label_week >= 4:
        svg.append(f'<text x="{x}" y="72" fill="#c3a7a9" font-size="13">{day:%b}</text>')
        month = day.month
        label_week = week
    delay = week * .020 + row * .015
    count = calendar.counts[key]
    svg.append(
        f'<g transform="translate({x} {y})" data-date="{day.isoformat()}" '
        f'data-level="{level}" data-count="{count}">'
        f'<title>{day.isoformat()}: {count:,} contribution{"s" if count != 1 else ""}</title>'
        f'<g class="tile" style="animation-delay:{delay:.3f}s">'
        f'<rect width="12" height="12" rx="2" fill="{colors[level]}"/>'
    )
    if day in longest:
        svg.append(
            f'<rect class="highlight" x=".5" y=".5" width="11" height="11" rx="1.5" fill="none" '
            f'stroke="#ffd1d2" stroke-width=".75" style="animation-delay:{delay:.3f}s"/>'
        )
    svg.append("</g></g>")

for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
    svg.append(f'<text x="34" y="{100 + row * 16}" fill="#c3a7a9" font-size="12">{label}</text>')
svg.append('<text x="66" y="223" font-size="13" fill="#c3a7a9">Outlined days mark the longest streak</text></g></svg>')
write_panel("contribution-calendar", "\n".join(svg) + "\n")
