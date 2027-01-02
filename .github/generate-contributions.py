from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs and "data-level" in attrs:
            self.days[date.fromisoformat(attrs["data-date"])] = int(attrs["data-level"])


with urlopen("https://github.com/users/Proxy939/contributions", timeout=30) as response:
    calendar = Calendar()
    calendar.feed(response.read().decode("utf-8"))

days = calendar.days
colors = ("#291516", "#632321", "#a1322b", "#e84f42", "#ff796d")
if not 350 <= len(days) <= 371 or not set(days.values()) <= set(range(len(colors))):
    raise ValueError("GitHub returned an unexpected contribution calendar")

active_days = sum(level > 0 for level in days.values())
first = min(days)
last = max(days)
start = first - timedelta(days=(first.weekday() + 1) % 7)
svg = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="252" viewBox="0 0 1040 252" role="img" aria-labelledby="title">
<title id="title">GitHub contribution calendar</title>
<style>.still { display: none } @media (prefers-reduced-motion: reduce) { .lift { display: none } .still { display: inline } }</style>
<rect width="1040" height="252" rx="18" fill="#140d0e"/>
<rect x="24" y="23" width="10" height="10" rx="2" fill="#ff675a"/>
<g fill="#f4dedb" font-family="monospace">
<text x="47" y="34" font-size="20" font-weight="bold">git activity</text>
<text x="1016" y="34" text-anchor="end" font-size="14">PUBLIC CONTRIBUTION CALENDAR</text>
</g>''']
month = None
for day, level in sorted(days.items()):
    week, row = divmod((day - start).days, 7)
    x, y = 99 + week * 17, 79 + row * 18
    if month != day.month:
        if row == 0 or month is None:
            svg.append(f'<text x="{x}" y="64" fill="#c7aaa7" font-family="monospace" font-size="13">{day:%b}</text>')
            month = day.month
    color = colors[level]
    block = f'<rect width="13" height="13" rx="2" fill="{color}"/>'
    svg.append(f'<g transform="translate({x} {y})">')
    if level:
        delay = (week * 0.075 + row * 0.035) % 4.8
        lift = 2 + level
        svg.append(f'<g class="still">{block}</g><rect width="13" height="13" rx="2" fill="#291516"/>')
        svg.append(f'''<g class="lift">{block}
<animateTransform attributeName="transform" type="translate" values="0 0;0 -{lift};0 0;0 0" keyTimes="0;.12;.26;1" begin="{delay:.3f}s" dur="4.8s" repeatCount="indefinite"/>
</g>''')
    else:
        svg.append(block)
    svg.append("</g>")

for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
    svg.append(f'<text x="48" y="{89 + row * 18}" fill="#c7aaa7" font-family="monospace" font-size="13">{label}</text>')
svg.append(f'<text x="48" y="225" fill="#c7aaa7" font-family="monospace" font-size="13">{first:%b %Y} – {last:%b %Y} / {active_days} active days</text>')
svg.append('<text x="848" y="225" fill="#c7aaa7" font-family="monospace" font-size="13">Less</text>')
for index, color in enumerate(colors):
    svg.append(f'<rect x="{885 + index * 17}" y="214" width="13" height="13" rx="2" fill="{color}"/>')
svg.append('<text x="975" y="225" fill="#c7aaa7" font-family="monospace" font-size="13">More</text></svg>')
Path("assets/contributions.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")
